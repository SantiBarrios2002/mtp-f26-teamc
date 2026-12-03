#!/usr/bin/env python3
"""Team C boards - live viewer for the two Raspberry Pi 3 A+ boxes (C1, C2). Standard library only.

    python3 tools/boardview/boardview.py            # targets from the repo's .env, then open http://localhost:8765
    python3 tools/boardview/boardview.py --c1 mtp-team-c1@192.168.1.164 --c2 local
    python3 tools/boardview/boardview.py --demo      # synthetic boards, no SSH (to try the page)

For each board it starts `ssh <target> 'exec python3 -u - --period 0.2'`, sends probe.py on stdin and reads one
JSON line per 0.2 s back (GPIO levels/edges, system, transceiver process, stick, radio registers). The page
(index.html) gets the merged state over Server-Sent Events. Nothing is installed on the Pis; the probe only reads.
"""

import argparse
import collections
import json
import math
import os
import queue
import re
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROBE_PATH = HERE / "probe.py"
PINS_PATH = HERE / "pins.json"
INDEX_PATH = HERE / "index.html"

PERIOD = 0.2            # probe window (s)
STALE_S = 6.0           # no line for this long -> kill and reconnect
RETRY_S = 3.0           # wait between connection attempts
NPINS = 28
EOF = object()
TARGET_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]*@[A-Za-z0-9][A-Za-z0-9._:-]*$")   # never starts with '-' 
SSH_OPTS = ["-T", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", "-o", "ServerAliveInterval=3",
            "-o", "ServerAliveCountMax=2", "-o", "StrictHostKeyChecking=accept-new"]
REMOTE_CMD = f"exec python3 -u - --period {PERIOD}"

# 40-pin header, index = physical pin: int = BCM GPIO, str = power/ground
HEADER = [None, "3V3", "5V", 2, "5V", 3, "GND", 4, 14, "GND", 15, 17, 18, 27, "GND", 22, 23, "3V3", 24,
          10, "GND", 9, 25, 11, 8, "GND", 7, 0, 1, 5, "GND", 6, 12, 13, "GND", 19, 16, 26, 20, "GND", 21]
PHYS = {g: i for i, g in enumerate(HEADER) if isinstance(g, int)}
FSEL_NAME = {0: "input", 1: "output", 4: "alt0", 5: "alt1", 6: "alt2", 7: "alt3", 3: "alt4", 2: "alt5"}


# ------------------------------------------------------------------------------------ .env ----
def find_env(explicit=None):
    if explicit:
        return Path(explicit).expanduser()
    dirs = []
    for base in (HERE, Path.cwd()):
        dirs += [base, *base.parents]
    try:     # from a git worktree, .env lives in the main checkout (parent of the common .git dir)
        common = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=HERE, capture_output=True,
                                text=True, timeout=3).stdout.strip()
        if common:
            dirs.append((HERE / common).resolve().parent)
    except (OSError, subprocess.SubprocessError):
        pass
    for d in dirs:
        if (d / ".env").is_file():
            return d / ".env"
    return None


def load_env(path):
    """KEY=VALUE lines; trailing '# comments' stripped; *PASSWORD* keys are skipped, never stored."""
    values = {}
    if not path or not path.is_file():
        return values
    for raw in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        if key.startswith("export "):
            key = key[7:].strip()
        if "PASSWORD" in key.upper():
            continue
        val = re.split(r"\s+#", val, maxsplit=1)[0].strip()
        if val.startswith("#"):
            val = ""
        if len(val) >= 2 and val[0] == val[-1] and val[0] in "'\"":
            val = val[1:-1]
        values[key] = val
    return values


def env_target(env, board):
    user = env.get(f"PI_USER_{board}")
    ip = env.get(f"PI_IP_{board}")
    host = env.get(f"PI_HOSTNAME_{board}")
    if user and ip:
        return f"{user}@{ip}"
    if user and host:
        return f"{user}@{host}.local"
    return None


def valid_target(target):
    return isinstance(target, str) and (target == "local" or bool(TARGET_RE.match(target)))


def hint_for(error):
    e = (error or "").lower()
    if "permission denied" in e:
        return ("SSH key not on this Pi (BatchMode never asks for a password): run ssh-copy-id <user>@<ip> "
                "once from this laptop")
    if "host key verification failed" in e or "remote host identification has changed" in e:
        return "The Pi was re-flashed: ssh-keygen -R <ip> (or <host>.local), then reconnect"
    if "could not resolve" in e or "name or service not known" in e:
        return ("Name does not resolve: .local names do not work from WSL. Use the IP (the Pi's `hostname -I`, "
                "or the phone hotspot's client list)")
    if any(s in e for s in ("timed out", "no route to host", "network is unreachable", "no data for")):
        return ("No answer: wrong IP, Pi off or still booting, or the laptop is on another network "
                "(both must be on the same WiFi / hotspot)")
    if "connection refused" in e:
        return "The Pi answers but SSH is not running yet (still booting?)"
    if "python3" in e and "not found" in e:
        return "python3 missing on the Pi"
    return None


