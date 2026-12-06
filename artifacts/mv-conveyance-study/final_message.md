## Independent Peer-Review Engineering Audit — Pacific Crest Space Force Annex 13.8 kV Conveyance Study (`FA4610-26-R-0031`)

### Deliverable Package Verification
- **Archive**: `/filesystem/final_batch4__electrical_task12_conveyance_study__blind/output/submission.zip` exists, is readable, and contains `conveyance_study.xlsx` and `conveyance_study_report.md` at the archive root.
- **Template compliance**: All 11 required sheets (`Items`, `Segments`, `Structures`, `Pulls`, `Alternatives`, `Takeoff`, `LaborRates`, `EquipmentRates`, `Markups`, `Register`, `Findings`) are present with matching Row 1 headers, and live Excel formulas are present in `Alternatives` (`K:U`) and `LaborRates` (`G`).
- **EquipmentRates**: All 6 USACE `EP 1110-1-8` Vol. 7 Region VII rates adjusted for `Fuel_Supplier_Invoice_FSI-0826-2207.pdf` (`$5.12/gal` gas, `$4.38/gal` off-road diesel per `EP 1110-1-8` 3.9–3.10) and all 4 rental rates (`RQ-26-0419`) independently verified and match.

However, independent verification against the governing contract documents (`Transmittal_T-0117-09.pdf`, `RFP_FA4610-26-R-0031_Sec01_11_00_Conveyance_Study_Amd0002.pdf`, `PCSFA-IEDS_Installation_Electrical_Design_Standard_Rev3.pdf`, `C-101_Site_Utility_Plan_Rev4.dxf`, `E-101_MB-1_Level1_Electrical_Plan_Rev2.dxf`, `A-501_MB-1_Ceiling_Space_Schedule_Rev1.xlsx`, `TS-24-0117_Arborist_Tree_Survey.csv`, `SUE-24-0117_Utility_Survey_QLB.csv`, `GEO-24-0117_Geotechnical_Report.pdf`, `TD-15AL-133_Ampacity_Tables.xlsx`, `TD-15AL-133_Cable_Data_Sheet.pdf`, `Labor_Unit_Database_PCEC_2026.xlsx`, `Payroll_Burden_and_Insurance_2026.xlsx`, `CA20260022_Mod5_2026-08-06.txt`, `Surety_Bond_Rate_Letter_2026.pdf`, `UFS_3-701-01_2025_Data_Tables.xlsx`, `UFC_3-550-01_2016_C3.pdf`, `UFC_3-520-01_2025.pdf`, `UFC_3-740-05_2022_C1.pdf`, `UFGS_33_71_02.pdf`, and `UFGS_26_20_00.pdf`) uncovered numerous severe, systemic engineering, criteria, geometric, electrical, and cost-estimating defects across all seven circuits.

---

VERDICT: DEFECTS_FOUND

1. **Scrambled Circuit Mapping for `C04`, `C06`, and `C07` (Violates RFP Amd 0002 Section 1.2)**
   - **Location**: `conveyance_study.xlsx` (`Items`, `Segments`, `Structures`, `Pulls`, `Alternatives`, `Takeoff`) and `conveyance_study_report.md`.
   - **Expected (`RFP Sec 01 11 00 Amd 0002 §1.2` & `C-101_Site_Utility_Plan_Rev4.dxf`)**:
     - `C04`: `CUP1-E` `(600, 1000–1040)` to `TX-LS2` `(1760, 1160)` (Lift Station LS-2, feeder `CF-2`, 300 kVA).
     - `C06`: `SS1-F4` `(180, 480)` to `TX-GH1` `(1800, 130)` (Main Gate House GH-1, feeder `F4`, 150 kVA).
     - `C07`: `CUP1-N` `(440–500, 1060)` to `TX-W3` `(1030, 1180)` (Warehouse W-3, feeder `CF-1`, 1,500 kVA).
   - **Observed**: The submission assigns `C04` to `SS1-F4 -> GH-1` `(180,480) -> (1806,134)` (start 668.4 ft and end 1,027.0 ft from true `C04` terminals), `C06` to `CUP1-E -> TX-W3` `(600,1010) -> (1030,1180)` (start 676.2 ft and end 1,302.1 ft from true `C06` terminals), and `C07` to `CUP1-E -> TX-LS2` `(600,1010) -> (1760,1160)` (start 111.8 ft and end 730.3 ft from true `C07` terminals).

