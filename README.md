# MTP F26 · Team C

Team C's repository for the **MTP F26** course project at UPC (Network Upgrade III + Sustainability competition):
radio analysis, the box hardware (KiCad), the file/Unicode module, the team's reports and tools. The software that
runs in the boxes lives in the team's transceiver repository (see [Software](#software)).

## Where things live: three repositories

| Repository | What lives there | Version used on 11-Dec-26 |
|---|---|---|
| **This one** — [SantiBarrios2002/mtp-f26-teamc](https://github.com/SantiBarrios2002/mtp-f26-teamc) | Everything except the code that runs in the boxes: radio analysis and decisions, link budget, regulatory checks, the box hardware (KiCad, BoM, build guide), the test battery and its results, tools, the Task 11 report, PDF exports of the team pages, the NMP-1 spec PDF | `main` |
| **Transceiver** — [ddries/mtp_transciever](https://github.com/ddries/mtp_transciever) | **The program that ran in the boxes** (Python, pyrf24): `main.py` for QM/SRI/MRM/NM, one config per mode, `panel.py` (GO/STOP button, mode switch, LEDs), stick mounting, systemd service. Use branch **`modes`**: `master` is the early single-mode version | **`modes` @ `26da5e3`** |
| **Network Mode** — [sofiavaleero/MTP-Protocol-NM](https://github.com/sofiavaleero/MTP-Protocol-NM) | Sofia's reference implementation of **NMP-1**, the NM protocol agreed by teams A–D (README in Spanish). The transceiver carries a copy in `mtp/modes/nm/` | `main` @ `5a87a27` |

The transceiver is cloned (git-ignored) into `mtp_transciever/` of a local checkout; commit inside that folder, never
from this repository.

The top level shows only what the built boxes use. Earlier designs that were never built and the C software the team
dropped on 3-Dec-26 are in [`archive/`](archive/README.md).

## The box

Two boxes, **C1** and **C2**, each with:

| Part | What |
|---|---|
| Controller | **Raspberry Pi 3 Model A+**, Raspberry Pi OS 13 (trixie, 64-bit) on a microSD card; Bluetooth disabled, WiFi only for development (off for the competition, [`PI_ACCESS.md`](PI_ACCESS.md)) |
| Radio | **Ebyte E01-ML01SP4** (genuine nRF24L01+ with PA/LNA, 14.5 × 18 mm, IPEX) on the single-sided **SP4 breakout** made at the UPC lab mill ([`hw/sp4-breakout/`](hw/sp4-breakout/)); SPI0 at 4 MHz, CE = GPIO 22, CSN = CE0, IRQ = GPIO 24 |
| Antenna | One **Ebyte TX2400-FPC-2509** flex omni ("2 dBi", IPEX) per box, the same in every mode ([`radio/DECISIONS.md`](radio/DECISIONS.md) D-R5c) |
| Carrier | **Rev C "simple"** ([`hw/teamc-carrier-simple/`](hw/teamc-carrier-simple/)): one copper layer milled at the UPC lab, through-hole parts and hand-soldered modules, 4 wire links, ERC 0, DRC 0/0/0, 120 × 68 mm. One protected **18650** cell in a holder on the board → 5×20 fuse → **Pololu U3V70F5** 5 V boost → **Pololu #5388** ideal diode → the Pi over a 2×20 ribbon; **MCP1700** 3.3 V LDO for the radio; **Adafruit MAX17048 #5580** fuel gauge on I2C (0x36); Adafruit #4410 USB-C charger off-board. BoM €148.29/box ([`hw/BOM_revC.csv`](hw/BOM_revC.csv)); build and test guide [`hw/REVC_GUIDE.md`](hw/REVC_GUIDE.md) |
| Panel | **GO/STOP** button (GPIO 17), **ON-OFF-ON mode switch** (GPIO 23 = NM, GPIO 16 = MRM, centre = SRI), green activity LED (GPIO 5), red status LED (GPIO 6); harness drawings in [`hw/panel_wiring/`](hw/panel_wiring/index.html) |

## Radio choices

- **Band:** 2.4 GHz ISM (2400–2483.5 MHz), chosen by all four teams on 9-Oct-26 (D-R1b).
- **QM, SRI and MRM:** one fixed channel, **RF_CH 74 (2474 MHz) for QM/SRI, RF_CH 68 (2468 MHz) for MRM** (since 9-Dec-26),
  **250 kbps GFSK**, Enhanced ShockBurst with hardware
  ACK (15 retries), address `TeamC`, PA at its minimum step (RF_PWR −18 dBm), so the e.i.r.p. stays within the
  **10 mW** of CNAF UN-85 b). SRI was tried at 2 Mbps and went back to 250 kbps. **MRM ran on the next step, PA low
  (RF_PWR −12 dBm), from 11-Dec-26** (Santiago's call on competition day): the SP4's PA gain was never measured (T0),
  so its e.i.r.p. is only estimated at ≈ 10.5–15.5 dBm, at or over the 10 mW cap.
- **NM:** the team's **NMP-1** protocol (broadcast with relay and HAVE-based repair, 27 B fragments) on **RF_CH 79 (2479 MHz), 1 Mbps**,
  no hardware ACK, PA at minimum. It replaced our earlier inter-team proposal [`radio/NM_SPEC.md`](radio/NM_SPEC.md)
  (RF_CH 77, 250 kbps) in practice. The NMP-1 specification is [`radio/NMP-1_Network_Mode_Protocol.pdf`](radio/NMP-1_Network_Mode_Protocol.pdf)
  (v1.0, 15-Nov-26, Teams A–D); the reference code is [sofiavaleero/MTP-Protocol-NM](https://github.com/sofiavaleero/MTP-Protocol-NM)
  (since 5a87a27, 9-Dec-26, with the spec's 10-byte stream header incl. HCRC).
- **Link budget** ([`radio/linkbudget.py`](radio/linkbudget.py), course-corrected AN5142, antennas 0.75 m high), on
  datasheet numbers at 10 mW and 250 kbps: SRI 70 m **+26.0 dB**, MRM 260 m **+3.4 dB**, NM 100 m hop with −10 dB
  obstruction **+9.9 dB**. The conservative planning case (receiver 3 dB worse, worst antenna azimuth, −6 dB fade)
  takes about 13 dB off these, and NMP-1 at 1 Mbps has a receiver about 9 dB less sensitive than at 250 kbps
  (−85 vs −94 dBm, nRF24L01+ datasheet). Distance tests decide; plan in [`radio/TEST_PLAN.md`](radio/TEST_PLAN.md).
- **Regulatory checks:** [`radio/phy_config.py`](radio/phy_config.py) checks every nRF24 profile against CNAF UN-85 and,
  for the 20 dBm hopping design that was studied (D-R6, EN 300 328 adaptive FHSS with LBT), against EN 300 328. That
  design was approved by the course (Atenea Q3) but only built in the archived C code; the boxes run on one fixed
  channel each, without hopping.

## Software

The program in the boxes is the team's Python transceiver (pyrf24), in its own repository:
**https://github.com/ddries/mtp_transciever**, branch **`modes`**, commit **`26da5e3`** (on both boxes for the
competition, 11-Dec-26). Its README describes every file and setting.

- `main.py --mode qm|sri|mrm|nm [--role tx|rx]` with one `configs/<mode>.json` per mode; each box's `config.json`
  holds only its usual role (C1 tx, C2 rx). It mounts the USB stick before the round and unmounts it after
  (`teamc-stick`). The sender picks the largest `.txt` at the stick root.
- **QM/SRI/MRM:** point to point with hardware ACK, 28 data bytes per 32 B packet, the file as one zlib stream (stored
  blocks when it does not compress), checked inflate, saved through a temporary file, fsync and rename. **STOP saves
  the decodable prefix** (the rules score the first continuous run of correct lines); no give-up inside a round.
- **NM:** NMP-1 from `sofiavaleero/MTP-Protocol-NM` (10-byte stream header with HCRC, files up to 854 B); every
  complete node, the source too, writes its copy at STOP.
- The receiver names its file the course way: `MTP-F26-<MODE>-C-RX.txt` (NM: `MTP-F26-NM-RX.txt`), or the round
  file's name with `TX` → `RX`.
- `panel.py` runs it **offline from the panel**: started at boot by a systemd user service (ready ≈ 25 s after power-on),
  GO reads the mode switch and starts `main.py`, STOP ends it, the role comes from the role toggle (`--role-switch`),
  the LEDs show running / last run OK / stopped / failed; everything is logged to `~/teamc-run.log`.

**Tests before the competition** (the battery and its results are in [`test_files/`](test_files/README.md)):
- Desk, 10-Dec: 53 runs, every QM/SRI/MRM transfer byte-identical (17 file types incl. empty, binary, UTF-16, BOM/CRLF;
  both directions; 250 k / 1 M / 2 M; the course pretest file in every mode); STOP mid-file → exact prefix in 5/5.
- Distance, 10-Dec, PA min: **SRI at 75 m 15/15 byte-identical** (250 kbps was the fastest: 1 MB English 39 s, 1 M and
  2 M slower from retries); **MRM at 260 m 5/5 at 250 kbps** (1 MB 72 s; the pretest-size file ≈ 7 s); NM 9/9.
- NM interop: Team A's NMP-1 node picked up our 500 B file on 10-Dec, byte for byte.
- After the competition (12-Dec) one box would not boot after the drop test: its microSD card broke (the Pi itself
  answers over USB). Fix: a new card set up like the other box.

## Repository map

| Path | What |
|---|---|
| [`radio/`](radio/) | Radio analysis: `linkbudget.py` and its workbook `MTP-F26_TeamC_Radio_LinkBudget.xlsx` (`build_workbook.py`), the course AN5142 sheet rebuilt (`build_course_sheet.py`), `phy_config.py` (nRF24 profiles + CNAF / EN 300 328 checks), `DECISIONS.md`, `TEST_PLAN.md`, `NM_SPEC.md`, `HANDOFF_ET.md`, `ATENEA_QUESTIONS.md`, and the sources of the published pages (`*.html`) |
| [`hw/`](hw/) | Hardware: `sp4-breakout/` (radio breakout), `teamc-carrier-simple/` (carrier rev C, with `CONCEPT.md` and order files), `lib/` (shared KiCad symbols, footprints, 3D models), `panel_wiring/` (panel harness page), `scripts/` (deterministic KiCad pipelines: `python3 hw/scripts/layout_carrier_simple.py` rebuilds rev C, `build_breakout.py` the breakout), `REVC_GUIDE.md`, `REVC_SHOPPING.md`, `BOM_revC.csv`, `DESIGN_NOTES.md` (all revisions) |
| [`proto/test_encoding_text/`](proto/test_encoding_text/) | Standalone file/Unicode module (Python and C++17, C ABI): checked file reconstruction, BOM inspection, separate UTF-8 views; guide in `guide/main.pdf` |
| [`docs/`](docs/README.md) | Task 11 report on Unicode file transfer (`docs/task_11_unicode/`, LaTeX + reproducible validation); course material stays local (not redistributed) |
| [`briefs/`](briefs/) | PDF exports of the published pages: radio brief, hardware and protocol proposals, Pi 3 switch, NM interop spec |
| [`test_files/`](test_files/README.md) | The test battery: seeded test-file generator (`make_test_files.py`, MD5 manifest), `battery.txt` (blocks: correctness, rate sweep, STOP, NM, …), `run_test.sh` (runs a block on both Pis over SSH, MD5 on the receiving stick), `sched.py` / `sched_run.py` (offline schedule for tests at distance) and `results/` (CSV + per-run logs of 10-Dec) |
| [`tools/`](tools/) | `export_page.py` (page → PDF), `boardview/` (live browser view of both Pis over SSH: status, radio, stick, panel, GPIOs), `runstats.py` (compression/throughput metrics of the last QM/SRI/MRM run from both boxes' logs; `--verify` MD5, `--codecs` zlib/bz2/lzma) |
| [`PI_ACCESS.md`](PI_ACCESS.md), [`.env.example`](.env.example) | How to reach the Pis (SSH, WiFi, serial console, no network); per-box access template |
| [`CLAUDE.md`](CLAUDE.md) | Team, calendar, status and the session log |
| [`archive/`](archive/README.md) | Superseded work: carrier rev A (JLCPCB HAT) and rev B (first lab version), their scripts and BoMs; the C software (nRF24 driver + Linux HAL, protocol, simulator, `teamc-node`) |

## Checks

```sh
python3 radio/phy_config.py                       # radio profiles: channel, band edge, e.i.r.p., EN 300 328 (all OK)
python3 radio/linkbudget.py                       # link budget, throughput, near-far, planning case
make -C proto/test_encoding_text test             # file/Unicode module (C++ and Python)
python3 docs/task_11_unicode/research_tools/validar_task11.py   # Task 11 validation (172 checks)
kicad-cli pcb drc --schematic-parity --severity-all hw/teamc-carrier-simple/teamc-carrier-simple.kicad_pcb
```
Needs `build-essential`, `zlib1g-dev` and Python 3; the KiCad scripts need KiCad 10 with its Python (`pcbnew`).
[GitHub Actions](https://github.com/SantiBarrios2002/mtp-f26-teamc/actions/workflows/encoding-tests.yml) runs these
(without KiCad), a syntax check of the Python scripts, ARM builds of the file module and the archived C host tests.
