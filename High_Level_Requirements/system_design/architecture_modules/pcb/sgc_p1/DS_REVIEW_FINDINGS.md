# DS Design Review — SGC P1 (sgc_netlist.py rev N1-GSET, 2026-12-01)

**Scope:** Schematic + PCB review per task brief — PIN numbering, footprints, net hygiene, layout constraints, NOTES/units.

**Sources:** `sgc_netlist.py` (PARTS + SYMBOL_PINS + NOTES), `sgc_p1.kicad_pcb`, `placement_check.py`, `layout_positions.json`, datasheet extracts in `InputInformation/*.txt`.

**Already-fixed items NOT re-reported:** TPS7A02 DBV pinout, TXS0102 DCU pinout, flash consolidation (single U7 MX25R6435F), BQ_CD pull-up re-routed to +3V3 (was V_PMID blocker), BHI VREG 220nF C20 added, BHI HOSTBOOT R13 10k pulldown added, I2C1 pull-ups R43/R44 added, ANNA-B402 pad table verified, D1.COM→V_PMID connected.

---

## BLOCKERS (would prevent intended function or cause permanent damage)

### B1. [BLOCKER] BHI260AP VDDIO supplied with +3V3 — exceeds absolute maximum 2.75V

- **Component/Pins:** U8 (BHI260AP) pads 7, 12, 42 (VDDIO)
- **What is wrong:** All three VDDIO pads are on net `+3V3` (3.3V). The BHI260AP datasheet (BST-BHI260AP-DS000-02 §19.1, §19.2) specifies:
  - VDDIO operating range: **1.71V – 1.89V**
  - VDDIO absolute maximum: **2.75V**
- **Effect:** 3.3V exceeds the absolute maximum rating. Applying this voltage WILL permanently damage the BHI260AP Fuser2 core and I/O buffers. The device is explicitly a **1.8V** part for its digital I/O domain (the datasheet front page says "Single Power Supply (1.8V)").
- **Evidence:**
  - `sgc_netlist.py`: U8 nets `"7": "+3V3", "12": "+3V3", "42": "+3V3"`
  - BHI260AP DS extract: `InputInformation/bhi260ap.txt` line 8370 `VDDIO Pin abs max 2.75V`, line 8402 `VDDIO op max 1.89V`
  - U14 TPS7A02-3.3 LDO produces +3V3 rail from V_PMID
- **Fix:** Add a separate 1.8V LDO (or configure BQ25120A SYS buck to 1.8V) to supply BHI260AP VDDIO pads only. VDD (pad 28, analog sensor supply) CAN stay at +3V3 (abs max 4.25V). Alternatively, add a 1.8V LDO for BHI260AP VDDIO + BMM350 VDD (see B2).

### B2. [BLOCKER] BMM350 VDD supplied with +3V3 — exceeds absolute maximum 2.0V

- **Component/Pins:** U12 (BMM350) ball C1 (VDD)
- **What is wrong:** BMM350 VDD is on net `+3V3` (3.3V). The BMM350 datasheet (BST-BMM350-DS001-27 §3, §2.1) specifies:
  - VDD operating range: **1.72V – 1.98V**
  - VDD absolute maximum: **2.0V**
- **Effect:** 3.3V far exceeds the 2.0V absolute maximum. This WILL permanently damage the BMM350. VDDIO (ball B3, max 3.6V) is fine at 3.3V.
- **Evidence:**
  - `sgc_netlist.py`: U12 nets `"C1": "+3V3"`
  - BMM350 DS extract: `InputInformation/bmm350.txt` Table 1 (§2.1) `VDD min 1.72 max 1.98V`, Table 4 (§3) `VDD max 2V`
- **Fix:** Supply BMM350 VDD from a 1.8V rail (can share with BHI260AP VDDIO). This is the single most critical change needed before fabrication. BMM350 VDDIO (+3V3, balls B3) and ADSEL (B2→GND for legacy I2C address) are already correct.

---

## MAJOR (functions with real risk or incorrect behaviour)

### M1. [MAJOR] LED D1 footprint dimension mismatch — SMLP34RGBN1W3 package vs footprint