2. **Inadmissible Conveyance Types Marked Admissible and Recommended (`UEDB`, `DBC`, `HDD`, `TRAY-EN`)**
   - **Location**: `conveyance_study.xlsx` (`Items` rows 7–8, `Alternatives` rows 5, 10, 15, 18–20, 24, 27, 29, 32, 34) and `conveyance_study_report.md`.
   - **Defects**:
     - **`UEDB` and `DBC` prohibited site-wide for primary distribution**: `PCSFA-IEDS Rev 3 §4.2` mandates that primary underground circuits shall be concrete-encased ductbanks (`UFC 3-550-01 3-11.2.1`; `UFGS 33 71 02 3.7.9`) and explicitly states: *"Direct-buried cable and conduit without concrete encasement are not permitted for the installation's primary distribution."* The builder erroneously marked `UEDB` as `admissible=Y` and **`recommended=Y`** for both `C06` and `C07`, and marked `UEDB` and `DBC` as `admissible=Y` for `C04`.
     - **Full-run `HDD` prohibited**: `PCSFA-IEDS Rev 3 §4.3` and `UFC 3-550-01 3-11.4.1` restrict directional boring strictly to authorized crossings (roads, parking lots, water bodies, TPZs) and prohibit extending a bore more than 50 ft beyond pavement edges or channel banks on either side. Yet `HDD` (full-run directional bore per RFP §1.4) is erroneously marked `admissible=Y` for all six site items (`C01`, `C02`, `C03`, `C04`, `C06`, `C07`).
     - **`C05` `TRAY-EN` inadmissible due to insufficient ceiling height**: `PCSFA-IEDS Rev 3 §5.1` requires **18 in** vertical space for cable tray (`6 in` tray + `12 in` access headroom). Per `A-501_MB-1_Ceiling_Space_Schedule_Rev1.xlsx`, `MR-2` has only `16 in` and `COR-1D`/`COR-2` have `14 in` (with `IT-1` SCIF blocking the north path with a 10 ft exclusion zone). No continuous path from `ER-A` to `MR-1` has >= 18 in clearance, yet `Alternatives` Row 24 marks `TRAY-EN` as `admissible=Y` using an erroneous `4 in + 12 in = 16 in` assumption.

3. **Undersized Cable and Wrong Ampacity Calculations (`C05` Fails Ampacity; `C01`–`C04` Mismatch Tables)**
   - **Location**: `conveyance_study.xlsx` (`Items` rows 2–8, cols C, G) and `conveyance_study_report.md`.
   - **Defects**:
     - **`C05` critically undersized**: Design current is `200 A` (`Protective_Device_Settings_Schedule_RevD.xlsx`), and `PCSFA-IEDS §4.6` specifies `40 °C` air ambient inside buildings. Per `TD-15AL-133_Ampacity_Tables.xlsx` (`Air` sheet), `250 kcmil` in conduit in air at `40 °C` is rated **`160 A`** (`< 200 A`, 20% overloaded), and `350 kcmil` is `195 A` (`< 200 A`). The minimum compliant size is **`500 kcmil`** (`245 A`). The submission erroneously selects `250 kcmil` and claims `ampacity_per_set_a = 255 A`.
     - **`C04` ACSR ampacity wrong**: `1/0 ACSR` at `40 °C` ambient (`PCSFA-IEDS §4.6`) is **`196 A`** per `TD-15AL-133_Ampacity_Tables.xlsx` (`ACSR` sheet), not `230 A`.
     - **`C02` ignores road-crossing depth derating**: `350 kcmil`, 2 circuits, `rho=120`, `100% LF`, `25 °C` earth ambient gives `310 * 0.965 = 299.15 A` at 30 in, but under the 48-in crossing (`Seg 2`), depth correction `0.976` reduces ampacity to `292.0 A` (and if `rho=150` governs for individual field dry readings up to `128 °C-cm/W`, `290 * 0.965 * 0.976 = 273.1 A < 280 A/set`).
     - **`C03` ampacity (`464 A`) inconsistent with table**: `750 kcmil` (1 circuit, `100% LF`, `25 °C` ambient, 30 in) yields `530 * 0.960 = 508.8 A` at `rho=120` (or `500 * 0.960 = 480.0 A` at `rho=150`), neither of which is `464 A`.

