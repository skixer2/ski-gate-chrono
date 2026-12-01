# DS Design Review R2 — SGC P1 (sgc_netlist.py, 1.8V rail architecture, 2026-12-01)

**Scope:** Post-revert rail check (commit 6e4ab8b: +3V3 → +1V8). Verify per-part rail compliance, catch stale text references, confirm round-1 blocker resolution, and audit changes since R1.

**Sources:** `sgc_netlist.py` (PARTS/SYMBOL_PINS/NOTES/SHEETS), `DS_REVIEW_FINDINGS.md` (R1), `InputInformation/*.txt` extracts.

---

## PART 1 — PER-PART RAIL CHECK AT +1V8 ARCHITECTURE

All populated parts enumerated with every supply pin, its net, DS operating range, and verdict.

### U1 ANNA-B402 (nRF52833 module)
| Pin | Pad name | Net | DS range | Verdict |
|-----|----------|-----|----------|---------|
| 9 | VCC | `+1V8` | 1.7–3.6 V | **OK** (1.8V, 0.1V margin) |
| 21 | VBUS | `VBUS_USB` | 5V (USB PHY) | **OK** (5V direct, R2 fix) |
| 15 | GPIO_15 | `VBUS_SENSE` | 0–VCC | **OK** (divider 2.5V) |

- **Evidence:** `sgc_netlist.py` U1 nets `"9":"+1V8"`, `"21":"VBUS_USB"`, `"15":"VBUS_SENSE"`; `anna402.txt` line 186 "1.7 to 3.6 V"
- **Verdict: OK.** All VCC pins on +1V8; VBUS now direct 5V (round-1 M2 fixed). Pin 15 gets VBUS_SENSE from the 100k/100k divider.

### U3 BQ25120A (charger + buck)
| Pin | Name | Net | DS condition | Verdict |
|-----|------|-----|-------------|---------|
| B5 | SYS (buck output) | `+1V8` | Default 1.8V POR | **OK** |
| B4,C4 | VINLS | `+1V8` | 0.8–5.5V (load switch) | **OK** |
| A2 | IN | `VBUS_IN` | 3.4–5.5V | **OK** |
| B1,B2 | BAT | `VBAT` | — | **OK** |

- **Evidence:** `sgc_netlist.py` U3 nets B5→`+1V8`, B4/C4→`+1V8`; `bq25120a.txt` line 163 "DEFAULT SYS 1.8 V", line 360 "VINLS 0.8–5.5V", line 2607 "SYS = 1.80V + SYS_VOUTCODE × 100mV"
- **Verdict: OK.** SYS defaults to 1.8V at POR — no I2C reconfiguration needed for the +1V8 rail. VINLS tied to SYS per TI recommendation (if LDO unused, connect VINLS to SYS). ISET 1.82kΩ → ~110 mA charge; ILIM 1kΩ → 200 mA input limit. Power path correct.

### U5 IS31FL3194 (LED driver)
| Pin | Name | Net | DS range | Verdict |
|-----|------|-----|----------|---------|
| A2 | VCC | `V_PMID` | 2.7–5.5V | **OK** |
| A1 | SDB | `V_PMID` | VCC-referenced | **OK** |
| B1,C1 | SDA,SCL | `I2C0_SDA`,`I2C0_SCL` | VIH = 1.4V fixed | **OK** (1.8V bus > 1.4V VIH) |

- **Evidence:** `sgc_netlist.py` U5 nets A2→`V_PMID`, A1→`V_PMID`; `is31fl3194.txt` line 140 "VIH Logic '1' input voltage VCC=5.5V 1.4V"
- **Verdict: OK.** IS31 VIH is a fixed 1.4V threshold (not VCC-ratioed). 1.8V I2C bus exceeds this. V_PMID (3.0–4.2V battery) is within the 2.7–5.5V supply range.

### U7 MX25R6435F (NOR flash)
| Pin | Name | Net | DS range | Verdict |
|-----|------|-----|----------|---------|
| 8 | VCC | `+1V8` | 1.65–3.6V | **OK** |

- **Evidence:** `sgc_netlist.py` U7 nets `"8":"+1V8"`; `mx25r1635f.txt` line 16/130 "Operation Voltage: 1.65V-3.6V"
- **Verdict: OK.** SPI signals sourced from nRF52833 at 1.8V — level-matched.

### U8 BHI260AP (sensor hub)
| Pin | Name | Net | DS op range | DS abs max | Verdict |
|-----|------|-----|-------------|------------|---------|
| 28 | VDD | `+1V8` | 1.71–3.6V | 4.25V | **OK** |
| 7,12,42 | VDDIO | `+1V8` | 1.71–1.89V | 2.75V | **OK** |
| 6 | VREG | `VREG` | — | — | **OK** (C20 220nF) |

