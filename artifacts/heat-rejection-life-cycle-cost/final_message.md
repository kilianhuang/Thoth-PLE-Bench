### Audit Verification & Remediation Summary

All four findings from the independent peer-review report were verified directly against the governing source documents on disk (`VD-04`, `DC-02 Rev 3`, `WT-01`, `UFM 3-230-13`, `VD-02`, `VD-03`, `M-601`, `EC-01`). **Three confirmed defects were fixed**, and **one finding was refuted against the source text** (retaining the globally optimal `SATURATED-EXIT` basis):

1. **Confirmed & Fixed — `DE-2` Certified Drift Rate (`0.002%`, not `0.001%`):**
   - Verified in `VD-04 Section 1` (`DE-2 = 0.002%` of design circulating water flow) and `23 65 00 §2.3`.
   - Updated `scripts/engine.py`, regenerated all three DXF schedules (`DRIFT 0.002` on every cell row), all three Excel workbooks (`AnnualDrift_kgal` updated to `8.25 kgal/yr` for `CUP`, `8.50 kgal/yr` for `ANNEX`, `14.74 kgal/yr` for `LAB`; blowdown and LCC water costs recalculated), `constraint_register.csv`, and `design_basis.md`.

2. **Confirmed & Fixed — `constraint_register.csv` Clause Citations & Hard-Requirement Coverage:**
   - Corrected all six misnumbered `DC-02` citations directly against `DC-02 Rev 3`: cell count/matching (`6.1`), pump hydraulic curves (`6.4 & Table 2`), design point capability (`6.9`), peak coincident demand (`6.10 & Appendix A.2`), freeze protection (`5.4`), and evaporation formulation (`7`).
   - Added explicit hard-requirement rows for `DC-02 5.5` (psychrometrics), `DC-02 6.2` (condenser water flow), `DC-02 6.5` (chiller staging), `DC-02 6.6` (cell staging), `DC-02 6.7` (CWS reset schedule), `WT-01 Section 2` (`WQP` analysis of record), and `UFM 3-230-13 5-3.2.5 & Eq. 5-8` (`150 ppm` silica solubility limit; calcium sulfate `Eq. 5-7` is explicitly addressed by the inhibitor per `WT-01 §4`). Register now contains **62 governing rows** with **zero** superseded/cancelled authorities cited.

3. **Confirmed & Fixed — Prose/Value Contradictions in `design_basis.md` & `constraint_register.csv`:**
   - Corrected circulating M-alkalinity to **`120 ppm as CaCO3`** (`WT-01 §3`), rated VFD efficiency to **`0.97`** (`VD-02`, `Drives` sheet), scenario bin grid to **`2 deg F WB x 5 deg F DB`** (`DC-02 §5.3`), and fixed chiller parameters (`VD-03 Section 1`, `M-601`): `CUP` `2 × 500T York YT 1758kW/6.28COP/Vanes` (`60.0–95.0 °F`, `750–1,800 gpm/ch`), `ANNEX` `2 × 500T Trane CVHE 1758kW/5.96COP/Vanes` (`75.0–95.0 °F`, `750–1,800 gpm/ch`), and `LAB` `3 × 425T York YT 1495kW/7.51COP/VSD` (`55.0–95.0 °F`, `532–1,278 gpm/ch`).

4. **Checked & Refuted — `ANNEX` `LOSS-FACTOR` Claim:**
   - Per `DC-02 §7`, `LOSS-FACTOR` must use the exact constant and temperature basis stated and confirmed by `UFM 3-230-13` Chapter 5 (PDF p. 127 / doc p. 110, `EXAMPLE 4-2`): $E = 0.01 \times R \times \Delta T_\text{°F} / 10 = \mathbf{0.001 \times R\text{ (gpm)} \times \Delta T\text{ (}^\circ\text{F)}}$ (confirmed by `EXAMPLE 4-2`: $0.01 \times 5000 \times 14 / 10 = 70\text{ gpm}$), **not** `0.0008`.
   - Using the governing `0.001` constant on `ANNEX` (`4 × CTX-0600-S` at `1,800 gpm`, `CWSMIN = 75.0 °F`, `CWSOFFSET = 11.0 °F`, `COC = 4.00`) produces **`13,250.2 kgal/yr > 12,600 kgal/yr`** (violating `PW-LTR-019`) and renders `4 × CTX-0600-S` infeasible under `LOSS-FACTOR` (best `LOSS-FACTOR`-feasible `ANNEX` configuration has negative Net Savings of `-$228,032`).
   - Retaining **`SATURATED-EXIT`** captures winter sensible cooling on the high-EWT Data Annex, making `4 × CTX-0600-S` compliant (`12,589.97 <= 12,600 kgal/yr`) and achieving the true global optimum (`NetSavings = +$260,323.85`). This comparison is documented explicitly in `design_basis.md §3.3`.

---

### Updated Deliverable & Key Computed Results

- **Archive path:** `/filesystem/final_batch4__mechanical_task3_ct_heat_lcc__blind/output/submission.zip` (`125,193 bytes`), containing all 8 required files (`CT_SCHEDULE_{CUP,ANNEX,LAB}.dxf`, `CT_CALC_{CUP,ANNEX,LAB}.xlsx`, `constraint_register.csv`, `design_basis.md`).

| Parameter | CUP | ANNEX | LAB |
|---|---:|---:|---:|
| Selected Plant (`SS-304`, `DE-2` `0.002%` drift) | `4 × CTX-0600-S` | `4 × CTX-0600-S` | `3 × CTX-0900-H` |
| `GPMTOTAL` / Cell Flow (`WFR`) | `1,800` / `450 gpm` (`0.7500`) | `1,800` / `450 gpm` (`0.7500`) | `2,028` / `676 gpm` (`0.7511`) |
| Achieved Design `CWS` / `CWR` / `App` / `Rng` | `85.36` / `98.02` / `5.36` / `12.66 °F` | `85.69` / `99.38` / `5.69` / `13.68 °F` | `85.99` / `100.57` / `5.99` / `14.58 °F` |
| Reset (`CWSMIN` / `CWSOFFSET`) & `COC` | `65.50` / `11.50 °F`, `4.14` | `79.50` / `11.60 °F`, `4.00` | `57.50` / `8.75 °F`, `3.88` |
| `AnnualDrift_kgal` / `AnnualMakeup_kgal` | `8.25` / `9,587.92` (`<=10,300`) | `8.50` / `12,589.97` (`<=12,600`) | `14.74` / `16,987.81` (`<=17,400`) |
| `PeakCoincidentDemand_kW` / MCC Spare | `515.07` / `528.00 kW` | `571.10` / `590.00 kW` | `634.17` / `641.14 kW` |
| `LCC_USD` / `BasicDesignLCC_USD` | `$5,647,092.86` / `$5,893,187.51` | `$7,642,022.56` / `$7,902,346.40` | `$7,771,208.84` / `$8,065,792.73` |
| **Life-Cycle `NetSavings_USD`** | **`$246,094.65`** | **`$260,323.85`** | **`$294,583.89`** |
| **Governing Constraint (Relative Margin)** | **`electrical capacity` (`0.0245`)** | **`water allocation` (`0.0008`)** | **`electrical capacity` (`0.0109`)** |

- **Verification:** Re-ran `scripts/verify_submission.py` plus direct archive inspection on `output/submission.zip` — **all checks passed with zero failures** (exact `DRIFT 0.002` in all three DXFs, exact updated `AnnualDrift_kgal` and LCC identities in all three workbooks, 62 valid register rows with zero superseded authorities, zero stale tokens in `constraint_register.csv` and `design_basis.md`).