4. **Severe Route Geometry Violations: Building Collisions, Prohibited Open-Cuts, TPZ Encroachments, Off-Route Structures, and Fueling-Point Setback Violation**
   - **Location**: `conveyance_study.xlsx` (`Segments` rows 2–17, `Structures` rows 2–17).
   - **Defects (verified via `shapely` against `C-101_Site_Utility_Plan_Rev4.dxf` and `TS-24-0117_Arborist_Tree_Survey.csv`)**:
     - **Routes pass directly through buildings (violates `UFC 3-550-01 3-11.1.3`)**: `C02` Seg 3 passes **254.6 ft** through building `MB-1`; `C03` Seg 1 passes **80.0 ft** through building `CUP-1`.
     - **Prohibited open-cut trenching across Mission Drive and Drainage Channel (violates `PCSFA-IEDS §4.3`, `UFC 3-550-01 3-11.2.2`)**: `C06` Seg 3 (`UE`) open-cuts Mission Drive (`x=760..790`); `C07` Seg 1 (`UE`) open-cuts both Mission Drive and the concrete Drainage Channel (`x=1420..1470`).
     - **Open-cut trenching through retained Tree Protection Zones (violates `PCSFA-IEDS §4.14`, `TS-24-0117`)**: `C01` Seg 1 trenches inside `T-201` TPZ (`d=15.0 ft < r=20.0 ft`); `C02` Seg 1 passes directly through `T-206` trunk (`d=0.0 ft < r=16.0 ft`); `C03` Seg 1 trenches inside `T-202` TPZ (`d=5.0 ft < r=16.0 ft`); `C04` Seg 1 trenches inside `T-208` TPZ (`d=10.0 ft < r=14.0 ft`).
     - **Manhole violates 200 ft Fueling-Point setback (`UFC 3-550-01 3-11.5.5`)**: `C02` `MH-C02-2` at `(840, 520)` is only **141.4 ft** from the Fueling Point at `(940, 420)` (minimum required: `200 ft`).
     - **Structures not on route polylines**: `MH-C01-2` (3.2 ft off route), `MH-C02-2` (1.9 ft off route), `P-C04-2` through `P-C04-7` (1.0–2.0 ft off route), and `MH-C06-1` (9.9 ft off route).
     - **`C05` terminal coordinates off `E-101` locations**: Start `(1130, 730)` is 5.0 ft from `MSG-A` `(1125, 730)`; end `(1440, 640)` is 10.0 ft from `USS-A1` `(1440, 650)`.
     - **Route length discrepancies between `Items`/`Alternatives` and actual `Segments` polylines**: `C01` reported `850 ft` vs actual `834.6 ft` (`-15.4 ft`); `C02` `1,120 ft` vs `1,079.5 ft` (`-40.5 ft`); `C03` `560 ft` vs `520.0 ft` (`-40.0 ft`); `C04` `1,960 ft` vs `1,832.8 ft` (`-127.2 ft`); `C06` `560 ft` vs `517.9 ft` (`-42.1 ft`); `C07` `1,320 ft` vs `1,261.6 ft` (`-58.4 ft`).