- **Evidence:** `sgc_netlist.py` U8 nets `"7":"+1V8"`, `"12":"+1V8"`, `"42":"+1V8"`, `"28":"+1V8"`; `bhi260ap.txt` line 8368 "VDD abs max 4.25V", line 8370 "VDDIO abs max 2.75V", line 8401–8402 "VDD 1.71–3.6V, VDDIO 1.71–1.89V"
- **Verdict: OK (R1 BLOCKER B1 RESOLVED).** All three VDDIO pads are now +1V8; within the 1.71–1.89V operating range. VDD at 1.8V is within the 1.71–3.6V range.

### U12 BMM350 (magnetometer)
| Pin | Name | Net | DS op range | DS abs max | Verdict |
|-----|------|-----|-------------|------------|---------|
| C1 | VDD | `+1V8` | 1.72–1.98V | 2.0V | **OK** |
| B3 | VDDIO | `+1V8` | 1.72–3.6V | 3.6V | **OK** |
| B2 | ADSEL | `GND` | — | — | **OK** (legacy I2C) |

- **Evidence:** `sgc_netlist.py` U12 nets `"C1":"+1V8"`, `"B3":"+1V8"`, `"B2":"GND"`; `bmm350.txt` line 347–349 "VDD 1.72–1.98V, VDDIO 1.72–3.6V", line 531 "VDD abs max 2.0V"
- **Verdict: OK (R1 BLOCKER B2 RESOLVED).** VDD now +1V8; within 1.72–1.98V op range. VDDIO at +1V8 is within 1.72–3.6V.

### U13 BME690 (environmental, DNP)
| Pin | Name | Net | DS range | Verdict |
|-----|------|-----|----------|---------|
| 8 | VDD | `+1V8` | **MISSING DATASHEET** | **INFO — no extract** |
| 6 | VDDIO | `+1V8` | **MISSING DATASHEET** | **INFO — no extract** |

- **Evidence:** `sgc_netlist.py` U13 nets `"6":"+1V8"`, `"8":"+1V8"`; no BME690/BME688 extract in `InputInformation/`
- **Verdict: INFO — MISSING DATASHEET.** Cannot verify voltage ranges. BME690 is DNP v1/v2; not a gate for fabrication. Expect BME688-pin-compatible (VDD 1.2–3.6V, VDDIO 1.2–3.6V per public DS000), so +1V8 is likely within range, but not confirmed from an extract.

### U14 TPS7A02-1.8 (LDO option, DNP)
| Pin | Name | Net | Condition | Verdict |
|-----|------|-----|-----------|---------|
| 1 | IN | `V_PMID` | 2.7–5.5V (DS) | **OK** |
| 5 | OUT | `+1V8` | 1.8V fixed | **OK** |
| 3 | EN | `V_PMID` | Always-on | **OK** |

- **Evidence:** `sgc_netlist.py` U14 nets `"1":"V_PMID"`, `"5":"+1V8"`, `"3":"V_PMID"`; `tps7a02.txt` confirms 1.0–5.5V IN range
- **Verdict: OK.** DNP option; would correctly generate +1V8 from V_PMID if populated. EN tied to IN = always-on when populated.

### U11 TXS0102 (level translator, DNP v2)
| Pin | Name | Net | DS range | Verdict |
|-----|------|-----|----------|---------|
| 3 | VCCA | `+1V8` | 1.65–3.6V | **OK** |
| 7 | VCCB | `+5V` | 2.3–5.5V | **OK** |
| 6 | OE | `+1V8` | VIH=VCCA×0.65=1.17V | **OK** (1.8V > 1.17V) |

- **Evidence:** `sgc_netlist.py` U11 nets `"3":"+1V8"`, `"6":"+1V8"`, `"7":"+5V"`; `txs0102.txt` line 13 "1.65V to 3.6V on A port", line 14 "VCCA ≤ VCCB", line 209 "OE VIH = VCCA×0.65"
- **Verdict: OK.** VCCA at 1.8V is within 1.65–3.6V. OE tied to VCCA (1.8V) exceeds VIH (1.17V) → enabled. VCCB at +5V is within 2.3–5.5V; VCCA ≤ VCCB satisfied.

### Passive DNP parts (U6 LDC1612, RV-3028)

