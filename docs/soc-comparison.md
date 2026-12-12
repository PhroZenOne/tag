# Tag SoC comparison

Researched 2026-12-11. Prices and stock change quickly, so check distributor pages before ordering. Figures marked *est.* are my own estimates, not from a datasheet.

## Context
- Tag: broadcaster only. Cell: CR1025 (~10 mm across, ~30 mAh). Life target: 6 months. Heartbeat: a burst of 3 advertising events about every 15 s.
- The coin cell sets the board size (a ~11–12 mm round PCB). Each SoC is competing for roughly 100 mm² on one side, shared with the chip antenna and its keep-out area.
- At this heartbeat rate, **sleep current is the biggest battery cost**. Every 1 µA is about a fifth of the ~4.8 µA budget.

## Candidates

| | Renesas DA14531 | Nordic nRF52805 | Nordic nRF54L15 | SiLabs EFR32BG27 | TI CC2340R5 |
|---|---|---|---|---|---|
| Smallest package | WLCSP17, 1.7 × 2.05 mm, 0.5 mm pitch | WLCSP28, 2.48 × 2.46 mm | CSP47, 2.4 × 2.2 mm | WLCSP, 2.3 × 2.6 mm | WCSP (YBG), 2.2 × 2.6 mm |
| Die area | 3.5 mm² | 6.1 mm² | 5.3 mm² | 6.0 mm² | 5.7 mm² |
| Sleep with timer running | 1.8 µA, all RAM retained (datasheet). About 0.9 µA claimed with less RAM | **1.1 µA**, RTC + RAM | 0.7–1.7 µA (product page range) | 1.6 µA EM2, 64 kB RAM | **0.71 µA**, RTC + full RAM, DC/DC |
| External parts | Few: 32 MHz crystal, buck/boost inductor, decoupling. No 32 kHz crystal needed | ~10 passives per Nordic (incl. crystal + 2 load caps). Reference layout 9.5 × 8.8 mm | Crystal, DC/DC inductor, matching network, decoupling (*est.* ~10–12) | 38.4 MHz crystal, inductor, matching network, decoupling (*est.* ~12–15) | 48 MHz crystal, inductor, matching network, decoupling (*est.* ~10–12) |
| SoC + parts area | *est.* 12–15 mm² | *est.* ~20 mm² | *est.* ~20 mm² | *est.* ~22–25 mm² | *est.* ~20 mm² |
| PCB process | 0.5 mm pitch, routable on a normal 2-layer board | Nordic designed this package for 2-layer boards | Finer pitch, may need microvias/HDI (**to check**) | Check pitch | Check pitch |
| Firmware | Renesas SDK6 (Keil/e²studio). **No Zephyr** | Zephyr / nRF Connect SDK, fully supported. 192 kB flash / 24 kB RAM is enough for a broadcaster | nRF Connect SDK, first-class support | Upstream Zephyr boards exist; Silabs calls it community-level. Main stack is Simplicity SDK | TI's own fork of Zephyr only, not mainline; 34 kB RAM is tight |
| Price | ~$1.07–1.10 @ 4k (DA14531-01000OG2) | ~£1.33 / €1.46 / $1.49 @ 1.5k (nRF52805-CAAA-R7) | ~$1.93 @ 7k; ~£2.95 for one | ~$1.54 @ 1k; prices vary widely | Not found |
| Availability | In stock at DigiKey | Orderable; **20-week lead time**; Future shows no factory stock | In stock at DigiKey/Farnell; 20-week lead time | Mixed. Some variants discontinued at DigiKey | Not checked |
| Notes | -01 ROM variant has no Central/Observer, so it can't be the base chip | Same family as nRF52832/840 for the base | Same toolchain as an nRF54L base; overkill for a tag | Has a boost converter for 1.5 V cells, which doesn't matter for a 3 V lithium coin cell | Lowest sleep current, highest toolchain risk |

The nRF54L05 and nRF54LS05A are only confirmed in QFN packages (5 × 5 mm or larger), so they aren't candidates for the smallest tag.

## Estimated battery effect (CR1025, ~4.8 µA usable budget)
Leftover current for heartbeats after sleep:
- CC2340R5 (0.71 µA): ~4.1 µA
- nRF52805 (1.1 µA): ~3.7 µA
- BG27 (1.6 µA): ~3.2 µA
- DA14531 (1.8 µA, full RAM): ~3.0 µA. Better if less RAM is retained.

Energy per advertising event and peak transmit current aren't compared yet; they come next and need datasheet numbers. Peak current matters because a CR1025 has high internal resistance, so the tag needs a buffer capacitor (e.g. 22–47 µF in 0603/0805) whichever SoC is chosen.

## Decision (2026-12-11): nRF52805 WLCSP for the tag
Reasoning as recommended below.

## Recommendation
**nRF52805 WLCSP for the tag.** It has the second-lowest sleep current, a package Nordic designed for 2-layer boards, and the same Zephyr toolchain as a Nordic base. It costs about $1.5.
- **DA14531:** physically smallest and cheapest, but it uses a separate non-Zephyr toolchain and has higher full-RAM sleep current. Its ~5–8 mm² saving is small next to a ~100 mm² board.
- **CC2340R5:** best on paper for battery life. Worth a look only if the toolchain risk is acceptable.
- **Lead time:** 20 weeks on Nordic parts. Order prototype quantities early, or use a module or dev kit for the first prototype.

## Sources
- Renesas DA14531: https://www.renesas.com/da14531 · datasheet https://cdn.sparkfun.com/assets/4/6/c/b/1/DA14531_datasheet.pdf · DigiKey https://www.digikey.com/en/products/detail/renesas-electronics-corporation/DA14531-01000OG2/20370546 · SDK6 docs https://lpccs-docs.renesas.com/lpc_docs_index/DA145xx.html
- Nordic nRF52805: https://www.nordicsemi.com/Products/nRF52805 · product brief https://cd0.nordicsemi.com/-/media/Software-and-other-downloads/Product-Briefs/nRF52805-SoC-PB.pdf · DigiKey UK https://www.digikey.co.uk/en/products/detail/nordic-semiconductor-asa/NRF52805-CAAA-R7/12326516
- Nordic nRF54L15/L05: https://www.nordicsemi.com/Products/nRF54L05 · https://www.nordicsemi.com/Products/nRF54LS05A · DigiKey UK https://www.digikey.co.uk/en/products/detail/nordic-semiconductor-asa/NRF54L15-CAAA-R/24773461 · Future https://www.futureelectronics.com/p/semiconductors--wireless-rf--transceiver-ics/nrf54l15-caaa-r-nordic-semiconductor-4204801
- SiLabs EFR32BG27: https://www.silabs.com/wireless/bluetooth/efr32bg27-series-2-socs · datasheet https://WWW.SILABS.COM/documents/public/data-sheets/efr32bg27-datasheet.pdf · Zephyr board https://docs.zephyrproject.org/latest/boards/silabs/radio_boards/xg27/doc/bg27_rb4111b.html · DigiKey https://www.digikey.com/en/products/detail/silicon-labs/EFR32BG27C320F768GJ39-B/21300092
- TI CC2340R5: https://www.ti.com/product/CC2340R5 · datasheet https://www.ti.com/lit/gpn/cc2340r5 · Zephyr status https://e2e.ti.com/support/wireless-connectivity/bluetooth-group/bluetooth/f/bluetooth-forum/1654229/cc2340r5-cc2340r5-zephyr-ble-peripheral-support-status-for-minimal-custom-gatt-app
