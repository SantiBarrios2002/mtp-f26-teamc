#!/usr/bin/env python3
"""Metrics of the last point-to-point run (QM/SRI/MRM) on the two boxes, read from ~/teamc-run.log.

    python3 tools/runstats.py                      # boxes from .env, or --c1/--c2 user@ip
    python3 tools/runstats.py --verify             # + MD5 of the sent and the received file (mounts the sticks)
    python3 tools/runstats.py --codecs             # + zlib/bz2/lzma sizes and times on the sent file (on the TX Pi)

Read-only on the Pis except for mounting the stick with --verify/--codecs (teamc-stick, then unmounted).
Run it after the transfer has finished on both boxes. NM runs log no sizes, so they are not covered.

Radio model per packet (Enhanced ShockBurst, auto-ack on, 32-byte static payload): frame = preamble 1 +
address 5 + payload 32 + CRC 2 bytes + 9-bit packet control field, ACK = the same without payload, plus
two 130 us PLL settling/turnaround gaps. That is the floor a perfect link could reach; the measured time
per packet above it is Python/SPI overhead plus retransmissions.
"""

import argparse
import re
import shlex
import subprocess
import sys
from pathlib import Path

PAYLOAD = 32
CHUNK = 28                      # 32-byte payload minus the 4-byte packet header (mtp/p2p.py)
RATES = {"250k": 250e3, "1m": 1e6, "2m": 2e6}
DESK_250K_MS = 2.074            # measured clean per-packet time, 250 kbps, desk, 9-Dec-26 19:44 (MRM 1 MB)

TS = r"\[(\d\d):(\d\d):(\d\d)\]\t"


def secs(m):
    return int(m[0]) * 3600 + int(m[1]) * 60 + int(m[2])


def ssh(target, command, stdin=None):
    out = subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", target, command],
                         input=stdin, capture_output=True, text=True, timeout=120)
    return out.stdout.replace("\x00", "")


def runs_in(log):
    """Every run in the log: from each 'Initializing transceiver' to the next one."""
    lines = log.splitlines()
    starts = [i for i, line in enumerate(lines) if "Initializing transceiver in" in line]
    return [parse(lines[a:b]) for a, b in zip(starts, starts[1:] + [len(lines)])]


def pick(runs, done_key):
    """The last run that finished its transfer, and the attempts after it that did not."""
    done = [i for i, r in enumerate(runs) if done_key in r]
    if not done:
        return (runs[-1] if runs else {}), []
    return runs[done[-1]], runs[done[-1] + 1:]


def parse(lines):
    run = {}
    for line in lines:
        m = re.match(TS + r"(.*)", line)
        if not m:
            continue
        t, text = secs(m.groups()[:3]), m.group(4)
        if (g := re.match(r"Initializing transceiver in (\w+) mode as (\w+)", text)):
            run.update(mode=g[1], role=g[2], t_init=t)
        elif (g := re.match(r"Successfully read file (.+) \((\d+) bytes\)", text)):
            run.update(src=g[1], src_size=int(g[2]))
        elif (g := re.match(r"Radio ready on address (\S+), channel (\d+), (\w+?)bps, PA (\w+)", text)):
            run.update(channel=int(g[2]), rate=g[3], pa=g[4], t_ready=t)
        elif (g := re.match(r"Sent (\d+) bytes as (\d+) payload bytes \((\w+)\) in (\d+) packets in ([\d.]+)s", text)):
            run.update(orig=int(g[1]), payload=int(g[2]), enc=g[3], packets=int(g[4]), t_send=float(g[5]), t_sent=t)
        elif (g := re.match(r"Receiving (\d+) packets", text)):
            run.update(rx_packets=int(g[1]), t_first=t)
        elif (g := re.match(r"Saved (\d+) bytes to (\S+)", text)):
            run.update(saved=int(g[1]), out=g[2], t_saved=t)
        elif (g := re.search(r"main\.py ended (.*?) after ([\d.]+) s(?: with code -?\d+)?: (\w+)", text)):
            run.update(ended=g[1], t_total=float(g[2]), verdict=g[3])
        elif re.search(r"did not answer|Failed|No valid packet|Unexpected packet|not responding", text):
            run.setdefault("errors", []).append(f"[{m[1]}:{m[2]}:{m[3]}] {text}")
    return run


