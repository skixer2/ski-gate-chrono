# SGC P1 Post-LED-Strip-Removal Audit — DeepSeek V4 Pro
**Date:** 2026-12-04 20:50 UTC  
**Auditor:** hf/deepseek-ai/DeepSeek-V4-Pro (subagent, read-only)  
**Scope:** Netlist→Schematic→PCB consistency after LED-strip removal pass  
**Files audited:** sgc_netlist.py, all 6 .kicad_sch sheets, sgc_p1.kicad_pcb, validate_sgc_p1.py, PLACEMENT_PLAN.md, placement_check.py

---

## Finding #1 — Netlist↔Schematic Consistency: PASS ✓
**Severity:** INFO

Evidence:
- `validate_sgc_p1.py` exits 0: "VALIDATION PASSED: all checks green (syntax + geometry + netlist + census)"
- 78 components, 352 pin connections checked, 332 global labels on 72 distinct nets
- All refdes assignments match SHEETS table in sgc_netlist.py (verified: no unassigned refs)
- Census: 9 U + 4 J + 25 C + 22 R + 1 L + 1 D + 18 power symbols — matches PARTS count

## Finding #2 — LED Strip Parts Removed from Netlist: PASS ✓
**Severity:** INFO

All 10 removed parts absent from PARTS:
` U10 (MT3608), U11 (TXS0102), L2, D2 (SS34), J4 (CON-3), R11, R12, C17, C18, C19 `

`sch_boost_led.kicad_sch` has **zero** global labels (empty sheet with only library definitions) — correct.

## Finding #3 — No Dangling Removed-Net Labels: PASS ✓
**Severity:** INFO

None of the 6 removed net names appear as global labels on any sheet:
`LED_DIN_5V, SK6812_DATA, BOOST_SW, BOOST_FB, BOOST_EN, VDD_LED`

The string `+5V` appears only in symbol library `(property "Value" "+5V")` boilerplate (every sheet duplicates the full lib_symbols set). **No `+5V` power symbol instance is placed on any sheet** (verified: 0 instances of `(symbol (lib_id … +5V …)` found). The `+5V` key remains in sgc_netlist.py's `POWER_SYMBOLS` dict at line ~707 — info-only finding, non-functional.

Power nets confirmed present on sheets: VBUS_USB, VBUS_IN, +1V8, VBAT, V_PMID, GND (all per spec).

## Finding #4 — ANNA-B402 NC Flags on Pins 38 and 49: PASS ✓
**Severity:** INFO

Evidence (`sch_mcu.kicad_sch`):
- U1 at sheet (`227.33, 130.81`), 9 no-connect flags present
- **Pin 38** (former SK6812_DATA): NC flag at (`247.65, 119.38`) — exact match
- **Pin 49** (former BOOST_EN): NC flag at (`247.65, 147.32`) — exact match
- All 9 NC pins (`2, 3, 13, 23, 32, 38, 47, 48, 49`) have matching NC flags
- Zero stray NC flags (none flagged on wired pins)
- Netlist confirms: `U1['nets']['38'] = 'NC'` and `U1['nets']['49'] = 'NC'`

## Finding #5 — PCB↔Netlist Cross-Reference: PASS ✓
**Severity:** INFO

Evidence (direct s-expr parse of `sgc_p1.kicad_pcb`):
- 78 footprints extracted, 78 netlist parts — **exact 1:1 match**
- **PCB-only footprints (not in netlist):** none
- **Netlist-only parts (not in PCB):** none  

Removed LED-strip footprints verified absent from PCB: U10, U11, L2, D2, R11, R12, C17, C18, C19, J4 — **none present**.

## Finding #6 — DNP Flag Discrepancy: BLOCKER
**Severity: BLOCKER**

Four parts are marked `dnp=True` in sgc_netlist.py but **lack DNP properties in sgc_p1.kicad_pcb**:

| Ref | Part | Netlist DNP | PCB DNP Flag | Impact |
|-----|------|-------------|-------------|--------|
| **U6** | LDC1612 | True | **MISSING** | v2 DNP footprint — if stuffed, no v2 I2C1 slave responds (but I2C1 pull-ups R43/R44 will drive an open bus). Fabricator will populate unless flagged. |
| **U13** | BME690 | True | **MISSING** | DNP v1 (gas/VOC not required per JP GO 2026-11-29). If stuffed: BHI260AP M1 CSB2 contention. |
| **U14** | TPS7A02-1.8 LDO | True | **MISSING** | DNP option (logic rail = BQ SYS @1.8V). If stuffed: second +1V8 source fights BQ SYS rail. Short-circuit risk — see Finding #7. |
| **C29** | 100n BME690 decap | True | **MISSING** | DNP along with U13. Minor (passive float). |

**Evidence:** Direct parse of `sgc_p1.kicad_pcb`: footprint blocks for U6, U13, U14, C29 contain no `(property "DNP" …)` entry.

**Fix:** Add `(property "DNP" "DNP")` to each of these 4 footprint blocks in sgc_p1.kicad_pcb, or set the DNP checkbox in KiCad.

## Finding #7 — TPS7A02 LDO (U14) auto-stuff Risk: BLOCKER
**Severity: BLOCKER**