# ------------------------------------------------------------------------------- sources ----
class ProcSource:
    """ssh (or a local python) running probe.py; stdout lines -> queue."""

    def __init__(self, argv, q):
        self.err = collections.deque(maxlen=12)
        self.p = subprocess.Popen(argv, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, start_new_session=True)
        self.threads = [threading.Thread(target=self._feed, daemon=True),
                        threading.Thread(target=self._out, args=(q,), daemon=True),
                        threading.Thread(target=self._errs, daemon=True)]
        for t in self.threads:
            t.start()

    def _feed(self):
        try:
            self.p.stdin.write(PROBE_PATH.read_bytes())
            self.p.stdin.close()
        except OSError:
            pass

    def _out(self, q):
        try:
            for line in self.p.stdout:
                q.put(line.decode("utf-8", "replace"))
        except (OSError, ValueError):
            pass
        q.put(EOF)

    def _errs(self):
        try:
            for line in self.p.stderr:
                text = line.decode("utf-8", "replace").rstrip()
                if text and not text.startswith("Warning: Permanently added"):
                    self.err.append(text)
        except (OSError, ValueError):
            pass

    def note(self, text):
        self.err.append(text)

    def kill(self):
        if self.p.poll() is None:
            for sig in (signal.SIGTERM, signal.SIGKILL):
                try:
                    os.killpg(self.p.pid, sig)
                except (ProcessLookupError, PermissionError):
                    break
                try:
                    self.p.wait(1.0)
                    break
                except subprocess.TimeoutExpired:
                    continue

    def error(self):
        try:
            rc = self.p.wait(1.0)
        except subprocess.TimeoutExpired:
            rc = None
        self.threads[2].join(0.5)
        lines = list(self.err)
        if lines:
            tb = [x for x in lines if x.strip() and not x.startswith(" ")]
            return " | ".join((tb or lines)[-2:])[:400]
        return f"exited with code {rc}" if rc is not None else "connection closed"