def floor_ms(rate):
    bits_frame = 8 * (1 + 5 + PAYLOAD + 2) + 9
    bits_ack = 8 * (1 + 5 + 2) + 9
    return ((bits_frame + bits_ack) / RATES[rate] + 2 * 130e-6) * 1e3


def kbps(nbytes, seconds):
    return nbytes * 8 / seconds / 1e3


def report(tx, rx):
    row = lambda k, v: print(f"  {k:<34} {v}")
    mode = tx.get("mode") or rx.get("mode", "?")
    print(f"Last run: {mode}  (channel {tx.get('channel', rx.get('channel', '?'))}, "
          f"{tx.get('rate', '?')}bps, PA {tx.get('pa', '?')})")
    if "orig" not in tx:
        print("  The TX log has no 'Sent ...' line for its last run (failed, still running, or NM).")
        for e in tx.get("errors", []) + rx.get("errors", []):
            print("  ", e)
        return
    orig, payload, packets, t = tx["orig"], tx["payload"], tx["packets"], tx["t_send"]

    print("\nCompression")
    row("file", f"{tx.get('src', '?')}: {orig:,} bytes")
    row("sent as", f"{payload:,} bytes ({tx['enc']})")
    if orig:
        row("ratio", f"{orig / payload:.2f} x   ({100 * (1 - payload / orig):.1f} % saved, "
                     f"{8 * payload / orig:.2f} bits per original byte)")
    row("packets", f"{packets:,} x {CHUNK} data bytes = {packets * CHUNK:,} "
                   f"(last one {payload - (packets - 1) * CHUNK} bytes)")

    print("\nThroughput (TX send time, first packet to last ACK)")
    row("send time", f"{t:.2f} s")
    row("effective (file bytes)", f"{kbps(orig, t):,.1f} kbps   ({orig / t / 1e3:,.1f} kB/s of the original file)")
    row("payload on air", f"{kbps(payload, t):,.1f} kbps")
    row("packet rate", f"{packets / t:,.0f} packets/s = {1e3 * t / packets:.3f} ms per packet")
    rate = tx.get("rate")
    if rate in RATES:
        fl = floor_ms(rate)
        ideal = packets * fl / 1e3
        row(f"radio floor at {rate}bps (model)", f"{fl:.3f} ms per packet -> {ideal:.2f} s, "
                                                f"max {kbps(CHUNK, fl / 1e3):.0f} kbps payload")
        row("time over the floor", f"{t - ideal:+.2f} s ({100 * ideal / t:.0f} % of the radio floor reached)")
        if rate == "250k":
            desk = packets * DESK_250K_MS / 1e3
            row("vs clean desk run (2.074 ms/pkt)", f"{t - desk:+.2f} s  (> ~+1 s = retransmissions / weaker link)")

    print("\nEnd to end")
    if "t_first" in rx and "t_saved" in rx:
        span = rx["t_saved"] - rx["t_first"]
        row("RX first packet -> file saved", f"{span} s (log has 1 s resolution)")
    if "t_total" in tx:
        row("TX main.py total", f"{tx['t_total']:.1f} s, {tx.get('ended', '')}: {tx.get('verdict')}")
    if "t_total" in rx:
        row("RX main.py total", f"{rx['t_total']:.1f} s incl. waiting for the TX, {rx.get('ended', '')}: {rx.get('verdict')}")
    if "saved" in rx:
        row("RX saved", f"{rx['saved']:,} bytes to {rx['out']}"
                        + ("  (size matches)" if rx["saved"] == orig else "  (SIZE DIFFERS from the TX file)"))
    elif rx:
        row("RX saved", "no 'Saved' line in the RX log")
    for e in tx.get("errors", []) + rx.get("errors", []):
        row("log", e)


MOUNT = "sudo -n teamc-stick mount >/dev/null"
UMOUNT = "cd /; for i in 1 2 3 4 5; do sudo -n teamc-stick umount 2>&1 | grep -q 'unmounted\\|nothing' && break; sleep 1; done"
BUSY = "ps -eo args | grep -q '^[^ ]*python[^ ]* -u [^ ]*main.py --mode' && { echo BUSY; exit 1; }; "