U14 (TPS7A02-1.8) has `dnp=True` in the netlist but no DNP flag on its PCB footprint (Finding #6). Per the netlist comment (sgc_netlist.py, U14 entry):
> "2026-12-01: DNP option, logic rail = BQ SYS @1.8V per JP"

If U14 is populated by the fabricator, its EN pin is tied to `V_PMID` (always on), and its OUT pin drives `+1V8` — fighting the BQ SYS buck output on the same rail. This is a **short-circuit risk** through two parallel regulators. Combined with C25/C26 (both `dnp=False` and populated), this creates a complete LDO path that will conflict with the BQ25120A's internal buck.

**Evidence:** U14 footprint at (`143.43, 107.53`) rot 90° in `sgc_p1.kicad_pcb`, no `(property "DNP")`, pads present.

## Finding #8 — J2 Connector Netlist↔PCB Mismatch: BLOCKER
**Severity: BLOCKER**

The J2 footprint in the PCB file differs from the netlist specification:

| Property | Netlist (sgc_netlist.py) | PCB (sgc_p1.kicad_pcb) |
|----------|-------------------------|----------------------|
| **Footprint** | `JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal` | `Connector_JST:JST_ACH_BM03B-ACHSS-GAN-ETF_1x03-1MP_P1.20mm_Vertical` |
| **Pitch** | **1.00 mm** (JST-SH series) | **1.20 mm** (JST-ACH series) |
| **Orientation** | Horizontal / side-entry | Vertical |
| **Package** | SM03B (SMD, 3-pos, JST-SH) | BM03B (SMD, 3-pos, JST-ACH) |

**This is a different connector family.** The SH-series (1.0mm pitch) mates with the standard JST-SH plug used on 3-wire LiPo packs (Nicla-parity). The ACH series (1.2mm pitch) **does not mate with SH plugs** — the battery pack cannot be connected.

**Evidence:**
- `sgc_p1.kicad_pcb`, line with `(footprint "Connector_JST:JST_ACH_BM03B…"`
- sgc_netlist.py J2 entry: `fp="sgc_p1:JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal"`
- Netlist value: `"SM03B-SRSS-TB battery (PN confirmed JP 2026-12-04, side entry)"`

**Fix:** Replace J2 footprint in sgc_p1.kicad_pcb with `JST_SH_SM03B-SRSS-TB_1x03-1MP_P1.00mm_Horizontal` (1.00mm pitch, horizontal/side-entry). Re-position as needed — J2 currently at (`155, 94.5`) in file coords = (`16.0, 38.0`) in board coords.

## Finding #9 — Placement vs Board Outline: PASS ✓
**Severity:** INFO

Board outline: `(gr_rect (start 139 56.5) (end 161 111.5))` = 22×55 mm.

All 74 populated footprints have pad extents within the board boundary. Exemptions: J1 (USB-C mid-mount, shell flush with edge), J6 (castellated pinholes, half-out by design), J3 (SWD TH pins through board — battery pocket must clear). No populated (non-DNP) parts have edge clearance below 0.5mm.

U1 (ANNA-B402) at (`145.5, 60.29`) file coords = (`6.5, 3.79`) board coords — antenna edge positioned at the board bottom-left, consistent with corner-antenna placement.

## Finding #10 — Battery Fit: INFO
**Severity:** INFO

- **Board:** 22mm × 55mm
- **Battery:** ICP632136HPST — 6.95 × 21.5 × 39.5 mm
- **Battery placement:** Bottom side (all components TOP side)  
  Cell width 21.5mm fits in 22mm board width with **0.25mm margin each side** — very tight but mechanically feasible.
  Cell length 39.5mm fits in 55mm board length with ~15.5mm remaining (bottom 15mm contains J1 USB-C + J2 battery connector + charger circuit).
  Cell thickness 6.95mm — the battery occupies the entire bottom face; this is the reason all components are TOP-only (PLACEMENT_PLAN.md: "battery occupies the whole bottom face").

- **J2 connector:** Currently uses JST-ACH BM03B vertical (1.2mm pitch, Finding #8). The netlist specifies JST-SH SM03B horizontal/side-entry (1.0mm pitch).  
  **Side-entry connector:** wires exit parallel to board surface — better for a battery strapped to the bottom face.  
  **Vertical connector:** wires exit perpendicular — would create bending stress on the battery wires.

**Note on placement evidence:** The board has no bottom-side footprints. J2 at file coords (`155, 94.5`) places it at board-local (`16.0, 38.0`) — near the right edge, ~17mm from the bottom. The battery would enter from the bottom, its connector mating vertically or from the side depending on J2 orientation.

---

## Summary of Overlaps from PCB Parse

A coarse AABB scan of the actual `sgc_p1.kicad_pcb` positions detected 19 populated footprint pairs whose bounding boxes overlap. These are mostly **tightly-packed 0402 passives in shared net groups** (R1/R2/R3 vertical stack, R43/R44 pull-up pair, R15/R16 TS divider, C10/C20/R13) — typical for passive clusters. However, note that `placement_check.py` (which uses a different coordinate table in board-relative space, verified PASS) is the reference placement check; the PCB file coordinates may not reflect the latest placement pass. The PCB-only overlaps should be verified against the placement_check.py table before fab.

---

## Verdict

The LED-strip removal pass was executed cleanly on the netlist and schematic side: all 10 parts are gone, removed nets leave no dangling labels, the empty `sch_boost_led` sheet is correctly inert, ANNA-B402 pins 38 and 49 are properly set to NC with matching flags, and `validate_sgc_p1.py` passes with zero errors. **However, the PCB file has 3 blocking issues that must be resolved before fabrication:** (1) four DNP parts (U6 LDC1612, U13 BME690, U14 TPS7A02, C29) are missing DNP flags in the PCB, meaning the fabricator would populate them — U14 being stuffed would create a dangerous parallel-regulator short on the +1V8 rail; (2) J2 uses a JST-ACH connector (1.2mm pitch) instead of the specified JST-SH (1.0mm pitch), which would prevent the 3-wire battery pack from mating; (3) these are all PCB-file-level issues — the netlist and schematic are correct, and the fix is to update footprints/flags directly in `sgc_p1.kicad_pcb` via KiCad. The schematic and netlist are ready for the next design iteration; the PCB needs these 3 corrections before gerber export.