class DemoSource:
    """Synthetic probe lines for --demo, fed through the same queue/handling path as a real board."""

    CYCLE = {"C1": 60.0, "C2": 80.0}
    OFFLINE = {"C2": (60.0, 72.0)}      # C2 goes silent here (WiFi drop), then refuses to connect
    IP = {"C1": "172.22.240.69", "C2": "172.22.240.209"}

    def __init__(self, name, t0, q):
        self.name, self.t0, self.q = name, t0, q
        self.stop = threading.Event()
        self.err = collections.deque(maxlen=4)
        self.prev = None
        threading.Thread(target=self._run, daemon=True).start()

    def note(self, text):
        self.err.append(text)

    def kill(self):
        self.stop.set()

    def error(self):
        return self.err[-1] if self.err else "demo source ended"

    def phase(self, t=None):
        return ((t if t is not None else time.monotonic()) - self.t0) % self.CYCLE[self.name]

    def offline(self, ph):
        w = self.OFFLINE.get(self.name)
        return bool(w and w[0] <= ph < w[1])

    def _run(self):
        if self.offline(self.phase()):
            self.stop.wait(1.0)
            self.err.append(f"ssh: connect to host {self.IP[self.name]} port 22: Connection timed out")
            self.q.put(EOF)
            return
        n = 0
        while not self.stop.wait(PERIOD):
            now = time.monotonic()
            if self.offline(self.phase(now)):
                continue                      # hangs: the server's 6 s watchdog must notice
            line = {"t": time.time(), "gpio": self.gpio_window(now)}
            if n % 5 == 0:
                line["slow"] = self.slow(self.phase(now), now)
            n += 1
            self.q.put(json.dumps(line) + "\n")

    # -- scenario ------------------------------------------------------------------------------
    def levels(self, ph):
        hi = {2, 3, 7, 8, 14, 15, 17, 27, 23, 16, 24, 4}
        lv = {p: (1 if p in hi else 0) for p in range(NPINS)}
        if self.name == "C1":
            xfer = 12 <= ph < 32
            if 3.0 <= ph < 3.12 or 6.0 <= ph < 7.2:
                lv[17] = 0                                  # a tap, then a 1.2 s press
            lv[27] = 0 if 10 <= ph else 1                   # RX -> TX at 10 s
            lv[23] = 0 if 14 <= ph < 20 else 1              # NM 14-20 s
            lv[16] = 0 if 25 <= ph < 40 else 1              # MRM 25-40 s
            lv[5] = (1 if int(ph * 4) % 2 == 0 else 0) if xfer else 0
            lv[6] = 1 if ph < 12 else ((1 if int(ph * 2) % 2 == 0 else 0) if 34 <= ph < 44 else 0)
            if xfer:
                lv[22] = 1 if (ph * 25) % 1 < 0.3 else 0    # TX bursts
                lv[24] = 0 if (ph * 25) % 1 > 0.75 else 1   # TX_DS
        else:
            lv[27] = 1
            if 20.0 <= ph < 20.1:
                lv[17] = 0
            lv[4] = 0 if 18 <= ph < 28 else 1               # a jumper on GPIO 4 (pin 7)
            if 10 <= ph < 34:
                lv[22] = 1                                  # RX: CE high = listening
            if 12 <= ph < 32:
                lv[24] = 0 if (ph * 25) % 1 > 0.7 else 1    # RX_DR
        return sum(v << p for p, v in lv.items())

    def gpio_window(self, now):
        steps = 40
        start = self.phase(now) - PERIOD
        edges = [0] * NPINS
        hi = lo = 0
        prev = self.prev
        lev = 0
        for i in range(1, steps + 1):
            lev = self.levels(start + PERIOD * i / steps)
            if prev is not None:
                ch = lev ^ prev
                for p in range(NPINS):
                    if ch >> p & 1:
                        edges[p] += 1
            prev = lev
            hi |= lev
            lo |= ~lev & ((1 << NPINS) - 1)
        self.prev = lev
        fsel = [0] * NPINS
        for p in (2, 3, 7, 8, 9, 10, 11, 14, 15):
            fsel[p] = 4
        fsel[22] = 1
        if self.name == "C1":
            fsel[5] = fsel[6] = 1                           # C2's LEDs stay inputs: "not driven"
        return {"source": "gpiomem", "lev": lev, "hi": hi, "lo": lo, "fsel": fsel, "edges": edges, "error": ""}

    def slow(self, ph, now):
        """now = monotonic (scenario clock); file / log times are wall-clock like on a real Pi."""
        c1 = self.name == "C1"
        wall = time.time()
        run = (12 <= ph < 32) if c1 else (10 <= ph < 34)
        start_ph = 12 if c1 else 10
        s = {"sys": {"hostname": f"mtp-team-{self.name.lower()}", "model": "Raspberry Pi 3 Model A Plus Rev 1.1",
                     "uptime": 3600 + now - self.t0, "load": [0.9 if run else 0.15, 0.4, 0.3],
                     "temp": round(47 + (6 if run else 0) + math.sin(now / 9), 1), "mem": [298, 421],
                     "spi": True, "i2c": True},
             "net": {"ips": [f"wlan0 {self.IP[self.name]}"], "wifi_dbm": -47.0 if c1 else -63.0, "ssid": "teamc-pi"},
             "probe_error": None}
        if run:
            role = "tx" if c1 else "rx"
            s["procs"] = [{"pid": 4242 if c1 else 5151, "prog": "main.py",
                           "cmd": f"/home/mtp/mtp_transciever/.venv/bin/python -u main.py --mode qm --role {role} --out test_qm.txt",
                           "elapsed": round(ph - start_ph, 1),
                           "opts": {"mode": "qm", "role": role, "out": "test_qm.txt"}}]
            s["radio"] = {"ok": None, "why": "in use by main.py"}
        else:
            s["procs"] = []
            s["radio"] = {"ok": True, "channel": 74, "rate": "250k", "pa": "min (-18)", "powered": False,
                          "prim_rx": False, "crc": True,
                          "regs": {"CONFIG": 8, "EN_AA": 63, "SETUP_AW": 3, "SETUP_RETR": 3, "RF_CH": 74,
                                   "RF_SETUP": 33, "STATUS": 14, "FIFO_STATUS": 17}}
        lines = ["Initializing transceiver in QM mode as " + ("TX" if c1 else "RX") + " (ch 74, 250k, PA min)"]
        if c1:
            lines += ["Mounted /mnt/usb", "Sending test.txt (145 312 B) -> zlib 48 211 B (3.01x)"]
            total = 1723
            sent = int(min(1.0, max(0.0, (ph - 13) / 18)) * total)
            for k in range(0, sent, 250):
                lines.append(f"  sent {k + 250 if k + 250 < sent else sent}/{total} packets, 3 retries")
            if ph >= 31 or not run:
                lines.append("Done: 1723 packets in 18.4 s (~21 kbps goodput, ACKed)")
        else:
            lines += ["Mounted /mnt/usb", "Listening on ch 74 ..."]
            if ph >= 12:
                lines.append("First packet from TeamC")
            if ph >= 32 or not run:
                lines += ["Received 1723 packets, zlib OK, 145 312 B", "Saved /mnt/usb/test_qm.txt (fsync), MD5 3b1f...e7"]
        end_ph = 32 if c1 else 34
        s["log"] = {"mtime": wall - (0.3 if run else (ph - end_ph) % self.CYCLE[self.name]), "lines": lines[-14:]}
        if c1:
            s["throttled"] = 0
            s["battery"] = {"ok": True, "vcell": round(3.95 - (now - self.t0) / 20000, 3), "soc": 81.4, "version": 18}
        else:
            s["throttled"] = 0x50005 if 40 <= ph < 44 else (0x50000 if ph >= 44 else 0)
            s["battery"] = {"ok": False, "why": "no fuel gauge at 0x36"}
        files = [{"name": "test.txt", "size": 145312, "mtime": wall - 86400},
                 {"name": "nm/", "size": None, "mtime": wall - 86400},
                 {"name": "CHECKSUMS.md5", "size": 160, "mtime": wall - 86400}]
        if not c1 and ph >= 32:
            files.insert(0, {"name": "test_qm.txt", "size": 145312, "mtime": wall - (ph - 32)})
        mounted = (8 <= ph < 36) if c1 else (9 <= ph < 36)
        s["stick"] = {"plugged": [{"dev": "sda", "model": "Generic USB DISK" if not c1 else "SanDisk Cruzer", "gb": 3.7 if not c1 else 15.4}],
                      "mounts": [{"dev": "/dev/sda1" if c1 else "/dev/sda", "at": "/mnt/usb", "fs": "vfat",
                                  "free_mb": 15120 if c1 else 3480, "size_mb": 15380 if c1 else 3700,
                                  "files": files, "count": len(files)}] if mounted else []}
        p2p = {"protocol": "p2p: Enhanced ShockBurst, hardware ACK", "channel": 74, "mhz": 2474, "rate": "250 kbps",
               "pa": "min", "address": "TeamC", "ack": True, "retries": {"count": 15, "delay_us": 1500},
               "payload": "dynamic, 4 B header + up to 28 B data", "crc": "16 bit", "overrides": []}
        s["schemes"] = {"branch": "modes", "commit": "830f214", "box": {"tx_rx_mode": "tx" if c1 else "rx"},
                        "modes": {"qm": p2p, "sri": dict(p2p), "mrm": dict(p2p),
                                  "nm": {"protocol": "NMP-1: broadcast, relay, HAVE-bitmap repair", "channel": 79,
                                         "mhz": 2479, "rate": "1 Mbps", "pa": "min", "address": "0x1C9B4E9B1C",
                                         "ack": False, "retries": None, "payload": "static 32 B", "crc": "16 bit",
                                         "overrides": []}}}
        return s