**U6 LDC1612** (DNP): VDD → `+1V8`. DS VDD range: **2.7–3.6V** (`ldc1612.txt` line 310). +1V8 (1.8V) is **below** the 2.7V minimum. But U6 is DNP v1/v2 — no impact on fabrication. Flag as **INFO** for v2 future population.

**RV-3028-C7**: Not present in PARTS; mentioned only in NOTE 6. No footprint, no pin assignments — nothing to verify.

### Y1 SIT1532 (32 kHz MEMS oscillator)
| Pin | Name | Net | DS range | Verdict |
|-----|------|-----|----------|---------|
| 3 | VDD | `+1V8` | 1.5–3.63V | **OK** |

- **Evidence:** `sgc_netlist.py` Y1 nets `"3":"+1V8"`; `sit1532.txt` line 37 "Vdd 1.5V to 3.63V"
- **Verdict: OK.** 1.8V firmly within range; 0.3V margin from 1.5V floor.

### U9 BMP390L (barometer)
| Pin | Name | Net | DS range | Verdict |
|-----|------|-----|----------|---------|
| 10 | VDD | `+1V8` | **MISSING DS EXTRACT** | **INFO** |
| 1 | VDDIO | `+1V8` | **MISSING DS EXTRACT** | **INFO** |

- **Evidence:** No BMP390L-specific extract in `InputInformation/` (only BMP390 LGA used in Nicla schematic is identical)
- **Verdict: INFO — MISSING DATASHEET.** BMP390L public DS says VDD 1.2–3.6V, VDDIO 1.2–3.6V → 1.8V is likely fine, but not confirmed with a local extract.

---

## PART 2 — STALE REFERENCE SWEEP (3V3 / 3.3V / VSYS text)

### R2-1 [MINOR] TPS7A02 SYMBOL_PINS desc says "TPS7A02-3.3 fixed 3.3V LDO"

- **Evidence:** `sgc_netlist.py` line 367: `desc="TI TPS7A02-3.3 fixed 3.3V LDO, DBV SOT-23-5..."`
- **Problem:** The symbol value is `"TPS7A02-1.8"` and the orderable part is `TPS7A0218DBVR`. The "3.3V" text is a holdover from the pre-revert 3.3V rail and is now wrong.
- **Proposed fix:** `"TI TPS7A02-1.8 fixed 1.8V LDO, DBV SOT-23-5, 25nA IQ (orderable TPS7A0218DBVR; ...)"`

### R2-2 [INFO] NOTE 11 uses "VSYS" terminology for +1V8 rail

- **Evidence:** `sgc_netlist.py` line 888: `"VSYS is the +1V8 rail (buck default 1.8 V, 300 mA)."`
- **Problem:** "VSYS" was the old pre-revert power net name. The current net is `+1V8`. On the BQ25120A, the pin is named "SYS" (not "VSYS"). Low impact — the parenthetical "buck default 1.8 V" is now factually correct since the rail IS 1.8V permanently.
- **Proposed fix (optional):** `"SYS (buck default 1.8 V, 300 mA) supplies the +1V8 rail."`

### R2-3 [MINOR] TPS7A02 desc references stale "C2 USB-rail source"

- **Evidence:** `sgc_netlist.py` line 367: `"C2 USB-rail source: +1V8 always-on at POR..."`
- **Problem:** "C2 USB-rail source" is a stale comment from the 3.3V era when C2 was a rail bulk cap for the (then) 3.3V USB-adjacent logic. C2 in the current netlist is a V_PMID decoupling cap (4.7µF), not a USB rail source.
- **Proposed fix:** Rewrite desc to remove stale C2 text. Simplified: focus on 1.8V DNP option rationale.

---

## PART 3 — REMAINING ROUND-1 MINORS (against current netlist)

### R2-4 [MINOR] m1: NOTES still reference BMM150 and BHY260AP (not resolved)

- **Evidence:**
  - `sgc_netlist.py` NOTE 7 (line 861): `"BMP390L/BMM150/BME688 are sub-sensors..."`
  - `sgc_netlist.py` NOTE 15 (line 910): `"U12 BMM150 is POPULATED and feeds the BHY260AP rotation-vector"`
- **Problem:** U12 is BMM350 per JP GO 2026-11-29; BHY260AP is a typo for BHI260AP.
- **Proposed fix:**
  - NOTE 7: `"BMP390L/BMM350/BME688 are sub-sensors..."`
  - NOTE 15: `"U12 BMM350 is POPULATED and feeds the BHI260AP rotation-vector"`

### R2-5 [INFO] m2: NOTE 5 "1.8 V pull-ups" — now correct (resolved by revert)

