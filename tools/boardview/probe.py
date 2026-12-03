#!/usr/bin/env python3
"""Team C board probe: runs on a Raspberry Pi, sent over SSH by boardview.py (nothing to install).

Prints one JSON line every --period seconds on stdout. It only reads:
- GPIO 0-27 levels and functions from /dev/gpiomem at ~200 Hz (does not request the lines, so
  main.py / teamc-node keep them; edges between two lines are counted, so a short button press
  or a blinking LED still shows up), else `pinctrl get` at ~10 Hz;
- system state (temperature, under-voltage, load, WiFi), the transceiver process (main.py,
  teamc-node, nrf24_probe) and its arguments, the USB stick, ~/teamc-run.log;
- the nRF24 registers over /dev/spidev0.0 (R_REGISTER only) while no transceiver is running;
- the MAX17048 fuel gauge (I2C 0x36) if it answers.
Standard library only (Python 3.9+).
"""

import ctypes
import fcntl
import json
import mmap
import os
import re
import shutil
import subprocess
import sys
import threading
import time

NPINS = 28
MASK = (1 << NPINS) - 1
SAMPLE_HZ = 200
TRANSCEIVERS = ("main.py", "teamc-node", "nrf24_probe")
RUN_LOG = os.path.expanduser("~/teamc-run.log")