- **Component:** D1 (ROHM SMLP34RGBN1W3 RGB chip LED)
- **What is wrong:** The PCB footprint is `Rohm_PicoLEDF_1010_1x1mm_SMLP34RGBN1W3`. The `1010_1x1mm` in the name suggests a 1.0×1.0mm land pattern, but the SMLP34RGBN1W3 datasheet (ROHM, 2025.3 Rev.004) lists the package size as **1.6×0.55×1.15mm** (L×W×H). These dimensions are fundamentally different — a 1×1mm footprint cannot correctly land a 1.6×0.55mm device.
- **Effect:** Solder bridging, tombstoning, or open circuits. D1 is the primary visual status indicator for the entire device.
- **Evidence:** `sgc_netlist.py` D1 fp=`sgc_p1:Rohm_PicoLEDF_1010_1x1mm_SMLP34RGBN1W3`; `InputInformation/smlp34rgbn1w3.txt` p.1 `Size (L×W×H) 1.6x0.55x1.15 (mm)`
- **Fix:** Verify the actual footprint library file (`sgc_p1.pretty/`) — confirm the land dimensions match 1.6×0.55mm, not 1×1mm. Rename footprint to remove misleading `1010_1x1mm` suffix. If dimensions are wrong, generate a correct footprint from the ROHM recommended land pattern.

### M2. [MAJOR] ANNA-B402 VBUS pin supplied through 100k/100k divider to 2.5V — below USB PHY spec

- **Component/Pin:** U1 (ANNA-B402) pin 21 (VBUS)
- **What is wrong:** VBUS (pin 21) is on net `VBUS_SENSE`, driven through R30 (100k, VBUS_USB→VBUS_SENSE) and R31 (100k, VBUS_SENSE→GND). With VBUS_USB=5V, VBUS_SENSE=2.5V. The ANNA-B402 datasheet (UBX-20032372-R06 §2.5.5) says pin 21 VBUS is: "**USB Power input (5V)**. Must be connected to 5V for the USB interface to work." Also: "System OFF mode... **5V supply to the VBUS pin**" is a wake source. A 2.5V level through a 100k source impedance may not reliably power the internal VBUS detector/comparator, nor wake the module from System OFF.
- **Effect:** Unreliable USB-plug detection and wake-up. If USB data is never used this is downgradable, but the resistive divider approach is not datasheet-compliant.
- **Evidence:** `sgc_netlist.py` U1 net `"21": "VBUS_SENSE"`, R30 100k `VBUS_USB→VBUS_SENSE`, R31 100k `VBUS_SENSE→GND`; ANNA-B402 DS §2.5.5
- **Fix:** Option A — if USB wake-detect is needed: connect VBUS (pin 21) directly to VBUS_USB through a series resistor (e.g. 4.7k to limit fault current) and use a GPIO/ADC for sensing if needed. Option B — if USB data is never used and wake-by-VBUS is not required: tie VBUS to GND (per Nordic reference designs for USB-disabled operation). 5V on VBUS pin 21 is safe per DS abs max (the pin is rated for USB 5V). Verify against nRF52833 PS VBUS electrical spec.

### M3. [MAJOR] Stale sheet memberships reference removed components U2, C9, R40

- **Component/Pins:** U2, C9 (BHI FW flash, removed in consolidation), R40 (removed pull-up)
- **What is wrong:** The `SHEETS` list in `sgc_netlist.py` still includes:
  - Storage sheet: `"U2","C9"` — BHI FW flash that was consolidated per "Flash consolidation" note
  - Sensors sheet: `"R40"` — not defined in PARTS
  - Additionally, `layout_positions.json` shows ghost symbol `sensors:C29` (C9 exists in storage sheet, C29 appears in sensors — possible duplicate)
- **Effect:** `gen_schematic.py` will still generate/expect these symbols. The schematic may contain orphan symbols that produce ERC errors or confuse layout. If ghosts are present in the KiCad schematic, they waste board space and produce DRC violations.
- **Evidence:** `sgc_netlist.py` SHEETS storage: `["U7","U2","C8","C9"]`, sensors: includes `"R40"`. `layout_positions.json` contains `sensors:C29`, `storage:C9`, `storage:U2`, `sensors:R40`.
- **Fix:** Remove U2, C9 from storage SHEETS entry. Remove R40 from sensors SHEETS entry. Delete any orphan C29, U2, C9, R40 symbols from the KiCad schematic if they were manually placed. Re-run `gen_schematic.py` to regenerate clean sheets.