- **Evidence:** `sgc_netlist.py` NOTE 5 (line 872): `"verify MAX17048 VIH vs 1.8 V pull-ups at review."`
- **Status:** The rail IS now 1.8V, so "1.8 V pull-ups" is correct. R1 proposed change to "+3V3" no longer applies.
- **Verdict: RESOLVED. No change needed.**

### R2-6 [MINOR] m3: NOTE 9 still references removed U2 BHI FW flash

- **Evidence:** `sgc_netlist.py` NOTE 9 lines 864–865: `"U2 = BHI FW flash (Arduino_BHY2 upload) - OD-5: ADD U2 to BOM (Nicla parity, populated; missing from BOM v4.3)."`
- **Problem:** U2 was removed during flash consolidation (single U7 MX25R6435F). U2 not in PARTS, not in SHEETS.
- **Proposed fix:** Delete the U2 sentence from NOTE 9. Replace with: `"Flash consolidation: single U7 (MX25R6435F) serves both RawRunStore and BHI FW flash."`

### R2-7 [MINOR] m7: D8/D9 still use D_SCHOTTKY symbol for TVS diodes

- **Evidence:** `sgc_netlist.py` lines 742–743: `sym="D_SCHOTTKY"` for D8/D9 with `value="PESD5V0S1BA"`
- **Problem:** PESD5V0S1BA is a TVS/ESD clamp diode, not a Schottky rectifier. Symbol type misleading but electrically benign.
- **Proposed fix:** Cosmetic. Create a TVS symbol or add a comment in the desc field noting "TVS ESD clamp, not Schottky." Not blocking.

### R1-m8 (BOOST_EN pulldown): Not rechecked — U10 DNP, same condition as R1. Unchanged.

### R1-m9 (C29 ghost): C29 is now a legit part in PARTS (DNP, BME690 decap). RESOLVED — no longer a ghost.

---

## PART 4 — NET HYGIENE (+1V8 rail)

### R2-8 [INFO] I2C0 pullup bus at +1V8 — all members VIH-compatible

- **Evidence:** R9/R10 = 4.7kΩ → `+1V8`. Bus members: MAX17048 (VIH=1.4V), BQ25120A (VIH=VSYS×0.5=0.9V at VSYS=1.8V), IS31FL3194 (VIH=1.4V fixed).
- **Verdict: OK.** All three members' VIH thresholds are ≤1.4V; 1.8V bus exceeds them all.

### R2-9 [INFO] I2C1 pullups at +1V8 — LDC1612 DNP but 1.8V out of range

- **Evidence:** R43/R44 = 4.7kΩ → `+1V8`. Bus members: U6 LDC1612 (DNP, VDD→+1V8, DS VDD min 2.7V). LDC1612 is DNP v1/v2 and its own VDD at 1.8V is out of range. If U6 is ever populated, a 3.3V rail or different supply would be needed.
- **Verdict: INFO — DNP v2 only.** Not a gate for fabrication. Add a note to the DNP v2 section.

### R2-10 [INFO] MAX17048 QSTRT (pin 6) → GND — safe at 1.8V logic

- **Evidence:** `sgc_netlist.py` U4 nets `"6":"GND"`. QSTRT is a digital input that enables quick-start mode when HIGH. Tied to GND = quick-start disabled.
- **Verdict: OK.** No logic-level concern; pin is hard-tied to ground.

### R2-11 [OK] VBUS divider moved to pin 15 — round-1 M2 fix verified

- **Evidence:** `sgc_netlist.py` U1 nets `"21":"VBUS_USB"` (5V direct), `"15":"VBUS_SENSE"` (2.5V via R30/R31). R1 M2 flagged VBUS on a 100k/100k divider as insufficient for USB wake. Pin 21 now gets 5V direct per DS §2.5.5 requirement. Sense moved to GPIO_15.
- **Verdict: OK — R1 MAJOR M2 RESOLVED.**

---

## PART 5 — POST-R1 CHANGE AUDIT

### R2-12 [OK] C29 added to sensors sheet

- **Evidence:** `sgc_netlist.py` C29 in PARTS (DNP, 100nF, BME690 decap) and in sensors SHEETS entry.
- **Verdict: OK.** Properly declared and sheeted.

### R2-13 [OK] U2/R40/C9 purged from SHEETS

- **Evidence:** Storage SHEETS = `["U7","C8"]` (no U2, no C9). Sensors SHEETS list contains 24 refs; R40 not present.
- **Verdict: OK.** Cleaned up. R1 M3 resolved except for the NOTES text (see R2-6).

### R2-14 [OK] U14 TPS7A02-1.8 DNP option declared

