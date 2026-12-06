Both peer-review findings were verified directly against `input/A-601.png`, `input/M-101.png`, and the deliverables on disk, confirmed, fixed, and re-verified across all gates.

### Confirmed Defects Fixed
1. **Corrected `TileAddress` across all 156 equipment units (`output/solution.py`, `output/model.ifc`)**:
   - Fixed `tile_address(x_mm, y_mm)` and `PERIMETER_CRAHS` so columns are lettered Eastward (`A..AS` along `X`) and rows are numbered Northward (`01..35` along `Y`) per `A-101` Note 3 and `A-601`.
   - Verified exact character-for-character match against `A-601` schedules:
     - Rows A–F first/last racks: `D05..AF05`, `D10..AG10`, `D14..AF14`, `D19..AG19`, `D23..AF23`, `D28..AG28`.
     - Perimeter CRAHs (`CRAH-01..04`): `B01`, `P01`, `AC01`, `AQ01`.
     - PDUs (`PDU-01..06`): `AJ05`, `AK10`, `AJ14`, `AK19`, `AJ23`, `AK28`.
2. **Corrected insulation & location on `TERM-CHW-CRAH-01..04` (`output/solution.py`, `output/model.ifc`)**:
   - Updated the four optional `CHWDropTermination` vertical risers to full insulated DN100 diameter (`OD = 168.3 mm`, `R = 84.15 mm`, including `25.4 mm` insulation per `M-101` Note 4 & `A-602`) and relocated them from `y = 1500 mm` to `(cx, 450.0 mm)`, `z = [-500.0, -35.0]`, directly beneath the footprints of `CRAH-01..04`.
3. **Clarified hanger clearance reporting (`output/reconciliation.json`)**:
   - Reported explicit centre-to-centre (`750.0 mm`), edge-to-centre (`740.0 mm`), and edge-to-edge (`710.0 mm`) XY clearances between busway hangers and ceiling sprinklers. *(For `CT-1`, flush-stacked contact at `z = -190.0 mm` is retained as strictly optimal for a `683 × 127 mm` tray: `0.0 mm` solid gap, `0.0 mm` 2D centreline gap, and `127.0 mm` 3D centreline step — smaller than the `341.5 mm` centreline gap of a coplanar butt-joint.)*

### Updated Deliverables & Re-Verification Results
- **`output/solution.py`** — Self-contained deterministic IFC4 generator (~4.1 s headless runtime; identical IFC body verified across independent runs).
- **`output/model.ifc`** — Valid IFC4 model (`0` issues under `ifcopenshell.validate.validate(..., express_rules=True)`).
- **`output/reconciliation.json`** — Valid JSON reconciliation log with updated clearance fields.
- **3D Solid Clash Check (`320` physical solids)**: `0` AABB overlaps `> 0.1 mm` and `0` `ifcopenshell.geom.tree` hard clashes at `2.0 mm`, `0.5 mm`, and `0.1 mm` tolerances.
- **Routing, Connectivity, Coverage & Code Compliance**: Unchanged and verified — `CT-1` (`60.200 m`, under-floor), `BW-1` (`60.072 m`, overhead), `CHW-1` (`85.648 m`, under-floor), total `205.920 m`; all three single-component networks reach `(0, 9900)`; row coverage `86.6%–100.0%` X-span (`82.6%–100.0%` rack count); all `22` CRAHs within `1671.2 mm` (2D) / `2245.7 mm` (3D) of CHW; `2700.0 mm` headroom, `727.6 mm` ceiling sprinkler clearance, `2763.0 mm` tray–busway separation, `0` PDU dedicated-space intrusions, and `28.0 mm` under-floor clearance below access-floor panel underside.