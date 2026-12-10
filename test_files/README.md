# Test battery: files per mode and rate

Desk (or distance) battery for the Python transceiver (`mtp_transciever`, branch `modes`): every mode, the
three nRF24 rates, files from 0 B to 2 MB. Files are generated (seeded, identical everywhere), staged on the
sticks one at a time, sent, and checked by MD5 on the receiving stick.

| What | Where |
|---|---|
| `p2p/` (17 files) | QM / SRI / MRM: English 1 k–2 M, repetitive 1.2 M (pretest-like, ~29×), random printable 100 k–1 M (~1.2×), random bytes, multilingual UTF-8, UTF-8 BOM + CRLF, UTF-16 LE BOM, one 100 kB line, 1 B, 0 B |
| `nm/` (8 files) | NM: 1 B, 100 B, 500 B (competition size), 854 B (NMP-1 max), 855 B (one over: NM sends the first 854 B, with a warning), UTF-8, random, binary |
| `files.csv` | each file: size, bytes on air (zlib 6), ratio, packets, estimated send time at 250k / 1m / 2m |
| `battery.txt` | the plan: blocks A correctness, B rate sweep SRI+MRM, S the course's pretest file in every mode/rate, R repeatability, D C1→C2, Q Quick Mode, P STOP mid-transfer, N NM (83 runs, ~60 min) |
| `MTP-F26-SRIPRE-C-TX.txt` | the course's SRI pretest file (1 198 764 B, UTF-16 LE BOM, 10 000 lines, zlib 30×, md5 `8437f29a…`); any `.txt` at this folder's root is a **course file**: git-ignored (public repo), pushed to the Pis by `push` (MD5-checked), usable as `FILE` |
| `run_test.sh` | laptop: push files, run one test or a plan, write `results/` |
| `stage.sh`, `setrate.py`, `rates/` | Pi-side helpers (pushed to `~/test_files` on both boxes) |
| `make_test_files.py` | regenerates `p2p/` + `nm/` (`--check` compares with disk); `MANIFEST.md5` = their MD5s |

The `.txt` files are git-ignored (6.7 MB); on a fresh clone run `python3 test_files/make_test_files.py`.

## Run it

```bash
# boxes: the .env IPs are old (192.168.1.x) -> give the current ones (hotspot 9-Dec: C1 .69, C2 .209)
export C1=mtp-team-c1@10.154.24.69 C2=mtp-team-c2@10.154.24.209

test_files/run_test.sh push                              # files + helpers to ~/test_files on both (MD5-checked)
test_files/run_test.sh sri 1m p2p/en_1M.txt c2           # one test: MODE RATE FILE TX-box
test_files/run_test.sh nm - nm/nm_en_500B.txt c1         # NM: c1 = source, c2 = relay, STOP after NM_SECONDS=20
test_files/run_test.sh sri 250k p2p/en_1M.txt c2 stop=10   # STOP both boxes 10 s in (partial save)
test_files/run_test.sh --plan test_files/battery.txt A   # one block (or several: A B R; none = all)
```