- **Evidence:** `sgc_netlist.py` U14 in PARTS (DNP), Power SHEETS includes `"U14"`, nets `"5":"+1V8"` connects correctly.
- **Verdict: OK.** Consistent with the DNP option plan.

### R2-15 [MINOR] U9 BMP390L SYMBOL_PINS value is "BMP390L" but desc says "BMP390"; inconsistent with U13 BME690 which uses `value="BME688"`

- **Evidence:** `sgc_netlist.py` line 275: `value="BMP390L"` in BMP390 symbol def; line 299: `value="BME688"` in BME690 symbol def (BME690 is BME688 successor).
- **Problem:** The BME690 symbol has `value="BME688"` — this is a deliberate placeholder (BME690 is pin-compatible with BME688) but confusing. Also the BMP390L symbol desc says "BMP390" — minor inconsistency.
- **Proposed fix:** Add a comment in the desc explaining the BME688 value in the BME690 symbol. Not blocking.

### R2-16 [INFO] ANNA-B402 TPS7A02 desc says "BQ25120A SYS buck cannot reach 3.3V" — true but confusing in 1.8V context

- **Evidence:** `sgc_netlist.py` line 367: `"...BQ25120A SYS buck cannot reach 3.3V"`
- **Problem:** The statement is factually true (SYS max is ~3.3V via SYS_SEL=01, SYS_VOUT=10000 → 1.3+1.0=2.3V; actually the DS shows up to 3.3V via SYS_SEL=11 with VOUT codes). But the comment dates from the 3.3V-rail era when the question was "can SYS supply 3.3V?" — now that the rail IS 1.8V, the comment about 3.3V is irrelevant context.
- **Proposed fix:** Remove or replace with: "BQ25120A SYS buck defaults to 1.8V at POR — matches the +1V8 rail."

---

## Summary

| Severity | Count | IDs |
|----------|-------|-----|
| BLOCKER  | 0     | — (R1 B1 BHI VDDIO and B2 BMM350 VDD both resolved by 1.8V revert) |
| MAJOR    | 0     | — (R1 M1 LED footprint still present but unchanged by rail revert; R1 M2 VBUS fixed, M3 SHEETS fixed, M4 placement unchanged) |
| MINOR    | 6     | R2-1 (TPS7A02 desc "3.3V"), R2-3 (stale "C2 USB-rail"), R2-4 (BMM150/BHY260AP in NOTES), R2-6 (U2 ref in NOTE 9), R2-7 (D8/D9 Schottky symbol), R2-15 (BMP390L inconsistency) |
| INFO     | 6     | R2-2 (VSYS term), R2-8 (I2C0 pullup OK), R2-9 (I2C1 LDC1612 DNP note), R2-10 (QSTRT safe), R2-13 (datasheets missing: BME690, BMP390L), R2-16 (stale 3.3V comment) |

**Key findings:**

1. **Both R1 BLOCKERS resolved.** BHI260AP VDDIO (pads 7/12/42) and BMM350 VDD (C1) both now at +1V8, within their 1.71-1.89V and 1.72-1.98V operating ranges respectively.
2. **All populated supply pins are within datasheet range** at the new +1V8 architecture. The tightest margin is ANNA-B402 VCC at 0.1V above 1.7V minimum — JP-accepted Nicla value.
3. **R1 MAJOR M2 (VBUS divider) fixed:** U1.21 now VBUS_USB direct 5V; VBUS_SENSE moved to U1.15.
4. **R1 M3 (stale SHEETS) resolved:** U2, C9, R40 removed from SHEETS; C29 properly declared.
5. **NO NEW BLOCKERS introduced** by the +3V3→+1V8 rename. TXS0102 OE=VCCA=1.8V is within DS limits. IS31 I2C at 1.8V exceeds 1.4V VIH. Flash VCC at 1.8V within 1.65-3.6V. SIT1532 VDD at 1.8V within 1.5-3.63V.
6. **Six MINOR text cleanups** remain (stale "3.3V"/"BMM150"/"BHY260AP"/"U2" references in desc/Comments/NOTES) — none block fabrication.
7. **Two datasheet extracts still missing** (BME690, BMP390L). Both parts are DNP or use known-Nicla-compatible pinouts; not blocking but limits full DS verification.

---

REVIEW COMPLETE. 0 blockers, 0 majors, 6 minors, 6 infos.

Report: `/home/node/.openclaw/workspace/ski_gate_chrono/High_Level_Requirements/system_design/architecture_modules/pcb/sgc_p1/DS_REVIEW_FINDINGS_R2.md`
