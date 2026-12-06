### Deliverable Package

The complete wind lateral engineering submittal for **Building A2 — Northern Divide Data Campus** (Lewis and Clark County, Montana) has been packaged and verified at:

- **`/filesystem/final_batch4__structural_task5_wind_diaphragm_shear__blind/output/submission.zip`** (`420 KB`) containing the five required root files:
  1. `lateral_schedule.xlsx` (`23,527 bytes`) — 9 populated worksheets (`DeckZones`, `ChordSchedule`, `Piers`, `ShearWalls`, `Diaphragm`, `Chords`, `Drift`, `Convergence`, `Cost`) matching the issued template schema, all reported as ASD (`0.6W`) magnitudes at mesh level `L2` (`H = 5.0 ft`).
  2. `diaphragm_plan.dxf` (`92,196 bytes`) — plan view drawings on the building grid in feet (`0..240 ft × 0..180 ft` with the `60 ft × 40 ft` NE generator-yard notch and `40 ft × 30 ft` mechanical well) for both transverse (`W01`) and longitudinal (`W07`) wind directions, using all 7 required CAD layers (`S-GRID`, `S-DIAP-ZONE`, `S-DIAP-SHEAR`, `S-WALL-REAC`, `S-CHRD`, `S-COLL`, `S-ANNO-TEXT`) with clean non-overlapping annotations and explicit ASD load notes.
  3. `constraint_register.xlsx` (`12,240 bytes`) — sheet `Register` with `102` audited requirement rows strictly citing active governing corpus documents only (zero superseded revisions or Building A1 / Hall B citations), `≤ 3` verbatim clauses per row, and `≤ 8` numeric tokens per row.
  4. `calculations.pdf` (`480,888 bytes`) — 6-page `8.5 × 11 in` portrait calculation package covering design basis, velocity pressures and parapet cantilever transfer, as-built geometry and `VE-1` solver verification, deck zone design with diaphragm shear contour plots, shear wall reactions, deflections, mesh convergence, chord/collector design, quarter-point station shears, panel connections (`E1`, `B1`, `T1`), and package cost.
  5. `design_basis.md` (`10,874 bytes`) — design basis narrative containing the two required `Spec 01 33 00` Section 1.6 summary tables and resolution of all nine conflicts between issued and superseded project documents.

---

### Key Engineering & Verification Results

- **Governing Wind & As-Built Basis:**
  - `2021 IBC` / `ASCE/SEI 7-16`, Risk Category `III`, `V = 115 mph`, Exposure `C`, `K_d = 0.85`, `K_zt = 1.19` (`TS-2026-02`), `z_g = 3,940.0 ft` NAVD 88 (`ALTA-2025-77`) $\Rightarrow$ `K_e = 0.8671`, `K_z(28 ft) = 0.9681`, `q_h(28 ft) = 28.75 psf`, `q_p(31 ft) = 29.37 psf`, `q_p(36 ft) = 30.31 psf`.
  - As-built geometry from `NDDC-A2_Federated_Model_2026.ifc` and `SR-2026-118` / `Roof_Line_Scan_2026-08-14.ply`: net roof area `39,600 sf`, solid north mechanical screen wall (`N108`–`N111`, `x = 96..168 ft`) to `36.00 ft`, and field-cut opening `S14-O1` (`x = 194.5..202.5 ft`) yielding **73 active piers** across 63 precast panels (`S14-P1` width `2.5 ft`, `k = 5.703 kip/in`; `1.5 ft` east leg neglected per `EOR-NDDC-A2-S01` Section 5.4).
  - Wall line `E2` wind pressures from `WT-2026-07_Cp_by_azimuth.csv` and `A-301` Rev C (`GENERATOR YARD - WEST ELEVATION`) are applied along `(+1, 0)` consistent with the wind-study windward/leeward sign convention; compliance was also verified under the alternate geometric normal.

- **FE Solver (`DIAPH-MT 1.0`) Verification & Mesh Convergence:**
  - **`VE-1` Verification Benchmark:** Exact match on all published quantities (`240` elements, `273` nodes, `20.00 kips` resultant, `10.00 / 10.00 kips` wall reactions, `185.2 plf` max unit shear, `2.57 kips` max chord force, `0.1669 in` max Y displacement).
  - **Mesh Convergence (`Wall W`, Scenario `W01`):** `L1 (10.0 ft, 396 elem) = 46.192 kips`, `L2 (5.0 ft, 1,584 elem) = 46.387 kips`, `L3 (2.5 ft, 6,336 elem) = 46.486 kips` $\Rightarrow$ `L2`-to-`L3` relative change = **`0.212%`** ($\le 5.0\%$, PASS).

- **Optimized Code-Compliant Lateral Package Design (`L2`, ASD `0.6W`):**
  - **Roof Deck (`4` distinct types $\le 4$ limit):** `D22-36/4-2` (`Z11, Z13, Z21, Z22, Z31`; `Z22` `G' = 17.8 × 1.15 = 20.47 kip/in` stiffness only), `D22-36/4-4` (`Z41, Z43`), `D22-36/7-4` (`Z32, Z33, Z42`), `D20-36/7-4` (`Z12, Z23`). All 12 zones satisfy `v_max ≤ S_n / 2.35` (peak utilization `0.96` in `Z43`).
  - **Chords & Collectors:** `PL12x1` on re-entrant notch chord `C-E2` and `PL3x3/8` on the other 11 chord/collector lines (`C-S`, `C-N1`, `C-N2`, `C-E`, `C-W`, `K-N2`, `K-E2`, `O-S`, `O-N`, `O-W`, `O-E`). All tension and compression checks pass.
  - **Deformation Limits:** Peak ASD relative diaphragm deflections `X = 0.2512 in`, `Y = 0.2991 in` (both $\le 0.55\text{ in}$, PASS); peak precast pier drift `0.1510 in` ($\le h/400 = 0.84\text{ in}$, PASS).
  - **Panel Connections:** `148` Type `E1` deck-to-panel embeds (`$27,380.00`), all 63 panels pass Type `B1` base shear (peak `1.394 ≤ 1.400 kip/ft` on `E201`), and `9` panels require Type `T1` base tie-downs (`N201, N202, N204, E201, E202, E203, E204, N110, N112`, `$22,050.00`, peak tension `27.14 ≤ 88.0 kips`).
  - **Governing Wind Scenario by Wall Line (`L2` max reaction):** `S: W07`, `E: W05`, `N2: W03`, `E2: W01`, `N1: W07`, `W: W01`.
  - **Total Installed Package Cost:** **`$208,846.73`** (`$141,012.00` deck + `$18,404.73` chords/collectors + `$27,380.00` E1 embeds + `$22,050.00` T1 tie-downs) — **`$101,153.27` below** the `$310,000.00` budget cap.