# -------------------------------------------------------------------------------- boards ----
def proc_label(p):
    opts = p.get("opts") or {}
    bits = []
    if opts.get("mode"):
        bits.append(str(opts["mode"]).upper())
    if opts.get("role"):
        bits.append(str(opts["role"]).upper())
    if opts.get("action"):
        bits.append(str(opts["action"]))
    if opts.get("out"):
        bits.append(f"out={opts['out']}")
    return p.get("prog", "?") + (f" ({' · '.join(bits)})" if bits else "")


def fmt_dur(s):
    s = int(max(0, s or 0))
    return f"{s // 3600}:{s // 60 % 60:02d}:{s % 60:02d}" if s >= 3600 else f"{s // 60}:{s % 60:02d}"


class Board:
    def __init__(self, name, target, hub):
        self.name = name
        self.target = target
        self.hub = hub
        self.lock = threading.RLock()
        self.restart = threading.Event()
        self.source = None
        self.conn = {"state": "connecting", "error": None, "hint": None, "since": time.monotonic(), "attempts": 0}
        self.last_rx = None
        self.last_fail = None
        self.new_session()

    # -- session state (reset on every connect) -------------------------------------------------
    def new_session(self):
        self.gpio = {}
        self.slow = {}
        self.slow_rx = None
        self.panel = {}
        self.first_gpio = True
        self.have_slow = False
        self.no_gpio_told = False
        self.hist = collections.deque(maxlen=15)          # (time, edges) of the last 3 s
        self.changed = 0                                  # pins seen toggling since connect
        self.last_edge = [None] * NPINS
        self.prev = {}
        self.led = {}
        self.unk_last = {}
        self.unk_pending = {}
        self.proc_seen = {}
        self.radio_ok = None
        self.throttle = None
        self.plugged = None
        self.mounts = None
        self.probe_error = None
        self.press_t = None
        self.last_tap = None

    def ev(self, kind, msg):
        self.hub.event(self.name, kind, msg)

    # -- connection loop ------------------------------------------------------------------------
    def argv(self, target):
        if target == "local":
            return [sys.executable, "-u", "-", "--period", str(PERIOD)]
        return ["ssh", *SSH_OPTS, "--", target, REMOTE_CMD]

    def set_target(self, target):
        with self.lock:
            old, self.target = self.target, target
            self.last_fail = None
        self.ev("conn", f"target {old} -> {target}, reconnecting")
        self.restart.set()
        src = self.source
        if src:
            src.kill()

    def kill(self):
        src = self.source
        if src:
            src.kill()

    def run(self):
        stopping = self.hub.stopping
        while not stopping.is_set():
            self.restart.clear()
            target = self.target
            with self.lock:
                self.conn.update(state="connecting", target=target)
                self.conn["attempts"] += 1
            q = queue.Queue()
            try:
                if self.hub.demo:
                    self.source = DemoSource(self.name, self.hub.t0, q)
                else:
                    self.source = ProcSource(self.argv(target), q)
            except OSError as error:
                self.offline(f"cannot start: {error}", online=False)
                stopping.wait(RETRY_S)
                continue
            online, err, last = False, None, time.monotonic()
            while True:
                if stopping.is_set() or self.restart.is_set():
                    err = "target changed" if self.restart.is_set() else "viewer stopped"
                    break
                try:
                    item = q.get(timeout=0.25)
                except queue.Empty:
                    if time.monotonic() - last > STALE_S:
                        err = f"no data for {STALE_S:.0f} s (WiFi drop? Pi hung or rebooting?)"
                        break
                    continue
                if item is EOF:
                    err = "target changed" if self.restart.is_set() else self.source.error()
                    break
                try:
                    msg = json.loads(item)
                except ValueError:
                    self.source.note(item.strip()[:200])
                    continue
                last = time.monotonic()
                if not online:
                    online = True
                    self.on_connect(target)
                try:
                    self.handle(msg)
                except Exception as error:      # a malformed line must not kill the board thread
                    self.ev("error", f"viewer could not process a probe line: {type(error).__name__}: {error}")
            self.source.kill()
            self.offline(err, online)
            if not stopping.is_set() and not self.restart.is_set():
                self.restart.wait(RETRY_S)

    def on_connect(self, target):
        with self.lock:
            self.new_session()
            self.conn.update(state="online", error=None, hint=None, since=time.monotonic(), target=target)
            self.last_fail = None
        self.ev("conn", f"connected ({target})")

    def offline(self, err, online):
        with self.lock:
            was = self.conn["state"]
            self.conn.update(state="offline", error=err, hint=hint_for(err), since=time.monotonic())
        if online or was == "online":
            self.ev("conn", f"disconnected: {err}")
        elif err != self.last_fail and err not in ("target changed", "viewer stopped"):
            self.ev("conn", f"cannot connect to {self.target}: {err}")
        self.last_fail = err

    # -- one probe line -------------------------------------------------------------------------
    def handle(self, msg):
        now = time.monotonic()      # durations: the wall clock can jump (WSL resyncs it by seconds)
        with self.lock:
            self.last_rx = now
            if isinstance(msg.get("gpio"), dict):
                self.on_gpio(msg["gpio"], now)
            if isinstance(msg.get("slow"), dict):
                self.on_slow(msg["slow"], now)

    def on_gpio(self, g, now):
        pins = self.hub.pins
        if g.get("source", "none") == "none" or "lev" not in g:
            self.gpio = {"source": g.get("source", "none"), "error": g.get("error")}
            self.panel = {"available": False, "why": g.get("error") or "no GPIO access"}
            if not self.no_gpio_told:
                self.no_gpio_told = True
                self.ev("error", f"no GPIO access on this host ({g.get('error') or 'no /dev/gpiomem, no pinctrl'})")
            return
        lev, hi, lo = int(g["lev"]), int(g.get("hi", g["lev"])), int(g.get("lo", ~g["lev"]))
        edges = list(g.get("edges") or [0] * NPINS) + [0] * NPINS
        edges = edges[:NPINS]
        fsel = list(g.get("fsel") or [0] * NPINS)[:NPINS]
        toggled = 0
        for p in range(NPINS):
            if edges[p] or (hi >> p & 1 and lo >> p & 1):
                toggled |= 1 << p
                self.last_edge[p] = now
        self.hist.append((now, edges))
        first = self.first_gpio
        self.first_gpio = False
        if not first:
            self.changed |= toggled

        def bit(p):
            return lev >> p & 1

        def asserted(p):
            return bit(p) == (0 if pins.get(p, {}).get("active", "high") == "low" else 1)

        def rate(p, span=1.0):
            win = [e[p] for t, e in self.hist if now - t <= span + 0.01]
            return round(sum(win) / max(PERIOD, len(win) * PERIOD), 1)

        def label(p):
            st = pins.get(p, {}).get("states", {})
            return st.get("low" if bit(p) == 0 else "high", "low" if bit(p) == 0 else "high")

        def ever(p):
            return bool(self.changed >> p & 1)

        cfg = self.hub.panel_cfg
        panel = {"available": True}

        # GO/STOP
        b = cfg.get("button")
        if b is not None:
            pressed = asserted(b)
            was = self.prev.get("button")
            name = pins.get(b, {}).get("name", f"GPIO {b}")
            if not first:
                if was is not None and pressed != was:
                    if pressed:
                        self.press_t = now
                        self.ev("button", f"{name} pressed")
                    else:
                        held = now - self.press_t if self.press_t else None
                        if held is not None and held < 0.5:
                            self.last_tap = now
                            self.ev("button", f"{name} released after {held:.1f} s (tap)")
                        else:
                            self.ev("button", f"{name} released" + (f" (held {held:.1f} s)" if held else ""))
                elif edges[b] >= 2:
                    taps = edges[b] // 2
                    self.last_tap = now
                    self.ev("button", f"{name} tapped" + (f" x{taps}" if taps > 1 else ""))
            self.prev["button"] = pressed
            panel["gostop"] = {"gpio": b, "pressed": pressed, "level": bit(b), "seen_change": ever(b),
                               "last_tap_age": None if self.last_tap is None else round(now - self.last_tap, 2)}

        # role toggle
        r = cfg.get("role")
        if r is not None:
            value = label(r)
            if not first and self.prev.get("role") not in (None, value):
                self.ev("switch", f"role -> {value}")
            self.prev["role"] = value
            panel["role"] = {"gpio": r, "value": value, "level": bit(r), "seen_change": ever(r),
                             "labels": pins.get(r, {}).get("states", {})}

        # mode switch
        m = cfg.get("mode")
        if m:
            value = m.get("default", "?")
            for item in m.get("order", []):
                if bit(item["gpio"]) == (0 if item.get("level", "low") == "low" else 1):
                    value = item["label"]
                    break
            mpins = [item["gpio"] for item in m.get("order", [])]
            if not first and self.prev.get("mode") not in (None, value):
                self.ev("switch", f"mode -> {value}")
            self.prev["mode"] = value
            panel["mode"] = {"value": value, "pins": mpins, "positions": m.get("positions", []),
                             "seen_change": any(ever(p) for p in mpins),
                             "levels": {str(p): bit(p) for p in mpins}}

        # LEDs: on/off only when the pin is an output; blinking = >= 2 edges in 2.5 s; events debounced
        for key in ("led_act", "led_status"):
            p = cfg.get(key)
            if p is None:
                continue
            name = pins.get(p, {}).get("name", key)
            out = fsel[p] == 1
            n_edges = sum(e[p] for t, e in self.hist if now - t <= 2.5)
            if not out:
                state = "not driven"
            elif n_edges >= 2:
                state = "blinking"
            else:
                state = "on" if asserted(p) else "off"
            tr = self.led.setdefault(key, {"shown": None, "cand": None, "since": now})
            if state != tr["cand"]:
                tr["cand"], tr["since"] = state, now
            if tr["shown"] is None:
                tr["shown"] = state
            elif tr["cand"] != tr["shown"] and (now - tr["since"] >= 0.6 or tr["cand"] == "blinking"):
                old, new = tr["shown"], tr["cand"]
                if new == "blinking":
                    self.ev("led", f"{name} started blinking")
                elif old == "blinking":
                    self.ev("led", f"{name} stopped blinking ({new})")
                elif new == "not driven":
                    self.ev("led", f"{name}: GPIO {p} is no longer an output (not driven)")
                elif old == "not driven":
                    self.ev("led", f"{name} now driven by software: {new}")
                else:
                    self.ev("led", f"{name} {new}")
                tr["shown"] = new
            panel[key] = {"gpio": p, "state": state, "shown": tr["shown"], "on": out and asserted(p),
                          "output": out, "seen_change": ever(p), "color": pins.get(p, {}).get("color"),
                          "blink_hz": round(n_edges / 2.5 / 2, 1) if state == "blinking" else 0}

        # radio CE / IRQ
        for key in ("ce", "irq"):
            p = cfg.get(key)
            if p is not None:
                panel[key] = {"gpio": p, "level": bit(p), "asserted": asserted(p), "rate": rate(p),
                              "fsel": FSEL_NAME.get(fsel[p], "?")}

        inputs = [x for x in [cfg.get("button"), cfg.get("role")] + (panel.get("mode", {}).get("pins") or [])
                  if x is not None]
        panel["inputs_never_changed"] = not any(ever(p) for p in inputs)
        panel["leds_not_driven"] = [cfg.get(k) for k in ("led_act", "led_status")
                                    if cfg.get(k) is not None and fsel[cfg[k]] != 1]
        self.panel = panel

        # GPIOs not in pins.json: the "jumpers" view, at most one event per pin per second
        for p in range(NPINS):
            if p in pins:
                continue
            if not first and toggled >> p & 1:
                self.unk_pending[p] = self.unk_pending.get(p, 0) + max(1, edges[p])
            pend = self.unk_pending.get(p, 0)
            if pend and now - self.unk_last.get(p, 0) >= 1.0:
                fn = FSEL_NAME.get(fsel[p], "?")
                extra = f", {pend} edges" if pend > 1 else ""
                self.ev("gpio", f"GPIO {p} (pin {PHYS.get(p, '?')}) {'high' if bit(p) else 'low'}"
                                f" ({fn}{extra})")
                self.unk_last[p] = now
                self.unk_pending[p] = 0

        self.gpio = {"source": g.get("source"), "error": g.get("error") or "", "lev": lev, "fsel": fsel,
                     "edges": edges, "rate": [rate(p) for p in range(NPINS)],
                     "changed": [bool(self.changed >> p & 1) for p in range(NPINS)],
                     "recent": [self.last_edge[p] is not None and now - self.last_edge[p] < 1.0
                                for p in range(NPINS)]}

    def on_slow(self, s, now):
        first = not self.have_slow
        self.have_slow = True
        self.slow.update(s)
        self.slow_rx = now

        # transceiver processes
        if "procs" in s:
            cur = {p["pid"]: p for p in s.get("procs") or [] if "pid" in p}
            for pid, p in cur.items():
                if pid not in self.proc_seen:
                    if first:
                        self.ev("proc", f"{proc_label(p)} already running ({fmt_dur(p.get('elapsed'))})")
                    else:
                        self.ev("proc", f"{proc_label(p)} started")
            for pid, (p, seen_at) in list(self.proc_seen.items()):
                if pid not in cur:
                    dur = (p.get("elapsed") or 0) + (now - seen_at)
                    self.ev("proc", f"{proc_label(p)} ended after {fmt_dur(dur)}")
                    del self.proc_seen[pid]
            for pid, p in cur.items():
                self.proc_seen[pid] = (p, now)

        # power
        if "throttled" in s and s["throttled"] is not None:
            th = int(s["throttled"])
            if first or self.throttle is None:
                if th & 1:
                    self.ev("power", "UNDER-VOLTAGE now")
                elif th & 0x10000:
                    self.ev("power", "under-voltage happened since boot (use the 5.1 V >= 2.5 A supply)")
            else:
                if th & 1 and not self.throttle & 1:
                    self.ev("power", "UNDER-VOLTAGE now")
                elif self.throttle & 1 and not th & 1:
                    self.ev("power", "under-voltage cleared")
                if th & 4 and not self.throttle & 4:
                    self.ev("power", "CPU throttled")
            self.throttle = th

        # stick
        st = s.get("stick")
        if isinstance(st, dict):
            plugged = {d.get("dev"): d for d in st.get("plugged") or []}
            mounts = {m.get("at"): m for m in st.get("mounts") or []}
            if self.plugged is not None:
                for dev, d in plugged.items():
                    if dev not in self.plugged:
                        self.ev("stick", f"stick plugged: {dev} ({d.get('model') or '?'}, {d.get('gb')} GB)")
                for dev in self.plugged:
                    if dev not in plugged:
                        self.ev("stick", f"stick removed: {dev}")
                for at, m in mounts.items():
                    if at not in self.mounts:
                        self.ev("stick", f"{m.get('dev')} mounted at {at} ({m.get('fs')})")
                for at in self.mounts:
                    if at not in mounts:
                        self.ev("stick", f"unmounted {at}")
            elif first and mounts:
                self.ev("stick", "stick mounted at " + ", ".join(mounts))
            self.plugged, self.mounts = plugged, mounts

        # radio
        rd = s.get("radio")
        if isinstance(rd, dict) and rd.get("ok") is not None:
            ok = bool(rd["ok"])
            if ok != self.radio_ok:
                if ok:
                    self.ev("radio", f"nRF24 detected (ch {rd.get('channel')}, {rd.get('rate')}, PA {rd.get('pa')})")
                else:
                    self.ev("radio", ("radio lost: " if self.radio_ok else "radio not responding: ")
                            + str(rd.get("why")))
                self.radio_ok = ok

        # radio schemes per mode (the transceiver's configs on this box) and its git commit
        sc = s.get("schemes")
        if isinstance(sc, dict) and "modes" in sc:
            prev = getattr(self, "schemes_prev", None)
            if prev is None:
                self.ev("radio", f"transceiver code {sc.get('branch') or '?'} @ {sc.get('commit') or '?'}")
            else:
                if sc.get("commit") != prev.get("commit"):
                    self.ev("radio", f"transceiver code changed: {prev.get('commit')} -> {sc.get('commit')}")
                for mode, cur in sc["modes"].items():
                    old = prev.get("modes", {}).get(mode, {})
                    for key in ("channel", "rate", "pa", "address", "ack", "payload"):
                        if old and cur.get(key) != old.get(key):
                            self.ev("radio", f"{mode.upper()} {key}: {old.get(key)} -> {cur.get(key)}")
            self.schemes_prev = sc

        # probe errors
        if "probe_error" in s and s["probe_error"] != self.probe_error:
            if s["probe_error"]:
                self.ev("error", f"probe: {s['probe_error']}")
            self.probe_error = s["probe_error"]

    # -- snapshot for the page ------------------------------------------------------------------
    def snapshot(self, now):
        with self.lock:
            conn = dict(self.conn)
            conn["target"] = self.target
            conn["age"] = None if self.last_rx is None else round(now - self.last_rx, 1)
            conn["for"] = round(now - conn["since"], 1)
            slow = json.loads(json.dumps(self.slow))
            if self.slow_rx is not None:
                dt = now - self.slow_rx
                for p in slow.get("procs") or []:
                    if p.get("elapsed") is not None:
                        p["elapsed_now"] = round(p["elapsed"] + dt, 1)
                if slow.get("sys", {}).get("uptime") is not None:
                    slow["sys"]["uptime_now"] = round(slow["sys"]["uptime"] + dt)
            return {"name": self.name, "conn": conn, "gpio": self.gpio, "slow": slow,
                    "slow_age": None if self.slow_rx is None else round(now - self.slow_rx, 1),
                    "panel": self.panel}