5. **Incorrect Conduit Fill and Jam Ratio Calculations in `Pulls`**
   - **Location**: `conveyance_study.xlsx` (`Pulls` rows 2–18, cols H–I).
   - **Expected (`TD-15AL-133_Cable_Data_Sheet.pdf` & `Supplier_Quote_Q-2608-114.pdf` Note 6)**:
     - `C01` (`500 kcmil`, `d=1.54 in`, `EB20-6` `D=6.265 in`): fill = `3*(1.54/6.265)^2 = 18.13%`, jam ratio (`1.05*D/d`) = `4.27` (or `D/d = 4.07`). Submitted: `fill_pct = 22.7%`, `jam_ratio = 3.637`.
     - `C02` (`350 kcmil`, `d=1.40 in`, `EB20-5` `D=5.263 in`): fill = `21.23%`, jam = `3.95` (`D/d=3.76`). Submitted: `27.3%`, `3.317`.
     - `C03` (`750 kcmil`, `d=1.74 in`, `EB20-6` `D=6.265 in`): fill = `23.14%`, jam = `3.78` (`D/d=3.60`). Submitted: `29.2%`, `3.207`.
     - `C04` (`250 kcmil`, `d=1.29 in`, `EB20-5` `D=5.263 in`): fill = `18.02%`, jam = `4.28` (`D/d=4.08`). Submitted: `23.4%`, `3.579`.
     - `C05` (using submitted `250 kcmil`, `RGS-5` `D=5.047 in`): fill = `19.60%`, jam = `4.11`. Submitted: `22.8%`, `3.631` (and with required `500 kcmil` in `RGS-5`, fill = `27.93%`, jam = `3.44`).
     - `C06`/`C07` (`250 kcmil`, `SCH40-5` `D=5.047 in`): fill = `19.60%`, jam = `4.11`. Submitted: `23.3%`, `3.592`.

6. **Wrong Labor Classifications, Wage Rates, and Payroll Burden Percentages (`LaborRates`)**
   - **Location**: `conveyance_study.xlsx` (`LaborRates` rows 2–9).
   - **Expected (`RFP Amd 0002 §2.1`, `CA20260022_Mod5_2026-08-06.txt`, `Payroll_Burden_and_Insurance_2026.xlsx`, `Labor_Unit_Database_PCEC_2026.xlsx`)**:
     - Statutory taxes = `FICA 7.65% + FUTA 0.60% + CA SUI 3.40% = 11.65%`. Combined with Workers' Compensation (`7538 = 8.74%`, `5190 = 4.12%`, `6218 = 7.35%`):
       - `LINEMAN` (`ELEC1245-001`): Base **`$70.16`**, Fringe **`$24.71`**, Burden **`20.39%`** (Submitted: `$68.09`, `$31.32`, `23.4%`).
       - `EQSPEC` (`ELEC1245-001`): Base **`$53.30`**, Fringe **`$22.26`**, Burden **`20.39%`** (Submitted: wrong class `EQUIP_OP_L`, `$55.49`, `$28.08`, `23.4%`).
       - `GROUNDMAN` (`ELEC1245-001`): Base **`$40.76`**, Fringe **`$21.76`**, Burden **`20.39%`** (Submitted: `$41.76`, `$26.80`, `23.4%`).
       - `ELECTRICIAN` (`ELEC0011-004`): Base `$60.80`, Fringe `$31.59`, Burden **`15.77%`** (Submitted: wrong class `ELEC_IN`, wrong burden `20.65%`).
       - `LAB1` (`LABO0300-003` Group 1): Base **`$46.48`**, Fringe **`$25.95`**, Burden **`19.00%`** (**completely omitted** from `LaborRates`).
       - `LAB3` (`LABO0300-003` Group 3): Base **`$47.58`**, Fringe **`$25.95`**, Burden **`19.00%`** (Submitted: wrong class `LAB_G3`, `$44.19`, `$25.04`, `24.45%`).
       - `LAB4` (`LABO0300-003` Group 4): Base **`$49.13`**, Fringe **`$25.95`**, Burden **`19.00%`** (Submitted: wrong class `LAB_G4`, `$45.74`, `$25.04`, `24.45%`).
       - `PUMPOP` (`ENGI0012-024` Group 1): Base **`$63.40`**, Fringe **`$33.20`**, Burden **`19.00%`** (Submitted: wrong classifications `OP_G6` `$59.10/$33.40` and `OP_G8` `$59.40/$33.40`, wrong burden `21.95%`).

