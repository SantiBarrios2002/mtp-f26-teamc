#!/usr/bin/env python3
"""Runs ON A PI (system python3). Plays this box's side of an offline schedule made by test_files/sched.py.

    setsid -f python3 ~/test_files/sched_run.py ~/test_files/sched/<name>.json c1

Needs no network once started. Both boxes walk through the same list of runs, in order, paired over the radio:
  TX  stages the run's file and runs main.py --role tx; "Receiver did not answer" = the receiver is not there
      yet (walking, waiting for GO) -> it tries the same run again, until the receiver answers.
  RX  runs main.py --role rx --out <out> (it waits for the first packet as long as needed); a transfer that
      breaks off ends on both sides (sender 150 s, receiver 160 s, prefix saved) and both go to the next run.
The GATE box (the receiver, e.g. C1 at 75 m / 260 m) waits for a GO press before each PHASE (e.g. SRI, then MRM):
  green LED slow blink = waiting for GO (move the box, then press) | steady = phase running | off = all done.
  GO held >= 3 s = cancel the schedule. A GO "press" over SSH: touch ~/test_files/sched/<name>/go
The gate box stops its teamc-panel service while the schedule runs (the panel owns the GO pin) and starts it
again at the end. Per-run output: ~/test_files/sched/<name>/<id>.<role>.log (+ ~/teamc-run.log); progress:
~/test_files/sched/<name>/<box>.status. `sched.py collect` reads them back.
"""

import json
import os
import signal
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

HOME = Path.home()
TESTS = HOME / "test_files"
PY = HOME / "mtp_transciever" / ".venv" / "bin" / "python"
GO_PIN, GREEN_PIN, STATUS_PIN = 17, 5, 6      # panel.py: GO/STOP button, activity LED, status LED
NO_ANSWER = "Receiver did not answer"
RETRY_PAUSE = 2.0


def stamp():
    return datetime.now().strftime("%H:%M:%S")


class Gate:
    """GO button + LEDs of the gate box (or only the go-file when GPIO is not available)."""

    def __init__(self, go_file, say, stop_flag):
        self.go_file, self.say, self.cancelled, self.stop_flag = go_file, say, False, stop_flag
        self.button = self.green = self.status = None
        self.panel_stopped = False
        if os.environ.get("TEAMC_SCHED_NO_GPIO"):
            say("gate: no GPIO (test mode): GO = the go file only")
            return
        r = subprocess.run(["systemctl", "--user", "stop", "teamc-panel"], capture_output=True, text=True)
        self.panel_stopped = r.returncode == 0
        say(f"gate: teamc-panel stopped (rc {r.returncode}) {r.stderr.strip()}")
        time.sleep(1.0)
        try:
            from gpiozero import LED, Button
            self.button = Button(GO_PIN, pull_up=True, bounce_time=0.05, hold_time=3.0)
            self.button.when_held = self._cancel
            self.green, self.status = LED(GREEN_PIN), LED(STATUS_PIN)
            self.status.off()
        except Exception as error:
            say(f"gate: GPIO not available ({error!r}): GO = the go file only")

    def _cancel(self):
        self.cancelled = True
        self.say("gate: GO held 3 s -> CANCEL")

    def wait_go(self, what):
        self.say(f"gate: waiting for GO ({what}); green LED slow blink")
        if self.green:
            self.green.blink(1.0, 1.0)
        while not self.cancelled and not self.stop_flag():
            if self.go_file.exists():
                self.go_file.unlink()
                self.say("gate: GO (go file)")
                break
            if self.button and self.button.is_pressed:
                t0 = time.time()
                while self.button.is_pressed and time.time() - t0 < 3.0:
                    time.sleep(0.02)
                if self.cancelled or time.time() - t0 >= 3.0:
                    self.cancelled = True
                    break
                self.say("gate: GO (button)")
                break
            time.sleep(0.05)
        if self.green and not self.cancelled and not self.stop_flag():
            self.green.on()

    def close(self, done):
        for led in (self.green, self.status):
            if led:
                led.off()
        for dev in (self.button, self.green, self.status):
            if dev:
                dev.close()
        if self.panel_stopped:
            r = subprocess.run(["systemctl", "--user", "start", "teamc-panel"], capture_output=True, text=True)
            self.say(f"gate: teamc-panel started again (rc {r.returncode})")


