### Deliverable

- **Signed Technical Note (Word `.docx`):** `/filesystem/CFDME-2025-041_transient_solve_disposition_revA.docx`
  - Formatted on **The CFD ME** letterhead (`AZ PE #48213`, Revision A, dated `10/10/2025`), 8 pages, with embedded Attempt 3 diagnostic residual/probe figure, Authorizing PE stamp block (`Gordon Selby, PE`, AZ #48213), Reviewing Engineer concurrence block (`Marguerite Falk, PE`, AZ #42798), and verbatim stamp boundary language (*"CFD thermal analysis only. Fire-resistance rating certified separately by others."*).

---

### Key Technical Results & Disposition Summary

1. **Residual Plateau Diagnosis & Existence of a Steady Solution**
   - **Disposition:** **Stop-work on steady solves.** Mulshi Simulation Labs shall not initiate a fourth steady-solve attempt; all three steady recovery options proposed in `log.solve_20251009_attempt3.txt` are rejected.
   - **What the plateau is:** Not convergence stalling or GAMG noise, but the **physical buoyant-plume puffing instability** (periodic vortex shedding/necking). After monotonic decay through iteration 400, Attempt 3 (`SLURM Job 41304`) plateaued between `3.24 × 10⁻⁴` and `7.83 × 10⁻⁴` (dimensionless) on `Ux` and `2.02 × 10⁻⁵` to `2.86 × 10⁻⁵` (dimensionless) on `p`, while Probe 0 at `(1.5 m, 0.0 m, 8.0 m)` oscillated by `~40 K` in `T` and `~2.4 m/s` in `Uz`.
   - **Predicted vs. Observed Puffing (`D = 3.0 m`, Cetegen–Ahmed per Modeling Standard rev 4 §4):**
     - **Predicted:** `f_pred = 1.5 · (3.0 m)⁻¹/² = 0.87 Hz` (`0.8660 Hz`), `T_pred = 1.15 s` (`1.1547 s`).
     - **Observed (Attempt 3):** `T_obs = 1.15 s`, `f_obs = 0.87 Hz` (`0.8696 Hz`).
     - **Closeness:** **`0.41 %` difference** (`99.59 %` agreement) against exact unrounded Cetegen–Ahmed values (`0.00 %` difference at two-decimal precision).
   - **Steady solution existence:** **No.** A buoyant fire plume at `D = 3.0 m` (`Fr = 0.92, 1.48, 2.21` [dimensionless] for `5.0, 8.0, 12.0 m/s`) has no time-invariant steady solution.

2. **Standards Audit of Delivered Setup (`CFDME_Modeling_Standards_Fire_rev4.pdf`)**
   - **Non-conforming items & required fixes:** Forced steady SIMPLE override (`§3.1/§3.6/§4`) → transient PIMPLE LES + multi-region CHT; `RAS kEpsilon` (`§5`) → LES `WALE` (preferred) or `Dynamic Smagorinsky`; steady `controlDict` (`§4`) → authorized transient block below; chemistry solved every 5 iterations (`§3.3`) → EDC chemistry coupled on every time step; 1-band `greyMeanCombustion` (`§3.4/App. A`) → 2-band `fvDOM` split at `2.5 μm` plus cavity radiation; omitted CHT solid regions (`§3.5/§6`) → coupled `atmosphere`, `outerLeaf`, `cavity`, `innerLeaf`, and `ties` with temperature-dependent solid properties; steady/upwind `fvSchemes` & `residualControlOverride.dict` → time-accurate second-order LES schemes; RANS `atmBoundaryLayerInletEpsilon` → LES SGS-consistent companion inlet BCs.
   - **Quarantine:** `Case/system_archive/OAS_case_setup_from_DWA.txt` is formally quarantined as a `§7` Cross-Regime Transfer violation from aerospace case `CFDME-2024-018`.

3. **Authorized Transient `system/controlDict` & Comparison vs. Mulshi Delivered**
   - **Reference dictionary (`fireFoam_transient_controlDict.txt`):** Governs case-specific ceilings and I/O defaults (`maxDeltaT = 0.01 s`, `deltaT = 0.001 s`, `startFrom = latestTime`, `writePrecision = 8`).
   - **Case-specific bounds (`§4`):** Largest compliant `writeInterval` (`≥ 25` samples/period) = **`0.0461 s`** (`1.1547 s / 25 = 0.046188 s`, floored to 4 decimals; `25.05` samples/period; `0.0460 s` on rounded `1.15 s`). Shortest compliant `endTime` (`8.00 s` startup + `≥ 20` periods) = **`31.10 s`** (`8.00 s + 20 × 1.1547 s = 31.094 s`, ceiling to 2 decimals; `20.01` cycles; `31.00 s` on rounded `1.15 s`).
   - **9 differing entries vs. Mulshi's delivered `controlDict`** (8 unchanged entries carry forward):
     - `startFrom`: `startTime` → `latestTime`
     - `endTime`: `2000` (iterations; stopped at 800) → `31.10 s`
     - `deltaT`: `0.01` (fixed pseudo-step) → `0.001 s`
     - `adjustTimeStep`: `no` → `yes`
     - `maxCo`: *(omitted)* → `0.9` (dimensionless)
     - `maxDeltaT`: *(omitted)* → `0.01 s`
     - `writeControl`: `timeStep` → `adjustableRunTime`
     - `writeInterval`: `100` (iterations) → `0.0461 s`
     - `writePrecision`: `6` → `8`

4. **Mesh, Verification Coverage & Carry-Forward / Inlet Settings**
   - **Mesh used in Attempt 3:** The **`11,214,862`-cell 5-region production mesh** (`OAS-WUI-01_revC`, `z_max = 40.0 m`, L0 `4.0 m` to L7 `0.03125 m` + prism layers, `V_min = 3.02 × 10⁻⁶ m³`, `dx_eff = 0.0145 m`, built in `3 h 12 min` on 32 cores) — **not** the `11,196,000`-cell fluid-only study fine grid (`z_max = 60.0 m`, `dx_min = 0.125 m`).
   - **Verification covers:** Production `checkMesh` (`max non-orthogonality 58.34° < 65°`, `max skewness 2.14 < 4.0`, `AR 8.42`) and fluid-only plume LES resolution on the study fine grid (`D*/dx = 7.52`, Pope `84 % ≥ 80 %` at `z = 2.82 m`, puffing period convergence `1.14 → 1.15 → 1.15 s`).
   - **Verification does NOT cover:** Post-solve Pope TKE on the production mesh; solid leaf, `205 mm` cavity, and `3.8 mm` steel-tie (`31.25 mm` L7) CHT resolution; near-wall `y+`; `40.0 m` vs. `60.0 m` ceiling height sensitivity; `12.0 m/s` / oblique `240°` patch mapping; excluded `OAS-WUI-01_revD` (`610 mm` parapet); and production-mesh runtime.
   - **Carry-forward & Inlet Settings:** Production mesh (after `splitMeshRegions`), `fireFoam` v2312, fluid `hePsiThermo` (`sutherland`/`janaf`), `EDC` `C7H16` (every step), `fvDOM` framework (upgraded to 2-band + cavity), probes (augmented), and ABL inlet: `atmBoundaryLayerInletVelocity`, `Uref = 8.0 m/s` (matrix `5.0, 8.0, 12.0 m/s`), `Zref = 6.1 m` (`20 ft`), `z0 = 0.03 m`, `d = 0.0 m`, `flowDir = (cos 240°, sin 240°, 0)` (matrix `240°`, `270°`), `T_inf = 308.15 K` (`35.0 °C`), with companion turbulence BCs updated to LES SGS.

5. **Cost, Projection Basis Audit & Attempt 3 Consumption**
   - **Firm projection basis (Falk 10/09/2025, `40.00 s` in `5 h 45 min` = `6.96 s/h`):**
     - **One authorized case (`31.10 s`):** **`4 h 28 min`** pure solver wall clock (`4 h 27 min` at `31.00 s`).
     - **Full SOW §3.1 matrix (6 cases):** **`26 h 49 min`** pure solver wall clock (`26 h 44 min` at `31.00 s`).
   - **Can the projection basis be met?** **No.** Conditions 1a (fixed mesh), 1b (fixed solver stack), 1c (fixed core count — study burst core count unrecorded), 2 (rate from production grid), and 3 (inlet invariance) all fail; Conditions 4 and 5 are met procedurally with a schedule/queue-wait caveat.
   - **Time step, Courant margin & value of the figure:** Study fine grid ran at `Mean Co = 0.47`, `Max Co = 0.90` against `maxCo = 0.9` (**zero Courant margin, `0.00` [dim.]**) and `dt_avg = 0.0022 s` (`4.55×` below non-binding `maxDeltaT = 0.01 s`). Smaller production cells (`2×–8.6×`), `12.0 m/s` wind, CHT, and 2-band cavity radiation will shrink `dt` and push runtime well above `4 h 28 min`. The projection is worth **only as an optimistic lower-bound floor**; execute a `2.00–5.00 s` production-mesh timing benchmark before committing full matrix compute.
   - **Attempt 3 consumption & usability:** Consumed **`6 h 41 min`** solver wall clock (`424.3 CPU-h` across 64 cores) — **`2 h 13 min` more (`+49.5 %`, `1.50×`)** than one authorized case on the firm's basis. **Zero solved fields are usable downstream** (discarded as both deliverable and LES initial condition); retain only the log for QA diagnostic evidence.