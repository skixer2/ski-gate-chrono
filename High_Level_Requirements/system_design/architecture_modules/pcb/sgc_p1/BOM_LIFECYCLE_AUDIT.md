# BOM Lifecycle Audit — sgc_p1 rev A
Date: 2026-11-29 · Method: Octopart stock/lifecycle sweep via r.jina.ai + manufacturer pages · Confidence graded per line.

## ALERTS

| Part | Refs | Status | Evidence | Action |
|---|---|---|---|---|
| **Bosch BME688** | U-sensors | **ALERT — effectively EOL/NRND** | Octopart: NO stock at authorized distributors; Bosch site promotes BME690 (successor) in its place | JP decision: (a) BME690 (verify footprint pin-compat before committing — NOT assumed drop-in), (b) broker-buy BME688 (price spike), (c) drop gas function |
| **Bosch BMM150** | U9 | **VERIFY AT ORDER** | Octopart bare-die authorized stock unclear; search surfaced BMM350 (successor family). Bosch page inconclusive via reader | Re-check authorized stock at PO time; BMM350 is NOT assumed pin-compatible |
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