CODECS = r'''
import bz2, lzma, sys, time, zlib
data = open(sys.argv[1], "rb").read()
print(f"{'codec':<10}{'bytes':>10}{'ratio':>8}{'compress s':>12}{'packets':>9}")
for name, f in (("zlib 6", lambda d: zlib.compress(d, 6)), ("zlib 9", lambda d: zlib.compress(d, 9)),
                ("bz2 9", lambda d: bz2.compress(d, 9)), ("lzma 6", lambda d: lzma.compress(d, preset=6)),
                ("lzma 9e", lambda d: lzma.compress(d, preset=9 | lzma.PRESET_EXTREME))):
    t = time.perf_counter(); out = f(data); t = time.perf_counter() - t
    print(f"{name:<10}{len(out):>10,}{len(data) / max(len(out), 1):>8.2f}{t:>12.2f}{-(-len(out) // 28):>9,}")
'''


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--c1", help="C1 target user@ip (default from .env)")
    ap.add_argument("--c2", help="C2 target user@ip (default from .env)")
    ap.add_argument("--env", default=str(Path(__file__).resolve().parents[1] / ".env"))
    ap.add_argument("--verify", action="store_true", help="MD5 of the sent and the received file (mounts the sticks)")
    ap.add_argument("--codecs", action="store_true", help="compress the sent file with zlib/bz2/lzma on the TX Pi")
    args = ap.parse_args()

    env = {}
    if Path(args.env).is_file():
        for line in Path(args.env).read_text().splitlines():
            if "=" in line and not line.lstrip().startswith("#"):
                k, v = line.split("=", 1)
                env[k.strip()] = v.split("#")[0].strip()
    targets = {"C1": args.c1 or f"{env.get('PI_USER_C1')}@{env.get('PI_IP_C1')}",
               "C2": args.c2 or f"{env.get('PI_USER_C2')}@{env.get('PI_IP_C2')}"}

    runs = {}
    for box, target in targets.items():
        log = ssh(target, "tail -n 400 ~/teamc-run.log")
        if not log:
            print(f"{box} ({target}): no answer or empty log", file=sys.stderr)
            continue
        runs[box] = (target, runs_in(log))
    tx = rx = None
    later = []
    for box, (target, box_runs) in runs.items():
        for role, key in (("TX", "orig"), ("RX", "saved")):
            mine = [r for r in box_runs if r.get("role") == role]
            if not mine:
                continue
            run, after = pick(mine, key)
            cand = (box, target, run)
            # the box whose finished run is newest holds this role
            if role == "TX" and (tx is None or run.get("t_init", 0) > tx[2].get("t_init", 0)):
                tx = cand
            if role == "RX" and (rx is None or run.get("t_init", 0) > rx[2].get("t_init", 0)):
                rx = cand
            later += [(box, role, r) for r in after]
    if not tx:
        sys.exit("No TX run found in the logs.")
    print(f"TX = {tx[0]}, RX = {rx[0] if rx else 'none found'}  (last finished transfer on each)\n")
    report(tx[2], rx[2] if rx else {})
    for box, role, r in later:
        if r.get("t_init", -1) > tx[2].get("t_init", 0) - 60:
            t = r.get("t_init", 0)
            print(f"  note: later {role} attempt on {box} at {t // 3600:02d}:{t // 60 % 60:02d}:{t % 60:02d}"
                  f" ended {r.get('verdict', 'unfinished')}: " + "; ".join(r.get("errors", [])))

    src = tx[2].get("src")
    if args.verify and src:
        print("\nVerify (MD5)")
        a = ssh(tx[1], BUSY + f"{MOUNT}; md5sum /mnt/usb/{shlex.quote(src)}; {UMOUNT}").split()
        b = ssh(rx[1], BUSY + f"{MOUNT}; md5sum {shlex.quote(rx[2]['out'])}; {UMOUNT}").split() if rx and "out" in rx[2] else []
        gone = "not on the stick now (deleted, stick swapped, or box busy)"
        print(f"  TX {a[0] if a else gone}  {src}")
        print(f"  RX {b[0] if b else gone}  {rx[2].get('out', '') if rx else ''}")
        if a and b and "BUSY" not in (a[0], b[0]):
            print("  ->", "IDENTICAL" if a[0] == b[0] else "DIFFERENT")
    if args.codecs and src:
        print(f"\nCodecs on {src} (on the {tx[0]} Pi; the transceiver uses zlib 6)")
        print(ssh(tx[1], BUSY + f"{MOUNT}; python3 - /mnt/usb/{shlex.quote(src)}; {UMOUNT}", stdin=CODECS).rstrip())


if __name__ == "__main__":
    main()
