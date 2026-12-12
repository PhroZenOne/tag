# Phone-free separation alarm (tag + base)

## Goal
A small tag on an item and a base unit in a bag or pocket. The base beeps or vibrates when a tag gets separated from it. No phone needed.
First use case: climbing brush + chalk bag. Keep it general-purpose: one base, several tags.

## Architecture
- **Tag:** BLE advertiser only (battery + SoC + antenna, no buzzer). **Design target: as small as possible** (smallest available cell and SoC package). **CR1025** coin cell (10 × 2.5 mm, ~30 mAh), user-replaceable, in a holder. **Battery life target: 6 months.**
- **Heartbeat:** each heartbeat is a burst of **3 advertising events** a few ms apart, which guards against single-packet loss and body shadowing. **Proposed interval: 15 s** (from the power budget below; confirm against the chosen SoC's datasheet). BLE legacy advertising tops out at a 10.24 s interval, so the firmware wakes on a timer and sends the burst as one-shot advertising.
- **Tag power budget:** 30 mAh with ~70% usable (cold, pulse loading, self-discharge) over 6 months ≈ 4.8 µA average. Sleep with the timer running ≈ 1.5–2 µA, which leaves ~3 µA for heartbeats. At ~15 µC per advertising event, that's ~45 µC per 3-event heartbeat, or one heartbeat per ~15 s.
- **Base:** BLE scanner + buzzer + vibration motor + accelerometer + button. Bigger battery (AAA or rechargeable). Learns each tag's heartbeat timing and scans only in a short window around each expected heartbeat, so it doesn't have to scan continuously.
- **Logic:** alarm when **two consecutive heartbeats are missed** from a tag (at a 15 s heartbeat, the alarm comes ~30–45 s after separation), gated on base motion. Snooze and vibrate-only mode. (The earlier averaged-RSSI and short/med/long sensitivity ideas are on hold, since one sample per minute is too sparse for RSSI averaging.)
- No phone app in v1. Keep BLE so one can be added later.

## Hardware plan
- **Tag SoC: Nordic nRF52805, WLCSP28 (MPN nRF52805-CAAA-R7)**, decided 2026-12-11. Sleep current 1.1 µA with RTC and RAM, about 10 external passives, package designed for 2-layer boards. Use the internal RC oscillator (no 32 kHz crystal) unless testing shows the timing drift is a problem. The 20-week lead time means prototype quantities need ordering early. See `docs/soc-comparison.md`.
- **Base SoC: Nordic nRF52832 QFN48 (nRF52832-QFAA)**, decided 2026-12-12.
- **Base power: 1×AAA + boost converter**, decided 2026-12-12. Boost is Microchip MCP1624 (LCSC C128443) set to 3.0 V: JLCPCB doesn't stock TI's TPS6109x. Its 19 µA typical no-load current costs base battery life (roughly 50 µA from the cell).
- **All parts are chosen from JLCPCB stock** (checked 2026-12-12; every BOM line has an LCSC number). The CR1025 holder was switched from MPD BHX1-1025-SM (6 in stock) to MYOUNG MY-1025-01 (192 in stock).
- **Assembly: JLCPCB PCBA.** Fab is **JLCPCB** (it replaces PCBWay as the primary choice). Prefer parts from JLCPCB's own parts library (LCSC numbers); global sourcing where needed (e.g. nRF52805).
- **Panel:** tags and base share one panel (1 base + 10 tags, 5 per row) with snap-off mouse-bite tabs, made with KiKit.
- **Tag shape (2026-12-12): rectangle 26 × 11 mm.** The short side is set by the CR1025 cell (10 mm) + 0.5 mm each side. Holder is the **MYOUNG MY-1025-01** metal clip (LCSC C5457114, JLCPCB stock) on the bottom, legs along the long axis; the clip is + only and a 5.6 mm round bare-ENIG pad is the cell's − contact. Chip antenna at the +x end (copper-free from x = 8.5 mm). SWD through a TC2030-IDC-NL footprint at the −x end, holes clear of the clip and the cell. **Program with the cell removed** anyway: VCC connects straight to the cell, so powering from the probe with a cell fitted would charge it.
- **Base: 62 × 26 mm**, 1×AAA MYOUNG BH-AAA-A1AJ001 (LCSC C5290189, through-hole, JLCPCB stock; spring end = −) on the bottom, TI SWRA117D PCB antenna along one short edge, Tag-Connect TC2030-IDC-NL for SWD (the user owns this cable).
- Tag antenna: start with a chip antenna, using the coin-cell can as RF ground. Follow the vendor reference layout closely. RF tuning is done by hand or by a consultant.
- Leave antenna matching components tunable (DNP option on some boards).

## Tools & workflow
- KiCad 10 (text files under git). No KiCad MCP server (decided 2026-12-12): work with the files directly, use `kicad-cli` for ERC, DRC and exports, and script board changes with `pcbnew` in KiCad's bundled Python (`C:\Program Files\KiCad\10.0\bin\python.exe`). Revisit if editing schematics as text gets slow or error-prone.
- **Hardware is generated** from `hw/gen/design.py` (parts, MPN/LCSC, pin-to-net map, placement, `FIXED` parts the overlap resolver must not move). `sh hw/gen/check.sh` regenerates `hw/lib`, both schematics, any **unrouted** board, the panel (`hw/panel`) and the JLCPCB files (`hw/fab/out`), then runs ERC/DRC with schematic parity. Change `design.py`, not the generated files.
- **Routing (2026-12-12):** both boards are autorouted with Freerouting (CLI build at `~\tools\freerouting\cli\freerouting-cli.exe`, its own bundled runtime). `python hw/gen/route.py tag|base` exports DSN, routes, imports, adds GND stitching vias and island-fix vias, refills and saves. `gen_pcb.py` refuses to overwrite a board that has tracks; to change placement use `gen_pcb.py --force=tag` (or `=base`), then re-run `route.py` for that board. After routing: run DRC on the board **and** on the panel (`kicad-cli pcb drc --refill-zones`), since the panel check catches copper near the snap-off holes.
- Net classes per board are in `gen_pcb.py` (`NETCLASSES`): tag default 0.1 mm (to escape the 0.4 mm WLCSP), power 0.15 mm, RF 0.3 mm; base default 0.15, power 0.2, RF 0.3. Copper stays 0.5 mm from board edges; mouse-bite holes are centred on the edge.
- Every part gets an `MPN` field (and `LCSC` where JLCPCB stocks it).
- JLCPCB: Standard PCBA (needed for 0201 and the 0.4 mm WLCSP), 2 layers, 0.8 mm, ENIG. Rules are in each `.kicad_pro` (0.1/0.1 mm, 0.45/0.2 mm vias).
- Panel: tabs only on the tags' long sides and on the base's top and left edges, never on an antenna end. Check part rotations in JLCPCB's placement preview.
- Firmware: Zephyr / nRF Connect SDK.

## Market & compliance (Sweden/EU only)
- CE via RED self-declaration: EN 300 328, EN 301 489-1/-17, EN 62368-1, EN 62479. Also RoHS.
- Producer registration with Naturvårdsverket (WEEE + batteries, via a PRO). GPSR: risk assessment, Swedish instructions/warnings.
- From 18 Feb 2027, batteries must be end-user replaceable without special tools.
- Avoid the "Bluetooth" name/logo unless SIG-listed.

## Working rules
- Ask before changing the architecture or major parts.
- Prefer simple, low-power, manufacturable choices. Flag anything that increases cost or compliance risk.