class Hub:
    def __init__(self, pins_doc, demo):
        self.demo = demo
        self.t0 = time.monotonic()
        self.server_id = f"{os.getpid()}-{int(time.time())}"
        self.pins = {int(k): v for k, v in pins_doc.get("pins", {}).items()}
        self.panel_cfg = pins_doc.get("panel", {})
        self.lock = threading.Lock()
        self.events = collections.deque(maxlen=300)
        self.seq = 0
        self.boards = {}
        self.stopping = threading.Event()
        self.config = {"pins": {str(k): v for k, v in self.pins.items()}, "panel": self.panel_cfg,
                       "header": HEADER, "fsel_names": {str(k): v for k, v in FSEL_NAME.items()},
                       "demo": demo, "period": PERIOD}

    def event(self, board, kind, msg):
        with self.lock:
            self.seq += 1
            self.events.appendleft({"seq": self.seq, "t": time.time(), "board": board, "kind": kind, "msg": msg})

    def state(self, after=None):
        now = time.monotonic()
        with self.lock:
            evs = [e for e in self.events if after is None or e["seq"] > after]
            seq = self.seq
        return {"now": time.time(), "server_id": self.server_id, "demo": self.demo, "seq": seq,
                "events_full": after is None, "events": evs,
                "boards": {n: b.snapshot(now) for n, b in self.boards.items()}}