**STOP mid-transfer (block P, `stop=S`)** tests the STOP fix (branch `stop-saves-partial`, fast-forwarded into
`modes` = 052b31d on 10-Dec; deploy = push `modes` + pull on both Pis): on STOP the receiver saves the part of
the file that decodes, and the timeouts become 150/160 s so only STOP ends a transfer inside a round. Pass =
`PARTIAL_OK_<n>B` (the RX file is exactly the first n bytes of the original) or `MD5_OK` (it finished before
STOP). A Pi still on `modes` 0227084 (before the fix) saves nothing on STOP → `NOT_SAVED`.
A receiver still running 60 s after the sender ended gets a STOP from the script (as from the panel), so the
next run is not blocked (the branch's receiver waits 160 s for a packet).

Each run: stage the file on the TX stick (old root `.txt` → `_old/<time>/`, nothing deleted), clear the RX
stick root, receiver in the background, sender in the foreground, wait, MD5 of `rx_<id>.txt` on the RX
stick vs the original, then `tools/runstats.py`. One line per run in `results/results.csv` (send s, packets,
ms/packet, file kbps, `MD5_OK` / `PARTIAL_OK_<n>B` / `MD5_DIFF` / `NOT_SAVED`), full log in `results/<when>_<id>.log`.
The rate goes through `--config ~/test_files/rates/<rate>.json`: the boxes' `config.json` is not touched.

Do not press GO while a script run is on. Ctrl+C on the laptop does not stop the Pis: check with
`ssh <box> "pgrep -af '[m]ain.py'"`, stop a leftover with `ssh <box> "pkill -INT -f '[m]ain.py'"`.

**By hand / with the panel instead:** on each Pi `bash ~/test_files/stage.sh ~/test_files/p2p/en_1M.txt`
(sender) and `bash ~/test_files/stage.sh --clear` (receiver); for another rate with the GO button run
`python3 ~/test_files/setrate.py 1m` on **both** boxes, and `setrate.py --clear` on both afterwards.

## Offline schedule (at distance: the RX box off the hotspot)

`run_test.sh` needs SSH to both boxes during each run. At 70 m / 260 m the receiver is out of the hotspot's
reach, so block B runs on a **fixed timetable** that each box plays on its own (`sched.py` + `sched_run.py`):

```bash
export C1=mtp-team-c1@10.154.24.69 C2=mtp-team-c2@10.154.24.209
python3 test_files/sched.py start B --in 10        # both boxes still on the hotspot; first run in 10 min
#   ...carry the RX box (C1) to its spot before the first slot; the timetable is printed...
python3 test_files/sched.py status                 # optional, while a box is reachable
python3 test_files/sched.py collect                # both back on the hotspot: MD5s + results.csv rows
python3 test_files/sched.py cancel                 # stop it early on both boxes
```

- `start` pushes the files, checks both Pi clocks against the laptop (aborts if they differ by > 2 s), writes
  `sched/<name>.json` and starts `sched_run.py` detached on both Pis. Options: `--at 18:40`, `--rates 250k,1m`,
  `--factor 2.5` (slot = 8 s + factor × the desk time + 20 s, then 15 s gap). Block B ≈ 45–50 min.
- Each slot: the receiver starts at the slot start; the sender stages its file and starts 8 s later; anything
  still running at the slot end gets STOP (the receiver saves the prefix → `PARTIAL_OK`), so a failed run never
  pushes the next one off its time. Received files keep their own names (`rx_<nn>_<run>.txt`).
- Nobody presses GO while a schedule runs. Per-run logs stay on the Pis in `~/test_files/sched/<name>/` (and in
  `~/teamc-run.log`) until `collect`.

## How did the transmission go?

- **`python3 tools/runstats.py --c1 $C1 --c2 $C2`**: metrics of the last QM/SRI/MRM run from both boxes'
  `~/teamc-run.log`: compression ratio, send time, effective and on-air kbps, ms/packet vs the radio floor
  (1.868 ms at 250k) and the clean desk value (2.074 ms), RX first packet → saved.
  `--verify` = MD5 of sent vs received (mounts the sticks), `--codecs` = zlib/bz2/lzma on the sent file.
  NM runs log no sizes: runstats does not cover them (run_test.sh checks NM by `output.txt` MD5 on both sticks).
- **Live viewer:** `python3 tools/boardview/boardview.py --c1 $C1 --c2 $C2` → http://localhost:8765
  (GPIO, LEDs, radio registers, the running main.py, the run log of both boxes).

## Notes

- Estimates in `files.csv` use the desk ms/packet measured on 10-Dec (boxes close): 250k 2.15, 1m 0.85,
  2m 0.70 (2m varied 0.65–0.88 run to run). At distance retries add to them: after block B there, update
  `PACKET_MS` in `make_test_files.py`.
- Every file fits the 2-min SRI/MRM round at 250k (longest: `rnd_1M` ~62 s, `en_2M` ~55 s).
- The generated English compresses 2.7× (real prose ~3×, the 9-Dec 1 MB English file 3.4×), so its times
  are a little pessimistic.
- All p2p modes run at PA min (10 mW fixed-channel cap). A desk battery says nothing about range: repeat
  block B at the real distances (SRI 70 m, MRM 260 m) before choosing 1m/2m for a mode.