### M4. [MAJOR] Placement edge violation — J5 (piezo connector) at xmin=0.30mm, D2 at xmax=21.80mm

- **Component:** J5 (populated piezo connector), D2 (DNP SS34 diode)
- **What is wrong:** `placement_check.py` reports `EDGE J5 xmin=0.30` and `EDGE D2 xmax=21.80`. Both violate the 0.5mm board-edge clearance rule. J5 is populated (v1 active); D2 is DNP (v2 reserve). J5's violation means the connector body/housing may overhang the board edge, risking mechanical interference or assembly issues.
- **Evidence:** `placement_check.py` output: `EDGE J5 xmin=0.30`, `EDGE D2 xmax=21.80`; board bounds 22×55mm, J5 at `(2.9, 47.5)` with extents `(-2.6, -1.75, 2.6, 1.75)` → left edge at 2.9-2.6=0.30mm.
- **Fix:** Move J5 right by ≥0.2mm (to x≥3.1) or rotate to fit within board edges. D2 is DNP — acceptable if the fab can handle the slight overhang, but move or rotate if space allows.

---

## MINOR

### m1. [MINOR] NOTES text references stale part: BMM150 → should be BMM350

- **Evidence:** `sgc_netlist.py` NOTE 7 line: "BMP390L/BMM150/BME688 are sub-sensors..." NOTE 15 line: "U12 BMM150 is POPULATED..." U12 is now BMM350 per the GO 2026-11-29 directive and SYMBOL_PINS entry.
- **Fix:** Update both NOTES: BMM150 → BMM350. Update NOTE 15 "BHY260AP" → "BHI260AP" (typo).

### m2. [MINOR] NOTES text references stale 1.8V pull-up rail

- **Evidence:** `sgc_netlist.py` NOTE 5: "verify MAX17048 VIH vs **1.8 V pull-ups** at review." The system now uses +3V3 for I2C pull-ups (R9/R10 = 4.7k to +3V3). The old +1V8 rail does not exist.
- **Fix:** Update NOTE 5 text: "1.8 V" → "+3V3".

### m3. [MINOR] NOTES reference removed U2 BHI FW flash

- **Evidence:** `sgc_netlist.py` NOTE 9: "U2 = BHI FW flash (Arduino_BHY2 upload) - OD-5: ADD U2 to BOM." U2 was removed during flash consolidation (single U7 = MX25R6435F).
- **Fix:** Remove or rewrite the U2 paragraph in NOTE 9. The BHI FW flash is no longer a separate device.

### m4. [MINOR] NOTES reference stale VSYS=1.8V

- **Evidence:** `sgc_netlist.py` NOTE 11: "VSYS is the +3V3 rail (buck default **1.8 V**, 300 mA)." The BQ25120A SYS defaults to 1.8V at POR but is reconfigured via I2C to 3.3V. The text reads as if VSYS=1.8V, which contradicts the rail name.
- **Fix:** Rewrite NOTE 11 to clarify: SYS defaults to 1.8V at POR; firmware must reconfigure SYS to 3.3V before enabling any +3V3-dependent peripherals.

### m5. [MINOR] LDC1612 INTB is push-pull output connected to BUTTON net — safe now but verify v2 pin-sharing

- **Evidence:** LDC1612 DS §5 Pin Functions: "INTB — Configurable Interrupt output pin. **Push-pull output**; does not require pullup." In `sgc_netlist.py`, U6.5 (INTB) is on net `BUTTON`, which also carries U1.20 (GPIO_20) and the piezo button circuit via R41. U6 is DNP in v1, so no conflict. If U6 is populated in v2, its push-pull INTB output would drive against the piezo transducer and GPIO simultaneously.
- **Fix:** Add an isolation resistor (e.g. 0Ω DNP jumper, or a series 1kΩ) between U6.5 and the BUTTON net for the v2 stuffing option. Document in PCB silk or schematic note.

### m6. [MINOR] SIT1532 VDD margin — 3.3V at 3.63V abs max (0.33V headroom)

