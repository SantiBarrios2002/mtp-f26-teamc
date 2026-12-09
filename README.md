# MTP F26 · Team C

Team C's repository for the **MTP F26** course project at UPC (Network Upgrade III + Sustainability competition):
radio analysis, the box hardware (KiCad), the file/Unicode module, the team's reports and tools. The software that
runs in the boxes lives in the team's transceiver repository (see [Software](#software)).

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
  **10 mW** of CNAF UN-85 b). SRI was tried at 2 Mbps and went back to 250 kbps.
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
  design was approved by the course (Atenea Q3) but only built in the archived C code; the boxes run at 10 mW.

## Software

The program in the boxes is the team's Python transceiver (pyrf24), in its own repository:
**https://github.com/ddries/mtp_transciever**, branch **`modes`**, commit **`830f214`**.

- `main.py --mode qm|sri|mrm|nm [--role tx|rx]` with one `configs/<mode>.json` per mode; each box's `config.json`
  holds its usual role (C1 tx, C2 rx). It mounts the USB stick before the round and unmounts it after (`teamc-stick`).
  In QM/SRI/MRM the file goes zlib-compressed; received files are saved through a temporary file, fsync and rename.
- `panel.py` runs it **offline from the panel**: started at boot by a systemd user service, GO reads the mode switch
  and starts `main.py`, STOP ends it (NM saves its file), the LEDs show running / last run OK / failed; everything is
  logged to `~/teamc-run.log`.
- Tested on both boxes on 3-Dec-26: QM both ways, SRI, MRM and NM, received files byte-identical; SRI back at
  250 kbps; the panel service starts by itself after a reboot. Earlier (27-Nov): 1 MB in 21 s (≈ 107 kbps of payload at
  250 kbps, as the model predicts), eight compression test files (UTF-8 with BOM and CRLF, UTF-16, random, empty, …)
  identical C1 → C2, QM also C2 → C1, NM relayed through the second box.

## Repository map

| Path | What |
|---|---|
| [`radio/`](radio/) | Radio analysis: `linkbudget.py` and its workbook `MTP-F26_TeamC_Radio_LinkBudget.xlsx` (`build_workbook.py`), the course AN5142 sheet rebuilt (`build_course_sheet.py`), `phy_config.py` (nRF24 profiles + CNAF / EN 300 328 checks), `DECISIONS.md`, `TEST_PLAN.md`, `NM_SPEC.md`, `HANDOFF_ET.md`, `ATENEA_QUESTIONS.md`, and the sources of the published pages (`*.html`) |
| [`hw/`](hw/) | Hardware: `sp4-breakout/` (radio breakout), `teamc-carrier-simple/` (carrier rev C, with `CONCEPT.md` and order files), `lib/` (shared KiCad symbols, footprints, 3D models), `panel_wiring/` (panel harness page), `scripts/` (deterministic KiCad pipelines: `python3 hw/scripts/layout_carrier_simple.py` rebuilds rev C, `build_breakout.py` the breakout), `REVC_GUIDE.md`, `REVC_SHOPPING.md`, `BOM_revC.csv`, `DESIGN_NOTES.md` (all revisions) |
| [`proto/test_encoding_text/`](proto/test_encoding_text/) | Standalone file/Unicode module (Python and C++17, C ABI): checked file reconstruction, BOM inspection, separate UTF-8 views; guide in `guide/main.pdf` |
| [`docs/`](docs/README.md) | Task 11 report on Unicode file transfer (`docs/task_11_unicode/`, LaTeX + reproducible validation); course material stays local (not redistributed) |
| [`briefs/`](briefs/) | PDF exports of the published pages: radio brief, hardware and protocol proposals, Pi 3 switch, NM interop spec |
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
