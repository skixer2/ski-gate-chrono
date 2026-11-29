# BOM Lifecycle Audit — sgc_p1 rev A
Date: 2026-11-29 · Method: Octopart stock/lifecycle sweep via r.jina.ai + manufacturer pages · Confidence graded per line.

## ALERTS

| Part | Refs | Status | Evidence | Action |
|---|---|---|---|---|
| **Bosch BME688** | U13 | **RESOLVED 2026-11-29 → BME690 adopted then set DNP (JP GO)** | Pin table verified identical (BST-BME690-DS001 == BME688: GND/CSB/SDI/SCK/SDO/VDDIO/GND/VDD), same 8-pad LGA → footprint reused. Note: BHy2 fw pack must support BME690 | Populated decision reversed to DNP same day (357213d): no F-requirement for gas/RH (F23 barometric = BMP390L); v1 BHy2 pack needs no BME68x driver. Footprint stays for a future weather variant. |
| **Bosch BMM150** | U12 | **RESOLVED 2026-11-29 → BMM350 adopted (JP GO)** | BST-BMM350-DS002-29: 9-ball WLCSP 1.28×1.28 P0.4 h0.5, I2C/I3C (fits M3 I2C), VDD 1.72-3.6 V. New footprint + ball map (ADSEL→GND legacy addr, CRST 2.2 µF C27, BYPASS 100 nF C28, INT unwired) | Applied in 0bba54a |
| SK6812-mini | J4 chain (DNP v1, off-board) | Minor | Octopart shows non-authorized lines only; LCSC C114586 carries it | Order from LCSC when v2 needs it |

## CONFIRMED ACTIVE + IN STOCK (2026-11-29)

| MPN | Ref | Octopart |
|---|---|---|
| u-blox ANNA-B402 | U1 | In Stock (re-check u-blox lifecycle page at PO) |
| TI BQ25120A (YFP) | U3 | In Stock |
| ADI MAX17048 | U4 | In Stock (3 distributors) |
| Bosch BHI260AP | U8 | In Stock |
| Bosch BMP390L | U13 | In Stock |
| Macronix MX25R1635F | U7 | In Stock |
| Lumissil IS31FL3194 | U6 | In Stock |
| TI TXS0102 | U11 (DNP) | In Stock |
| GCT USB4085-G6A | J1 | In Stock |
| Nexperia PMEG4005EPK | D5 | In Stock |
| SiTime SiT1532 | Y1 | In Stock |

## GENERIC (no lifecycle risk)
R/C/L passives (0402/0603 standard values), BAT42WS (multi-source), SS34 (generic, TBD-JP), JST-SH battery/piezo connectors, mounting hardware, LDC1612 (TI, DNP v2, active line).

## Notes
- Sweep ran from gateway (octopart via r.jina.ai reader); manufacturer lifecycle badges did not render through the reader — stock signals + successor-promotion are the graded evidence above.
- BME688 presence on this board was already flagged for sensor-zone keepout; if BME690 is adopted, redo its keepout + footprint check.