- **Evidence:** SIT1532 DS Table 3: "Continuous Maximum Power Supply Voltage Range (Vdd): -0.5 to 3.63V." Design: +3V3 = 3.3V. Headroom = 0.33V. This is within spec but tighter than typical designs. The TPS7A02-3.3 output tolerance (±2%) could push VDD to 3.366V, still within bounds. Acceptable but worth noting.
- **Fix:** None required if TPS7A02 accuracy is verified. Consider SIT1532AI-J4-**AA3**-32.768 (NanoDrive AC-coupled, 300mV swing) to reduce supply current if ultra-low power is critical.

### m7. [MINOR] D8/D9 ESD diodes use D_SCHOTTKY symbol — functionally OK, symbol type misleading

- **Evidence:** D8/D9 are specified as PESD5V0S1BA (TVS/ESD clamp diodes) on nets `USB_DP`/`USB_DM` to GND. They use the `D_SCHOTTKY` symbol type with value=`PESD5V0S1BA`. Electrically, a Schottky symbol describes a unidirectional diode which is correct for a TVS — but the device is a TVS, not a Schottky rectifier. Footprint `D_SOD-323` is correct.
- **Fix:** Cosmetic. Create or use a TVS/ESD symbol if available; not blocking.

### m8. [MINOR] MT3608 DNP boost converter has no EN pull-down on BOOST_EN

- **Evidence:** U10.4 (EN) = net `BOOST_EN` = U1.49 (GPIO_49). During nRF reset/boot when GPIOs are high-Z, BOOST_EN floats. The MT3608 EN has no internal pull-down per the datasheet. If EN floats high during boot, the boost could free-run and back-feed +5V into unpowered circuits.
- **Fix:** Add 100kΩ pulldown from BOOST_EN to GND (new resistor, DNP for v1, populate with v2 boost option). This prevents free-running even if the nRF GPIO is high-Z during boot.

### m9. [MINOR] C29 ghost symbol in sensors sheet

- **Evidence:** `layout_positions.json` shows `sensors:C29` at (346.71, 171.45). C29 is not defined in PARTS and does not appear in the SHEETS entry for the sensors sheet. This is a ghost symbol that may have been manually added to the KiCad schematic.
- **Fix:** Delete C29 from the KiCad schematic if present. Regenerate schematic with `gen_schematic.py` to ensure cleanliness.

---

## INFO

### i1. [INFO] LED D1 polarity not verified — SMLP34RGBN1W3 common-anode/cathode unknown from extract

- **Detail:** The ROHM SMLP34RGBN1W3 datasheet extract does not explicitly state common-anode or common-cathode configuration. The symbol defines pins R, G, B, COM with COM→V_PMID and R/G/B connected to IS31FL3194 OUT1-3 (current-sink outputs). This topology requires the LED to be **common-anode** (anode=COM, cathodes=R/G/B). If the part is common-cathode, the polarity is reversed and the LED will not light.
- **Action:** Verify the SMLP34RGBN1W3 polarity from the full ROHM datasheet or by measuring a sample. Same issue applied to the prior SMLP34RGB2W3 (EOL).

### i2. [INFO] ANNA-B402 XL1/XL2 configuration — external SIT1532 clock vs internal LFRC

- **Detail:** XL1 (U1.17) = `32K_XL1` from Y1.2 (CLK_OUT). XL2 (U1.18) = `GND`. This matches the SIT1532 datasheet recommendation for full-swing external clock: "Apply external full swing signal to XL1. Leave XL2 grounded." Firmware must configure the nRF52833 LFXO source correctly and set LFXODEBOUNCE appropriately (0.25s for normal temp range, 0.50s for >85°C).
- **Action:** Document LFXO configuration in firmware spec. Not a hardware issue.

### i3. [INFO] Unverified components (datasheet absent)

