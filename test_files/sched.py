#!/usr/bin/env python3
"""Offline schedule: run plan lines on both boxes with NO network while they run; the receiver starts each
distance phase with its GO button. Runs ON THE LAPTOP (block B at 75 m / 260 m, the RX box off the hotspot).

  python3 test_files/sched.py start B [--phases sri,mrm] [--rates 250k,1m] [--gate c1]
  python3 test_files/sched.py status  [NAME]     # progress on each reachable box
  python3 test_files/sched.py go      [NAME]     # a GO press on the gate box over SSH (if the button fails)
  python3 test_files/sched.py collect [NAME]     # logs + MD5s back into test_files/results/
  python3 test_files/sched.py cancel  [NAME]     # stop it on both boxes (or hold GO 3 s on the gate box)

start (both boxes on the hotspot): pushes the test files, writes test_files/sched/<name>.json, copies it with
sched_run.py to both Pis and starts it there detached. Runs are grouped in PHASES by mode, in plan order (block B:
phase 1 = SRI, phase 2 = MRM). Both boxes then walk through the same runs in order, paired over the radio; the
gate box (the receiver, default) waits for a GO press before each phase:
  green LED slow blink = waiting for GO: carry it to the next distance, then press GO
  green LED steady     = phase running: leave it alone
  green LED off        = all done (its panel service is back; collect when both are on the hotspot again)
The sender just keeps retrying a run until the receiver answers, so walking and pressing need no timing.
collect (both back on the hotspot): fetches the per-run logs and status of both boxes, MD5s every received file on
the RX stick, appends one row per run to results/results.csv (run_test.sh's columns) + results/<when>_<id>.log.
Only point-to-point lines (qm/sri/mrm, no stop=) are scheduled.
Boxes: C1=user@ip C2=user@ip in the environment, else PI_USER_Cn@PI_IP_Cn from the repo's .env.
"""

import argparse
import hashlib
import io
import json
import math
import os
import re
import subprocess
import sys
import tarfile
import time
from datetime import datetime
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
SCHED = HERE / "sched"
RESULTS = HERE / "results"
sys.path.insert(0, str(HERE))
import make_test_files as mt  # noqa: E402  (wire_size, CHUNK, PACKET_MS)

PER_RUN_S = 15        # desk overhead per run: stick mount/unmount, radio set-up, save


# ------------------------------------------------------------------------------------------ helpers --
def targets():
    env = {}
    for line in (ROOT / ".env").read_text().splitlines() if (ROOT / ".env").exists() else []:
        if "=" in line and not line.lstrip().startswith("#"):
            k, v = line.split("=", 1)
            env[k.strip()] = v.split("#")[0].strip().strip('"')
    return {b: os.environ.get(b.upper()) or f"{env.get(f'PI_USER_{b.upper()}')}@{env.get(f'PI_IP_{b.upper()}')}"
            for b in ("c1", "c2")}


def ssh(target, command, stdin=None, timeout=120, binary=False):
    return subprocess.run(["ssh", "-o", "BatchMode=yes", "-o", "ConnectTimeout=5", target, command],
                          input=stdin, capture_output=True, timeout=timeout, text=not binary)


def latest(name):
    if name:
        return name
    names = sorted(p.stem for p in SCHED.glob("sched-*.json"))
    if not names:
        sys.exit("no schedule in test_files/sched/")
    return names[-1]


def md5(data):
    return hashlib.md5(data).hexdigest()


# -------------------------------------------------------------------------------------------- start --
def plan_runs(plan, blocks, rates):
    runs = []
    for line in Path(plan).read_text().splitlines():
        f = line.split()
        if not f or f[0].startswith("#") or (blocks and f[0] not in blocks):
            continue
        block, mode, rate, file, tx = f[:5]
        if mode == "nm" or any(x.startswith("stop=") for x in f[5:]):
            print(f"  skipped (not schedulable): {line.strip()}")
            continue
        if rates and rate not in rates:
            continue
        runs.append(dict(block=block, mode=mode, rate=rate, file=file, tx=tx, rx="c1" if tx == "c2" else "c2"))
    return runs


def build(runs, phases):
    order = []
    for group in phases:
        order += [r for r in runs if r["mode"] in group]
    n_run, used = 0, {}
    for phase, group in enumerate(phases):
        for r in [r for r in order if r["mode"] in group]:
            n_run += 1
            data = (HERE / r["file"]).read_bytes()
            packets = max(1, math.ceil(mt.wire_size(data) / mt.CHUNK))
            base = f"{r['mode']}_{r['rate']}_{Path(r['file']).stem}_{r['tx']}to{r['rx']}"
            used[base] = used.get(base, 0) + 1
            r["id"] = f"{n_run:02d}_{base}" + (f"_{used[base]}" if used[base] > 1 else "")
            r["out"] = f"rx_{r['id']}.txt"
            r["bytes"], r["md5"], r["phase"] = len(data), md5(data), phase
            r["est_s"] = round(packets * mt.PACKET_MS[r["rate"]] / 1000, 1)
    return order


