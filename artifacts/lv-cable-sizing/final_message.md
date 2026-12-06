The low-voltage wire schedule and supporting design deliverables for **Project P-4210 — Building 4210, Consolidated Support Facility (Naval Support Activity Whitmore Ridge, NSA-WR)** have been completed and packaged into:

- **`/filesystem/electrical__lv_cable_sizing__blind/output/submission.zip`** (49,641 bytes, 5 top-level files):
  1. `wire_schedule.csv` — Complete 32-circuit, 27-column low-voltage wire schedule covering service entrance, feeders, motor/equipment feeders, and branch circuits.
  2. `E-621_wire_schedule.dxf` — Issued-for-construction contract drawing sheet `E-621` with project title block (`P-4210`, `E-621`, `NAVAL SUPPORT ACTIVITY WHITMORE RIDGE (NSA-WR)`), abbreviation legend, and all 32 circuit rows in exact `wire_schedule.csv` column order.
  3. `calc_book.xlsx` — Three-sheet calculation workbook (`front_sheet`, `duct_assignment`, `cost_ledger`) written as stored numeric values with source-document and clause traceability.
  4. `design_basis.md` — Basis of Design narrative opening with the structured JSON summary block (`codes_of_record`, `environment`, `sources`, `voltage_drop`, `cost`, `duct_assignment`, `mutual_heating_rise_k`).
  5. `constraint_register.xlsx` — 76-row atomic criteria compliance matrix tracing each governing requirement (and explicit non-governing/superseded documents) to its source document, clause, value, applicability, and resolution.

---

### Key Engineering Results

- **Codes of Record & Precedence**: `IBC 2024` and `NFPA 70 (NEC) 2023`, adopted by **`UFC 1-200-01` (Change 4, 2024-12-17, §§1-6.2 & 1-6.3.1.1)** based on the design start date of `2025-07-14` (`G-001`). Where criteria conflict, the most restrictive requirement governs (`G-001`, `EDS-26 Rev 4 §1.1`). Superseded documents (`EDS-26 Rev 2`, `E-601 Rev A`) and non-basis products (`Meridian Cable MC-BW-2025`) are excluded.
- **Environmental Basis**:
  - Outdoor design dry-bulb: **`42 °C`** (`NOAA USW00003145` peak `DLY-TMAX-NORMAL = 106.8 °F = 41.56 °C`, rounded up per `EDS-26 §5.2`).
  - Roof tray (`CT-R1`) ambient: **`46 °C`** (`42 °C + 4 K` solar elevation, `EDS-26 §5.4`), solar irradiance **`1030 W/m²`**.
  - Undisturbed earth ambient: **`27.45 °C`** (`NOAA USW00003145` 366-day mean `DLY-TAVG-NORMAL = 24.45 °C + 3 K` per `EDS-26 §5.3.2`; seasonal spring probe measurements rejected).
  - Thermal resistivities: **`0.60 K·m/W`** fluidised thermal backfill (`GEO-4210-T §2.2` + `E-619`; native soil `0.95 K·m/W` rejected), **`0.55 K·m/W`** concrete encasement (`GEO-4210-T §2.3`), load factor **`1.0`** (`UFC 3-501-01 §3-2.3.3`).
  - Interior mechanical/pump/electrical spaces: **`45 °C`** (`F-01, F-03, B-11..B-15`) and **`40 °C`** (all other interior spaces) per `M-501-C`.