# ---------------------------------------------------------------------------------- HTTP ----
def make_handler(hub):
    class Handler(BaseHTTPRequestHandler):
        server_version = "boardview/1"

        def log_message(self, *args):
            pass

        def send_json(self, obj, code=200):
            body = json.dumps(obj).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            path = self.path.split("?", 1)[0]
            if path in ("/", "/index.html"):
                try:
                    body = INDEX_PATH.read_bytes()
                except OSError as error:
                    self.send_json({"error": str(error)}, 500)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                self.wfile.write(body)
            elif path == "/api/state":
                self.send_json(hub.state())
            elif path == "/api/config":
                self.send_json(hub.config)
            elif path == "/api/events":
                self.sse()
            else:
                self.send_json({"error": "not found"}, 404)

        def sse(self):
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream")
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Accel-Buffering", "no")
            self.end_headers()
            try:
                self.wfile.write(b"retry: 2000\n\n")
                self.wfile.write(b"event: config\ndata: " + json.dumps(hub.config).encode() + b"\n\n")
                after = None
                while not hub.stopping.is_set():
                    st = hub.state(after)
                    after = st["seq"]
                    self.wfile.write(b"data: " + json.dumps(st).encode() + b"\n\n")
                    self.wfile.flush()
                    hub.stopping.wait(PERIOD)
            except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError, OSError):
                pass

        def do_POST(self):
            if self.path.split("?", 1)[0] != "/api/target":
                self.send_json({"ok": False, "error": "not found"}, 404)
                return
            try:
                n = int(self.headers.get("Content-Length") or 0)
                if n > 4096:
                    raise ValueError("body too large")
                req = json.loads(self.rfile.read(n) or b"{}")
                board = req.get("board")
                target = str(req.get("target", "")).strip()
            except (ValueError, AttributeError) as error:
                self.send_json({"ok": False, "error": f"bad request: {error}"}, 400)
                return
            if board not in hub.boards:
                self.send_json({"ok": False, "error": f"unknown board {board!r}"}, 400)
                return
            if not valid_target(target):
                self.send_json({"ok": False, "error": "target must be user@host (letters, digits, . _ - :) "
                                                      "or 'local'"}, 400)
                return
            hub.boards[board].set_target(target)
            self.send_json({"ok": True, "board": board, "target": target})

    return Handler