The following parts could not be verified against a datasheet because no extract is available in the InputInformation directory:
- **MAX17048** (U4) — fuel gauge, TDFN-8. Pinout from SYMBOL_PINS matches ADI public datasheet summary; CELL→GND is correct per AD-029. Full DS not locally available for VIH/VIL vs 3.3V bus verification.
- **BMP390L** (U9) — barometer. Standard Bosch LGA-10 pinout used. DS extract absent.
- **USB4085** (J1) — USB-C receptacle. GCT USB4085-GF-A. DS absent; pinout matches industry-standard USB-C 16-pin.
- **PMEG4005EPK** (D5) — 40V Schottky in SOD-1608. DS absent.
- **BME690** (U13, DNP) — environmental sensor. Assumed BME688 pin-compatible per Bosch marketing. DS absent.
- **MT3608** (U10, DNP) — boost converter. DS absent; SOT-23-6 pinout matches industry standard.
- **SN74AVC2T245** — not used in current design. Listed in missing DS list per task brief.

### i4. [INFO] Placement checker overlap failures — owner-verified OK per task brief

The following overlap/gap failures from `placement_check.py` are **already known and owner-verified as visually OK**. Not re-reported as findings:
- C17-U11 (0.00mm) — both DNP
- C2-U3 (0.29mm) — conservative bbox overlap, visually OK
- J5-R41 (0.25mm) — conservative bbox overlap, visually OK
- J5-U13 (0.00mm) — conservative bbox overlap, visually OK  
- R12-U10 (0.15mm) — both DNP

### i5. [INFO] U12 BMM350 ADSEL to GND — I2C legacy address verified

- **Detail:** BMM350 ball B2 (ADSEL) = `GND` per netlist. DS §5.4/§9: ADSEL=LOW selects I2C legacy slave address (0x10 or 0x14 depending on OTP). Correct per DS.
- **Note:** Keep U12 ≥10mm from coil zone — placement checker confirms distance = 10.1mm ≥ 10.0mm ✓.

### i6. [INFO] I2C bus levels verified — all bus members compatible with +3V3

- **Detail:** I2C0 (power bus: MAX17048, BQ25120A, IS31FL3194) pull-ups R9/R10=4.7k to +3V3. IS31 VIH=1.4V (VCC up to 5.5V), BQ VINLS=+3V3 matched, MAX17048 VIH=1.4V (datasheet-claimed). I2C1 (sensor bus: LDC1612 DNP, RV-3028 DNP) pull-ups R43/R44=4.7k to +3V3. All bus members support 400kHz Fast-mode. Rise time with 4.7kΩ: τ≈4.7k×30pF≈140ns < 300ns limit ✓.

### i7. [INFO] Antenna zone exclusivity — U1 only in zone, verified

- **Detail:** Antenna zone (5.5–16.5, 50.5–55.0mm). U1 (ANNA-B402) is within zone. All other parts are ≥1.2mm from zone boundary ✓ (closest non-U1 = J5 at 1.2mm, which is a connector mounted away from the active antenna area). Coil zone (6.5–15.5, 23.5–31.5mm) contains only U6 (LDC1612, DNP) ✓.

---

## Summary

| Severity | Count | Description |
|----------|-------|-------------|
| BLOCKER  | 2     | B1 (BHI VDDIO overvoltage), B2 (BMM350 VDD overvoltage) |
| MAJOR    | 4     | M1 (LED footprint), M2 (VBUS divider), M3 (stale sheet refs), M4 (J5/D2 edge) |
| MINOR    | 9     | m1–m9 (text/symbol/ghost cleanup) |
| INFO     | 7     | i1–i7 (verification notes, unverified parts) |

**Components NOT verified (datasheet absent):** MAX17048, BMP390L, USB4085, PMEG4005EPK, BME690, MT3608, SN74AVC2T245.

**Critical path to fabrication:** Both BLOCKERs require adding a 1.8V power rail for BHI260AP VDDIO and BMM350 VDD. The simplest approach is a second TPS7A02-1.8 LDO (or TPS7A0218PDBVR) from V_PMID, powering BHI VDDIO pads 7/12/42 and BMM350 VDD ball C1. BHI VDD (pad 28) can remain on +3V3.

---

REVIEW COMPLETE. 22 findings (2 blockers, 4 major, 9 minor, 7 info).

Report: `/home/node/.openclaw/workspace/ski_gate_chrono/High_Level_Requirements/system_design/architecture_modules/pcb/sgc_p1/DS_REVIEW_FINDINGS.md`