# --------------------------------------------------------------------------------------- GPIO ----
class Gpio:
    """GPLEV0 / GPFSEL0-2 of the BCM2837 through /dev/gpiomem, else `pinctrl get`."""

    PINCTRL_FUNC = {"ip": 0, "op": 1, "a0": 4, "a1": 5, "a2": 6, "a3": 7, "a4": 3, "a5": 2}
    PINCTRL_RE = re.compile(r"^\s*(\d+):\s+(\w+)\s.*?\|\s*(hi|lo)")

    def __init__(self):
        self.source = "none"
        self.error = ""
        self.words = None
        self.prev = None          # last sampled level, carried across windows
        try:
            fd = os.open("/dev/gpiomem", os.O_RDWR | os.O_SYNC)
            try:
                mm = mmap.mmap(fd, 4096, mmap.MAP_SHARED, mmap.PROT_READ)
            finally:
                os.close(fd)
            # native 'I' items: each read is one aligned 32-bit load (peripheral registers)
            self.words = memoryview(mm).cast("I")
            self.source = "gpiomem"
        except (OSError, ValueError) as error:
            self.error = f"/dev/gpiomem: {error}"
            if shutil.which("pinctrl"):
                self.source = "pinctrl"

    def level(self):
        if self.source == "gpiomem":
            return self.words[13] & MASK          # GPLEV0 at 0x34
        return self.full()[0]

    def full(self):
        """(level bitmask, [function code per pin]) - code as in GPFSEL: 0 in, 1 out, else alt."""
        if self.source == "gpiomem":
            fsel = []
            for pin in range(NPINS):
                fsel.append((self.words[pin // 10] >> (3 * (pin % 10))) & 7)
            return self.words[13] & MASK, fsel
        if self.source == "pinctrl":
            try:
                out = subprocess.run(["pinctrl", "get", f"0-{NPINS - 1}"], capture_output=True,
                                     text=True, timeout=2).stdout
            except (OSError, subprocess.SubprocessError) as error:
                self.error = f"pinctrl: {error}"
                return 0, [0] * NPINS
            lev, fsel = 0, [0] * NPINS
            for line in out.splitlines():
                m = self.PINCTRL_RE.match(line)
                if m and int(m.group(1)) < NPINS:
                    pin = int(m.group(1))
                    fsel[pin] = self.PINCTRL_FUNC.get(m.group(2), 0)
                    if m.group(3) == "hi":
                        lev |= 1 << pin
            return lev, fsel
        return 0, [0] * NPINS


def gpio_window(gpio, duration):
    """Sample for `duration` s: last level, which levels were seen, edges per pin."""
    lev, fsel = gpio.full()
    if gpio.source == "none":
        time.sleep(duration)
        return {"source": "none", "error": gpio.error}
    hz = SAMPLE_HZ if gpio.source == "gpiomem" else 10
    edges = [0] * NPINS
    prev = lev if gpio.prev is None else gpio.prev
    seen_hi, seen_lo = lev | prev, (~lev | ~prev) & MASK
    changed = lev ^ prev
    for pin in range(NPINS):
        if changed >> pin & 1:
            edges[pin] += 1
    prev = lev
    end = time.monotonic() + duration
    while True:
        now = time.monotonic()
        if now >= end:
            break
        time.sleep(min(1.0 / hz, end - now))
        lev = gpio.level()
        changed = lev ^ prev
        if changed:
            for pin in range(NPINS):
                if changed >> pin & 1:
                    edges[pin] += 1
        seen_hi |= lev
        seen_lo |= ~lev & MASK
        prev = lev
    gpio.prev = prev
    return {"source": gpio.source, "lev": lev, "hi": seen_hi, "lo": seen_lo, "fsel": fsel,
            "edges": edges, "error": gpio.error}


# ---------------------------------------------------------------------------- nRF24 over SPI ----
class SpiXfer(ctypes.Structure):
    _fields_ = [("tx_buf", ctypes.c_uint64), ("rx_buf", ctypes.c_uint64), ("len", ctypes.c_uint32),
                ("speed_hz", ctypes.c_uint32), ("delay_usecs", ctypes.c_uint16),
                ("bits_per_word", ctypes.c_uint8), ("cs_change", ctypes.c_uint8),
                ("tx_nbits", ctypes.c_uint8), ("rx_nbits", ctypes.c_uint8),
                ("word_delay_usecs", ctypes.c_uint8), ("pad", ctypes.c_uint8)]


SPI_IOC_MESSAGE_1 = 0x40206B00
NRF_REGS = {"CONFIG": 0x00, "EN_AA": 0x01, "SETUP_AW": 0x03, "SETUP_RETR": 0x04, "RF_CH": 0x05,
            "RF_SETUP": 0x06, "STATUS": 0x07, "FIFO_STATUS": 0x17}


def nrf24_read(dev="/dev/spidev0.0"):
    """R_REGISTER of a few registers (no write, CE untouched)."""
    if not os.path.exists(dev):
        return {"ok": False, "why": f"{dev} missing (SPI off?)"}
    try:
        fd = os.open(dev, os.O_RDWR)
    except OSError as error:
        return {"ok": False, "why": f"{dev}: {error.strerror}"}
    regs = {}
    try:
        for name, reg in NRF_REGS.items():
            tx = ctypes.create_string_buffer(bytes([reg & 0x1F, 0xFF]), 2)
            rx = ctypes.create_string_buffer(2)
            xfer = SpiXfer(tx_buf=ctypes.addressof(tx), rx_buf=ctypes.addressof(rx), len=2,
                           speed_hz=1_000_000, bits_per_word=8)
            fcntl.ioctl(fd, SPI_IOC_MESSAGE_1, xfer)
            regs[name] = rx.raw[1]
            regs["_status_byte"] = rx.raw[0]
    except OSError as error:
        return {"ok": False, "why": f"SPI transfer: {error.strerror}"}
    finally:
        os.close(fd)
    values = {regs[n] for n in NRF_REGS}
    aw = regs["SETUP_AW"]
    if values <= {0x00} or values <= {0xFF}:
        why = "all registers read 0x%02X: no answer (wiring, 3V3, CSN?)" % regs["CONFIG"]
        return {"ok": False, "why": why, "regs": regs}
    if aw not in (1, 2, 3) or regs["RF_CH"] > 0x7F:
        return {"ok": False, "why": "registers look wrong (SPI noise or another chip)", "regs": regs}
    rf = regs["RF_SETUP"]
    rate = "250k" if rf & 0x20 else ("2M" if rf & 0x08 else "1M")
    pa = {0: "min (-18)", 1: "low (-12)", 2: "high (-6)", 3: "max (0)"}[(rf >> 1) & 3]
    cfg = regs["CONFIG"]
    return {"ok": True, "regs": regs, "channel": regs["RF_CH"], "rate": rate, "pa": pa,
            "powered": bool(cfg & 2), "prim_rx": bool(cfg & 1), "crc": bool(cfg & 8)}


# ----------------------------------------------------------------------- MAX17048 over I2C ----
class I2cMsg(ctypes.Structure):
    _fields_ = [("addr", ctypes.c_uint16), ("flags", ctypes.c_uint16), ("len", ctypes.c_uint16),
                ("buf", ctypes.c_void_p)]


class I2cRdwr(ctypes.Structure):
    _fields_ = [("msgs", ctypes.POINTER(I2cMsg)), ("nmsgs", ctypes.c_uint32)]


I2C_RDWR = 0x0707


def max17048_read(dev="/dev/i2c-1", addr=0x36):
    if not os.path.exists(dev):
        return {"ok": False, "why": f"{dev} missing (I2C off?)"}
    try:
        fd = os.open(dev, os.O_RDWR)
    except OSError as error:
        return {"ok": False, "why": f"{dev}: {error.strerror}"}

    def word(reg):
        wbuf = ctypes.create_string_buffer(bytes([reg]), 1)
        rbuf = ctypes.create_string_buffer(2)
        msgs = (I2cMsg * 2)(I2cMsg(addr, 0, 1, ctypes.addressof(wbuf)),
                            I2cMsg(addr, 1, 2, ctypes.addressof(rbuf)))
        fcntl.ioctl(fd, I2C_RDWR, I2cRdwr(msgs, 2))
        return rbuf.raw[0] << 8 | rbuf.raw[1]

    try:
        vcell = word(0x02) * 78.125e-6
        soc = word(0x04) / 256.0
        version = word(0x08)
    except OSError as error:
        return {"ok": False, "why": "no fuel gauge at 0x36" if error.errno in (6, 121) else error.strerror}
    finally:
        os.close(fd)
    return {"ok": True, "vcell": round(vcell, 3), "soc": round(soc, 1), "version": version}


# ------------------------------------------------------------------------------ slow state ----
def read(path, default=""):
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read()
    except OSError:
        return default


def run(cmd, timeout=2):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        return ""


def system():
    s = {"hostname": os.uname().nodename, "model": read("/proc/device-tree/model").strip("\0\n")}
    up = read("/proc/uptime").split()
    s["uptime"] = float(up[0]) if up else None
    s["load"] = [float(x) for x in read("/proc/loadavg").split()[:3]] if read("/proc/loadavg") else None
    temp = read("/sys/class/thermal/thermal_zone0/temp").strip()
    s["temp"] = int(temp) / 1000 if temp.isdigit() else None
    mem = dict(re.findall(r"^(\w+):\s+(\d+)", read("/proc/meminfo"), re.M))
    if "MemTotal" in mem:
        s["mem"] = [int(mem.get("MemAvailable", 0)) // 1024, int(mem["MemTotal"]) // 1024]
    s["spi"] = os.path.exists("/dev/spidev0.0")
    s["i2c"] = os.path.exists("/dev/i2c-1")
    return s


def throttled():
    out = run(["vcgencmd", "get_throttled"]) if shutil.which("vcgencmd") else ""
    m = re.search(r"0x([0-9a-fA-F]+)", out)
    return int(m.group(1), 16) if m else None


def network():
    n = {"ips": []}
    for line in run(["ip", "-4", "-o", "addr", "show"]).splitlines():
        parts = line.split()
        if len(parts) >= 4 and parts[1] != "lo":
            n["ips"].append(f"{parts[1]} {parts[3].split('/')[0]}")
    m = re.search(r"wlan0:\s+\S+\s+([\d.]+)\s+(-?[\d.]+)", read("/proc/net/wireless"))
    if m:
        n["wifi_dbm"] = float(m.group(2))
    if shutil.which("nmcli"):
        n["ssid"] = run(["nmcli", "-t", "-g", "GENERAL.CONNECTION", "device", "show", "wlan0"]) or None
    return n


def processes(self_pid):
    found = []
    clk = os.sysconf("SC_CLK_TCK")
    uptime = float(read("/proc/uptime", "0").split()[0] or 0)
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or int(pid) == self_pid:
            continue
        raw = read(f"/proc/{pid}/cmdline")
        if not raw:
            continue
        argv = raw.rstrip("\0").split("\0")
        hit = next((i for i, a in enumerate(argv[:3]) if os.path.basename(a) in TRANSCEIVERS), None)
        if hit is None or os.path.basename(argv[0]) in ("sudo", "tee", "bash", "sh", "ssh", "timeout"):
            continue
        prog = os.path.basename(argv[hit])
        args = argv[hit + 1:]
        p = {"pid": int(pid), "prog": prog, "cmd": " ".join(argv)[:300]}
        stat = read(f"/proc/{pid}/stat")
        if stat:
            fields = stat.rsplit(")", 1)[-1].split()
            p["elapsed"] = round(uptime - int(fields[19]) / clk, 1)
        opts = {}
        i = 0
        while i < len(args):
            a = args[i]
            if a.startswith("--"):
                key, _, val = a[2:].partition("=")
                if not val and i + 1 < len(args) and not args[i + 1].startswith("-"):
                    val = args[i + 1]
                    i += 1
                opts[key] = val or True
            elif prog == "nrf24_probe" and "action" not in opts:
                opts["action"] = a
            i += 1
        if prog == "main.py" and not ("mode" in opts and "role" in opts):
            try:
                cwd = os.readlink(f"/proc/{pid}/cwd")
                box = json.loads(read(os.path.join(cwd, "config.json"), "{}") or "{}")
                opts.setdefault("mode", box.get("mode", "qm"))
                if box.get("tx_rx_mode"):
                    opts.setdefault("role", box["tx_rx_mode"])
            except (OSError, ValueError):
                pass
        p["opts"] = opts
        found.append(p)
    return found


def is_usb_disk(dev):
    """sda / sda1 -> True if the disk hangs off a USB host (a stick), not a SATA / virtual disk."""
    disk = re.sub(r"\d+$", "", os.path.basename(dev))
    return disk.startswith("sd") and "/usb" in os.path.realpath(f"/sys/block/{disk}")


def stick():
    s = {"plugged": [], "mounts": []}
    for dev in sorted(os.listdir("/sys/block")) if os.path.isdir("/sys/block") else []:
        if not is_usb_disk(dev):
            continue
        sectors = read(f"/sys/block/{dev}/size").strip()
        model = (read(f"/sys/block/{dev}/device/vendor").strip() + " "
                 + read(f"/sys/block/{dev}/device/model").strip()).strip()
        s["plugged"].append({"dev": dev, "model": model,
                             "gb": round(int(sectors) * 512 / 1e9, 1) if sectors.isdigit() else None})
    for line in read("/proc/mounts").splitlines():
        parts = line.split()
        if len(parts) < 3 or not parts[0].startswith("/dev/sd") or not is_usb_disk(parts[0]):
            continue
        parts = [re.sub(r"\\([0-7]{3})", lambda o: chr(int(o.group(1), 8)), x) for x in parts]
        m = {"dev": parts[0], "at": parts[1], "fs": parts[2], "files": []}
        try:
            st = os.statvfs(parts[1])
            m["free_mb"] = st.f_bavail * st.f_frsize // 1_000_000
            m["size_mb"] = st.f_blocks * st.f_frsize // 1_000_000
            entries = []
            with os.scandir(parts[1]) as it:
                for e in it:
                    if e.name.startswith(".") or e.name in ("System Volume Information", "$RECYCLE.BIN"):
                        continue
                    st_e = e.stat(follow_symlinks=False)
                    entries.append((st_e.st_mtime, e.name + ("/" if e.is_dir() else ""),
                                    None if e.is_dir() else st_e.st_size))
            entries.sort(reverse=True)
            m["files"] = [{"name": n, "size": sz, "mtime": t} for t, n, sz in entries[:10]]
            m["count"] = len(entries)
        except OSError as error:
            m["error"] = error.strerror
        s["mounts"].append(m)
    return s


def run_log():
    try:
        st = os.stat(RUN_LOG)
    except OSError:
        return None
    if time.time() - st.st_mtime > 6 * 3600:
        return None
    with open(RUN_LOG, "rb") as f:
        f.seek(max(0, st.st_size - 16384))
        # NUL bytes: what a hard power-off leaves at the end of the file; not text
        lines = f.read().replace(b"\0", b"").decode("utf-8", "replace").replace("\r", "\n").splitlines()
        if st.st_size > 16384 and lines:
            lines = lines[1:]
        lines = [x for x in lines if x.strip()]
    return {"mtime": st.st_mtime, "lines": lines[-60:]}


APP = os.path.expanduser("~/mtp_transciever")


def _rate(text):
    """250k / 1m / 2m / RF24_1MBPS / 1MBPS -> '250 kbps' / '1 Mbps' / '2 Mbps'."""
    t = str(text or "").lower().replace("rf24_", "").replace("bps", "")
    return {"250k": "250 kbps", "1m": "1 Mbps", "2m": "2 Mbps"}.get(t, str(text) if text else None)


def schemes():
    """The radio scheme of every mode as this box would run it: the transceiver's own files
    (configs/<mode>.json, the box's config.json overrides, p2p.py, NMP-1's constants) and its git commit."""
    if not os.path.isdir(APP):
        return {"error": f"{APP} not found"}
    out = {"app": APP, "modes": {}}
    head = read(f"{APP}/.git/HEAD").strip()
    if head.startswith("ref: "):
        ref = head[5:]
        out["branch"] = ref.rsplit("/", 1)[-1]
        sha = read(f"{APP}/.git/{ref}").strip()
        if not sha:
            for line in read(f"{APP}/.git/packed-refs").splitlines():
                if line.endswith(" " + ref):
                    sha = line.split()[0]
        out["commit"] = sha[:7] or None
    else:
        out["commit"] = head[:7] or None
    try:
        box = json.loads(read(f"{APP}/config.json") or "{}")
    except ValueError:
        box = {"_error": "config.json is not valid JSON"}
    out["box"] = box
    overrides = {k: v for k, v in box.items() if k not in ("mode", "tx_rx_mode", "_error")}

    p2p = read(f"{APP}/mtp/p2p.py")
    m = re.search(r"set_retries\((\d+),\s*(\d+)\)", p2p)
    retry = {"count": int(m.group(2)), "delay_us": (int(m.group(1)) + 1) * 250} if m else None
    dyn = re.search(r"dynamic_payloads\s*=\s*(True|False)", p2p)
    for mode in ("qm", "sri", "mrm"):
        try:
            cfg = json.loads(read(f"{APP}/configs/{mode}.json") or "{}")
        except ValueError:
            cfg = {}
        eff = {**cfg, **overrides}
        ch = eff.get("channel")
        out["modes"][mode] = {
            "protocol": "p2p: Enhanced ShockBurst, hardware ACK",
            "channel": ch, "mhz": 2400 + ch if isinstance(ch, int) else None,
            "rate": _rate(eff.get("data_rate")), "pa": eff.get("pa_level"), "address": eff.get("address"),
            "ack": True, "retries": retry,
            "payload": ("dynamic, " if dyn and dyn.group(1) == "True" else "") + "4 B header + up to 28 B data",
            "crc": "16 bit", "compression": eff.get("compression"), "spi_hz": eff.get("spi_hz"),
            "overrides": sorted(k for k in overrides if k in cfg or k in ("channel", "data_rate", "pa_level", "address")),
        }

    nm_src = read(f"{APP}/mtp/modes/nm/radio.py")
    if nm_src:
        def grab(pattern, default=None):
            g = re.search(pattern, nm_src, re.M)
            return g.group(1) if g else default
        try:
            nm_cfg = json.loads(read(f"{APP}/configs/nm.json") or "{}")
        except ValueError:
            nm_cfg = {}
        ch = grab(r"^CHANNEL\s*=\s*(\d+)")
        ch = int(ch) if ch else None
        ack = grab(r"^AUTO_ACK\b[^\n]*=\s*(True|False)\s*$")
        size = grab(r"^PAYLOAD_SIZE\s*=\s*(\d+)")
        out["modes"]["nm"] = {
            "protocol": "NMP-1: broadcast, relay, HAVE-bitmap repair",
            "channel": ch, "mhz": 2400 + ch if ch is not None else None,
            "rate": _rate(grab(r"data_rate\s*=\s*pyrf24\.RF24_(\w+)")),
            "pa": {**nm_cfg, **overrides}.get("pa_level"),
            "address": ("0x" + grab(r'ADDRESS\s*=\s*bytes\.fromhex\("([0-9A-Fa-f]+)"\)', "")) or None,
            "ack": ack == "True" if ack else None, "retries": None,
            "payload": f"static {size} B" if size else None,
            "crc": (grab(r"RF24_CRC_(\d+)") or "?") + " bit",
            "overrides": sorted(k for k in overrides if k == "pa_level"),
        }
    return out


class Slow(threading.Thread):
    """Everything that is not GPIO, on its own thread so the 200 Hz sampling never waits."""

    def __init__(self):
        super().__init__(daemon=True)
        self.lock = threading.Lock()
        self.data = {}
        self.version = 0

    def put(self, **kw):
        with self.lock:
            self.data.update(kw)
            self.version += 1

    def snapshot(self):
        with self.lock:
            return self.version, dict(self.data)

    def run(self):
        me = os.getpid()
        tick = 0
        while True:
            try:
                procs = processes(me)
                kw = {"sys": system(), "procs": procs, "log": run_log()}
                if tick % 2 == 0:
                    kw["throttled"] = throttled()
                    kw["stick"] = stick()
                    # only while nothing else drives the radio
                    kw["radio"] = nrf24_read() if not procs else {"ok": None, "why": "in use by " + procs[0]["prog"]}
                if tick % 5 == 0:
                    kw["net"] = network()
                    kw["battery"] = max17048_read()
                if tick % 10 == 0:
                    kw["schemes"] = schemes()
                kw["probe_error"] = None
                self.put(**kw)
            except Exception as error:      # keep the probe alive; report what broke
                self.put(probe_error=f"{type(error).__name__}: {error}")
            tick += 1
            time.sleep(1.0)


def main():
    period = 0.2
    if "--period" in sys.argv:
        period = float(sys.argv[sys.argv.index("--period") + 1])
    try:
        os.nice(5)
    except OSError:
        pass
    gpio = Gpio()
    slow = Slow()
    slow.start()
    sent = -1
    out = sys.stdout
    while True:
        line = {"t": time.time(), "gpio": gpio_window(gpio, period)}
        version, data = slow.snapshot()
        if version != sent:
            line["slow"] = data
            sent = version
        try:
            out.write(json.dumps(line, separators=(",", ":")) + "\n")
            out.flush()
        except BrokenPipeError:
            # the viewer went away: silence the flush at interpreter exit
            os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
            return


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
