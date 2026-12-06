The completed roof deck design deliverable for **DC-2 Helena Data Centre — Building A** has been packaged and verified at:

- **`/filesystem/final_batch4__structural_task7_roof_deck_design__blind/output/submission.zip`**

### Archive Contents (at ZIP root)

1. **`deck_design.xlsx`** — Complete design workbook containing all six required sheets (`Zones`, `DesignBasis`, `Drifts`, `CalcSummary`, `Diaphragm`, `BOM`).
2. **`roof_deck_plan.dxf`** — Roof deck zoning and framing plan in feet in project grid coordinates (`x ∈ [0, 240]`, `y ∈ [0, 180]`, origin at Grid `1-A`), with closed `LWPOLYLINE` zone rectangles on `S-DECK-ZONE`, `TEXT` zone labels strictly inside each zone on `S-DECK-TEXT`, joists/girders/braced bays on `S-FRAMING`, and framed roof openings (`RO-1`, `RO-2`, `RO-3`) on `S-OPENING`.
3. **`constraint_register.xlsx`** — Sheet `Register` containing 73 verbatim-verified governing requirements across `OBD-DC2-A Rev A`, `T-118`, `DC2-A-STR Rev C`, `SNOW-2026-014 Rev 0`, `USGS_ASCE7-22_RC-III_SiteClass-D`, `EOR-DC-RD-01 Rev 2`, `LAT-2026-003 Rev 1`, `NORDECK B-36 2026 Edition`, `Joist_and_Joist_Girder_Schedule`, `S-501 Rev 2`, `Deck_Stock_Availability_2026-07`, `CP-RD-2026 Rev 0`, `UFC 3-301-01`, and `29 CFR 1926.754(e)(3)` (with all superseded/non-governing revisions excluded).
4. **`design_basis.md`** — Engineering narrative documenting the governing document hierarchy and conflict resolution, snow/wind/seismic bases, semi-rigid FEM diaphragm analysis and classification, zoning rationale, constructability compliance, and installed cost breakdown.

---

### Key Design Basis & Analytical Results

- **Governing Document Hierarchy**: `DC2-A-STR Rev C` governs 3D geometry (relocating `SCR-N` to `y = 164 ft` over withdrawn `A-201 Rev B`); `EOR-DC-RD-01 Rev 2` governs loads, combinations, resistance factors, and zoning rules (superseding `Rev 1`); `SNOW-2026-014 Rev 0` governs `pg = 63 psf` (RC II basis per `UFC 3-301-01` para 2-4.5); `USGS ASCE 7-22 RC-III Site Class D` governs `SDS = 0.44`, `SD1 = 0.24`, `SDC = D`; and `OBD-DC2-A` Sec 5 + `Deck_Stock_Availability_2026-07` exclude 16 gage deck (14-week lead time > 9-week limit).
- **Design Basis Parameters (`DesignBasis` sheet)**:
  - Snow & Gravity: `PG_PSF = 63.0`, `CE = 0.90`, `CT = 1.00`, `IS = 1.10`, `PF_PSF = 43.66`, `GAMMA_PCF = 22.19`, `LR_PSF = 20.0` (unreduced per `EOR-DC-RD-01 Rev 2` Clause 4.2 & `UFC 3-301-01` Table E-1 Item 51).
  - Wind & Uplift: `QH_PSF = 29.93`, `A_ZONE_FT = 12.8`, `WIND_X_KIP = 118.0`, `WIND_Y_KIP = 152.0`.
  - Seismic & Diaphragm: `SDS = 0.44`, `IE = 1.25`, `R = 3.25`, `W_SEISMIC_PSF = 26.73` (`18.0 + 0.20 × 43.66`), `FPX_KIP = 195.43` (design verified for both gross and net seismic force), `DIAPHRAGM_CLASS = SEMI-RIGID`.
- **Reported Snow Drifts (`Drifts` sheet)**:
  - `MEP-PH-1` face `W`: `104.28 psf` peak surcharge, `60.00 ft` to `41.20 ft`
  - `SCR-N` face `S`: `89.46 psf` peak surcharge, `163.67 ft` to `147.54 ft`
  - `PARAPET` face `N`: `34.01 psf` peak surcharge, `179.33 ft` to `167.07 ft` (inside face of 8 in north parapet)
  - `RTU-1` face `E`: `98.17 psf` peak surcharge, `36.00 ft` to `53.70 ft`
- **Roof Deck Zoning & Performance (`Zones`, `CalcSummary`, `Diaphragm` sheets)**:
  - **3 zones, 14 rectangles** on the 6-ft grid, **2 gages** (`18` and `22`), **3 attachment patterns**, covering all **1,172 non-opening cells (`42,192 sf`)** and leaving all 28 framed-opening cells (`RO-1`, `RO-2`, `RO-3` = `1,008 sf`) undecked. Every zone provides `≥ 36/7` and `≥ 3` sidelaps per span (`EOR-DC-RD-01 Rev 2` Clauses 10.2–10.4), and button punches (`BP`) are used strictly on 22 gage (`NORDECK B-36` Clause 6.4).
  - **`Z1`** (`8,640 sf`, 2 rects): `18 ga, 36/9, SCREW-10, ns = 4` (`φSn = 1,039.5 plf`, `G' = 37.8 kip/in`, uplift cap `126.05 psf`) — governed by `S08` (`967.1 plf`, D/C `0.930`) and Zone 3 uplift (`101.2 psf`).
  - **`Z2`** (`15,768 sf`, 4 rects): `22 ga, 36/9, BP, ns = 4` (`φSn = 521.5 plf`, `G' = 17.6 kip/in`, uplift cap `79.99 psf`) — governed by `S04` (`103.51 psf / 106.45 psf`), with `S07/S10` shear `488.3 plf` (D/C `0.936`) and Zone 2 uplift `74.2 psf`.
  - **`Z3`** (`17,784 sf`, 8 rects): `18 ga, 36/7, SCREW-10, ns = 3` (`φSn = 742.7 plf`, `G' = 26.8 kip/in`, uplift cap `99.44 psf`) — governed by `S02` (`160.94 psf / 176.87 psf`, D/C `0.910`), shear `629.4 plf` (D/C `0.847`).
  - **Global Lateral Envelopes**: Max in-plane deflection `1.422 in ≤ 1.60 in` (`S08`), max chord force `30.89 kip ≤ 38.0 kip` (`S08`), max `Ω₀`-amplified collector force `56.89 kip ≤ 58.0 kip` (`S10`), regularization spring share `< 0.04% ≪ 2%`, and `SEMI-RIGID` across all lateral scenarios (`S05`–`S08`, `S10`).
- **BOM & Installed Cost (`CP-RD-2026 Rev 0`)**:
  - `26,424 sf` of 18 gage deck, `15,768 sf` of 22 gage deck, `19,120 ea` `HX-12` support fasteners, `8,388 ea` sidelap connectors (`4,884 SCREW-10` + `3,504 BP`).
  - **Total Installed Cost**: **`$217,576.36`** (`$164,886.48` deck + `$25,812.00` support fasteners + `$6,737.88` sidelap connectors + `$20,140.00` indirects).