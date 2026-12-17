# MTP-F26 — Team C (UPC)

Santiago's workspace for the MTP F26 course project (Network Upgrade III+ Sustainability
competition). Santiago is on the **Radio Team**. This file is the shared memory between
sessions: read it first, and update the **Team**, **Status** and **Session log** sections
at the end of every session.

## Team C

| Sub-team | Members | Scope |
|---|---|---|
| RT — Radio | Santiago, Andrian, Marcos | Spectrum analysis + band choice, spectrum-sharing talks with other teams, antennas (QM → NM omni → MRM), MRM link budget, MRM multiple-access strategy |
| ET — Electronics | Carlos, Michele, Bikash, Guillem | Hardware; picks the micro and adapts to the radio module RT chooses |
| PT — Protocols/SW | Ibrahim, Guillem, Sofia | Protocol + software |
| PM / leader | Marcos | |

- ~9–10 people. Members move between RT and PT.
- Decision split: **RT picks the transceiver module and antennas; ET adapts and picks the micro.**
- Source of truth: `Project_Definition_Team_C.docx` (Ed. 00, 3-Oct-26) in the team Drive
  folder "MTP" (id `1fDriz2utaKJeJH9nbBDpE4Sf5K1nGDj2`). Writing there is visible to the
  whole team — ask Santiago before creating/changing files in it.

## Calendar

Classes and tutor meetings are on **Fridays**. Week 2 = Fri 2-Oct-26.

| Date | Milestone |
|---|---|
| Fri 16-Oct-26 | Band (9-Oct) and module + antenna (13-Oct) decided; order radios + antennas (10–12 day delivery) |
| Fri 23-Oct-26 | Inter-team meeting: agree `NM_SPEC.md`, every team's chip, MRM etiquette (hop + LBT, ≥ 10 m) |
| Fri 6-Nov-26 | Quick Mode attempt (week 7); NM interop test with the other teams |
| Fri 20-Nov-26 | NM rehearsal on the rims; go/no-go for MRM hopping |
| Fri 4-Dec-26 | Pretest |
| Fri 11-Dec-26 | Competition / project deadline (week 12) |
| Fri 18-Dec-26 | Presentations |

## Layout

- **`archive/` (3-Dec-26, Santiago): superseded work, moved with `git mv` (history kept), see `archive/README.md`.** Carrier
  rev A `hw/teamc-carrier/` and rev B `hw/teamc-carrier-lab/` (+ their scripts, BoMs, REVB_*/KICAD prompt), the C
  software the team dropped for the Python transceiver: all of `proto/` except Guillem's `proto/test_encoding_text/`,
  and `radio/fw/`. **In the bullets below, `proto/…` (other than test_encoding_text), `radio/fw/…`, `hw/teamc-carrier/`
  and `hw/teamc-carrier-lab/` now mean `archive/…`** (e.g. `make -C archive/radio/fw test`, `make -C archive/proto test`);
  `radio/phy_config.py` writes `archive/radio/fw/nrf24_config.h`. Rev A/B pipelines run from commit 9b4232b (before the move).
  The top-level `README.md` is written for the report (the box, radio choices, software pointer, repo map).
- **`tools/boardview/` (3-Dec): live localhost viewer of both boxes** — `python3 tools/boardview/boardview.py --c1
  mtp-team-c1@<ip> --c2 mtp-team-c2@<ip>` (defaults from `.env`), http://localhost:8765. Read-only probe over SSH (GPIO at
  200 Hz from /dev/gpiomem, panel button/switch/LEDs, power/throttle, MAX17048, nRF24 registers when idle, stick, running
  main.py, `~/teamc-run.log`, radio scheme per mode read from the transceiver's configs + git commit). `--demo` without Pis.
- **`tools/runstats.py` (9-Dec): metrics of the last QM/SRI/MRM run** from both boxes' `~/teamc-run.log` over SSH
  (compression ratio, send time, effective and on-air kbps, ms/packet vs the radio floor 1.868 ms and the clean desk
  2.074 ms at 250k, RX first packet → saved); `--verify` = MD5 of sent vs received (mounts the sticks), `--codecs` =
  zlib/bz2/lzma on the sent file on the TX Pi. Picks the last *finished* transfer per box. NM logs no sizes (not covered).
- **`test_files/` (10-Dec): the test battery** — `make_test_files.py` (seeded: 17 p2p files 0 B–2 MB incl. random,
  binary, UTF-8/16, BOM/CRLF; 8 NM files incl. 854 B max and 855 B over; `.txt` git-ignored, `MANIFEST.md5` +
  `files.csv` with estimated times tracked), `battery.txt` (blocks A correctness, B rate sweep SRI/MRM 250k/1m/2m,
  R repeat, D C1→C2, Q QM, P STOP mid-transfer, N NM; 73 runs ~55 min), **`run_test.sh`** (laptop: `push`,
  `MODE RATE FILE TX [stop=S]`,
  `--plan battery.txt [BLOCK]`; rate via `--config ~/test_files/rates/<r>.json`, config.json untouched; MD5 on the RX
  stick; `results/results.csv` + per-run logs), Pi helpers `stage.sh` (one file at the stick root, old → `_old/`)
  and `setrate.py` (panel runs). See `test_files/README.md`.
- **`reports/sustainability/` (16-Dec): the Sustainability Report** (rules Annex I, pp. 16–18) = `build_report.js` (all inputs
  in `IN`, `[[...]]` = yellow gap, none left; needs npm `docx`) → `TeamC_Sustainability_Report.docx`, to paste into Sofia's Google Doc.
  `build_slides.py <team deck.pptx> <out>` → `TeamC_Sustainability_Slides.pptx` = 3 slides in the team deck's style (its slide 25).
- **`hw/panel_wiring/` (3-Dec): panel harness page** (board picture, wire list, per-lead drawings, tests) = artifact
  https://claude.ai/artifact/D1qTMQKw99B1Lm61gsWF4p (private).
- `docs/` — course material: competition rules PDF, Session #1 and PM slides, AN5142
  (annotated PDF + course-corrected `.xls`), CNAF poster, Project Definition example, `.mpp`
  example plan.
  Guillem's own Task 11 report, LaTeX sources, research tools and validation are tracked in
  `docs/task_11_unicode/`. Local originals are organised in `docs/course_material/`,
  `docs/encoding_references/` and `docs/task_11_unicode/source_images/` and remain ignored.
- `radio/linkbudget.py` — course-corrected AN5142 model (no 1/2 factor in flat-earth,
  |cos| worst-case ground bounce). `SCENARIOS` and `FRAMING` live here. Run
  `python3 radio/linkbudget.py`.
- `radio/build_workbook.py` — generates `radio/MTP-F26_TeamC_Radio_LinkBudget.xlsx` with
  live formulas (the hand-in artefact). Keep it in sync with `linkbudget.py`.
- `radio/build_course_sheet.py` → `radio/AN5142_course_layout_869MHz.xlsx`: the course AN5142 sheet
  rebuilt row for row (Ground Multipath inlined), course example as a check + SRI/MRM/NM baseline sheets.
- `radio/phy_config.py` — nRF24L01+/E01-ML01SP4 profiles (`TEAM_250K`, `TEAM_1M`, `NM_COMMON`, `TEAM_20DBM_FIXED` = option B, and `TEAM_FHSS`
  = the SRI/MRM baseline since 16-Oct, D-R6), UN-85 b checks (channel, band edge, e.i.r.p. with the omni at 3 dBi peak, RF_PWR ≤ −18 dBm,
  MRM plan spacing) and EN 300 328 adaptive-FHSS checks for `TEAM_FHSS` (37-channel hop set without the BLE advertising channels, COT/idle/CCA,
  RPD threshold vs the LBT level, [T0] e.i.r.p. with +1.5 dB uncertainty); regenerates `radio/fw/nrf24_config.h` (incl. `NRF24_RF_PWR_MAX_BITS`, `…_FHSS`, the
  hop order). `E01_PA_GAIN_DB` and `SP4_LNA_GAIN_DB` are estimates until T0/T17.
- `radio/fw/` — portable C99 nRF24L01+ driver behind a HAL (DPL + NOACK frames, RF_CH ≤ 83, RPD),
  CRC-16, power cap per profile (−18 dBm; only an `lbt` profile may use `NRF24_RF_PWR_MAX_BITS_FHSS`), LBT for
  the hopping profile (`nrf24_cca`, hop-set-only channels, 50 ms COT, idle gap), mock nRF24 with a simulated
  channel, host tests: `make -C radio/fw test` (318 checks; on Linux it also builds the Pi tool). **`radio/fw/linux/`
  (18-Oct): Linux HAL for the Pi 3** (spidev `xfer` = one ioctl per command, GPIO chardev v2 for CE/IRQ with edge
  timestamps, busy-wait delays, `nrf24_linux_realtime`) + bench tool `nrf24_probe` (init / survey / tx / rx / timing,
  mapped to T0/T2/T14 in its README); `make -C radio/fw linux`. Not yet run on a Pi. Profiles carry `hop`, `cot_us`, `idle_us`.
  The RFM69 driver and duty-cycle guard were removed 9-Oct (in git history).
- `radio/DECISIONS.md` (D-R1b/D-R2c/D-R3/D-R5c/D-R6/D-R6b current; D-R6 = 20 dBm hopping for MRM, D-R6b = option B;
  D-R4 fixed plan = 10 mW fallback only; D-R2b/D-R5b and the 868 records superseded),
  `HANDOFF_ET.md` (SP4 interface for electronics), **`NM_SPEC.md` (NM interop spec v1.0 for all teams: registers, frame,
  gossip, CRC, test vector; `NM_PHY_PROPOSAL.md` is now a pointer)**, `TEST_PLAN.md`
  (T0 gate at all RF_PWR steps, T2, T4, T5, T5b Ebyte flex acceptance (Molex fallback), T13–T18; T17/T18 = CCA threshold and hopping, gates for TEAM_FHSS outdoors; PER-based, nRF24
  has no RSSI), `ATENEA_QUESTIONS.md` (for Marcos; Q3 answered yes 16-Oct: 20 dBm confirmed).
- Radio brief (artifact, private — Santiago shares it with the team):
  https://claude.ai/artifact/MqP1rz4NzHmGTgJCYMYGqw — source `radio/brief.html`; edit it and
  republish to the same URL (v0.11 18-Oct: Pi 3 note, T0 Pi-noise check, T2 frame gap, Pi pins, Q22; v0.10 17-Oct: review fixes, conservative planning case, 37 hops / 30 ms, NM ch 77 + link to
  the NM spec, Q12–Q21; v0.9: options A/B, NM diagram).
- Hardware proposal for electronics (artifact, private): https://claude.ai/artifact/81s3ZPuHznAvgXU9zWjaWb
  — source `radio/hw_proposal.html` (**v0.7 21-Oct: carrier rev A routed, DRC 0/0/0, gerbers ready, 3D renders
  (top/iso/HAT on the Pi/bottom), 5 review points for ET**; v0.6 19-Oct: the KiCad carrier (status table, renders, BoM-based parts ≈ €102, fab rules, asks to ET), SP4 14.5 mm, Ebyte flex antenna; v0.5.1 18-Oct: block diagram with the HAT boundary, microSD and GPIO numbers; v0.5: Raspberry Pi 3 (A+ suggested) + SP4 HAT, 5.1 V boost ≥ 2.5 A, MAX17048,
  BoM ~70–90 €, Pi options table**; v0.4.4 17-Oct: TX/RX role switch (Atenea Q8), U.FL secured for the drop test, Mac/Windows
  sticks; v0.4.3: Pico 2 + one E01-ML01SP4 + flex omni, radio LDO, breakout, BoM, low-battery countermeasures).