- **Service Entrance (`SE-1`) & Duct Banks (`E-619`)**:
  - `SE-1` (`T-1 -> MSB-1`, `DB-1`, `320 ft`): **`6× 500 kcmil CU`** with **`4/0 CU`** EGC per set in ducts **`D1, D2, D5, D6, D9, D10`**, sized for full `2000 A` main bus capacity (`EDS-26 §3.2.1`) and voltage drop at `1600 A` OCPD (`1.04%`). Mutual heating rise in `DB-1` = **`31.09 K`** (`348.1 A/set × 6 = 2088.6 A >= 2000 A`), leaving buffer column `D3, D7` open and `D11, D12` reserved per `E-619`.
  - `F-10` (`MSB-1 -> DP-4`, `DB-1`, `369 ft`): **`2× 500 kcmil AL`** with **`1 CU`** EGC per set in ducts **`D4, D8`** (mutual heating rise **`23.53 K`**, `302.2 A/set × 2 = 604.5 A >= 600 A`, cumulative VD `2.78% <= 3.0%`).
  - `F-05` (`MSB-1 -> DP-3`, `DB-2`, `514 ft`): **`3× 600 kcmil AL`** with **`250 kcmil CU`** EGC per set (upsized per `NEC 250.122(B)`) in ducts **`E1, E2, E3`** (`E4` reserved for communications; mutual heating rise **`1.54 K`**, `336.0 A/set × 3 = 1008 A`, cumulative VD `2.58% <= 3.0%`).
- **Roof Cable Tray (`CT-R1`)**:
  - Single-layer 18-in aluminium ladder tray (`26 05 33 §2.3`), `N = 18` CCCs (`k_t = 1.90`), `F-04`/`F-12` = `2× 4/0 AL` (`3 CU` EGC) and `F-08`/`F-13` = `1× 4/0 AL` (`6 CU` EGC), `171.9 A/set`, total cable OD sum = **`12.21 in`** (all 24 cables including EGCs; `10.40 in` phase-only) `<= 16.20 in` (`90%` fill cap).
- **Voltage Drop Budget & Transformer Reset**:
  - Starts at secondary terminals of `T-1` (`WRPU` service letter + `UFC 3-501-01 §3-2.7.4.3.1`).
  - Feeder chains spend up to **`2.99%`** (`<= 3.0%`), branch circuits `<= 3.0%`, and combined totals `<= 5.0%` (`UFC 3-501-01 §3-2.7.4.3.2`, `EDS-26 §4.2`), with `F-03` fire pump `<= 1.5%` running and `<= 15%` locked-rotor (`NEC 695.7`) and `F-01` UPS `<= 1.5%`.
  - Voltage drop **resets** at the `480V -> 208Y/120V` dry-type transformers `TX-1` (`LP-1`, `LP-2`) and `TX-2` (`LP-3`, `LP-4`) per `UFC 3-501-01 §3-2.7.4.3.3.b` (`6` of `18` branch circuits — `B-01` through `B-06` — are reset downstream of `TX-1`/`TX-2`; the remaining `12` branch circuits at `480 V` inherit upstream feeder VD).
- **Standardisation & Installed Cost**:
  - Distinct large phase conductor sizes (`> #1 AWG`): **`5`** (`4/0`, `300 kcmil`, `400 kcmil`, `500 kcmil`, `600 kcmil`), satisfying `EDS-26 §3.4.2` (`<= 5`).
  - Total conductor length: **`40,888 ft`** (`>= 38,000 ft` threshold, qualifying for the **`-6%`** campus quantity break on conductor material and pulling labour).
  - **Installed Package Cost**:
    - Conductor (gross): `$99,420.79` (`$74,970.80` material + `$24,449.99` labour)
    - Campus Quantity Break (`-6%`): `-$5,965.25` (`-$4,498.25` material + `-$1,467.00` labour)
    - Conductor (net): `$93,455.54` (`$70,472.55` material + `$22,982.99` labour)
    - Terminations: `$9,601.70` (`$5,100.92` material + `$4,500.78` labour)
    - Interior Rigid Steel Conduit (RSC): `$47,589.60` (`$21,406.08` material + `$26,183.52` labour)
    - **Grand Total**: **`$150,646.84`** (`$96,979.55` material + `$53,667.29` labour), reconciled exactly across `calc_book.xlsx`, `design_basis.md`, and independent recalculation with **0 hard violations and 0 warnings**.