def start(args):
    boxes = targets()
    runs = plan_runs(args.plan, set(args.blocks), set(args.rates.split(",")) if args.rates else None)
    if not runs:
        sys.exit("no schedulable runs")
    modes = list(dict.fromkeys(r["mode"] for r in runs))
    phases = [p.split("+") for p in args.phases.split(",")] if args.phases else [[m] for m in modes]
    missing = set(modes) - {m for p in phases for m in p}
    if missing:
        sys.exit(f"modes {missing} are in no phase (--phases)")
    runs = build(runs, phases)
    gate = args.gate or runs[0]["rx"]
    for b, t in boxes.items():
        out = ssh(t, "pgrep -af '[s]ched_run.py'; pgrep -af '^/home/[^ ]+/mtp_transciever/\\.venv/bin/python -u [m]ain\\.py'")
        if out.returncode == 255:
            sys.exit(f"{b} ({t}) not reachable: {out.stderr.strip()}")
        if out.stdout.strip():
            sys.exit(f"{b}: a schedule or main.py is already running:\n{out.stdout}")
    print("== push test files")
    subprocess.run(["bash", str(HERE / "run_test.sh"), "push"], check=False)
    name = f"sched-{datetime.now():%Y%m%d-%H%M%S}"
    sched = dict(name=name, created=time.time(), gate=gate, phases=["+".join(p) for p in phases],
                 boxes=boxes, runs=runs)
    SCHED.mkdir(exist_ok=True)
    path = SCHED / f"{name}.json"
    path.write_text(json.dumps(sched, indent=1))
    print(f"== copy + start on both boxes ({name})")
    payload, runner = path.read_text(), (HERE / "sched_run.py").read_text()
    for b, t in boxes.items():
        ok = ssh(t, f"mkdir -p ~/test_files/sched && cat > ~/test_files/sched/{name}.json", stdin=payload).returncode == 0
        ok &= ssh(t, "cat > ~/test_files/sched_run.py", stdin=runner).returncode == 0
        ok &= ssh(t, f"setsid -f python3 ~/test_files/sched_run.py ~/test_files/sched/{name}.json {b} "
                     "</dev/null >/dev/null 2>&1").returncode == 0
        print(f"  {b}: {'started' if ok else 'FAILED'}")
    time.sleep(3)
    for b, t in boxes.items():
        print(f"  {b}: " + (ssh(t, f"tail -n 2 ~/test_files/sched/{name}/{b}.status").stdout.strip().replace("\n", " | ")
                            or "no status yet"))
    print()
    for p, group in enumerate(sched["phases"]):
        mine = [r for r in runs if r["phase"] == p]
        est = sum(r["est_s"] for r in mine) + PER_RUN_S * len(mine)
        print(f"PHASE {p + 1} = {group.upper()}: {len(mine)} runs, ~{est / 60:.0f} min on the desk (more at distance)")
        for r in mine:
            print(f"   {r['id']}  (~{r['est_s']} s)")
    print(f"""
What to do with {gate.upper()} (the receiver), green LED:
  slow blink = waiting: carry it to the phase's distance, then press GO once
  steady     = phase running: leave it alone (the sender keeps retrying until it answers)
  slow blink again = next phase: move it, press GO;   off = all done;   hold GO 3 s = cancel
Afterwards, both boxes back on the hotspot:  python3 test_files/sched.py collect {name}""")


# ---------------------------------------------------------------------------------- status/go/cancel --
def status(args):
    name = latest(args.name)
    for b, t in targets().items():
        out = ssh(t, f"tail -n 5 ~/test_files/sched/{name}/{b}.status 2>/dev/null; pgrep -af '[s]ched_run.py' >/dev/null "
                     "&& echo '(schedule running)' || echo '(schedule not running)'")
        print(f"== {b}\n{out.stdout.strip() if out.returncode != 255 else 'not reachable'}")


def go(args):
    name = latest(args.name)
    sched = json.loads((SCHED / f"{name}.json").read_text())
    out = ssh(targets()[sched["gate"]], f"touch ~/test_files/sched/{name}/go")
    print(f"GO sent to {sched['gate']}" if out.returncode == 0 else f"failed: {out.stderr.strip()}")


def cancel(args):
    for b, t in targets().items():
        out = ssh(t, "pkill -TERM -f '[s]ched_run.py'; sleep 25; pgrep -af '[s]ched_run.py|^/home/[^ ]+/mtp_transciever/\\.venv/bin/python -u [m]ain' "
                     "|| echo stopped; systemctl --user is-active teamc-panel")
        print(f"{b}: {out.stdout.strip() if out.returncode != 255 else 'not reachable'}")


# ------------------------------------------------------------------------------------------- collect --
STICK_SCRIPT = r'''
M=${TEAMC_MNT:-/mnt/usb}
sudo -n teamc-stick mount >/dev/null || { echo "MOUNT_FAILED"; exit 0; }
for f in "$@"; do
  if [ -f "$M/$f" ]; then echo "$f $(stat -c %s "$M/$f") $(md5sum < "$M/$f" | cut -d' ' -f1)"; else echo "$f 0 MISSING"; fi
done
cd /; sync; sudo -n teamc-stick umount >/dev/null 2>&1 || true
'''