def run_main(args, log, cancelled):
    """main.py until it exits (or until a cancel: STOP, then SIGTERM/SIGKILL); returns (code, its output)."""
    start = log.tell()
    proc = subprocess.Popen(args, cwd=HOME / "mtp_transciever", stdin=subprocess.DEVNULL,
                            stdout=log, stderr=subprocess.STDOUT)
    while proc.poll() is None:
        if cancelled():
            proc.send_signal(signal.SIGINT)
            try:
                proc.wait(20)
            except subprocess.TimeoutExpired:
                proc.terminate()
                try:
                    proc.wait(5)
                except subprocess.TimeoutExpired:
                    proc.kill()
            break
        time.sleep(0.2)
    proc.wait()
    log.flush()
    with open(log.name) as f:
        f.seek(start)
        return proc.returncode, f.read()


def play(run, role, out_dir, say, cancelled):
    log_path = out_dir / f"{run['id']}.{role}.log"
    args = [str(PY), "-u", "main.py", "--mode", run["mode"], "--role", role,
            "--config", str(TESTS / "rates" / f"{run['rate']}.json")]
    if role == "rx":
        args += ["--out", run["out"]]
    with open(log_path, "a") as log:
        if role == "tx":
            staged = subprocess.run(["bash", str(TESTS / "stage.sh"), str(TESTS / run["file"])],
                                    capture_output=True, text=True)
            last = (staged.stdout.strip().splitlines() or [staged.stderr.strip()])[-1]
            say(f"{run['id']}: stage rc {staged.returncode}: {last}")
            if staged.returncode:
                say(f"{run['id']}: tx NOT STARTED (staging failed)")
                return
        attempts = 0
        while True:
            attempts += 1
            code, out = run_main(args, log, cancelled)
            if role == "tx" and NO_ANSWER in out and not cancelled():
                if attempts == 1 or attempts % 5 == 0:
                    say(f"{run['id']}: receiver not there yet (attempt {attempts}), trying again")
                time.sleep(RETRY_PAUSE)
                continue
            break
    with open(log_path) as src, open(HOME / "teamc-run.log", "a") as run_log:
        run_log.write(src.read())
    say(f"{run['id']}: {role} ended, code {code}, attempts {attempts}" + (" (cancelled)" if cancelled() else ""))


def main():
    sched_path, box = Path(sys.argv[1]), sys.argv[2]
    sched = json.loads(sched_path.read_text())
    out_dir = sched_path.with_suffix("")
    out_dir.mkdir(parents=True, exist_ok=True)
    status = open(out_dir / f"{box}.status", "a", buffering=1)

    def say(text):
        status.write(f"[{stamp()}] {text}\n")

    stop = {"flag": False}
    signal.signal(signal.SIGTERM, lambda *_: stop.update(flag=True))      # sched.py cancel
    mine = [r for r in sched["runs"] if box in (r["tx"], r["rx"])]
    say(f"start: {len(mine)} runs for {box}, pid {os.getpid()}, gate box {sched['gate']}")
    gate = Gate(out_dir / "go", say, lambda: stop["flag"]) if box == sched["gate"] else None
    cancelled = lambda: stop["flag"] or bool(gate and gate.cancelled)  # noqa: E731
    phase, done = None, False
    try:
        for run in mine:
            if cancelled():
                break
            if run["phase"] != phase:
                phase = run["phase"]
                if gate:
                    gate.wait_go(f"phase {phase + 1}: {sched['phases'][phase]}")
                    if cancelled():
                        break
                say(f"phase {phase + 1} ({sched['phases'][phase]}) started")
            role = "tx" if run["tx"] == box else "rx"
            try:
                play(run, role, out_dir, say, cancelled)
            except Exception as error:              # one broken run must not end the schedule
                say(f"{run['id']}: {role} ERROR {error!r}")
        done = not cancelled()
    finally:
        say("done" if done else "CANCELLED")
        if gate:
            gate.close(done)


if __name__ == "__main__":
    main()