- **`hw/teamc-carrier-lab/` = carrier rev B for the UPC lab mill (23-Oct: PLACED + ROUTED on one copper layer, ERC 0,
  DRC 0/0/0, 10 wire links, gerbers + 1:1 PDFs in `fab/` + zip, BoM `hw/BOM_revB.csv` ≈ €139; outline 100 × 80 mm
  provisional until the box is measured; DRAFT for ET):** single-sided,
  hand-soldered modules (Pololu U3V70F5 boost, Pololu #5388 ideal diode, Adafruit MAX17048 #5580), AP2112K radio LDO,
  2×20 IDC ribbon to the Pi (not a HAT), the SP4 breakout plugs into a 1×8 socket, TP4056 USB-C charger off-board.
  `python3 hw/scripts/build_carrier_lab.py` = footprints (`teamc_lib/gen_lab.py`, `gen_modules.py` from
  `sheets/modules.py`, makers' CAD) + 4 sheets + ERC 0 + unplaced board with lab rules. Decisions/parts/lab rules:
  **`hw/REVB_LAB_PLAN.md`**; the loop prompt **`hw/REVB_LOOP_PROMPT.md`** (steps 2–6 done); what to buy (2 boxes + 1 spare, stock 23-Oct): **`hw/REVB_SHOPPING.md`**.
  Pipeline (all scripts, deterministic): `build_carrier_lab.py` → `place_carrier_lab.py` → `route_carrier_lab.py
  [--search]` (hand-coded power/SCK swap/left half + `linkroute.py`, a one-layer grid router whose second "layer" is
  straight wire links) → `finish_carrier_lab.py` (pour, FR10 rule areas, ground-island joins, links → W parts with
  `teamc:WireLink_L<len>mm` footprints, jumper pads, `links.json`) → `fab_carrier_lab.py`. Single-layer schematic
  changes and the link list: **`hw/DESIGN_NOTES.md` "Carrier rev B"**.
- **`hw/teamc-carrier-simple/` = carrier rev C ("simple", 24-Oct)**: THT + modules, one copper layer, 4 wire links,
  DRC 0/0/0. Pipeline `hw/scripts/layout_carrier_simple.py` (build → place → route → finish → fab, all `*_simple.py`);
  build guide `hw/REVC_GUIDE.md`, shopping `hw/REVC_SHOPPING.md`, BoM `hw/BOM_revC.csv`, decisions `CONCEPT.md`.
- `hw/` — carrier PCB work. `hw/KICAD_SESSION_PROMPT.md` is the prompt for the KiCad session (**v2 19-Oct: a lead
  agent with ~8 subagents**: research of power / Pi + SP4 footprint / UI parts with verified symbols and footprints,
  SP4 breakout first, one owner per schematic sheet, adversarial datasheet review, 3 checkpoints with Santiago).
  Tools checked 19-Oct: KiCad 10.0, `pcbnew` Python 10.0.6, `RaspberryPi-HAT` template; the KiCad MCP edits
  schematics, searches/downloads registry parts and runs ERC/DRC, but cannot place or route (use pcbnew scripts).
  **Built 19-Oct (DRAFT – for ET review), all in `hw/DESIGN_NOTES.md`:** `hw/sp4-breakout/` (single-sided, ERC/DRC 0,
  gerbers + 1:1 copper PDFs in `fab/` — ready for the lab); `hw/teamc-carrier/` (Pi 3 A+ HAT: 4 generated sheets
  power/pi_header/radio/ui, ERC 0; placed in functional clusters; **fully routed 21-Oct: DRC 0 violations / 0
  unconnected / 0 parity, gerbers + drill + CPL in `fab/` and `teamc-carrier_gerbers.zip`, 3D renders incl. HAT on the
  Pi** (rev A for ET review); **designed for a JLCPCB-class fab: 0.2 mm clearance**, 0.25 mm signals);
  `hw/lib/teamc.*` (E01-ML01SP4 from the manual drawing with a no-tracks keep-out on both layers, MAX17048, 2×20
  socket with 1.5 mm pads; `teamc.3dshapes/` VRML models: SP4, MAX17048, JST-VH, simplified Pi 3 A+);
  `hw/BOM.csv` (≈ €102/device); `hw/scripts/` (schgen.py sheets from Python, netlist2pcb.py, build_breakout.py,
  build_carrier.py, place_carrier.py, route_carrier.py + gridroute.py A* router, **autoroute_carrier.py (Freerouting
  2.5 via DSN/SES; needs a portable Java 25 + the jar, not in the repo), finish_carrier.py, silk_carrier.py,
  fab_carrier.py, render_board.py + fetch_3d.py** (stock 3D models into the ignored `hw/.3dmodels/`), build_bom.py).
  The `.kicad_sch` files are generated: edit `hw/teamc-carrier/sheets/*.py`, then `python3 hw/scripts/build_carrier.py`.
- **`mtp_transciever/` (27-Nov, git-ignored): Adrián's (ddries) transceiver repo = the team's Python code**, cloned here
  (https://github.com/ddries/mtp_transciever). **Our work is on branch `modes`** (pushed 27-Nov; Santiago has write
  access; `master` untouched): `main.py --mode qm|sri|mrm|nm [--role tx|rx] [--usb P] [--out NAME]`, `configs/<mode>.json`,
  `mtp/` (hardware, usb, codec, p2p, modes/qm|sri|mrm, modes/nm = Sofia's NMP-1), `tools/teamc-stick`, 59 tests
  (`python -m unittest discover -s tests -t .`). Both Pis run `modes` tracking `origin/modes`; each box's
  `config.json` = its usual role (C1 tx, C2 rx). Own git history: commit and push inside that folder, never from this repo.
  **3-Dec: `modes` @ 830f214** (on GitHub, both Pis): SRI back to 250 kbps (0889891; all p2p modes ch 74 / 250 kbps / PA
  min); **`panel.py`** = offline launcher (GO/STOP GPIO 17 starts/stops `main.py --mode --role` like Ctrl+C, ON-OFF-ON
  mode switch GPIO 23 NM / 16 MRM / centre SRI, role from config.json or `--role-switch` GPIO 27, LEDs GPIO 5 blink while
  running / GPIO 6 on = ready-OK, fast blink = failed; pull-ups via gpiozero, system python3; log `~/teamc-run.log`;
  `--check` = print presses only) + **systemd user service** `tools/teamc-panel.service` (`bash tools/install-panel.sh`,
  no sudo, lingering on; installed + enabled on both Pis, ready ~25 s after boot). **867bb45** (3-Dec, pushed): STOP of a
  running QM/SRI/MRM = "stopped by STOP", status LED **slow** blink (fast blink = real failure; main.py prints a
  KeyboardInterrupt traceback there, harmless). 66 tests (7 panel tests run on a Pi with the system python3 + gpiozero
  mock pins). **Per-box override** `~/.config/systemd/user/teamc-panel.service.d/role-switch.conf` on **both** Pis =
  `panel.py --role-switch` (role from the toggle on GPIO 27, closed = TX; an unwired pin reads RX); undo = delete it +
  `systemctl --user daemon-reload && systemctl --user restart teamc-panel`.
  **9-Dec: `modes` @ 0227084** (GitHub, both Pis, laptop): **2fb9075 = NM header fixed to NMP-1** (10-byte stream
  header LEN | CRC-32 | HCRC, chunk 0 with a bad HCRC or LEN > 854 dropped, max file 854; the c77ce69 import sent 6
  bytes and could not talk to a spec node) and **0227084 = MRM on channel 68** (QM/SRI 74). 68 tests (7 Pi-only skipped).
  Same NM fix on **sofiavaleero/MTP-Protocol-NM `main` 5a87a27** (Santiago now has write access there; PR #1 merged).
  NMP-1 spec PDF: `radio/NMP-1_Network_Mode_Protocol.pdf`. NM sends the largest `.txt` at the stick root (not
  subfolders) and **every complete node, the origin included, writes `output.txt` at STOP** (NMP-1 §7.8); an
  incomplete node writes nothing but the status LED still goes steady. NMP-1 has no end-to-end ack: only the sticks
  after STOP prove delivery.
- `.env.example` (22-Oct) — per-box access to the Pis (hostname, user, password, IP); copy to `.env` (git-ignored,
  Santiago's has the passwords). WiFi and the Raspberry Pi Connect token are set in Raspberry Pi Imager. How
  teammates connect, other WiFi, no network: `PI_ACCESS.md`. WiFi + Connect off before QM.
- `proto/` — PT protocol code (`src/`: link ARQ+resume, NM Trickle gossip + relay log `nm_log.c`, codec, USB stick
  I/O `usb_msc.c` over FatFs R0.15a in `third_party/fatfs/`) and the PC simulator (`sim/`, `--fhss BUSY` = the SRI/MRM
  hopping radio layer): `make -C proto test` (21 scenarios incl. T18 = NM spec test vector and T19 = Pi 3 reboot, + 116 usb_msc checks, ~2 s; `--reboot-down S` sets the
  downtime per reboot, 0.3 s Pico / 10–30 s Linux); `make usb-xcheck PYTHON=<venv
  python with pyfatfs + setuptools<81>` cross-checks FAT16/32 images. `port/pico/usb_msc_pico.c` = TinyUSB + PIO-USB
  skeleton, obsolete since the Pi 3 switch (18-Oct); the Linux port is still to write.
  See `proto/README.md`. **`proto/port/linux/` (18-Oct): `teamc-node`, the complete Pi 3 program** (setup from the
  stick → GO → SRI/MRM/NM → STOP → save, resume after reboot; radio layer with real hop acquisition = timing estimate +
  hop-0 beacon; SD store with two-slot CRC record; stick as raw block device; GPIO UI with 3-position mode switch 23/16;
  MAX17048; systemd notify/watchdog) + `mkstick` + `e2e.sh` (nodes over an emulated UDP radio, `make -C proto e2e`,
  ~3 min, 6 scenarios). Pi setup/install: `proto/port/linux/README.md`. `port/pico/` removed (git history).
- Protocol/firmware proposal for PT (artifact, private): https://claude.ai/artifact/6g1P41SGs1eGf9Jme8YsAK
  — source `radio/pt_proposal.html` (**v0.4 18-Oct: Linux on the Pi 3: HAL on spidev/libgpiod, threads, SD-card store,
  FatFs on the raw stick, PREEMPT_RT pitfall, T19**; v0.3.7 17-Oct: **Protocol specs section** = where each interface is defined, POLL,
  streaming codec, 107 kbps, sim results; v0.3.6: NM diagrams, relay log, usb_msc, option B).
- **NM Interop Spec** (artifact, private — Santiago shares it with the other teams): https://claude.ai/artifact/CeoNGSUz67ifecwzzkmgLS
  — source `radio/nm_spec.html`, built from `radio/NM_SPEC.md` (keep both in sync; v1.0 draft 16/17-Oct).
- **Pi 3 switch page** (artifact, private — for the whole team): https://claude.ai/artifact/Q5EZxmB1HhcbiQhs2menMw
  — source `radio/pi3_impact.html` (v0.1 18-Oct: what a Raspberry Pi 3 instead of the Pico 2 changes; styles copied from
  `hw_proposal.html`). Assumes the WiFi/BT chip is disabled or desoldered (Atenea Q22).
- **Carrier rev A page** (artifact, private — for ET / the whole team): https://claude.ai/artifact/NeS65Jp2GF4pEAVRZ6z5ER
  — source `radio/carrier_breakdown.html` (21-Oct: full hardware breakdown of one box and the carrier, power chain,
  pin map, net classes, cost, the routing decisions of 21-Oct, 5 review points; renders as page files; styles from
  `hw_proposal.html`). Keep in sync with `hw/DESIGN_NOTES.md`.
- PDF/HTML exports of the pages: `briefs/` (PDF) and the Windows folder (HTML + PDF + workbooks), light theme, headless
  Chromium from `~/.cache/ms-playwright/chromium-1243/chrome-linux64/chrome`, mermaid@11.4.1 from jsDelivr; the export
  script is `tools/export_page.py <page.html> <out-dir> "<name>" [img.png=path ...]` (wraps the page in a doctype with
  `data-theme="light"`, renders mermaid, inlines images). No poppler here: check PDFs with pypdf text.

## Working rules

- Conventions in the model: gains in dBi, losses as **negative** dB, powers in dBm.
- LibreOffice is not installed. `openpyxl` is not installed system-wide, so build the workbook from a
  scratch venv (`python3 -m venv <scratch>/venv && <scratch>/venv/bin/pip install openpyxl
  formulas`), then recalculate it with `formulas` and compare against `linkbudget.py`. Scratch
  venvs under /tmp disappear, so recreate it when needed.
- After changing scenarios: also extend `RX_BW_KHZ` / `NF_DB` in `build_workbook.py` (one
  entry per scenario) and add any new carrier frequency to its `REG` table.
- Before ending a session: `make -C archive/radio/fw test` and `make -C archive/proto test` must pass (archived since
  3-Dec, still in CI), `python3 radio/phy_config.py` must report all checks OK, and if the transceiver changed, its 65
  tests (`python -m unittest discover -s tests -t .` in `mtp_transciever/`).
- The Sept-18 `mtp-f26.zip` "advisory kit" in Downloads is **not** team work (assumes
  "Team X", wrong dates, pre-picked RFM69/nRF24/Black Pill). Use its analysis as input only;
  never present its choices as team decisions.
- Treat anything not in the Project Definition or confirmed by Santiago as a proposal.
- Git repo: https://github.com/SantiBarrios2002/mtp-f26-teamc (public, created 9-Oct-26). Early commits
  may go straight to main (Santiago, 9-Oct); never force-push. **Keep one branch, `main`** (Santiago, 16-Oct): a
  session that works in a worktree branch fast-forwards `main` to it at the end and deletes the branch.
  Original course material and downloaded reference files in `docs/` are git-ignored;
  the team's own Task 11 report and reproducible validation are tracked. Put PDF exports of the pages in `briefs/` too.

## Status (keep current)

- **12-Dec-26: a box (assumed C2, not confirmed) died after the drop test: its SD card is dead.** Pi shows only
  the red power LED (no green ACT), box status LED never lit. Plugged into the laptop, the Pi enumerated as
  **"BCM2710 Boot" (USB 0a5c:2764)** = its boot ROM fell back to USB boot because it could not read the SD card →
  SoC + power OK. Card reseated: same. Card in the laptop's built-in reader (BayHub): **not detected at all**; a
  known-good card in the same reader appeared at once → the card is broken (drop), not the reader. Fix: new microSD,
  flash Pi OS like C1 (hostname/user `mtp-team-c2`, SPI/I2C/BT off/UART/isolcpus, `PI_ACCESS.md`), clone `modes`,
  `teamc-stick` + panel service + `--role-switch` override. WiFi is off on both boxes since the competition.

- **11-Dec-26 (midday): MRM on PA low (Santiago), `modes` 26da5e3.** `configs/mrm.json` + `mtp/modes/mrm.py`:
  `pa_level` low (chip −12 dBm, +6 dB); QM/SRI/NM stay on PA min. SP4 PA gain never measured (T0) → ≈ 10.5–15.5 dBm
  e.i.r.p. by the 20–25 dB estimate, at or over the UN-85 b) 10 mW cap (said to Santiago; his call). Not tested on air
  on PA low. **Deployed on both** (C2 first, C1 once it rejoined the hotspot at 10.154.24.69): pulled, 80 tests OK,
  panel active, `config.json` = role only (C1 tx, C2 rx). WiFi still on on both. Laptop copy at 26da5e3.

- **11-Dec-26 (13:27): WiFi OFF on both boxes** (`sudo nmcli radio wifi off`, persists; back on only via serial/keyboard). Just before, 1 min after boot, idle with the panel running: **C1 VCELL 3.856 V (SOC 63 %), C2 3.774 V (SOC 52 %)**, throttled=0x0. RI=1 (gauge reset at boot), so the SOC % is a quick-start estimate: trust VCELL.

- **11-Dec-26 (morning, competition day): received file named the course way, `modes` dd75e89 deployed.** Carles's
  email: round file `MTP-F26-<Comp>-<Team>-TX.txt` (NM: `MTP-F26-NM-TX.txt`), hand back the same name with TX → RX.
  Receiver now writes `MTP-F26-<MODE>-C-RX.txt` / `MTP-F26-NM-RX.txt` (or the stick's round `…-TX.txt` → `-RX`;
  `--out` still overrides); TX skips old `-RX.txt`. Pushed to GitHub, pulled on both Pis, 80 tests OK, panel restarted;
  real SRI C1 → C2 saved `MTP-F26-SRI-C-RX.txt` MD5-identical. `test_files/run_test.sh` NM block still looks for
  `output.txt` (battery only). Laptop copy pulled; viewer stopped (boxes off to charge). Order today: SRI, NM, drop test, MRM.

- **10-Dec-26 (close): both boxes prepared for 11-Dec, WiFi still ON.** To do before the rounds: WiFi off on both
  (`ssh -t <box> 'sudo nmcli radio wifi off'`, needs the password; Santiago), clean C1's stick (it was not plugged in),
  charge both cells (C1 3.67 V, C2 3.72 V). Board viewer must stay closed during runs (it lists /mnt/usb).

- **10-Dec-26 (night): block B at distance → keep 250k for SRI and MRM.** Offline gated schedule (C1 RX at 75 m, then
  260 m; PA min, `test_files/results/20261210-180832_*`): every completed run byte-identical. Real transfer times
  (RX first packet → TX last ACK): **SRI 75 m: 250k 3.0–4.1 ms/pkt (1 MB English 39 s, 2 MB 85 s); 1m 4.8–9.0 ms/pkt
  (1 MB 118 s); 2m 2.7–6.2 ms/pkt (1 MB 82 s)** → at 75 m 1m/2m are SLOWER than 250k for real files (retries).
  **MRM 260 m at 250k: 4.6–5.5 ms/pkt (2.2–2.5× desk): 1 MB 72 s, 2 MB 122 s, pretest-size (1 407 pkts) ≈ 7 s.**
  NM 9/9 on a clean channel. Margin check, not yet done: attenuate-to-failure at 260 m (planning case +0.9 dB).

- **10-Dec-26 (evening): STOP fix DEPLOYED, desk battery passed.** `modes` **052b31d** pushed to GitHub and pulled on
  both Pis (75 tests + 7 panel tests OK on each, `teamc-panel` restarted, ready; both role toggles read TX). Branch
  `stop-saves-partial` + its worktree deleted. Desk battery (boxes close, PA min; `test_files/results/`): **53 runs,
  every QM/SRI/MRM transfer byte-identical** (all 17 file types, both directions, 250k/1m/2m, QM, the course pretest
  file in every mode/rate); **STOP mid-file → exact prefix in all 5 runs** (pretest at 2 s: 827 912 / 1 198 764 B);
  NM block: the saved copies on the sticks were all right, but the runner flagged 3 DIFFs; reruns with the md5
  logged showed the C2 relay ending with **our earlier 500 B file** instead of the 854/855 B one. **C2 alone as a
  relay (C1 off air) still completed that 500 B file in < 20 s → a FOREIGN NMP-1 node on ch 79 (another team's box
  nearby) learned our file and keeps gossiping it**; NMP-1 has no file ID, so a fresh node adopts whatever complete
  stream it hears first. Our NM code/radios are fine (close() = CE low + power down + flush). NM tests are not
  valid while that node runs; at the competition all nodes start together, but a box left running from practice
  would poison the round. 855 B: NM truncates to 854 (warns), not refused. Desk ms/packet: 250k 2.15, 1m 0.85,
  2m 0.70 (0.65–0.88). **Open:** block B at distance (SRI 70 m, MRM 260 m); NM retest away from other teams.

- **10-Dec-26 (eve of the competition): rules re-read in full; fix for STOP ready, not deployed.** Found in `modes`
  0227084: a QM/SRI/MRM receiver that hears STOP before the last packet hands in **nothing** (rules count the first
  continuous range of correct lines), and both sides quit after 30/35 s without a packet (an "attack" > 35 s = no
  file). Fix on **local branch `stop-saves-partial` 052b31d** in `mtp_transciever/` (worktree
  `mtp_transciever/.claude/worktrees/stop-saves-partial`; not pushed): STOP/give-up saves the decodable prefix,
  timeouts 150/160 s, SIGINT/SIGTERM always reach it, TX skips an old `output.txt`; 75 tests (7 Pi-only skipped),
  new ones fail on the old code. **Santiago (10-Dec): fold it into `modes`, one push + deploy when the Pis are on →
  laptop `modes` fast-forwarded to 052b31d (ahead 1 of origin, NOT pushed; 75 tests OK).** Deploy: push `modes`,
  `git pull --ff-only` on both Pis, restart `teamc-panel`, then `test_files/run_test.sh push` + blocks S and P.
  Competition-day checklist given in the chat (10-Dec log). Project Definition goal names QM/SRI/NM/MRM, not cost.

- **9-Dec-26: NM fixed to the NMP-1 spec, MRM on channel 68, all modes pass on the desk via the panels.** Both boxes back
  (C1 now has buttons again; both on a phone hotspot 10.154.24.x: C1 .69, C2 .209 — `.env` still has old IPs). `modes`
  0227084 on both Pis. Panel switch map checked on C2: role closed = TX (GPIO 27), mode lever one side NM (GPIO 23),
  centre SRI, other side MRM (GPIO 16). Desk results: **NM** 429 B C1 → C2 by hand and with the buttons, byte-identical;
  **MRM ch 68** 1 MB English 21.2 s (~108 kbps payload, no retries), 1.2 MB pretest file (zlib 30×, 39 kB) 2.96 / 3.42 s on
  air, RX saved 4–9 s after the first packet (stick write dominates). Rate/power advice: power stays at PA min (10 mW
  fixed-channel cap; 20 dBm needs hopping, not written); MRM stays 250 kbps (+3.4 dB nominal at 260 m); SRI at 1 Mbps
  only if a test at the real distance is clean every run. lzma 6 would cut the pretest file 1 407 → 495 packets (team
  call, header change). C1 `~/stick-backup-2026-12-09/source.txt` = the 1 MB English file from its stick's trash.
  **Open:** distance tests (SRI distance at 250k vs 1M; MRM 260 m); C1 red LED (3-Dec); `.env` IPs; tell the other
  teams about the NMP-1 HCRC fix (link: github.com/sofiavaleero/MTP-Protocol-NM).

- **3-Dec-26: the team runs the Python transceiver only; boxes work offline via `panel.py`.** Santiago dropped our C
  software (teamc-node, C driver) → `archive/`, with rev A/B. Both radios pass a per-wire test (C1 MISO fixed, C2 IRQ wire
  link fitted); on the desk: QM both ways, SRI, MRM, NM byte-identical; via the panel (mock presses, real radios) SRI 1 MB
  in 21 s + NM with STOP byte-identical; panel service autostarts (~25 s after boot). `modes` @ **867bb45** on GitHub + both
  Pis + laptop. **Real buttons (evening):** panel parts on a protoboard, first on C1, then **moved to C2 (C1 is
  buttonless now; start C1 over SSH)**. GO from a real button: C1→C2 and C2→C1 SRI 35 kB in 0.9 s, MD5-identical; GO
  without a receiver → 31 s → "Receiver did not answer" (fast blink); role toggles work on both (role-switch override).
  **Offline tests (19:2x):** C2 from a cold power-on, GO only, SRI 1 MB → C1 `test_sri.txt`, 3 runs, 23–26 s each,
  **bit-for-bit identical** (`cmp` + SHA-256 5e4585a9…). **Open:** **C1 red LED fault** (C2's red LED works, so it is C1's
  carrier): J14 pin 2 reads 1.8 V with the LED cable unplugged (should be 3.3 V; pin 1 ≈ 0 V, so not a pin1–pin2 short).
  Best guess: a cold/cracked joint on Pi pin 31 → J1-31 → R61 → J14-2 (MΩ joint + the meter's 10 MΩ ≈ 1.8 V). Box off:
  Pi pin 31 ↔ J14 pin 2 should be ≈ 330 Ω (green reference: pin 29 ↔ J14-1), then split (ribbon / J1-31 / R61 / J14-2),
  press on the joints while measuring; J14-2 ↔ GND must be high; swap the LED wires at the plug as a no-meter check.
  Last C2 receive (19:48:38–19:49:00, 1 MB saved as `test_sri.txt`) is **unverified** (both boxes went off; sender
  unknown, presumably C1). **Cells low** (C1 3.35 V, C2 3.26 V under load at ~19:00: charge, box off);
  **fuel gauge:** C1 SJ2 OK (RI stayed 0 across a power-toggle off/on), SOC % still wrong until a rest start or a full
  charge (VCELL fine); C2 same check once its toggle is fitted. Distance tests (T4/T5); 1 MB stick test per mode.

- **27-Nov-26: both boxes talk over the SP4 breakouts; the team's Python transceiver runs every mode.** Breakouts on
  C1 + C2 (C1 had a CE–CSN solder short, fixed). Code = `ddries/mtp_transciever` branch **`modes`** (d89792a; laptop
  copy and both Pis on it): `main.py --mode qm|sri|mrm|nm`, one `configs/<mode>.json` each, box role in `config.json`
  (C1 tx, C2 rx), stick mounted/unmounted by `main.py` via `teamc-stick` (password-free on both), `--out NAME`.
  Profiles: QM/MRM ch 74, 250 kbps, PA min; **SRI ch 74, 2 Mbps**; NM = Sofia's NMP-1 (ch 79, 1 Mbps). Verified on
  the radios: 19/19 clean run (8 compression files, both directions, NM both ways, abort), 1 MB in 21 s (~107 kbps at
  250 kbps), NM relay OK; C2 runs over the CP2102 serial console with WiFi off. Not yet: distance tests, MRM hopping,
  GO/STOP button, PR to `master`. Details: session log 27-Nov.

- **24-Oct-26: carrier rev C ("simple") on `main`, ready to order and build** (`hw/teamc-carrier-simple/`, DRAFT): THT
  parts + Pololu U3V70F5 / #5388 / Adafruit #5580 modules, 18650 holder on the board, MCP1700 TO-92 radio LDO, 5×20 fuse
  + 1N5822, P4KE10A TVS per panel lead, Adafruit #4410 USB-C charger off-board. One copper layer, no vias, 4 wire
  links, **ERC 0/0, DRC 0/0/0**, 120 × 68 mm (provisional), **BoM €148.29/box**. Build/test guide
  **`hw/REVC_GUIDE.md`**, breakout + ribbon drawing `breakout_placement.png`, order **`hw/REVC_SHOPPING.md`** (DigiKey cart
  `order/digikey_cart.csv` + Kiwi + TME + nkon, ≈ €253 excl. for 3 boards). Rules learned: do not fit the breakout's
  J2 bench pins in the box (they hang over TP2/TP4); the ribbon may be unkeyed → marked wire on pin 1 at both ends +
  beep check. Rebuild after the box is measured: `python3 hw/scripts/layout_carrier_simple.py`.

- **23-Oct-26 (late): Santiago wants a SIMPLER carrier → rev C.** Rev B works on paper but is too subtle for the team
  (ribbon-ground limits, SMD details, 10 links in a dense layout). Rev C = modules + THT parts, every part easy to buy
  in the EU with a footprint and a 3D model, all header GND pins on the carrier ground, bigger board / more wire links
  allowed, a plain-language build guide. Prompt for a new **Opus lead session with Haiku/Sonnet research subagents**
  and the KiCad MCP: **`hw/REVC_SIMPLE_PROMPT.md`** (3 checkpoints with Santiago; output in `hw/teamc-carrier-simple/`).
  Rev A, rev B and the SP4 breakout stay as they are.

- **23-Oct-26 (evening): carrier rev B placed and routed on ONE copper layer** (`hw/teamc-carrier-lab/`): ERC 0, DRC 0
  violations / 0 unconnected / 0 parity (all severities), tracks ≥ 0.5 mm, pads ≥ hole + 0.7, pour clearance 0.4,
  FR10 no-fill areas, **10 wire links** (insulated 22 AWG solid, 138 mm; J1's pin order forces the crossings), fab
  zip ready, BoM ≈ €139.
  Outline 100 × 80 mm **assumed** (box 15 × 15 × 7 cm outside, not measured). Schematic changes to make one layer work
  (all DRAFT, for ET): 1206 R/C; no UI pull-ups (ui.c uses the Pi's); 4 × SMF5.0A instead of the SP0504; R80 to
  3V3_RADIO, no R81 (HAL pull-up); no C71/TP10/TP2 (C12 = 10 µF); 3V3_PI from J1 pin 1 (pin 17 unused); FG_ALRT not
  routed (software polls); U6 header GND not connected (BAT_GND); LEDs return on J1 pin 25 (LED_RTN); J1 GND pins
  20/30/34/39 unused (Pi ground on 6/9/14). Details: `hw/DESIGN_NOTES.md`.
  **Review fixes (23-Oct, night):** J23 charger back on VBAT behind F1/Q1 (moved above C5); links insulated, not bare;
  ribbon grounds 20/25 cannot reach the pour (no legal wire link out of J1's inner pocket) → **SPI default 4 MHz**
  (`teamc-node --spi-hz`, HAL default; was 8 MHz) until T2 is clean over the ribbon.
- **23-Oct-26: the carrier goes to the UPC lab mill → rev B with hand-soldered modules (set up, loop pending).**
  Meeting with Prof. Chávez: lab rules = track > 0.3 (better > 0.5) mm, via hole ≥ 0.7 mm, **no plated holes**, no
  mask/silk (Chávez slides + Jiménez guide; memory `upc-lab-pcb-milling`); gerbers by email to Chávez, pick-up C5-114.
  Rev A cannot be milled (and TPS61022 / Si2333DDS are out of stock until Jan-27 / Dec-26); it stays as the
  external-fab option. Santiago's choices: modules only, TP4056 charger (charge with the box off), IDC ribbon to the Pi,
  breakout plugged in. **SP4 breakout updated for the lab (2.0 mm header pads, C1 no-pour) → ready to email.**
  Next: box inside dimensions, then `hw/REVB_LOOP_PROMPT.md`; order the modules soon (Botland lots 13–39 pcs).

- **22-Oct-26: both Pi 3 A+ (C1, C2) are up and configured** (Pi OS 13 trixie 64-bit; hostname = user
  `mtp-team-c1` / `mtp-team-c2`; SSH key login from Santiago's laptop). Pi setup step 1 done on both: SPI, I2C,
  Bluetooth off, `core_freq=250`, `isolcpus=3`, no desktop at boot, `enable_uart=1`. WiFi = Santiago's home network +
  team hotspot **`teamc-pi`** (tested on both); WiFi + Pi Connect stay on for development only. How to reach them:
  **`PI_ACCESS.md`**. Both under-voltage on laptop USB and on a phone charger → official 5.1 V ≥ 2.5 A supply before
  any radio/timing test. Not yet: repo clone + build on the Pis (the team does it, Santiago 22-Oct), `/data`
  partition, read-only root, SP4 wiring.

- **20-Oct-26, Guillem: file/Unicode layer integrated into `teamc-node`.** C ABI links the C++17 module into the C node. Setup caches and sender reads check length/CRC; complete reception checks stream CRC and complete zlib decoding before SD/USB export. Encoding reports and strict UTF-8 views remain on the SD card; ambiguous/invalid text still transfers unchanged. `--text-encoding` and `--text-bom-policy` select view policy. Partial STOP and the existing resume store remain in place. CI includes whole-node encoding cases plus the existing SRI/MRM/reboot/NM e2e suite; physical Pi/USB validation is still pending. Root/protocol/node READMEs now describe the integrated path, dependencies, commands, cache files and LaTeX reports.

- **20-Oct-26, Guillem: team-repository migration.** Write access is available. The encoding/file-stream work is incorporated into `SantiBarrios2002/mtp-f26-teamc`, retaining both its original commits and the team's newer hardware/export changes. Task 11's own report and validation are now versioned under `docs/task_11_unicode/`; external sources remain local. Continue work directly on this repository's `main`.

- **19-Oct-26, Guillem: encoding/file-stream test layer.** `proto/test_encoding_text/` adds equivalent Python and C++17 APIs for binary streams, checked file reconstruction, BOM/candidate inspection and separate UTF-8 decoding. Native host and interoperability tests pass; Linux CI and ARM cross-builds are included. It is standalone and does not change the radio or `teamc-node` runtime. Usage is in `proto/test_encoding_text/guide/main.pdf` with LaTeX source alongside. The local documentation is organised under `docs/course_material`, `docs/encoding_references` and `docs/task_11_unicode`; original course sources remain git-ignored.

**9-Oct-26: BAND SWITCH to 2.4 GHz.** All four teams (us + 3 others) chose 2.4 GHz for every mode;
868 MHz is dropped (kept in `radio/DECISIONS.md` as superseded history). Everything below is the 2.4 GHz baseline.

**16-Oct-26: 20 dBm e.i.r.p. is the SRI/MRM BASELINE (D-R6).** A professor said yes to 20 dBm (Santiago).
Under CNAF UN-85 a) a narrowband radio gets it only while hopping with the EN 300 328 sharing rules, so SRI/MRM run
as adaptive FHSS + LBT; NM stays at 10 mW on one channel (UN-85 b). **Confirmed: Atenea Q3 answered yes.**

**Radio — key results (17-Oct, `python3 radio/linkbudget.py`, workbook S21–S28, formulas = Python to 0 dB):**
- SRI/MRM: hopping at ≤ 20 dBm e.i.r.p. (S24–S26): **SRI 70 m +36.5 · MRM 260 m +13.9 dB** (+6.9 at 0.5 m; +8.4 at
  today's RF_PWR −12 until T0 shows the PA gain ≤ 21.5 dB and allows −6). **NM 100 m hop (−10 dB) +9.9 dB** at 10 mW.
- **Conservative planning case (17-Oct review: sens +3 dB, 0 dBi worst azimuth, −6 dB fade/body): MRM 20 dBm +0.9 dB
  (−4.6 at −12), NM −3.1 dB, SRI +23.5.** Antenna height, people away from the boxes and T4/T5 attenuation-to-failure
  decide. Repeat this caveat whenever margins come up.
- 10 mW fixed-channel fallback (S21–S22, also Quick Mode): SRI +26.0, MRM +3.4. If T0 measures only ~+2 dBm at
  −18, the 10 mW margins drop ~5 dB (hopping picks the highest legal step anyway).
- Non-adaptive FHSS would be capped at MU 10 % (10 % duty at 20 dBm, ~16 kbps): too slow → adaptive with LBT.
- Goodput (model counts the 4 B header and a 0.3 ms frame gap since 17-Oct): 107 kbps fixed, 96 kbps hopping with 10 %
  busy (> 67 needed raw, 22 at 3×). Sim: T2 27 s, T12 37.7 s, T13 68.6 s, T14 58.3 s, T14b 114.7 s (all pass).
- **SRI runs on `TEAM_250K`** (10 mW fixed, +26 dB, 107 kbps, no hop-sync dependency; 16-Oct review). 20 dBm is for MRM.
- **Every team uses 20 dBm (Santiago, 16-Oct) → every team hops; no fixed MRM plan.** Near-far at 10 m: 41.4 dB (+6 two-ray
  peak); hops ≤ 4 MHz apart collide (13 % of pairs at 10–20 m) → ~31 % lost ACKs at the sender (pessimistic) + ~7 % co-channel
  floor at any spacing → POLL frame. Sim T14 (5 % data / 30 % ACK loss): 58 s. **≥ 10 m between teams' boxes, 30 m between
  senders**; per-team hop order (ours stride 7).
- NM round is **5 min** (SRI/MRM 2 min); NM file is 0.5 kB. No duty-cycle limit anywhere in 2.4 GHz.
- Power: radio 3.3 V LDO straight from the 3.0–4.2 V cell is fine (dropout ≤ 0.1 V at 150 mA; below ~3.4 V it passes
  the cell through, ≥ 2.95 V at cutoff). Countermeasures in `HANDOFF_ET.md`: ideal diode → ADC3 battery sense,
  firmware thresholds (3.5 / 3.4 / 3.2 V), T0 at 3.6/3.3/3.0 V, buck-boost fallback. Not after the 5 V boost.

**Baseline (2.4 GHz):**
- D-R1b 2400–2483.5 MHz, **250 kbps GFSK in every mode**.
- D-R2c **Ebyte E01-ML01SP4** (genuine nRF24L01P + PA/LNA, SMD **14.5 × 18 mm** (19-Oct: the manual's drawing; 14.85
  was a copy-paste error), 8 castellations at 1.27 mm + 2 GND half-holes, IPEX), one per box
  (decided 13-Oct, Santiago with Marcos). RF_PWR −18 (+2..+7 dBm est.) for 10 mW; −12/−6 while hopping. Needs a
  breakout from the first bench test (QM module = final). Not the DP5, not the 2G4M27D (can't do 10 mW), never E01C-*.
- D-R5c **one flex omni per box, since 19-Oct the Ebyte TX2400-FPC-2509** (25 × 9 mm, "2 dBi", IPEX, came with the
  SP4s) in the SP4, vertical, high on a wall. Same antenna for SRI/MRM/NM and QM. Acceptance test TEST_PLAN T5b before
  QM; **Molex 146153-0100 (34.9 × 9 mm, 2.4–3.0 dBi) = fallback, bought only if the Ebyte flex fails.**
- **D-R6 MRM: `TEAM_FHSS`** — 37 hops, even RF_CH 4–78 without 26 (BLE advertising 2/26/80 left out), stride 7, 30 ms
  slots, RPD as the CCA (170 µs), COT 50 ms + 2.5 ms idle, power cap per profile in the driver. **NM: `NM_COMMON`**
  (RF_CH 77 = 0x4D, 10 mW; `NM_SPEC.md`). **QM/bench/fallback: `TEAM_250K`** (RF_CH 74, 10 mW).
- D-R4: superseded for MRM (all teams hop at 20 dBm); fixed plan RF_CH 24/49/74/82 = 10 mW fallback (and option B).
- Software: **Raspberry Pi 3 with Linux (D-H1, 18-Oct)**, our C code as one program (radio thread SCHED_FIFO); protocol in `proto/` (SR-ARQ + resume + POLL, one deflate
  stream, Trickle NM gossip, usb_msc over FatFs); where each interface is defined: pt page "Protocol specs".

**20 dBm, two versions (rechecked 16-Oct, D-R6/D-R6b):** A = hopping (`TEAM_FHSS`, default, EN 300 328 compliant).
B = one fixed channel at 20 dBm with frame-based LBT (`TEAM_20DBM_FIXED`, COT 10 ms): same margins, no hop sync, but
EN 300 328 cl. 4.3.2.3 / the EU SRD decision cap non-hopping radios at 10 dBm/MHz → our 0.6 MHz signal is 5–10 dB
over; use B only on an explicit yes (Atenea Q11). CNAF in force: Orden TDF/732/2026 (BOE-A-2026-15661); its
consolidated text omits the UN notes, so the EU decision 2006/771/EC (as amended to 2022/180) is the reference.

**18-Oct-26: controller → Raspberry Pi 3 (team request; proposal page v0.1).** Working assumption (Santiago): the Pi 3 is
allowed with its WiFi/BT chip disabled in software or desoldered; the rule (p.6) bans "any chip implementing" WiFi/BT,
so Atenea Q22 asks. Radio unchanged (SP4, omni, margins, NM spec). Changes: always-on 5.1 V boost ≥ 2.5 A from the cell
(Pi ~1.7–2.2 W with the A+, 4–5 h on 3000 mAh), MAX17048 fuel gauge (no ADC on the Pi), radio LDO from the cell as before,
HAT-style carrier; Linux HAL (spidev buffer transfers, libgpiod, busy-wait delays, timerfd), PREEMPT_RT or wider ACK/TX_DS
timers, read-only root + data partition, boot ≤ 10 s target; goodput 107 → ~97 kbps if the frame gap grows to 0.5 ms;
sim T19: MRM with a 30 s reboot still 90.8 s. PIO-USB + stick boost obsolete. Cost ~70–90 €/box (was 40–55).

**Open decisions:**
- [ ] D-R3 NM common PHY + protocol: agree `NM_SPEC.md` v1.0 with the teams by 23-Oct; every team's chip in writing;
      interop test by 6-Nov (NM win gates the cost category)
- [ ] D-R6 go/no-go for MRM hopping on Fri 20-Nov (T17, T18, 260 m transfer); else TEAM_250K, or option B on a Q11 yes
- [ ] ET: micro — **2 × Raspberry Pi 3 A+ ordered 19-Oct** (WiFi/BT chip disabled or desoldered, Atenea Q22 before QM
      6-Nov) — the pin map (Pi proposal on the Pi 3 page); microSD = SanDisk Ultra 32 GB A1 (Santiago 19-Oct; the
      cards in use on 22-Oct are 16 GB); **both Pis delivered and configured 22-Oct**; bench 5.1 V supply still to get

**19-Oct-26: KiCad session (hw/).** SP4 breakout ready for the lab; carrier HAT drafted (schematic + placement +
power/SPI routing) for ET. Choices approved by Santiago: panel-mount controls on JST-XH leads (power toggle drives a
P-FET), TPS61022 boost. Review-driven changes: Si2333DDS for Q1/Q2, BCM857BS, 5 A fuse at the cell, Q2 soft start,
TPS61022 MODE → VIN (forced PWM, layout), header pin 1 unused (3V3 from pin 17), radio pull-ups to 3V3_PI. Rule:
**HAT on → never plug the Pi's micro-USB** (the A+ has no reverse blocking; silkscreen). Evening (routing pass):
SP4 keep-out on both layers, SW1/J21/D1 removed (bench button → J10; 2nd cell paralleled in the harness; VBUS ESD on
U12's spare channel), carrier rules → JLCPCB-class 0.2 mm (the board does not route at the lab-safe 0.3 mm).

**21-Oct-26: carrier rev A routed.** DRC 0 violations / 0 unconnected / 0 parity (all severities); gerbers, drill,
JLCPCB CPL, assembly PDF in `hw/teamc-carrier/fab/` + `teamc-carrier_gerbers.zip`; 3D renders. Freerouting for the
signal nets, a scripted finishing pass for the boxed-in pins (U5/U6 GND pins tied to their EPs, L2 turned 90°, C15
180°, a 3V3_RADIO via moved; all DNP-side except the EP ties and the FG_ALRT escape). Net classes fixed (a `/power/*`
pattern had put gate/LED nets at 1 mm). ET reviews 5 points in DESIGN_NOTES, then orders.

**Next up (17-Oct, roughly in order):**
- [x] **Ordered 19-Oct (Santiago): 2 × Pi 3 A+, 4 × E01-ML01SP4 from ebyteiot.com** (2 + TX2400-FPC-2509 = box
      antennas, 2 + TX2400-JKS-IPX20 = bench pigtails/reference rods). 2 boxes + 2 spare SP4s (the rod-kit ones); no spare flex antenna (Molex if one breaks). microSD: SanDisk Ultra 32 GB A1 twin
      pack (2 packs suggested: boxes, flashed spare, dev). Still to get: bench 5.1 V supply, SMA pads 1/2/3/6/10 dB (or the lab's step attenuator); Molex only if T5b fails. Log the delivery dates.
- [ ] Name owners: SP4 breakout, Pi 3 HAT, Linux port (HAL, timers, store, USB) + hop sync, NM inter-team talks (PT),
      sustainability report, BoM + invoices, mechanics/drop test (secure the U.FL plug)
- [ ] Santiago: share the NM Interop Spec page (artifact Share menu) with the other teams; brief v0.10 / hw v0.4.4 /
      pt v0.3.7 with Team C (pt → Ibrahim, Guillem, Sofia)
- [ ] By 20-Oct: Marcos posts `ATENEA_QUESTIONS.md` Q1, Q4–Q9, Q11–Q22 (Q22 = Pi 3 wireless chip; Q2, Q10 not needed; Q3 answered yes —
      archive the written answer)
- [ ] By 23-Oct inter-team meeting: each team's chip; NM spec agreed; everyone hops with LBT at ≤ 20 dBm in its own
      order, ≥ 10 m between boxes (30 m between senders); interop date 6-Nov
- [ ] QM deliverables (PD, plan, action item list, provisional BoM) + Atenea petition before 17:00 the day before;
      check the Project Definition lists QM, SRI, MRM, NM and cost (rules p.3)
- [ ] Andrian: campus 2.4 GHz survey (T14): WiFi load per hop channel and on the NM channel 77
- [ ] ET/lab: make the SP4 breakout (`hw/sp4-breakout/fab/`, single-sided; measure one SP4 = 14.5 mm first);
      Santiago: measure the IKEA 365+ inside dimensions
- [ ] Email `hw/sp4-breakout/sp4-breakout_gerbers.zip` to juan.antonio.chavez@upc.edu (lab mill)
- [ ] Carrier rev C (simple): **order** — DigiKey cart `hw/teamc-carrier-simple/order/digikey_cart.csv` (upload in
      BOM Manager; includes the Adafruit #4410 charger), Kiwi (fuel gauge, ribbon, M2.5 kit), TME (switches), nkon
      (cells) per `hw/REVC_SHOPPING.md` "How to order" (≈ €253 excl. for 3 boards); before paying: the cell fit in
      the holder (69.1 mm Keeppower; buy one first) and nkon shipping to Spain (BoM €148.29/box); box
      inside dimensions → edit W/H in `place_carrier_simple.py`, re-run `layout_carrier_simple.py`; email
      `hw/teamc-carrier-simple/teamc-carrier-simple_gerbers.zip` to Chávez; first build with the guide's tests
- [ ] Carrier rev B (lab): **routed 23-Oct (provisional outline)**. Santiago: box inside dimensions → re-run
      place/route/finish/fab (see `hw/DESIGN_NOTES.md`); ET reviews the single-layer schematic changes and the 10 wire
      links → email `hw/teamc-carrier-lab/teamc-carrier-lab_gerbers.zip` to Chávez; order U3V70F5, #5388, MAX17048
      #5580, TP4056 USB-C, AP2112K, DMP2035U, 0466005 fuse, IDC box header + 40-way F-F ribbon, 1×8 socket, 1206 R/C,
      SMF5V0A x6 per box (`hw/REVB_SHOPPING.md`)
- [ ] (Fallback only) carrier rev A at a JLCPCB-class fab: TPS61022 has no stock until Jan-27 (re-footprint to
      TPS61033/TPS61023), Si2333DDS → DMP2035U-7, 22 µF → CL31A226KAHNNNE
- [ ] Bench, once modules arrive: T0 at all four RF_PWR steps and at 3.6/3.3/3.0 V (pigtail, ≥ 30 dB pad), then T2;
      T13 lab booking with T17 (RPD trip level) + T18 (hop pattern) — gates for TEAM_FHSS outdoors
- [ ] Field: T4/T5 attenuate to failure (planning case MRM +0.9, NM −3.1 dB); antenna as high as the box allows
- [ ] Pi 3 software: **written and e2e-tested 18-Oct** (`proto/port/linux/teamc-node`); Pis configured 22-Oct
      (`PI_ACCESS.md`); team: clone + `make -C radio/fw linux` + `make -C proto linux` on a Pi; then `nrf24_probe init`,
      `timing --rt 3`, T0/T2, then two boxes; tune RADIO_GUARD_US + link timers from measurements. Was:
      SD-card store with fdatasync, `usbm_disk_t` on the raw stick, read-only root, boot ≤ 10 s; hop clock + acquisition
      (only in the simulator so far); measure frame gap/turnaround (T2)
- [ ] Simulator: MRM scenario with the 4 teams' boxes modelled explicitly (today a loss rate, T14)
- [ ] **ON HOLD (9-Oct):** CST MCP (patches dropped 13-Oct; still useful to model the omni in the box). Santiago is
      asking the radio teacher which CST version the team may install on laptops. Then: review the code of
      `teslawei/mcp-cst-studio` (live on Windows, or offline VBA from WSL) or `woson-L` CST-MCP (CST 2026 Python API)
      before installing; `mcp-openems` as a free cross-check. Nothing installed yet.

## Session log

Newest first. One entry per session: what was done, what was decided (and by whom),
what's pending.

### 2026-12-16 — sustainability report draft
- Santiago writes the Sustainability Report. Sources: rules Annex I, Eva Vidal's slides (`docs/Sustainability reporting  MTP.pdf`,
  git-ignored), Drive (final BoM, invoices, action item list; the Drive connector cannot edit the team's files). Sofia's Drive doc
  had only the Annex I questions. Draft: ~52 kg CO2e (laptops 24.3, two boxes 20.6, air freight 6.9, running 0.1; travel not
  in), €146.02/box final vs €148.29 estimate, €396 spent incl. VAT + shipping.
- Assumptions to replace: 150 h/person, 9 people, €20/h, 50 h per box, 0.4 kg per air parcel; box power 2.4 W never measured.
- 17-Dec: 3 slides for the team deck (footprint, suppliers, keep/change), separate file because Guillem edits the deck on Drive.
  New hours → change both scripts. Santiago uploaded both files to Drive `MTP/Sustainability/`.
- 17-Dec (Santiago): **no decimals in the estimates** (all assumptions) → inputs are whole numbers now: about 50 kg CO2e (laptops 24,
  two boxes 22, air freight 7, running < 1; replaces the 52 kg above); report Table 5 = every input, published or assumption;
  slide notes = a script to read (~3 min) + likely questions.
- 17-Dec, report finished with Santiago's answers: keep 150 h (ECTS) and ~50 h per box; travel not calculated; AI = Claude and Codex
  for coding and tools; box power never measured; solder type unknown (the report says so); one box stays with the professors, the Pi
  of the other is reused; lesson = management tools help, competence and skills matter more. Report and slides have no gaps left.

### 2026-12-12 — dead box after the drop test: SD card broken
- Santiago: the day after the competition one box (he thinks C2) shows only the Pi's red LED; plugged into the PC.
- Windows saw the Pi as `BCM2710 Boot` (WinUSB driver "Raspberry Pi USB Boot" already installed; usbipd-win present,
  no rpiboot.exe on C:). Reseat + reboot: no change. Card in the built-in reader: no disk; Santiago's homelab card in
  the same reader: detected (32 GB SDHC, not opened) → the C2 card is dead. Nothing was written to any card or the Pi.
- Santiago: push the note and leave the repo clean for writing the presentations. README: new "Where things live:
  three repositories" table (this repo = analysis/hardware/tests/tools/reports; `ddries/mtp_transciever` `modes`
  @ 26da5e3 = the code that ran on 11-Dec, `master` is the early version; `sofiavaleero/MTP-Protocol-NM` `main`
  @ 5a87a27 = NMP-1, copied into `mtp/modes/nm/`), Software section brought to 26da5e3 + the 10-Dec test results,
  MRM PA low noted, `test_files/` in the map. Local: merged worktrees/branches removed, empty `quick_mode/` and two
  Windows download markers deleted, local `main` fast-forwarded.
- **Start next session with:** presentation 18-Dec (README = the map of the three repos); new card for the dead box.

### 2026-12-11 — TX power vs CNAF (competition day, question only)
- Santiago: can we transmit with more power? Reread CNAF 2017 UN-85 in the BOE consolidated text (Orden ETU/1033/2017,
  last change 24-Dec-2021): a) wideband/RLAN 100 mW e.i.r.p., density 100 mW/100 kHz FHSS or 10 mW/MHz other
  modulation, access + mitigation per EN 300 328; b) generic SRD 10 mW e.i.r.p. (EN 300 440). Same as D-R6 / phy_config.
- Answer: on a fixed channel the cap is 10 dBm e.i.r.p. either way (our 250 kbps GFSK is < 1 MHz wide). PA min =
  chip -18 dBm -> ~ +2...+7 dBm conducted -> ~ 4.5-9.5 dBm e.i.r.p. (PA gain still an estimate: T0 never run). The next
  step (PA low, -12) gives ~ 10.5-15.5 dBm: over the cap for any PA gain above ~19 dB, and the SP4 reaches +20 dBm
  from 0 dBm in -> PA min stays the highest legal fixed-channel step. +10 dB only with hopping (UN-85 a, Atenea Q3
  yes); the Python transceiver does not hop -> not for today (MRM 260 m already 5/5 at PA min, pretest-size ~ 7 s).
  Nothing changed. ANNEX line: RF_PWR -18 dBm, ~ +2...+7 dBm conducted (estimate), <= 10 dBm e.i.r.p., UN-85 b).
- Then Santiago: why 10 dBm if MRM sends only 2 min? → UN-85 is a cap at every instant (no duty-cycle trade in
  2.4 GHz; that exists at 868 MHz, UN-39 500 mW at <= 10 % duty per hour). Santiago: put MRM on PA low anyway
  (SP4 gain unmeasured) → `modes` 26da5e3, C2 deployed, C1 pending (see Status). ANNEX: MRM RF_PWR -12 dBm.

### 2026-12-11 — battery check + WiFi off (competition day)
- Santiago: check the battery % and disable the WiFi. Both boxes on the hotspot (C1 .69, C2 .209). Gauge numbers in Status;
  WiFi off via sudo with the `.env` password (piped to `sudo -S` only); both dropped off the network as expected.

### 2026-12-10 — boardview restarted; test battery files + runner
- Viewer started for C1 .69 / C2 .209 (both unreachable: "No route to host", laptop on the hotspot as .42).
- Santiago: files in `test_files/` for every mode at different rates + reminder of the stats tool. Built the
  generator, plan, `run_test.sh`, Pi helpers (see Layout). Smoke-tested on two fake boxes (stub ssh/sudo/teamc-stick
  + a fake main.py over a shared file): push, SRI MD5_OK, NM output.txt on both, 855 B refused, plan block Q. **Not
  yet run on the real Pis.** 1m/2m per-packet times in `files.csv` are guesses (1.04 / 0.90 ms) until block B/R.
- Santiago: check the transceiver branch **`stop-saves-partial`** too (052b31d on origin/modes 0227084, made today
  by another session, local only, worktree `mtp_transciever/.claude/worktrees/stop-saves-partial`, clean). It: RX
  saves the decodable zlib prefix on STOP/SIGTERM or give-up (exit 0, "PARTIAL" in the log); TX STOP logs n of N
  packets, no traceback; SEND/RECEIVE timeouts 30/35 → 150/160 s; usb.py skips an old output.txt. 75 tests OK
  (7 Pi-only skipped; modes 68). Reviewed: correct; notes: a partial save lights the status LED steady like a
  full one (only the log tells); TX with no receiver now fails after 150 s (was 31 s); a second STOP/SIGTERM
  during the save can interrupt it (temp + rename, so no corrupt file). Battery: block P + `stop=S` (pass =
  exact prefix), RX STOP fallback 60 s after the sender (the 160 s receiver would block the next run).
- Santiago added the course's pretest file `test_files/MTP-F26-SRIPRE-C-TX.txt` (UTF-16 LE, 10 000 lines, md5
  8437f29a…, 1 407 packets): root `.txt` = course files, git-ignored, pushed by `run_test.sh push` with MD5s
  (EXTRA.md5); block S runs it in every mode/rate (+ C1→C2, + stop=2). Plan now 83 runs ~60 min.
- Checks: fw 318, proto all + 116 usb, phy_config all OK.
- Santiago: fold stop-saves-partial into `modes` → ff 052b31d; later "raspis are on, deploy and eliminate the
  redundant branch" → pushed `modes`, pulled on both Pis (tests OK, panel restarted), branch + worktree deleted.
  Then "run all that we can do here closeby": blocks S P A R D Q N (53 runs) — all p2p MD5_OK, P all PARTIAL_OK,
  NM: 3 DIFFs flagged; stick read itself stable (8/8 repeated reads); runner now logs + re-reads the md5; reruns
  showed C2 relay ending with our old 500 B file, and C2 alone (C1 off air) still got it → foreign NMP-1 node on
  ch 79 gossiping our file (see Status). **Santiago confirmed: another team was running their NM in the next lab.**
  Lone-relay check repeated later: still on air (our 500 B file) → block N rerun waits until they stop.
  **Their stick (read on the laptop, nothing written): `network_20261210-173424.txt` = our nm_en_500B.txt byte for
  byte (md5 10d9a443…) → it was Team A's NMP-1 node, and it is an NM interop pass us → them.** Their
  `NETWORK_MODE_FILE.txt` (112 682 B, UTF-16, lines 9048–10000 of their "Equip A SRIPRE-1" file + a typed header) is
  their own stress file, not a course file; NMP-1 would send its first 854 B (rules' NM file = 0.5 kB). The board viewer lists /mnt/usb whenever it is mounted → "umount busy"
  races: close it during batteries (it is off on competition day anyway).
- NM retest (block N) once Team A switched off: lone-relay check clean, **9/9 OK on both nodes, first read**.
- Block B at distance with the new offline schedule (`test_files/sched.py` + `sched_run.py`, Santiago: "press to
  start the 75 m ones, then again for 260"): C1 = RX gated by GO per phase, C2 = TX retries until the RX answers.
  Desk dry run of the real boxes reported 0/3 saved (cause not found, Santiago chose to go on); the real run was
  fine: **SRI at 75 m 15/15 MD5_OK (250k/1m/2m), MRM at 260 m 5/5 MD5_OK at 250k**, then cancelled on request
  (1m/2m MRM skipped; run 21 cut after 8 s kept an exact 95 225 B prefix). Real times = RX first packet → TX "Sent".
- Scheme per mode (answered): run everything as deployed — QM/SRI ch 74, MRM ch 68, all 250k, PA min, zlib; NM
  NMP-1 (ch 79, 1 Mbps). Outdoor test files on the laptop: `C:\Users\santi\Desktop\TeamC_outdoor_tests\` (TEST_SRI =
  the course pretest file, TEST_MRM = en_1M, TEST_NM = nm_en_500B, CHECKSUMS.md5, HOW_TO.txt).
- **Competition prep (19:15 C2, 19:58 C1):** both on 052b31d, 75 tests OK, configs as above, `config.json` = role only,
  panel enabled with `--role-switch`; viewer probes killed, `~/test_files` removed, run log archived as
  `~/teamc-run-2026-12-10.log`. C2 stick: root already clean. **C1: no stick plugged in → not cleaned.** VCELL C2
  3.72 V, C1 3.67 V → charge. WiFi off: NetworkManager refuses it over SSH without sudo (needs the box password) →
  Santiago runs `ssh -t <box> 'sudo nmcli radio wifi off'` himself on 11-Dec (persists; back on via serial/keyboard).
- **Start next session with:** competition 11-Dec (SRI + MRM at 250k): WiFi off on both (Santiago), C1 stick clean,
  charged cells; collect the 4 received files; presentation 18-Dec.

### 2026-12-10 — rules re-read for the competition (11-Dec); STOP saves the prefix (branch, not deployed)
- Santiago: read the rules again in depth and check what we need. Read all 18 pages (pypdf), checked each rule
  against the boxes, `mtp_transciever` `modes`, the BoM and the Project Definition on Drive (read only).
- Gaps found in `mtp/p2p.py`: no partial file at STOP; 30/35 s give-up. Fixed on local branch `stop-saves-partial`
  052b31d (see Status); real-signal check in scratch: SIGINT (also when inherited ignored) and SIGTERM mid-file save
  half the file, byte-exact prefix. A "resync on TX restart" idea was dropped: the old receiver already rides a
  restart (same zlib stream).
- Other findings (chat checklist): stick procedure per round (only the round's .txt on the root, both boxes get it,
  role flipped after the professor's pick), WiFi off on both Pis (rules p.6, Q22), mark boxes "Team C MTP F26",
  bring two ~70 cm supports + foil, drop test between NM and MRM, BoM €148.29 is under €150 only without VAT, PD goal
  lacks the cost category, NMP-1 HCRC fix still to tell the other teams, Q6 (stick in the box during Tx/Rx) unanswered.
- **Start next session with:** branch pushed/deployed? competition results + the 4 received files; presentation
  18-Dec (annex list rules p.12), BoM PDF with invoices, sustainability report.

### 2026-12-09 — NM HCRC fix (modes + Sofia's repo), MRM ch 68, desk tests via the panels, runstats
- Boards: C2 found via Windows mDNS on the laptop's hotspot (10.154.24.209), later C1 (.69). Viewer restarted twice
  (it dies with the session). Switch map read with a pin-change log on C2 (see Status).
- SRI data rate question (answered, nothing changed): Python/SPI overhead ~0.6 ms/packet caps 2 Mbps at ~2.3×; 1 Mbps
  ~2× for −9 dB; link quality (retries) dominated the pretest runs.
- **NM spec check** (subagents: PDF extract + code description; I compared): only deviation = the 6-byte stream header
  (no HCRC) → fixed in `modes` 2fb9075 (Santiago: "IMMEDIATE" in the commit) and pushed to Sofia's `main` 5a87a27
  after accepting her pending write invite (first as PR #1 from the fork SantiBarrios2002/MTP-Protocol-NM). New tests
  fail on the old code (18 failures). Spec has no CRC test vector; ours: chunk 0 of "123456789" =
  `0900 2639f4cb 17e14844 31..39`. Subagent finding: NMP-1 cannot tell that the whole chain has the file (§10.1).
- Santiago: MRM → channel 68 (`modes` 0227084, configs/mrm.json + profile + test). Desk tests via the panels: NM and
  MRM byte-identical (numbers in Status). Sticks cleaned on request (C1's trash file backed up first).
- `tools/runstats.py` (metrics script) added; NMP-1 PDF filed as `radio/NMP-1_Network_Mode_Protocol.pdf`;
  README/DECISIONS: MRM ch 68, NMP-1 links.
- Pitfalls: `pkill -f`/`pgrep -f` inside one shell line can match their own command (use a `ps -eo args | grep`
  pattern anchored on the python path); a viewer peek can leave the stick "busy" (retry umount).
- **Start next session with:** distance tests (runstats after each), C1 red LED, `.env` IPs.

### 2026-12-03 — radios fixed, all modes on air, offline panel, live viewer, repo archived for the report
- Pis on the `teamc-pi` hotspot (C1 172.22.240.69, C2 .209). **C1 radio:** per-wire test (IRQ pull test, MISO under
  pd/pu, blind TX → MAX_RT on IRQ) found **only MISO open** (path SP4 pad 7 → breakout J1-7 → J30-7 → **R84 33 Ω** →
  J1-21); fixed by the team. **C2:** SPI fine, **IRQ open** (the rev C IRQ **wire link** not fitted); fixed. Both now pass.
- Desk tests (stick, PA min): QM C1→C2 + C2→C1, SRI (2 Mbps then), MRM, NM, all MD5-identical. Santiago: **SRI back to
  250 kbps** (`modes` 0889891). Santiago: **drop our C code, use only the tested Python**; no changes to main.py.
- **`panel.py` + systemd user service** (830f214, pushed to `modes` with Santiago's OK; my first push was blocked by the
  permission check): mock-pin tests on both Pis, real pins claimed without root, e2e through the panel on the real
  radios (SRI 1 MB 21.2 s, NM + STOP) byte-identical; installed on both; **reboot test** (Santiago ran `sudo reboot`):
  ready 25.2 / 25.8 s after boot. `systemctl reboot` needs a password (polkit); only teamc-stick is NOPASSWD.
- **`tools/boardview/`** (subagent + me): live localhost viewer; later the radio-scheme-per-mode table (55addc9).
  **`hw/panel_wiring/`** page (subagent, artifact D1qTMQKw99B1Lm61gsWF4p): J12/J14 pin 1 = right-hand pad in top view;
  toggle lever ↔ mode is a suggestion (lever down = NM).
- Mode switch in hand = DPDT ON-OFF-ON (2×3 lugs): one column, middle → J12-2 (GND), ends → J12-1 (NM) / J12-3 (MRM).
- Fuel gauges: genuine MAX17048 (VERSION 0x0012); VCELL trusted, SOC not (restarts under load; RI=1 after every boot so
  far, but the cell was pulled each time — no power toggle fitted yet, so SJ2 must be checked with a meter).
  The Pi's `throttled=0x0` says nothing about the cell (the boost hides it); watch VCELL.
- **Repo cleanup** (Santiago: archive, pointer only): subagent moved rev A/B + C software to `archive/` (436cc6d renames,
  53936df paths/READMEs/CI); rev C pipeline rerun in scratch identical (ERC 0, DRC 0/0/0), phy_config 57 OK, fw 318,
  proto all + 116 usb, Task 11 172/172. Stale on purpose: Guillem's guide `main.tex` (no pdflatex here), breakout
  schematic note text. Pages not republished (their path text was updated in the sources).
- Laptop copy `mtp_transciever/` (shared checkout) was still at d89792a during the session: `git pull` it.
- Later (evening): viewer got the **radio scheme per mode** table. Gauge test with C1's new power toggle: RI cleared,
  toggled off/on, RI stayed 0 → C1's SJ2 is on BAT. Panel parts wired (protoboard; LEDs via J14, which already carries
  R60/R61 330 Ω: pin 1 green anode, pin 2 red anode, pin 3 GND, pin 1 = the pin nearest R60/R61); first real GO on C1
  (C1→C2 OK), then parts moved to C2 (C2→C1 OK). Role toggles: hardware fine on both (GPIO 27 clean), panel needed
  `--role-switch` → per-box systemd drop-in on both. Edge case found by Santiago: GO as RX with no sender, then STOP →
  traceback + "FAILED" → panel fix **867bb45** (slow blink = stopped by STOP), pushed to `modes` with his OK, deployed.
  C1 red LED: J14 pin 2 = 1.8 V unloaded (fault on C1's carrier, open). Pitfall: `pgrep -f` inside `ssh '…'` matches its
  own command line — pipe a script with `ssh … 'bash -s' < file` instead.
- Late evening: sticks cleaned (C2 `source.txt` = 1 MB, C1 empty); 3 offline SRI runs C2 → C1 bit-for-bit identical; viewer
  run log longer (095eaf2, 60 lines, 560 px, follows the newest line). **Hand-started runs (C1 has no buttons) bypass the
  panel: no LEDs and no STOP.** Pitfall: `nohup … &` from a script starts Python with **SIGINT ignored** (Ctrl+C did
  nothing; SIGTERM + `sudo teamc-stick umount` instead) → start by hand with `setsid -f nohup …` (keeps Ctrl+C). A
  viewer peek into /mnt/usb once made an unmount "busy" (retry worked). Ideas offered, not built: a "remote GO" for
  buttonless boxes (SIGUSR1 to panel.py = a press) and a "waiting vs receiving" LED pattern. Viewer stopped at the end.
- **Start next session with:** C1 red-LED fault (Pi pin 31 ↔ J14-2 ≈ 330 Ω?); verify C2's last `test_sri.txt`; charge both
  cells; C2 gauge check after its toggle; NM via the panel (STOP = save); remote GO for C1?; distance tests T4/T5.

### 2026-11-27 (later) — SP4 breakouts up, first radio transfers, transceiver restructured per mode (`modes`)
- Both Pis up on the `teamc-pi` hotspot (C1 172.22.240.69, C2 172.22.240.209; `.local` resolves only via
  Windows), `throttled=0x0`, SPI on. Their clones were at b2bedd3 with pyrf24 0.6.0 in `~/mtp_transciever/.venv`.
- The local `sp4-bench` branch (893c548: PA min, 250 kbps, SPI 4 MHz, ch ≤ 83, sync) pushed over SSH into the Pis'
  clones (not to GitHub) and checked out; 6/6 unit tests pass on both. Pi configs untouched (C1 rx → home dir,
  C2 tx → `/mnt/usb`, empty).
- **No radio on either Pi:** pyrf24 `begin()` False, raw SPI reads all 0x00, IRQ (GPIO 24) low → breakout not
  wired or not powered. Wiring table in `mtp_transciever/README.md` (CE GPIO 22, CSN CE0, IRQ GPIO 24).
- Later: breakout wired to **C1** (VCC from the Pi's 3V3 pin, fine at PA min, `throttled=0x0`). SPI OK but CE dead:
  Pi pin 15 read high with any pull; with the jumper off it followed the pulls → **CE–CSN short on the breakout**
  (J1 pins 3–4 beeped; CSN idles high, so CE followed it). Santiago cleared it. Now: CE test 15 retries/packet
  (no RX), RPD sees the WiFi (ch 12 20 %, ch 40 8 %, ch 76 0.04 %). Lesson: beep every adjacent J1 pair after
  soldering; a pin that reads high with a pull-down = external drive, check before driving it.
- C2's breakout wired: SPI, CE and RPD OK first time. **First box-to-box transfer (17:18):** C2 → C1, `main.py` from
  a `/tmp/run` copy (Pi configs untouched), ch 76, PA min, 250 kbps, on the same desk: GPL-3 text 35 149 B → zlib
  12 118 B, 433 packets in 0.91 s (≈ 107 kbps payload = the model), MD5 identical.
- **Stick → radio → C2 (17:23):** Marcos's stick (FAT32, Windows leftovers) on C1, mounted with
  `sudo mount -o uid=$(id -u),gid=$(id -g),umask=022 /dev/sda1 /mnt/usb` (udisksctl is refused over SSH); C1 TX → C2 RX:
  same 0.91 s, MD5 identical. Found first: `usb.py` would have sent `desktop.ini` (it only skipped dotfiles) → fixed on
  `sp4-bench` 61102bf (skip `~*`, desktop.ini, Thumbs.db; largest `.txt`), 10 tests, on both Pis. The laptop copy of
  `mtp_transciever/` still lacks 61102bf (pull it from a Pi).
- **C1 → radio → C2 → stick (17:25):** Santiago's 3.7 GB stick has FAT on the whole device (no partition table:
  mount `/dev/sda`, not `sda1`) and a dirty flag (last used on a Mac; harmless). RX into `/mnt/usb/radio_test/` so the
  stick's own `output.txt` stayed (MD5 unchanged): 433 packets in 0.95 s, saved + synced 2 s later, MD5 identical.
- **Compression test set** (`compression_test/` on both sticks, 8 cases: English, random, UTF-8+BOM+CRLF, UTF-16,
  1 line x 22 000, 1 byte, empty, 1 MB English) C1 → C2 over the radio: all MD5-identical; 1 MB = 10 240 packets in
  21.3 s. Pi 3 timing of compressors (C2, core 3): all compress 1 MB in <= 1.3 s; vs zlib 6 the total for 1 MB
  English drops 21.7 → 11.1 s (bz2 9) / 9.2 s (lzma 6); 145 KB of non-repeating English 3.4 → 2.7 s (bz2).
  zlib 9 = zlib 6. Multi-codec not done (needs a header change: team decision).
- Reviewer subagent on the compression path: zlib path never saved a wrong file; found 4 transfer bugs →
  **`sp4-bench` dd7e990** (on both Pis, 17 tests, each new test fails on the old code): receiver gives up after
  35 s without a valid packet (was: hangs forever), incompressible data as zlib stored blocks (+11 B, Adler-32;
  raw only with compression off), sender deadline 30 s (was ~1.7 s), receiver lingers 0.5 s to ACK a resent last
  packet, fsync before rename, boolean `compression`. Real radios: rerun of the 8 cases OK; sender killed 5 s into
  the 1 MB file → C2 gave up 35 s later, no file left. Laptop copy of `mtp_transciever/` lacks 61102bf + dd7e990.
- **Per-mode structure → branch `modes` (09220d0, on both Pis, checked out there):** `main.py --mode qm|sri|mrm|nm`
  (or `"mode"` in config.json); `mtp/` = hardware.py (CE 22, CSN spidev0.0, SPI 4 MHz), usb.py, codec.py, p2p.py
  (was radio.py, + run()), modes/qm|sri|mrm.py (profile each: TEAM_250K ch 74, 250 kbps, PA min; MRM = 10 mW
  fixed-channel fallback, no hopping yet), modes/nm/ = Sofia's NMP-1 (sofiavaleero/MTP-Protocol-NM c77ce69:
  ch 79, 1 Mbps, no auto-ACK; only package imports + optional --spi-hz changed). 50 tests. Real radios: QM 35 kB
  0.95 s, NM 500 B source C1 → relay C2, both output.txt MD5-identical at STOP.
  (GitHub push was refused at first; it worked later the same day.) Note: NMP-1 (ch 79, 1 Mbps) replaces our `radio/NM_SPEC.md` (ch 77, 250 kbps) in practice; NMP-1's
  "20 dBm" is only legal with hopping, so NM runs at PA min.
- **Full clean run (18:2x): 19/19 PASS** — clean state + 50 unit tests on laptop/C1/C2; QM C1→C2 all 8 compression
  files, QM C2→C1, SRI, MRM, NM both ways (500 B), abort (receiver gives up, no file). Repo checks: fw 318, proto all
  scenarios + 116 usb, phy_config all OK. Santiago: keep both branches local for now (no push). Manual test lines
  for C1/C2 given in the chat (config.json per role, receiver first, NM Ctrl+C on both).
- **Config per mode (`modes` 3ba5b26, both Pis):** `configs/qm|sri|mrm|nm.json` in git (stick /mnt/usb, ch 74,
  250 kbps, PA min, address **TeamC** instead of pyrf24's example 1Node); `main.py --mode X --role tx|rx [--usb P]`;
  merge = mode file < config.json (per box) < flags. Pis: old config.json → config.json.bak, new box file = usual
  role (C1 `tx`, C2 `rx`). 52 tests; SRI on the radios OK. Manual test: C2's stick (USB DISK) is `/dev/sda`.
- **NM safe save (`modes` 436df55, both Pis):** Sofia's STOP wrote output.txt with write_bytes, no flush → now
  `mtp.codec.save_payload` (temp, fsync, rename) + os.sync; failed write keeps the old file. 53 tests; NM on the real
  sticks (`--mode nm --usb /mnt/usb/nm`): C1 + C2 output.txt fresh, MD5 = nm.txt, no `.mtp-*` left. Old manual-run
  outputs kept as `/mnt/usb/nm/output_prev.bak` on both sticks.
- Santiago: don't change Sofia's NM code further for now (the safe save 436df55, imports and --spi-hz stay unless
  he says otherwise). **Serial + sticks for competition day (`modes` 7113faa):** C2's serial console checked
  (ttyAMA0, 115200, getty active); CP2102 wiring in the transceiver README + PI_ACCESS.md (GND pin 9).
  `tools/teamc-stick mount|umount|status` (finds sda1 or whole-disk sda, vfat/exfat/ntfs, owned by the caller;
  tested on both stick layouts). `tools/install-stick.sh` = /usr/local/sbin copy + NOPASSWD sudoers rule: **installed
  on C2 only** (the C1 install was blocked by the auto-mode classifier as a sudoers change; Santiago decides). Undo on
  C2: `sudo rm /usr/local/sbin/teamc-stick /etc/sudoers.d/teamc-stick`.
- **Sticks backed up and reset (19:00):** full copies, MD5-verified, in `~/mtp-usb-backup/2026-11-27/` (MARCOS 22
  files, USB_DISK 225 files / 736 MB). MARCOS now = `test.txt` (145 kB licences, eb003ee3…), `nm/nm.txt` (500 B,
  be5e4a09…), `CHECKSUMS.md5`; USB DISK = empty `nm/`. **`modes` adbc7a3:** main.py mounts the stick before the
  mode and unmounts after (also on failure/Ctrl+C; `--keep-mounted`, `--no-mount`); `--out NAME` names the received
  file (test_qm.txt …). 59 tests; QM check on the radios with auto mount + --out OK, both sticks left unmounted.
  Next: Santiago tests all modes with C2 on the CP2102 serial console, off the hotspot.
- **SRI → 2 Mbps** (Santiago; `modes` d89792a; chip readback of 250k/1M/2M OK on C1; ~12 dB less sensitivity than
  250 kbps, margin at 70 m ~+15 dB estimated: check at distance). C2 tested over the CP2102 serial console with WiFi
  off (Santiago drives PuTTY himself, COM4), then WiFi back on.
- **Close:** branch `modes` pushed to GitHub `ddries/mtp_transciever` (write access now works; PR link
  .../pull/new/modes). Both Pis cleaned: `modes` @ d89792a tracking origin, `master` = origin, local `sp4-bench` deleted
  (contained in `modes`), test files in /tmp and old config.json.bak/.old removed, sticks unmounted, 59 tests each.
  Santiago then asked for password-free sudo on both: `teamc-stick` + sudoers rule now on **C1 and C2** (checked with
  `sudo -k; sudo -n teamc-stick status`; undo: `sudo rm /usr/local/sbin/teamc-stick /etc/sudoers.d/teamc-stick`).
  Laptop `mtp_transciever/` switched to `modes` (tracking origin, local `sp4-bench` deleted, 59 tests); main repo
  fast-forwarded. Both Pis shut down cleanly (`systemctl poweroff`) for unplugging.
- Checks at the end: fw 318, proto all scenarios + 116 usb, phy_config all OK (nothing outside docs changed here).
- **Start next session with:** boot both Pis (they rejoin `teamc-pi`), README "Competition day" in `mtp_transciever`;
  distance tests (T4/T5, SRI at 2 Mbps vs 250 kbps); MRM hopping in Python; NM GO/STOP on the button (Sofia's code:
  ask first); bz2/lzma codec (team call); PR `modes` → `master` when the team agrees.

### 2026-11-27 — cloned the teammate's transceiver repo
- Santiago: clone https://github.com/ddries/mtp_transciever and git-ignore it, the team will work on it. Cloned to
  `mtp_transciever/` (master @ 7c751e4, also has `lossless-compression`); `.gitignore` entry added.

### 2026-10-24 (later) — rev C fixes after Santiago's questions; order-ready cart
- Breakout J2 (bench pins, pointing down) sat over TP2 (5 V): TP2 moved, "no J2 on box breakouts" in the guide;
  placement drawing `hw/teamc-carrier-simple/breakout_placement.png` (+ ribbon to the Pi, pin 1 marked).
- Order check (Sonnet subagent): every DigiKey line verified; C1/C9 → KEMET ESS107M016AE2EA (EEU-FR1C101 did not
  fit the footprint), red LED → WP7113SURDK; standoffs/screws/LED clips sourced at DigiKey. Cart + check report +
  other shops in `hw/teamc-carrier-simple/order/`; ≈ €242 excl. for 3 boards. BoM €148.00/box. DRC 0/0/0.
- Charger: no TP4056 USB-C board with protection was orderable (TinyTronics 2–4 weeks, Grobotronics/Electrokit out,
  Amazon.es unreadable) → **Adafruit #4410** on the DigiKey cart (Santiago; 500 mA jumper, ~7–8 h; the protected
  18650 has the protection). Box went to €150.45 → panel switches to TME (his lever) → **€148.29/box**. Pi M2.5
  standoffs: Kiwi KW-2754 nylon kit. Four orders ≈ €253 excl. / €306 incl. for 3 boards.
- Ribbon Kiwi 1160: female-female by its description, keying not stated anywhere → guide no longer relies on a key
  (marked wire on pin 1 at both ends, J1 pin 2 ↔ Pi pin 2 beep check before power).
- Checks at the end: fw, proto, phy_config (below). Amazon.es / RS / AZ-Delivery block automated reads (503/403/429).
- **Start next session with:** cell fit (buy one), box inside dimensions → re-run `layout_carrier_simple.py`, email
  the rev C gerbers to Chávez, place the four orders; first build with `hw/REVC_GUIDE.md`.

### 2026-10-24 — carrier rev C: checkpoint-3 fixes, build guide, shopping list
- Took over the rev C lead mid-task (worktree `agent-ac126a28c4ef25725`). Santiago's checkpoint-3 fixes: **P4KE10A
  TVS** (DO-41 standing, cathode on the line) at each panel-lead connector (D12–D15 inputs, D16 power toggle);
  **TP2/TP3/TP4 → low wire loops** (TP2/TP4 sit under the breakout; a Keystone 5010 is too tall). UART J13 kept as rev
  A/B (1 GND, 2 TX, 3 RX; an uncommitted swap was reverted, the routing never needed it); ui.py "no TVS" text fixed.
- Layout: D12/D13 in a row under J10/J11 (J row up 0.6 mm, the 1 k row down), D14/D15 beside J12 in the top band
  (R56 + the CSN line moved down a little), D16 between J23 and C18. The board grew **66 → 68 mm**: the role line
  along the bottom edge had closed the only copper path between the left and right halves of the GND pour (found by
  DRC; the old board had just a 1.1 mm sliver there, now ≥ 1.9 mm). Still 4 wire links. DO-41 3.81 mm vertical has no
  upstream 3D model → own stand-in (`gen_3d_revc.py`, `fetch_3d.SUBSTITUTES`). ERC 0/0, DRC 0/0/0, renders resolved.
- Stock: P4KE10A at DigiKey.es 1,543 pcs (€0.371 at qty 10); TME 0. BoM €145.51/box.
- New `hw/REVC_GUIDE.md` (blocks, soldering order, polarity, tests before the Pi/breakout incl. SJ2 and the 1N5822
  leakage, charging, common mistakes), `hw/REVC_SHOPPING.md`, DESIGN_NOTES "Carrier rev C", CONCEPT addendum.
- Sonnet review: no blockers; fixed: fit the fuse before the first power test (the holder feeds the board only
  through it), OFF-current expectation 0.05–0.3 mA (not a datasheet figure), reversed D16 = undefined ENABLE, MCP1700
  check as a hard 3.2–3.4 V rule, C11/C12 pushed low under the breakout.
- Checks: fw 318, proto all scenarios + 116 usb, phy_config all OK.
- **Start next session with:** guide reviewed? box inside dimensions; order placed? gerbers to Chávez.

### 2026-10-23 (night) — review of the rev B layout; review fixes
- Santiago: pull the other session's rev B (4f65e84) after a review. Reviewed and pulled: DRC/ERC 0 rerun, one F.Cu
  layer, no vias, tracks ≥ 0.5 mm, pads ≥ hole + 0.7, breakout mating (J30 order, H30) exact, the 10 links cross
  nothing, rev A BoM unchanged; the schematic changes checked against ui.c/HAL (pull-ups requested in software).
- Santiago: fix the review points. Done: **J23 on VBAT** behind F1/Q1 (placed above C5, GND via C5, R1 to J20's GND);
  **insulated 22 AWG solid link wire** (schematic note, W MPN, footprint text, BoM, shopping list). **Ribbon grounds:**
  tying J1 20/25 to the pour was tried (LEDs on GND at 25, pin 20 on GND): the outer pockets cost 3 more wire links and
  the inner pocket (LEDs, 20, 25) has no legal link (J1's body, the band links) → reverted; **SPI default 4 MHz**
  instead (`teamc-node --spi-hz`, `NRF24_LINUX_CFG_DEFAULT`; was 8 MHz), flying-wire fallback documented.
  Outline: still waits for the box dimensions.
- Pipeline rerun twice (stable): ERC 0, DRC 0/0/0, 10 links, fab zip + renders regenerated, BoM €139.01.
- **Start next session with:** box inside dimensions → rerun place/route/finish/fab; ET review; email the zip.
- Later: Santiago asked for a simpler design he can follow ("it's a university project"): wrote
  `hw/REVC_SIMPLE_PROMPT.md` for a new Opus lead session (rev C, modules + THT, Haiku scouts / Sonnet analysts,
  KiCad MCP + pcbnew scripts, checkpoints, plain-language guide). **Start next session with:** that prompt.

### 2026-10-23 (evening) — carrier rev B placed and routed on one copper layer
- Santiago: read `hw/REVB_LOOP_PROMPT.md` and start designing. Box inside dimensions unknown → **outline kept at the
  provisional 100 × 80 mm** (box 15 × 15 × 7 cm outside, cell holder beside the board); step 1 still open.
- Placement (`place_carrier_lab.py`): power right (U2 upright, J20/F1/Q1 column on the right edge, U3 at J1 pins 2/4),
  J1 centre, J13 straight out of pins 6/8/10, SP4 socket on the top-left edge (back-side handedness of J1 and the
  breakout is fixed: pin 1 of J1 at the bottom with odd pins left; breakout pins left→right ⇒ body down), UI leads on
  the left edge, U6 bottom-left level with SDA/SCL, LEDs at J1's top.
- Routing: no single-layer autorouter → `linkroute.py` (A* on F.Cu + straight wire links as macro moves, priced in mm);
  power, the SCK swap under R84/R83 (1206 bridges) and the left half hand-coded; the "band" nets (MRM, CSN, IRQ, NM)
  searched over orders/link costs. Findings: J1's pin order forces crossings (IRQ/CSN inherent for the radio; the
  even-row mode lines must cross the radio lanes); a 3V3 bus to UI pull-ups and the TVS array cut the pour into ~15
  islands → schematic changes (see Status) brought it to 1 main pour + 2 ground links. Wire links are W parts:
  one-pin symbol + footprint with two pad-1 pads declared jumpers (KiCad 10 connectivity treats them as copper; tested).
- Result: ERC 0, DRC 0/0/0 (silk/mask checks off: the lab board has neither), 10 links (138 mm), gerbers/drill/1:1
  PDFs/assembly/schematic PDFs + zip, renders, `hw/BOM_revB.csv` (`build_bom.py --rev b`, ≈ €139). Docs: DESIGN_NOTES
  "Carrier rev B", REVB_LAB_PLAN, REVB_LOOP_PROMPT, REVB_SHOPPING.
- Checks: fw 318, proto all scenarios + 116 usb, phy_config all OK (nothing outside hw/ changed).
- **Start next session with:** box inside dimensions → re-run place/route/finish/fab; ET review of the schematic
  changes and the links; email the zip to Chávez; modules ordered?

### 2026-10-23 — meeting with Prof. Chávez (ET): lab PCB rules; breakout pads; carrier rev B set up
- Santiago (in the meeting) asked for a PCB overview, the BoM, the trace sizes; the lab wants track > 0.3/0.5 mm and
  via holes ≥ 0.7 mm. Read the Chávez slides and the Jiménez milling guide (Windows Downloads): no plated holes, no
  mask/silk, OSP; process = email gerbers, pick-up C5-114. Memory `upc-lab-pcb-milling`.
- Stock check (subagent): TPS61022 0 until Jan-27 (no RWU drop-in), Si2333DDS 0 until Dec-26 (DMP2035U-7 instead),
  GRM31CR61E226KE15L obsolete (CL31A226KAHNNNE); everything else in stock.
- SP4 breakout: header pads 1.7 → 2.0 mm, no pour between C1's pads (FR10), lab floor restored; DRC 0 (03eebba).
- Santiago: use the breakout, redesign the carrier with hand-soldered modules only, bigger board OK; then picked the
  simpler options (TP4056, IDC ribbon) and the plugged-in breakout; "set up the design, I'll run the loop later".
- Module research (2 subagents): U3V70F5 / #5388 / Adafruit #5580 chosen, pads from Pololu DXFs and the Adafruit .brd
  (`hw/teamc-carrier-lab/sheets/modules.py`). The #5388 needs ~3.9 V to start: fine on the 5 V side only.
- Built the rev B set-up: `build_carrier_lab.py`, `gen_lab.py`, `gen_modules.py`, sheets power/pi_link/radio/ui,
  ERC 0/0, board with every footprint unplaced; `hw/REVB_LAB_PLAN.md`, `hw/REVB_LOOP_PROMPT.md`.
- Left uncommitted in the main checkout: KiCad 10 default keys added to the two rev A/breakout `.kicad_pro` files
  (14:38; Santiago keeps or discards).
- **Start next session with:** box inside dimensions → `hw/REVB_LOOP_PROMPT.md`; breakout emailed? modules ordered?

### 2026-10-22 — Pi 3 A+ bring-up (C1, C2); `.env`; `PI_ACCESS.md`; team hotspot
- Santiago flashed both Pis with Raspberry Pi Imager (WiFi, user/password per Pi, Pi Connect token set there).
  `.env.example` (tracked, per box: hostname, user, password, IP) + `.env` (ignored, Santiago's has the passwords).
- Found by mDNS through Windows (WSL cannot resolve `.local`); MAC filtering does not work (no `b8:27:eb` prefix).
  Both: Pi 3 A+ Rev 1.1, Pi OS 13 trixie 64-bit **desktop** image (Lite was the plan), 16 GB cards. C1 re-flashed once
  (its first WiFi entry never joined); C2 once booted on a weak laptop port without joining WiFi.
- Configured both (Pi setup step 1): `dtparam=spi=on`, `i2c_arm=on`, `disable-bt`, `core_freq=250`, `enable_uart=1`,
  `isolcpus=3`, bluetooth.service off, `multi-user.target`, Santiago's SSH key; verified after reboots
  (`/dev/spidev0.0`, `/dev/i2c-1`, core 3 isolated, serial getty on ttyAMA0). Backups `/boot/firmware/*.bak-teamc`.
- Team hotspot `teamc-pi` added by Santiago with `nmtui` on both (password outside the repo); round trip tested on
  both from his phone (joined in seconds, DHCP 10.72.203.x, DNS OK, back to the home WiFi).
- `PI_ACCESS.md` (root): power, find, SSH (WSL, keys, `ssh -t` for one-line sudo), Pi Connect (Santiago's account
  only), shutdown, another WiFi (`nmtui` / `nmcli connection add`), team hotspot, eduroam (untested), no network,
  competition days. Linked from README and the node README.
- Power: under-voltage on laptop USB and on a phone charger (`0x50005` / `0x50000`) → official supply.
- Lessons: never feed `sudo -S` and the command's own stdin from one pipe (it once wrote C2's password into
  config.txt; removed, 0 copies left; Santiago may change it); Pi OS sudo has `timestamp_type=global` (15 min
  cache, no NOPASSWD); systemd-run scripts need a shebang.
- Santiago: the team clones and builds the repo on the Pis later.
- Checks: fw 318, proto all scenarios + 116 usb, phy_config all OK (docs-only changes).
- **Start next session with:** official supply on both? repo cloned + built on a Pi? SP4 breakout wired →
  `nrf24_probe init`, `timing --rt 3`.

### 2026-10-21 — carrier routed to DRC 0/0/0; gerbers; 3D renders; hw page v0.7
- Santiago: finish the hw project for the ET team. Started from the `kicad-carrier` worktree (76 unconnected).
- Root cause of the stalled routing: the `/power/*` net-class pattern put the power sheet's gate/LED/status nets in
  the 1 mm Power class, and FinePitch was 0.4 mm wide → classes rewritten (`build_carrier.NET_CLASSES`, `--rules-only`).
- Freerouting 2.5 (portable Java 25 + jar in the job dir, not in the repo) via `autoroute_carrier.py`: power copper
  fixed, GND class ignored, DSN clearances padded (Freerouting rounds 4 µm under), neck-downs widened, merge of the
  autorouted nets only (its session drops fixed copper). Best of ~10 variants: keep power only → 16 unconnected.
- `finish_carrier.py`: the last pins by hand + grid router from existing copper (`complete_net`), GND passes on KiCad's
  own connectivity (`GetConnectedItems`), anchors, dangling clean-up; 7 routing orders tried, 3 reach 0. pcbnew 10.0.6
  quirks: `Remove()`/many deletions corrupt the track list (segfaults) → `Delete()` or text edits; ratsnest not exposed.
- `silk_carrier.py` (59 refs on silk at 1.0/0.8 mm, 26 on F.Fab), `fab_carrier.py` (gerbers, drill, CPL, PDFs, zip).
- Subagent: 3D (`fetch_3d.py` into `hw/.3dmodels/`, own VRML SP4/MAX17048/JST-VH/Pi 3 A+, `render_board.py --with-pi`);
  breakout renders refreshed.
- DESIGN_NOTES ("State of the carrier board on 21-Oct" + 5 review points), README, hw page v0.7 republished (same URL,
  4 renders), PDF in `briefs/` + Windows folder (v0.6 removed).
- Checks: fw 318, proto all scenarios + 116 usb, phy_config all OK; carrier ERC unchanged (schematic not touched).
- **Start next session with:** ET owner for the review + order (early Nov)? box inside dimensions; SP4 measured;
  breakout made? T0.

### 2026-10-20 — Guillem: refresh the repository READMEs
- Updated the main status/layout and links for the integrated Linux node, file/Unicode APIs, Task 11 report and current hardware proposal. Added C++17 dependencies and the standalone/integrated test commands.
- Documented node encoding flags, original USB bytes versus SD reports/UTF-8 views, partial STOP behaviour and staging-file recovery. Clarified that physical Pi/radio/USB validation remains pending.

### 2026-10-20 — Guillem: integrate the file/Unicode module into the node
- Added a C ABI around the existing C++ implementation and linked it into `teamc-node` without compiling its C sources as C++. Application-owned SD caches use verified staging before replacement; prepared sender caches are rechecked at GO.
- Complete reception checks the announced stream CRC and requires a complete valid zlib stream before exporting original bytes. Partial STOP still hands in the ordered/decompressed prefix. Optional strict decoding produces separate SD-card views and reports; unknown encodings never block byte-preserving hand-in.
- Added C bridge/complete-deflate checks and whole-node FatFs/UDP tests for Unicode/BOM policies, empty/malformed files, disabled decoding, a corrupt sender cache and partial STOP. CI also runs existing reboot and NM scenarios; updated the LaTeX usage/integration guide. Hardware testing remains pending.

### 2026-10-20 — Guillem: consolidate the fork into the team repository
- Cloned the current team repository and merged the fork's two commits without rewriting either history. Kept Santiago's newer carrier, hardware proposal and export tooling changes.
- Versioned the Task 11 report/PDF, LaTeX source, research tools and validation; retained local course/reference originals in separate ignored folders. Added the report's 172 checks to the Linux workflow alongside the encoding, radio/protocol and ARM build checks.
- The simulator's sample generator accepts course PDFs in `docs/course_material/` and retains support for the original `docs/` layout.
- Preserved a verified Git bundle and a hash-checked archive of ignored/local files before retiring the fork checkout. Use the team repository as the sole working remote after migration.

### 2026-10-19 — Guillem: file streaming and Unicode test layer
- Work continues on `unworthyzeus/mtp-f26-teamc` until team-repository write access is available. The first Linux CI run exposed a GCC warning/error in the CLI's `fclose` deleter; replaced its function-pointer template argument with a lambda while retaining `-Werror`.
- Added `proto/test_encoding_text/` with matching Python and C++17 APIs/CLIs, generated samples, receiver checks and differential/interoperability tests. Raw bytes, BOMs, NULs and line endings are preserved; decoding writes a separate UTF-8 copy and does not silently choose an ambiguous format.
- The receiver validates length and CRC-32, checks saved bytes and publishes without overwriting an existing file. It expects ordered payloads from the transport; radio framing, retries, compression and partial-prefix scoring remain with the existing protocol.
- Local Windows host validation: C++ API checks and all 12 Python/interoperability test methods passed. Added Linux CI for the new tests, existing radio/protocol suites and both Pi ARM cross-builds. Physical Pi/USB/radio validation is still required.
- Added a three-page LaTeX usage and integration guide. Migrated local course sources, encoding references and Task 11 report/validation into separate `docs/` subfolders; these remain ignored by Git.

### 2026-10-19 (KiCad session) — SP4 breakout ready, Pi 3 A+ HAT carrier drafted
- Ran `hw/KICAD_SESSION_PROMPT.md` v2 as lead with 7 subagents (research ×3: power, Pi/SP4/mechanics, UI/sensing;
  library; schematic sheets ×2; adversarial review). Checkpoint 1 (Santiago): panel-mount controls + JST-XH, TPS61022,
  go. Santiago reminded: Raspberry Pi 3 **Model A+** only (it was already the basis).
- Findings: **SP4 = 14.5 × 18 mm** with 8 castellations + 2 GND half-holes (docs corrected: HANDOFF_ET, DECISIONS,
  CLAUDE.md; brief/hw pages and the workbook text still say 14.85 → fix on the next republish/regeneration); the
  **A+ has no ideal diode on 5 V** (header bypasses its polyfuse); 18650 holder too long for the HAT; TPS61088 gone.
- **SP4 breakout** `hw/sp4-breakout/`: single-sided, 31 × 37.5 mm, 1×8 header in nRF24 order + 1×2 bench supply,
  10 µF/100 nF/100 µF, ERC 0, DRC 0, gerbers + drill + 1:1 copper PDFs. Pushed to main early (17af6d8).
- **Carrier** `hw/teamc-carrier/`: 4 sheets generated from Python (`schgen.py`), ERC 0/0; placement by script (boost to
  TI's RWU layout, SP4 bottom-right, connectors on the edges); grid router + escapes route the power path and SPI/radio
  (100 %), copper areas for the boost, GND pours + stitching; DRC 0 errors. Left for ET: the boost GND pocket (fenced
  by two B.Cu trunks), a few GND vias, ~30 small nets (list in DESIGN_NOTES). No carrier gerbers.
- Review (no blockers): Q1/Q2 → Si2333DDS, BCM857BS, fuse, soft start, D_SMF footprint, micro-USB rule, pull-ups to
  3V3_PI; design notes rewritten. KiCad quirks: `kicad-cli` ignores `.kicad_dru`; 1.7 mm header pads block the edge
  row at 0.3/0.3 mm → 1.5 mm-pad socket. BoM ≈ €103/device (cap €150).
- Checks: fw 318, proto all scenarios + 116 usb, phy_config all OK.
- **Start next session with:** box inside dimensions; lab limits; ET owner for the carrier; breakout made? T0.

### 2026-10-19 (KiCad, evening) — carrier routing pass; hand-off to ET
- Santiago: fix the boost GND pocket and route the rest, then commit/push for the electronics team.
- Boost GND pocket **fixed** (D3 and the battery path re-placed; U2 GND via in the free pocket left of the IC).
- Placement redone in functional clusters (battery path J20 → F1 → Q1 → Q2 beside J20, charger + USB-C below it,
  feedback divider beside U2, UI networks at the connectors, pull-ups under the header). Found and fixed: signal
  tracks ran under the SP4 on the bottom layer → keep-out on both layers. Removed SW1, J21, D1 (see DESIGN_NOTES).
- Routing: rip-up/reroute and a 78-min negotiated-congestion (PathFinder) run both stalled on ~10 small nets at the
  lab-safe 0.3 mm; carrier rules moved to JLCPCB-class 0.2 mm (it needs a fab anyway). Santiago then chose the
  hand-off: power + SPI/radio routed by script (100 %), DRC 0 errors, 76 unconnected items = small nets for ET.
- Checks: fw 318, proto all scenarios + 116 usb, phy_config all OK.
- **Start next session with:** who on ET routes the carrier's small nets; box inside dimensions; breakout made? T0.

### 2026-10-19 — Pi 3 A+ listing, SP4 sourcing, antenna A/B test (T5b)
- Santiago asked whether a store listing for the "Pi 3 Modelo A+, 1.4 GHz, WiFi 5 GHz" works: yes, it is the board we
  suggested (CYW43455 chip still off/desoldered until Atenea Q22; add a microSD; WiFi on for SSH only while developing).
- Ebyte store link checked: the variant in Santiago's link is the module alone ($3.39, in stock); bundles + TX2400-FPC-2509
  ($3.88) and + TX2400-JKS-IPX20 ($5.79). Ships from China (China Post 7–15 working days), after our 16-Oct order date.
- Santiago: why not Ebyte's own flex antenna, test both? → yes. Molex stays the D-R5c baseline, Ebyte FPC-2509 under
  test: TEST_PLAN v0.6 **T5b** (closed box, ~70 m, pads on a reference box with the JKS rod, A/B/A/B at 4 azimuths,
  Ebyte wins if ≥ −1 dB on average). DECISIONS D-R5c/D-R2c (order list, sources), HANDOFF_ET, KiCad brief updated.
- EU sources for the SP4: none found at TME, Botland, Mouser, DigiKey (Kamami/TME behind Cloudflare). Options listed
  in D-R2c: ebyteiot.com, AliExpress Ebyte store, LCSC C97340, Amazon.es B07P9Y1LW1 (~€5, seller to check live).
- Santiago asked for nRF24L01+ modules from DigiKey/Mouser instead of Ebyte: only Talon Tango-24PA-PCBANT (genuine
  nRF24L01+ + 100 mW PA/LNA, trace antenna, DigiKey 38 in stock, €14.46; RP-SMA version out of stock, 8 weeks); the
  rest are 0 dBm boards (MRM fails). Recorded in D-R2c; not decided (SP4 stays the D-R2c baseline).
- Molex sources: DigiKey charges €25 shipping below €75 → LCSC C152350 ($3.16) or ET's DigiKey order. Soldered
  101219 at Mouser = plain nRF24L01+ (no PA), bench only. Generic Amazon "nRF24L01+PA+LNA" boards: likely Si24R1
  (RF_SETUP 0x20/0x22 = −12/−4 dBm there → over the legal caps); genuine on Amazon = Ebyte E01-ML01DP5/SP4 sold by EBYTE;
  check with the RF_SETUP bit-0 power test at T0.
- **Ordered (Santiago): 2 × Pi 3 A+ and 4 × SP4 from Ebyte (2 + FPC-2509, 2 + JKS-IPX20).** "If they don't work we
  switch to the Molex" → D-R5c: Ebyte flex = working antenna, Molex = fallback; T5b rewritten as an acceptance test
  (VNA S11 + substitution gain if the lab has them; 70 m attenuation to failure vs the model and vs the JKS rod;
  Molex A/B only on a fail). D-H1: 2 × A+ ordered. HANDOFF_ET, KiCad brief, phy_config comment updated.
- Pages (brief, hw) still say Molex only in the BoM; update on the next republish.
- microSD: unbranded "TF183" rejected; PNY Elite 16 GB OK but no A1; **SanDisk Ultra 32 GB A1 twin pack** chosen
  (Santiago). Test each card with H2testw/f3, tape it in for the drop test.
- Santiago closed the session and asked for a detailed prompt for an Opus lead + subagents using the KiCad MCP:
  `hw/KICAD_SESSION_PROMPT.md` v2 (tools verified: KiCad 10.0, pcbnew Python, HAT template; MCP has no placement/routing).
- Checks: fw 318, proto all scenarios + 116 usb, phy_config all OK (docs-only changes after the first commit).
- **Start next session with:** the KiCad session (paste `hw/KICAD_SESSION_PROMPT.md`); delivery dates (Ebyte, Pi)?
  bench supply + pads? Then T0 → T2 → T5b on arrival.

### 2026-10-18 (evening) — the Pi 3 port finished: teamc-node
- Santiago: finish porting everything. New `proto/port/linux/` (see its README): `node.c` (round state machine, resume,
  sd_notify), `radio.c` (queue, proto_env_t, FHSS master/slave), `phy_nrf24.c` / `phy_udp.c` (real radio / emulator),
  `store.c` (SD card, two-slot CRC record, sync thread that never blocks the radio thread), `stick.c` (raw block device,
  O_DIRECT, write-protect), `ui.c` (GPIO, 3-position mode switch on 23 + 16, MAX17048), `mkstick.c`, `e2e.sh`,
  systemd unit + install.sh. usb_msc: optional `write_protected` hook (FatFs STA_PROTECT), test added (116 checks).
- Hop acquisition on real radios (the sim copies the master clock): first try (late-biased estimate) took 13-23 s to
  re-sync after a reboot; frames read after a channel change were attributed to the wrong hop (fixed: by start time);
  final rules = acquisition mid-interval, earlier at once, late-arrival halving, later only by the 8-slot minimum, plus
  a 1-byte beacon opening hop 0 of each cycle. e2e (2 runs): SRI 3.7 s, MRM 7.4-9.1 s, SRI rx reboot 1.4 s, MRM rx
  reboot 4.3-4.6 s, MRM tx reboot 8.3-9.5 s, NM 3 nodes 3.2-3.4 s; all files byte-identical.
- Docs: KiCad brief + Pi 3 page + hw page (mode switch on 2 GPIOs), pt v0.4.1, proto/README, README.
- Then: hw page v0.5.1 (block diagram redrawn for the Pi 3 HAT with GPIO numbers + microSD; pin map adds GPIO 16/25/26); PDF re-exported.
- Santiago asked for /compact and an ultra review after this (user-run commands: `/compact`, `/code-review ultra`).
- **Start next session with:** ultra review findings; then real Pi bring-up.

### 2026-10-18 (later) — Linux HAL port started
- Santiago: start the Linux HAL port for the Pi 3. Driver: optional `nrf24_hal_t.xfer` (one whole SPI transaction,
  select/transfer may be NULL; the mock stays byte-wise); `nrf24_send` re-reads TX_DS after its deadline, so a
  preempted process does not report a sent frame as a timeout (test reproduces the race; fails without the fix).
- `radio/fw/linux/`: `nrf24_hal_linux.c` (spidev, GPIO uAPI v2 without libgpiod, CLOCK_MONOTONIC, IRQ edge
  timestamps, SCHED_FIFO/affinity/mlockall helper) and `nrf24_probe` (init, survey, tx, rx, timing). Pi setup and
  wiring in its README. Builds with `-Werror -Wconversion` on x86 Linux; no Pi or ARM compiler here, so not run on
  hardware. `timing` on this WSL box: worst 1 ms wake-up 2.06 ms late (the Pi needs its own run, with `--rt 3`).
- Checks: fw 318, proto 21 scenarios + 109 usb, phy_config all OK. pt page v0.4 board_hal row updated.
- **Start next session with:** `nrf24_probe init` + `timing --rt 3` on a real Pi 3; then `proto_env_t` on Linux.

### 2026-10-18 — Pi 3 instead of the Pico 2: impact analysis + team page
- Santiago: the team wants a Raspberry Pi 3 in the build; asked for an analysis with subagents (code inventory + web
  research). Finding: every Pi 3 (B/B+/A+) has a WiFi/BT chip, which the rules (p.6) ban "even unused"; CM3+ has none.
  Santiago then: assume we can disable or desolder the chip and use the Pi 3; make a page to share with the team.
- Page "Team C Pi 3 Switch" v0.1 (`radio/pi3_impact.html`, artifact Q5EZxmB1HhcbiQhs2menMw; PDF in `briefs/` + Windows
  folder): at-a-glance table, variant pick (A+), power tree (boost, fuel gauge, runtime), Pi pin map, software port,
  Linux timing, goodput (107 → 97 / 91 / 73 kbps), reboot sim results, mechanics, BoM delta, owners. Atenea Q22 drafted.
- Simulator: `--reboot-down S` and test T19 (MRM as T14, receiver down 30 s → 90.8 s; 10 s → 78 s; Pico 60.5 s).
- Santiago then: update the other pages for the Pi 3 too. Republished brief v0.11, hw v0.5 (Pi 3 + SP4 HAT, boost,
  fuel gauge, BoM 70–90 €), pt v0.4 (Linux architecture, SD store, FatFs on the raw stick, lzma now possible);
  rewrote the KiCad brief for a HAT; HANDOFF_ET v0.5; DECISIONS D-H1; TEST_PLAN T0 step 5 + T2 frame gap; READMEs.
  PDFs re-exported. NM spec unchanged (no Pico in it).
- Checks: fw 244, proto 21 scenarios + 109 usb, phy_config all OK.
- **Start next session with:** Q22 answer? which Pi 3 variant and how many boards? then port the HAL to Linux.

### 2026-10-17 — Opus review fixes; NM interop spec; protocol specs section
- Santiago asked for Opus reviewers on the whole project, then to fix their findings (commit a4bbad7 + this one):
  link (duplicated tail after a late HELLO, done without END, ACK sent mid-burst, POLL frame for lost ACKs), driver (COT
  overflow, SETUP_AW before the addresses, CW/PLL_LOCK bits masked, channel change via standby), codec (streaming, 4 KB
  buffers instead of whole-file RAM), NM (64 chunks, stale `have`, whole-file CRC before "complete"), radio model
  (header counted as payload + frame gap → 107 kbps not 159; 30 ms slots; BLE advertising channels out → 37 hops;
  two-ray near-far; conservative planning case MRM +0.9 / NM −3.1 dB), sim hop clocks with drift (T14 realistic 58 s,
  T14b stress, T15–T17). USB: Mac/Windows sticks (GPT, UTF-8 names, write-protect); we bring our own sticks.
- Santiago asked for a protocol-specs section, especially the NM spec to share with the other teams: `radio/NM_SPEC.md`
  v1.0 (RF_CH 77, registers in hex, frame, Trickle rules, CRC-16 check 0x29B1, 3-frame test vector, interop test) and
  its page (NM Interop Spec artifact); sim T18 decodes the test vector. pt v0.3.7 has the "Protocol specs" table
  (NM spec, frames.h/link.h, phy_config → nrf24_config.h, nrf24.h, codec.h, usb_msc.h, nm_log.h). Brief v0.10, hw v0.4.4
  (role switch, U.FL secured). `NM_PHY_PROPOSAL.md` → pointer; TEST_PLAN T16 written out; PDFs re-exported (4 pages).
- Checks: fw 244, proto 20 scenarios + 109 usb, phy_config all OK, workbook = Python (0 dB over 28 scenarios),
  usb-xcheck (bare FAT16/32, MBR, GPT) OK. Santiago then asked to tidy CLAUDE.md/README and leave the repo clean:
  Calendar, Status and Next up deduplicated; README status updated; only `main`, no worktrees.
- **Start next session with:** NM spec shared with the teams? order placed? T0 at all four steps and at 3.0 V.

### 2026-10-16 (night) — relay log, usb_msc started, 20 dBm rechecked (A/B), NM diagrams
- Relay log: `nm_gossip` keeps a trace (first/last heard, broadcasts, per-chunk times); `nm_log.c` formats
  NM_LOG.TXT; the sim writes one per node (`build/nm_logs/`) and checks them (T10).
- usb_msc: portable module over FatFs R0.15a (LFN, exFAT, cp850, fixed 11-Dec-2026 timestamp): largest root .txt
  (skips hidden, "._", our log), 4 KB chunked load to a flash sink, save via `.part` + read-back CRC + rename
  (found by the tests: a failing stick left a truncated final file). 96 host checks (FAT16/32/exFAT, full, fault,
  unplugged) + pyfatfs cross-check. Pico glue skeleton + bench checklist in `proto/port/pico/`.
- 20 dBm recheck (Santiago: "apparently we wouldn't need to hop"): EN 300 328 V2.2.2 non-FHSS = 20 dBm AND
  10 dBm/MHz PSD (cl. 4.3.2.3) + frame-based LBT above 10 dBm; EU SRD decision same density. Kept both: A default,
  B built (profile, driver per-profile COT/idle/hop, 41 new fw checks → 235; S27–S28; workbook 28 scenarios, 0 dB),
  Atenea Q11 drafted. Pages: brief v0.9 (A/B table, NM diagram), pt v0.3.6 (NM sequence + node flowchart, relay
  log, usb_msc), hw v0.4.3 footer. Mermaid: a ";" inside a sequence label breaks it (fixed).

### 2026-10-16 (close) — Atenea Q3 answered yes; every team at 20 dBm
- Santiago: assume every team uses 20 dBm e.i.r.p. → they hop too (narrowband needs FHSS for 20 dBm). Hop set opened
  to all 40 even channels 2–80 (no fixed channels to avoid); near-far back to the equal-power ratios: ≥ 10 m between
  boxes; random hop collisions estimated (12 % of pairs) and simulated (T14, 30 % loss both ways: 81 s). D-R4 fixed
  plan → fallback only. Pages: brief v0.8, pt v0.3.5.
- NM status (answered in chat): NM_COMMON + Trickle gossip, 8 nodes in 8.3 s (17 s harsh); 100 m hop +9.9 dB, ~177 m
  max with −10 dB obstruction; risks = other teams' chips (must speak nRF24 ESB) and rim spacing > ~150 m
  (then a shared 20 dBm hopping NM). D-R3 agreement + interop day are the open items.
- NM proof (rules): a team wins NM by "delivering a copy of the NM-file from at least one of their node devices",
  byte-identical, uploaded to USB in 3 min after STOP; bonus needs one prior individual success (QM/Pretest/SRI).
  Our gossip gives every node a full copy. To do: Atenea Q9 (output name/encoding), write the file to flash as soon
  as it completes, optional relay log on the USB stick (offered to Santiago).
- Santiago: Q3 confirmed, 20 dBm e.i.r.p. for our hopping design is allowed in writing. D-R6 status → confirmed;
  the "written confirmation" items are closed (DECISIONS, ATENEA_QUESTIONS, workbook, brief v0.7.2, CLAUDE.md).
- **Start next session with:** order placed? T0 at all four steps and at 3.0 V; teams told (≥ 15 m)?

### 2026-10-16 (end) — low-battery countermeasures; everything on `main`
- Santiago asked whether a 3.3 V LDO works from a 3.0–4.2 V cell, or should sit after the 5 V boost / use a 5 V
  battery. Answer: LDO from the cell is right (after the boost ~60 % efficient + ripple at the PA; no 5 V cell).
- Santiago: add the countermeasures to the docs anyway and keep one branch (`main`). Added to HANDOFF_ET (Power),
  TEST_PLAN T0 (output at 3.6/3.3/3.0 V), KiCad brief (ideal diode LM66100, LDO dropout spec, low-battery row,
  buck-boost option), pages brief v0.7.1 / hw v0.4.3 / pt v0.3.4 (battery check in ui/store); PDFs re-exported.
- Branch `worktree-fhss-20dbm` fast-forwarded into `main` and deleted on GitHub.
- **Start next session with:** written yes on Atenea? order placed? T0 at all four steps and at 3.0 V; teams told (≥ 15 m)?

### 2026-10-16 (later) — 20 dBm hopping made the SRI/MRM baseline
- Santiago: a professor said yes to 20 dBm e.i.r.p. → make D-R6 the baseline (not a draft). Atenea Q3 now asks for
  the yes in writing (rules: oral comments don't override the written rules); not blocking.
- New finding at 20 dBm next to 10 mW teams: hops 5 MHz away (−38 dB) would drown them → hop guard widened to ±5 MHz
  (27 channels, nearest 6 MHz, −50 dB); still needs **≥ 15 m between our boxes and theirs** at MRM (51.9 dB at 10 m).
- Relabelled S21–S26 (baseline / fallback), near-far printout for 20 dBm, workbook rebuilt (0 dB diff); phy_config
  profiles retitled (TEAM_FHSS = SRI/MRM, TEAM_250K = QM/bench/fallback); fw 194 checks; sim 13/13 (T12 35.9 s,
  T13 53.8 s). DECISIONS, TEST_PLAN v0.5, Q3, handoff, NM note, READMEs. Pages: brief v0.7, hw v0.4.2, pt v0.3.3; PDFs.
- **Start next session with:** written yes on Atenea? order placed? T0 at all four steps; other teams told (≥ 15 m)?

### 2026-10-16 — 20 dBm with frequency hopping (D-R6 draft)
- Santiago: a teacher mentioned we could qualify for 20 dBm e.i.r.p.; asked how, which module, how to know, then
  asked to add the scenarios and update the whole project. Also asked for a HW/SW stack walkthrough and the power
  tree (answered in chat: Pico VSYS via diode, radio LDO, 5 V boost for the stick, MCP73831 USB-C charging).
- Checked primary texts: CNAF UN-85 a)/b) (CNAF 2013 notes, same structure in 2017) and ETSI EN 300 328 V2.2.2
  cl. 4.3.1. Only adaptive FHSS with LBT gives 20 dBm without a duty cap. Rules: oral comments don't override the
  written rules → Atenea Q3 in writing, cc Prof. Umbert.
- Built (proposal, not decided): `linkbudget.py` S24–S26 + FHSS goodput; workbook rebuilt (0 dB diff, FHSS block in
  Throughput); `phy_config.py` TEAM_FHSS + EN 300 328 checks (all OK); driver power cap per profile + `nrf24_cca`,
  hop order, COT/idle (194 checks); sim `--fhss` with T12/T13 (13/13 pass); DECISIONS D-R6, TEST_PLAN v0.4 (T17,
  T18), Q3 rewritten, handoff v0.4, NM note, READMEs. Pages: brief v0.6, hw v0.4.1, pt v0.3.2 republished; PDFs.
- Module answer: keep the SP4 (it is a +20 dBm module); the 2G4M27D would be legal while hopping but not at 10 mW.
- **Start next session with:** Atenea Q3 answer? order placed? T0 at all four steps.

### 2026-10-13 — Antenna + module decided: one omni on the E01-ML01SP4
- Santiago and Marcos reviewed the 2.4 GHz options. Antennas can't change between competition modes.
- Explained why antenna gain matters under the e.i.r.p. cap (RX gain is free; the E01 can't fill the cap
  with a low-gain antenna; patches also reject neighbours sideways). Vistronica VIS1797 (generic
  NRF24L01+PA+LNA, Colombian shop): drop-in but unverified chip and optimistic −104 dBm; not added.
- Fixed-antenna comparison: patches risk NM (aiming, rim corner, tuning); one omni is simplest. The
  E01-2G4M27D (−99 dBm) was rejected by Santiago: ~+9 dBm floor + 3 dBi antenna exceeds 10 dBm.
- **Decided (Santiago, with Marcos): one Molex 146153-0100 flex omni + one Ebyte E01-ML01SP4 per box**
  (D-R2c, D-R5c). SP4 datasheet: −96 dBm @250k, +20 dBm max, 120/26 mA, IPEX on the module.
  Margins: SRI +26.0, MRM +3.4 (+8.3 at 1.0 m), NM +9.9 dB (S21–S23; workbook 0 diff).
- Firmware: power clamp (init refuses, write_reg clamps RF_PWR above −18 dBm), 124 checks. phy_config: SP4 + omni
  at 3 dBi peak ≤ 9.5 dBm e.i.r.p.; BENCH_WHIP dropped. Docs: HANDOFF_ET v0.3, KiCad brief (one SP4, no patches),
  TEST_PLAN v0.3, Atenea Q10 not needed. Pages: brief v0.5, hw v0.4, pt v0.3.1 republished; PDFs re-exported.
- **Start next session with:** order placed? who builds the SP4 breakout? CST answer from the radio teacher.

### 2026-10-09 (evening) — 2.4 GHz port finished
- Santiago asked to finish the "Next up" and how a single omni for RX/TX would look.
- Single omni: −4 dB on every link (E01 can't fill the 10 dBm cap without antenna gain; RX loses the patch gain):
  MRM 260 m +0.4 dB, NM +6.9 dB. Recorded in D-R5b with a patch + omni middle option. Not decided.
- Firmware: nRF24 driver + mock + 138 checks; phy_config rewritten for nRF24 (4 profiles, all checks OK);
  RFM69 driver, SX1231 mock and dc_guard removed. Protocol: 32 B frames (DATA 28, HELLO name 21, NM chunk 25),
  nRF24 airtime, 250 kbps; sim 11/11 pass, no-compression case now delivers all 10 000 lines (73 s).
- Docs: NM PHY v0.2, test plan v0.2 (T0 output-power gate, T14 survey, T15 near-far), ET handoff v0.2 (radio LDO,
  2 × E01 pin map), KiCad brief (2 footprints, patch boards + tuning coupon), README.
- Republished brief v0.4, hardware v0.3, protocol v0.3; PDFs re-exported to `briefs/` and the Windows folder.
- **Start next session with:** antenna decision (patches / omni / mix), order placed?, ET pin map → Pico HAL.

### 2026-10-09 (later) — 2.4 GHz switch
- The other 3 teams want 2.4 GHz for all modes; Santiago: drop 868. 4 teams in total. Two antennas per box allowed.
- Haiku agents swept our files/web; a Sonnet agent picked the module from primary datasheets. Found in the rules:
  MRM is simultaneous (decisive for 2.4 GHz), NM round is 5 min.
- RT pick: Ebyte E01-ML01DP5 at ~+7 dBm + pad; 250 kbps everywhere; two vertical FR4 patches per box (one E01 each).
  MRM 260 m margin drops to +4.4 dB (from +13.9 at 868): antenna height and Atenea Q3 (FHSS 100 mW) are the levers.
- Added S16–S20 + near-far/channel-plan printout to `linkbudget.py`; workbook rebuilt, formulas = Python (0 diff).
  New D-R1b/D-R2b/D-R4 draft/D-R5b; old 868 records marked superseded. Atenea Q2 obsolete, Q3/Q4 rewritten, Q10 added.
- **Start next session with:** order placed? T0 output measurement; then redo the stale docs/firmware list above.

### 2026-10-09
- Andrian is starting band research: data/time, bandwidth, noise and interference per band,
  EIRP, spectral efficiency, modulation. Most of it is already in the workbook. Still open:
  measuring interference on campus (SDR/analyser survey) and 4-GFSK as an option (Si4463 only).
  Offered him a research map or a Noise & Interference sheet; no answer yet.
- Created the public GitHub repo `mtp-f26-teamc` (Santiago: OK if other teams see it). Excluded `docs/`
  and added `briefs/` (PDF exports), a README, and a sample-generator fallback to repo text when
  the course PDFs are missing (2.67×; all 11 sim tests still pass).
- Antennas: the RFM69HCW has none (only a 50 Ω ANT pad). Shortlist added to D-R5: Molex 211140 flex,
  Taoglas FXP895 flex, Linx ANT-868-HETH helical, Ignion NN chip. Wire λ/4 (86 mm) stays the QM antenna.
- Santiago opened the course AN5142 .xls (f0 = 2467 MHz) thinking it was ours. Built
  `AN5142_course_layout_869MHz.xlsx`, which reproduces the course example to 2e-13 dB. The 869 MHz baseline
  gives margins of SRI +36.7, MRM +13.9 and NM +20.5 dB, matching linkbudget.py. No Excel or LibreOffice here,
  so the original .xls can't be edited with its formulas kept.
- Purchase recommendation: Adafruit RFM69HCW breakout (PID 3070) for bench + QM, kept for the final
  so the QM module stays the same. €13.65 excl. VAT at Opencircuit, 10–12 days delivery: order by 16-Oct. Recorded in D-R2.
- Antenna pick: wire for QM, Molex 211140-0100 for the final (buy 4 + 3 u.FL connectors). Recorded in D-R5.
- Radio brief v0.3 and hardware page v0.2 republished (Adafruit breakout, antenna, shopping list,
  cost ≈€55–65 with lab PCB). PDFs re-exported to `briefs/` and the Windows folder; old versions removed.
- Wrote `hw/KICAD_SESSION_PROMPT.md` for a new session to design the carrier PCB with the KiCad MCP.
- Now a git repo: background sessions edit in a worktree (`.claude/worktrees/`, ignored). Santiago
  allowed pushing early commits straight to main.
- End of day: radio driver 154 checks, sim 11/11 scenarios, phy_config all checks OK.
- **Start next session with:** the KiCad prompt, or the outcome of Fri 16-Oct (sign-off, order placed?).

### 2026-10-07
- Read the full competition rules for hardware constraints. Key ones: one micro module only; no
  WiFi/BT chip, even unused (so no Pico W/ESP32); USB file I/O during a foil-wrapped setup,
  so ≥1 MB on-board storage is needed; drop test; Tx/Rx button + blinking LED; no node-position switch.
- Published the RT hardware suggestion for ET: Pico 2 (RP2350, non-W) + RFM69HW/HCW-868 on a
  custom 2-layer carrier, PIO-USB host on USB-A, 18650 + MCP73831, 5 V boost only for the stick,
  ≈€30–55/device. It is a suggestion, since ET owns the micro choice.
- Added Atenea Q6 (USB through the foil) and Q7 (micro+radio combo boards).
- Published the RT protocol/firmware suggestion for PT. Measured compression on English text in 100 B lines:
  deflate stream ≈3.0× (UTF-16 ≈4.7×), 4 KB blocks 2.2×. At ~3× the file takes ≈40 s instead of 119 s,
  so ≈9 rounds/h fit the duty limit instead of 3. NM proposal: Trickle gossip (RFC 6206), no routing.
  Added Atenea Q8 (role switch) and Q9 (encoding, output file name).
- Built the PC protocol simulator in `proto/`, which runs the same C protocol code the Pico
  will run. All 11 tests pass, and the main scenarios were checked over 20 seeds:
  10k lines in ≤38 s at 5 % loss, ≤50 s with fades plus a 10 s jamming attack, reboots resume,
  NM far end in ≤14 s (10 nodes). Without compression, only 9 643 lines.
  The sim found a bug: fixed timeouts broke the 38.4 kbps fallback (883 lines). Timeouts now
  scale with bit rate, and the fallback delivers 10k lines in 92 s.
- Exported the 3 pages (HTML + PDF, light theme for print) to
  `C:\Users\santi\Documents\Máster\3er Cuatri\MTP\Team C briefs\`. Re-export after republishing.

### 2026-10-04
- Created this CLAUDE.md (team, calendar, layout, status, log).
- Santiago adopted the RT recommendations as the working baseline (868 MHz + RFM69HCW).
- Built `radio/phy_config.py` (register profiles, CNAF fit, duty budget), `radio/fw/` driver +
  154 passing host tests, and the decision/handoff/NM/test-plan/Atenea docs.
- Finding: duty cycle, not range or rate, is the binding constraint (≈3 rounds/h/box).
- Published radio brief v0.2 (baseline, duty budget, ET handoff, NM PHY, test plan, questions).
- Added baseline scenarios S13–S15 to `linkbudget.py` and rebuilt the workbook (15 scenarios;
  formulas recalculated with `formulas`, zero difference vs Python).
- **Start next session with:** what came out of Fri 9-Oct (sign-off? other teams' bands?
  Atenea answers? ET micro choice?), then log it and update Status.

### 2026-10-03
- Read Team C's Project Definition from Drive; mapped sub-teams and RT scope.
- Found the Sept-18 advisory zip diverges from the real PD (dates, team, decisions).
- Built `radio/` workpack: `linkbudget.py`, `build_workbook.py`, link-budget xlsx
  (formulas verified against Python), and published the radio brief artifact.
- Proposed (not decided) 16-Oct band/module decision date.