def fetch_dir(target, name):
    out = ssh(target, f"tar -C ~/test_files/sched -cf - {name} 2>/dev/null", binary=True)
    files = {}
    if out.returncode == 0 and out.stdout:
        with tarfile.open(fileobj=io.BytesIO(out.stdout)) as tar:
            for m in tar.getmembers():
                if m.isfile():
                    files[Path(m.name).name] = tar.extractfile(m).read().decode("utf-8", "replace")
    return files


def collect(args):
    name = latest(args.name)
    sched = json.loads((SCHED / f"{name}.json").read_text())
    boxes = targets()
    logs = {b: fetch_dir(t, name) for b, t in boxes.items()}
    for b in boxes:
        print(f"== {b} status\n" + (logs[b].get(f"{b}.status", "(no status file: box not reachable?)").strip()))
    stick = {}
    for rxb in {r["rx"] for r in sched["runs"]}:
        outs = [r["out"] for r in sched["runs"] if r["rx"] == rxb]
        res = ssh(boxes[rxb], "bash -s " + " ".join(outs), stdin=STICK_SCRIPT)
        for line in res.stdout.splitlines():
            parts = line.split()
            if len(parts) == 3:
                stick[parts[0]] = (int(parts[1]), parts[2])
    RESULTS.mkdir(exist_ok=True)
    csv = RESULTS / "results.csv"
    if not csv.exists():
        csv.write_text("when,id,mode,rate,file,bytes,tx,rx,tx_exit,send_s,packets,ms_per_packet,file_kbps,result,log\n")
    print(f"\n{'run':44} {'result':22} {'send s':>7} {'ms/pkt':>7}  tries")
    n_ok, when = 0, name[6:]
    for r in sched["runs"]:
        tx_log = logs[r["tx"]].get(f"{r['id']}.tx.log", "")
        rx_log = logs[r["rx"]].get(f"{r['id']}.rx.log", "")
        status_tx = next((l for l in logs[r["tx"]].get(f"{r['tx']}.status", "").splitlines()
                          if f"{r['id']}: tx ended" in l), "")
        code = (re.search(r"code (-?\d+)", status_tx) or [None, ""])[1]
        tries = (re.search(r"attempts (\d+)", status_tx) or [None, ""])[1]
        size, got = stick.get(r["out"], (0, "MISSING"))
        original = (HERE / r["file"]).read_bytes()
        if got == r["md5"]:
            result = "MD5_OK"
        elif got == "MISSING":
            result = "NOT_SAVED"
        elif md5(original[:size]) == got:
            result = f"PARTIAL_OK_{size}B"
        else:
            result = "MD5_DIFF"
        n_ok += result == "MD5_OK"
        m = list(re.finditer(r"Sent (\d+) bytes as (\d+) payload bytes \((\w+)\) in (\d+) packets in ([\d.]+)s", tx_log))
        sent, packets = (float(m[-1][5]), int(m[-1][4])) if m else (None, None)
        ms = f"{sent * 1000 / packets:.3f}" if m and packets else ""
        kbps = f"{r['bytes'] * 8 / sent / 1000:.1f}" if m and sent else ""
        rid = f"{r['id']}_{when}"
        log_name = f"{when}_{rid}.log"
        (RESULTS / log_name).write_text(
            f"== {rid}  (offline schedule {name}, phase {r['phase'] + 1} {sched['phases'][r['phase']]}, "
            f"est {r['est_s']} s desk)\n-- TX ({r['tx']}) {status_tx.strip()}\n{tx_log}\n-- RX ({r['rx']})\n{rx_log}\n"
            f"  RX stick: {r['out']} {size} B md5 {got} (original {r['md5']})\nRESULT {rid}: {result}\n")
        with open(csv, "a") as f:
            f.write(f"{when},{rid},{r['mode']},{r['rate']},{r['file']},{r['bytes']},{r['tx']},{r['rx']},{code},"
                    f"{sent if sent is not None else ''},{packets or ''},{ms},{kbps},{result},{log_name}\n")
        print(f"{r['id']:44} {result:22} {sent if sent is not None else '-':>7} {ms or '-':>7}  {tries}")
    print(f"\n{n_ok}/{len(sched['runs'])} MD5_OK; rows appended to {csv.relative_to(ROOT)}")


def main():
    sys.stdout.reconfigure(line_buffering=True)      # keep our lines in order with run_test.sh's output
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("blocks", nargs="*", help="plan blocks (default: all)")
    s.add_argument("--plan", default=str(HERE / "battery.txt"))
    s.add_argument("--phases", help="mode groups in order, e.g. sri,mrm (default: one phase per mode, plan order)")
    s.add_argument("--rates", help="only these rates, e.g. 250k,1m")
    s.add_argument("--gate", choices=("c1", "c2"), help="box that waits for GO before each phase (default: the RX)")
    for cmd in ("status", "go", "collect", "cancel"):
        p = sub.add_parser(cmd)
        p.add_argument("name", nargs="?")
    args = ap.parse_args()
    {"start": start, "status": status, "go": go, "collect": collect, "cancel": cancel}[args.cmd](args)


if __name__ == "__main__":
    main()