7. **Six of Seven Economic Markup Parameters Fail RFP Amd 0002 §3.6 Tolerance (`0.02` Percentage Points)**
   - **Location**: `conveyance_study.xlsx` (`Markups` rows 2–7) and `conveyance_study_report.md`.
   - **Expected vs Observed**:
     - `jooh_pct`: Expected **`9.5%`** (`RFP Amd 0002 §3.6`) vs Observed **`8.5%`** (`-1.00 pp`).
     - `hooh_pct`: Expected **`4.5%`** (`RFP Amd 0002 §3.6`) vs Observed **`4.25%`** (`-0.25 pp`).
     - `profit_pct`: Expected **`7.95%`** (Weighted Guidelines per `RFP §3.6` & `UFC 3-740-05 11-2.2`: Risk `20%*0.08=1.60%`, Difficulty `15%*0.09=1.35%`, Size `$4.2M` `15%*0.06143=0.921%`, Duration `15 mo` `15%*0.08478=1.272%`, Investment `5%*0.06=0.30%`, Gov Assist `5%*0.07=0.35%`, Subcontracting `30%` `25%*0.08625=2.156%` -> `7.949%`) vs Observed **`9.54%`** (`+1.59 pp`).
     - `bond_rate_pct`: Expected **`0.9270%`** (`Sierra Surety Class B` on `$4,200,000` contract = `$37,800` base * `1.03` for 3 months over 12 months = `$38,934`; `$38,934 / $4,200,000 = 0.9270%`) vs Observed **`1.2163%`** (`+0.29 pp`).
     - `escalation_factor`: Expected **`1.0194`** (`UFS 3-701-01 Table 4-2` linear interpolation from `2026-09-15` [`1.041501`] to `2027-08-18` [`1.061693`], ratio `1.01939`) vs Observed **`1.0201`** (computed to wrong midpoint `2027-08-31`; `+0.07 pp`).
     - `contingency_pct`: Expected **`5.0%`** (`RFP Amd 0002 §3.6`) vs Observed **`10.0%`** (`+5.00 pp`).

8. **Invalid / Non-Existent Take-off Codes Across `Takeoff` Sheet (48 of 71 Codes Invented)**
   - **Location**: `conveyance_study.xlsx` (`Takeoff` rows 2–485, col C).
   - **Expected**: Task specification and `RFP §3.7–3.8` require take-off codes to be the exact codes from `Labor_Unit_Database_PCEC_2026.xlsx`, `Supplier_Quote_Q-2608-114.pdf`, and `SUB-HDD`/`SUB-JB`/`SUB-JS`.
   - **Observed**: 48 of 71 unique codes in `Takeoff` do not exist in either the labor-unit database or supplier quote (e.g., `EXC-T`, `BED-SAND`, `SAND-TH`, `COND-5`, `COND-6`, `PVC-40-5`, `PVC-40-6`, `PVC-EB-5`, `PVC-EB-6`, `CAB-250`, `CAB-350`, `CAB-500`, `CAB-750`, `CONC-DB`, `MH-EXC`, `MH-887`, `TAPE-W`, `TAPE-W-M`, `GND-40`, `GND-40-M`, `ACSR-10`, `ACSR-336`, `RMC-5-M`, `EMT-4-M`, `TRAY-EN`, `TRAY-LD`, etc.). Consequently, direct labor hours, labor/equipment/material dollars, and rolled-up project costs across all alternatives cannot reconcile to the RFP estimating basis.