# boardview — see both boxes live in the browser

A small viewer for the two Pi 3 A+ boxes (C1, C2). It shows each board's status (online, under-voltage,
temperature, WiFi, battery gauge), the radio register check, the USB stick, the running transceiver and its log,
the front panel (GO/STOP, role toggle, mode switch, the two LEDs) and every GPIO on the 40-pin header going on
and off. Nothing is installed on the Pis: the laptop sends a small read-only script over SSH.

![demo](screenshot_demo.png)

## Start it

From the repo root on the laptop (WSL is fine):

```
python3 tools/boardview/boardview.py
```

Then open **http://localhost:8765** in the Windows browser. Stop it with Ctrl+C.

To try the page without the boards: `python3 tools/boardview/boardview.py --demo` (made-up data, no SSH).

## Which Pi it talks to

- By default it reads the repo's `.env` (`PI_USER_C1` + `PI_IP_C1`, same for C2; see `PI_ACCESS.md`). It never
  reads the password lines. If the IP is empty it tries `user@hostname.local`, but `.local` names do not
  resolve inside WSL, so fill in the IP.
- Or on the command line: `--c1 mtp-team-c1@172.22.240.69 --c2 mtp-team-c2@172.22.240.209`.
- Or click the address next to the board name on the page, type `user@ip`, press connect.
- `local` instead of `user@ip` runs the probe on the laptop itself (to test the viewer; no GPIO there).

SSH runs with `BatchMode=yes`, so it never asks for a password: your SSH key must be on the Pi
(`ssh-copy-id user@ip` once). The page shows the reason when a board stays offline and retries every 3 s.
Other flags: `--port 8765`, `--bind 127.0.0.1`, `--env PATH`.

## See the transceiver's output

The viewer always shows *which* transceiver runs (main.py / teamc-node / nrf24_probe, mode, role, running time).
To also see its output on the page, start it with a log file:

```
python -u main.py --mode qm --role tx 2>&1 | tee ~/teamc-run.log
```

## What the probe does on the Pi

- Reads GPIO 0–27 levels and pin functions straight from `/dev/gpiomem` about 200 times a second (else
  `pinctrl get`, 10 times a second). It does **not** claim the GPIO lines, so main.py keeps them, and it counts
  short pulses (a quick button tap, a blinking LED) between updates.
- Reads temperature, `vcgencmd get_throttled`, load, WiFi, the USB stick, the process list and
  `~/teamc-run.log`; the MAX17048 fuel gauge if it answers on I2C 0x36.
- Reads a few nRF24 registers (read-only, CE untouched) **only while no transceiver runs**; while main.py runs it
  shows "in use by main.py" instead.
- Costs about 1–2 % of one CPU core. Stop the viewer during timing-critical tests.

## Important: the switches need pull-ups

The Python transceiver does not enable pull-ups, and at reset the Pi pulls GPIO 9–27 **down**. A switch or
button to GND on GPIO 16, 17, 23 or 27 then reads **low in both positions**. Fix, on each Pi:

- permanent: add `gpio=16,17,23,27=ip,pu` to `/boot/firmware/config.txt` and reboot, or
- until the next reboot: `pinctrl set 16,17,23,27 ip pu`.

The LEDs (GPIO 5 and 6) start as inputs. They only light properly once software drives them as outputs. To
test one by hand: `pinctrl set 5 op dh` (on), `pinctrl set 5 op dl` (off).

An unwired input looks exactly like an idle switch, so the page marks every control "no change seen yet" until
it has seen it change. Flip each switch once to check its wiring.

## Files

- `boardview.py`: the laptop server (Python 3 standard library only).
- `probe.py`: sent to the Pi over SSH on every connect.
- `pins.json`: pin names and labels (carrier rev C). Edit the names here, not in the code.
- `index.html`: the page.