# ---------------------------------------------------------------------------------- main ----
def main():
    ap = argparse.ArgumentParser(description="Live viewer for Team C's two Pi boards (C1, C2).")
    ap.add_argument("--c1", help="C1 target: user@ip, user@host.local or 'local' (default: from .env)")
    ap.add_argument("--c2", help="C2 target (default: from .env)")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--bind", default="127.0.0.1", help="address to listen on (default 127.0.0.1)")
    ap.add_argument("--env", help="path of the .env with PI_USER_Cn / PI_IP_Cn / PI_HOSTNAME_Cn")
    ap.add_argument("--demo", action="store_true", help="synthetic boards, no SSH (to try the page)")
    args = ap.parse_args()

    pins_doc = json.loads(PINS_PATH.read_text(encoding="utf-8"))
    hub = Hub(pins_doc, args.demo)

    env_path = find_env(args.env)
    env = load_env(env_path)
    targets = {}
    for name, flag in (("C1", args.c1), ("C2", args.c2)):
        t = flag or env_target(env, name) or ("demo" if args.demo else None)
        if args.demo and not flag:
            t = f"demo@{DemoSource.IP[name]}"
        if not t:
            t = f"mtp-team-{name.lower()}@mtp-team-{name.lower()}.local"
        if not valid_target(t):
            sys.exit(f"{name}: bad target {t!r} (want user@host or 'local')")
        targets[name] = t
        hub.boards[name] = Board(name, t, hub)

    server = ThreadingHTTPServer((args.bind, args.port), make_handler(hub))
    server.daemon_threads = True

    def on_term(*_):
        raise KeyboardInterrupt
    signal.signal(signal.SIGTERM, on_term)

    print(f"boardview: .env = {env_path or 'not found'}" + ("  (demo mode, no SSH)" if args.demo else ""))
    for name, t in targets.items():
        print(f"  {name}: {t}")
    host = "localhost" if args.bind in ("127.0.0.1", "0.0.0.0", "::") else args.bind
    print(f"Open http://{host}:{args.port}/   (Ctrl+C to stop)", flush=True)

    for b in hub.boards.values():
        threading.Thread(target=b.run, name=f"board-{b.name}", daemon=True).start()
    try:
        server.serve_forever(poll_interval=0.5)
    except KeyboardInterrupt:
        pass
    finally:
        hub.stopping.set()
        for b in hub.boards.values():
            b.kill()
        server.server_close()
        print("boardview: stopped", flush=True)


if __name__ == "__main__":
    main()
