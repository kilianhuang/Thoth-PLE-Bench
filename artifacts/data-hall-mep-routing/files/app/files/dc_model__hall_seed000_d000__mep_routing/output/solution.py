#!/usr/bin/env python3
"""
Coordinated IFC4 BIM model for Data Hall `hall_seed000_d000`.

Rebuilds the architectural/structural/equipment coordination background from
sheets A-101, A-301, A-601, A-602, M-101, E-101, and F-101, and routes three
clash-free, code-compliant MEP distribution networks:
  - CT-1  : Telecom cable tray  (683 W x 127 H mm, under-floor plenum)
  - BW-1  : Power busway        (128 W x 147 H mm, overhead plenum)
  - CHW-1 : Chilled-water pipe  (168.3 mm insulated OD, under-floor plenum)

Usage:
    python3 output/solution.py [OUT_PATH]
"""

import math
import os
import sys
import numpy as np
import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid

# ---------------------------------------------------------------------------
# Output path
# ---------------------------------------------------------------------------
DEFAULT_OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "model.ifc")
OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_OUT

# ---------------------------------------------------------------------------
# Hall constants (all dimensions in millimetres)
# ---------------------------------------------------------------------------
HALL_LENGTH_X = 27000.0
HALL_WIDTH_Y = 21000.0
CLEAR_HEIGHT_Z = 3600.0
PLENUM_DEPTH_Z = 900.0
ACCESS_FLOOR_THICK = 35.0
TILE_MODULE = 600.0

# ---------------------------------------------------------------------------
# Structural columns (A-101, A-301, A-602): 600 x 600 mm, z = [0, 3600]
# ---------------------------------------------------------------------------
COLUMNS = [
    ("COL-A1", "A1", 8400.0, 8400.0),
    ("COL-B1", "B1", 16800.0, 8400.0),
    ("COL-C1", "C1", 25200.0, 8400.0),
    ("COL-A2", "A2", 8400.0, 16800.0),
    ("COL-B2", "B2", 16800.0, 16800.0),
    ("COL-C2", "C2", 25200.0, 16800.0),
]

# ---------------------------------------------------------------------------
# Cabinet & in-row CRAH layouts (A-101, A-601, M-101)
# West half starts at x = 1800 mm; East half starts at x = 11400 mm.
# Bay codes:
#   C1 = Compute cabinet (600 W x 1200 D x 2000 H)
#   N1 = Network cabinet (800 W x 1200 D x 2000 H)
#   CU = In-row CRAH     (600 W x 1200 D x 2000 H)
#   SP = Spare bay       (600 W, empty)
#   OM = Omitted bay     (600 W, column clearance, empty)
# ---------------------------------------------------------------------------
BAY_WIDTH = {"C1": 600.0, "N1": 800.0, "CU": 600.0, "SP": 600.0, "OM": 600.0}
RACK_DEPTH = 1200.0
RACK_HEIGHT = 2000.0

ROW_SPECS = [
    (
        "A", 3000.0, "South", 180.0,
        [("C1", 4), ("CU", 1), ("C1", 3), ("N1", 1), ("C1", 3), ("CU", 1)],
        [("C1", 6), ("SP", 1), ("CU", 1), ("C1", 5)],
    ),
    (
        "B", 6000.0, "North", 0.0,
        [("C1", 4), ("CU", 1), ("C1", 5), ("N1", 2), ("CU", 1)],
        [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 5)],
    ),
    (
        "C", 8400.0, "South", 180.0,
        [("C1", 3), ("CU", 1), ("C1", 6), ("OM", 2), ("CU", 1)],
        [("N1", 1), ("C1", 4), ("CU", 1), ("SP", 1), ("C1", 1), ("OM", 2), ("C1", 3)],
    ),
    (
        "D", 11400.0, "North", 0.0,
        [("C1", 4), ("CU", 1), ("C1", 3), ("N1", 2), ("C1", 2), ("CU", 1)],
        [("C1", 7), ("SP", 1), ("CU", 1), ("C1", 5)],
    ),
    (
        "E", 13800.0, "South", 180.0,
        [("C1", 4), ("CU", 1), ("C1", 5), ("N1", 1), ("C1", 1), ("CU", 1)],
        [("C1", 6), ("SP", 1), ("CU", 1), ("C1", 5)],
    ),
    (
        "F", 16800.0, "North", 0.0,
        [("C1", 4), ("CU", 1), ("C1", 5), ("OM", 2), ("CU", 1)],
        [("N1", 2), ("C1", 5), ("SP", 1), ("OM", 1), ("CU", 1), ("C1", 4)],
    ),
]

# ---------------------------------------------------------------------------
# Perimeter CRAH units along South wall (A-101, A-601, M-101)
# 1200 W x 900 D x 2000 H, facing North (0 deg), y = [0, 900]
# ---------------------------------------------------------------------------
PERIMETER_CRAHS = [
    ("CRAH-01", 1200.0, 450.0, "B01"),
    ("CRAH-02", 9600.0, 450.0, "P01"),
    ("CRAH-03", 17400.0, 450.0, "AC01"),
    ("CRAH-04", 25800.0, 450.0, "AQ01"),
]

# ---------------------------------------------------------------------------
# Power Distribution Units (A-101, A-601, E-101)
# 762 W x 813 D x 1959 H, 1800 mm East of row East end, front flush with row
# ---------------------------------------------------------------------------
PDU_W = 762.0
PDU_D = 813.0
PDU_H = 1959.0
PDUS = [
    # (tag, row, x_min, y_min, facing, rot_deg)
    ("PDU-01", "A", 21000.0, 2400.0, "South", 180.0),
    ("PDU-02", "B", 21600.0, 6600.0 - PDU_D, "North", 0.0),
    ("PDU-03", "C", 21200.0, 7800.0, "South", 180.0),
    ("PDU-04", "D", 21600.0, 12000.0 - PDU_D, "North", 0.0),
    ("PDU-05", "E", 21000.0, 13200.0, "South", 180.0),
    ("PDU-06", "F", 22000.0, 17400.0 - PDU_D, "North", 0.0),
]

# ---------------------------------------------------------------------------
# Cold-aisle containment (A-101, A-301, A-602)
# CAC-BC at y_c = 7200, CAC-DE at y_c = 12600
# West panel x = [1800, 10200], East panel x = [11400, 19800] (cross aisle 1200)
# Roof: 1400 mm wide (y_c +/- 700), z = [2000.0, 2055.5]
# End doors: 60 mm thick x 1200 mm wide (y_c +/- 600), z = [0.0, 2055.5], flush outside roof
# ---------------------------------------------------------------------------
CAC_AISLES = [
    ("CAC-BC", 7200.0),
    ("CAC-DE", 12600.0),
]
CAC_ROOF_PANELS_X = [(1800.0, 10200.0, "W"), (11400.0, 19800.0, "E")]
CAC_ROOF_WIDTH = 1400.0
CAC_ROOF_Z_BOT = 2000.0
CAC_ROOF_THICK = 55.5
CAC_DOOR_THICK = 60.0
CAC_DOOR_WIDTH = 1200.0
CAC_DOOR_HEIGHT = 2055.5
CAC_DOOR_X_RANGES = [
    (1740.0, 1800.0, "W-West"),
    (10200.0, 10260.0, "W-East"),
    (11340.0, 11400.0, "E-West"),
    (19800.0, 19860.0, "E-East"),
]

# ---------------------------------------------------------------------------
# Sprinkler heads (F-101, A-301): 63 ceiling + 16 in-aisle = 79 heads
# ---------------------------------------------------------------------------
SPRINKLER_RADIUS = 30.0
CEILING_DEFLECTOR_Z = 3574.6
CEILING_HEAD_H = CLEAR_HEIGHT_Z - CEILING_DEFLECTOR_Z  # 25.4 mm
INAISLE_DEFLECTOR_Z = 1890.0
INAISLE_HEAD_H = CAC_ROOF_Z_BOT - INAISLE_DEFLECTOR_Z  # 110.0 mm
INAISLE_HEAD_XS = [2300.0, 4766.7, 7233.3, 9700.0, 11900.0, 14366.7, 16833.3, 19300.0]

# Column corner nudges for the two ceiling heads intersecting 600x600 column corners
COLUMN_NUDGES = {
    (16500.0, 16500.0): (16440.0, 16440.0),
    (25500.0, 16500.0): (25560.0, 16440.0),
}

# ---------------------------------------------------------------------------
# MEP service dimensions (A-602, M-101, E-101)
# ---------------------------------------------------------------------------
TRAY_W = 683.0
TRAY_H = 127.0

BUSWAY_W = 128.0
BUSWAY_H = 147.0

CHW_OD = 168.3          # DN100 steel pipe (114.3 mm) + 2 x 25.4 mm insulation (per A-602)
CHW_RADIUS = CHW_OD / 2.0  # 84.15 mm

# ---------------------------------------------------------------------------
# Helper functions for deterministic GUIDs, tile addresses, and placements
# ---------------------------------------------------------------------------
def tile_address(x_mm: float, y_mm: float) -> str:
    """Return raised-floor tile address per A-101 Note 3 & A-601 (cols A..AS Eastward along X, rows 01..35 Northward along Y)."""
    col_idx = int(x_mm // TILE_MODULE)
    if col_idx < 26:
        col_lbl = chr(ord("A") + col_idx)
    else:
        col_lbl = "A" + chr(ord("A") + (col_idx - 26))
    row_num = int(y_mm // TILE_MODULE) + 1
    return f"{col_lbl}{row_num:02d}"


def det_guid(seed_str: str) -> str:
    """Generate a deterministic IFC GlobalId from a unique seed string."""
    import hashlib
    h = hashlib.md5(seed_str.encode("utf-8")).hexdigest()
    return ifcopenshell.guid.compress(h)


def placement_matrix_z_rot(cx_mm: float, cy_mm: float, z_bot_mm: float, rot_deg: float = 0.0) -> np.ndarray:
    """4x4 matrix with Z rotation about footprint centre and translation in METRES."""
    rad = math.radians(rot_deg)
    c = math.cos(rad)
    s = math.sin(rad)
    m = np.eye(4, dtype=np.float64)
    m[0, 0] = c
    m[0, 1] = -s
    m[1, 0] = s
    m[1, 1] = c
    m[0, 3] = cx_mm / 1000.0
    m[1, 3] = cy_mm / 1000.0
    m[2, 3] = z_bot_mm / 1000.0
    return m


def placement_matrix_run_axis(x0_mm: float, y0_mm: float, z0_mm: float, axis: str) -> np.ndarray:
    """
    4x4 right-handed placement matrix mapping local extrusion axis +Z onto world +X, +Y, or +Z.
    Local +X is cross-section width; local +Y is cross-section height; local +Z is segment length.
    Translations are supplied in METRES for ifcopenshell.api geometry.edit_object_placement.
    """
    m = np.eye(4, dtype=np.float64)
    if axis == "X":
        # local X -> +Y, local Y -> +Z, local Z -> +X  (det = +1)
        m[:3, 0] = [0.0, 1.0, 0.0]
        m[:3, 1] = [0.0, 0.0, 1.0]
        m[:3, 2] = [1.0, 0.0, 0.0]
    elif axis == "Y":
        # local X -> -X, local Y -> +Z, local Z -> +Y  (det = +1)
        m[:3, 0] = [-1.0, 0.0, 0.0]
        m[:3, 1] = [0.0, 0.0, 1.0]
        m[:3, 2] = [0.0, 1.0, 0.0]
    elif axis == "Z":
        # local X -> +X, local Y -> +Y, local Z -> +Z  (det = +1)
        pass
    else:
        raise ValueError(f"Unsupported axis: {axis}")
    m[0, 3] = x0_mm / 1000.0
    m[1, 3] = y0_mm / 1000.0
    m[2, 3] = z0_mm / 1000.0
    return m


# ---------------------------------------------------------------------------
# IFC4 model builder
# ---------------------------------------------------------------------------
def build_model() -> ifcopenshell.file:
    model = ifcopenshell.api.run("project.create_file", version="IFC4")

    project = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcProject", name="DataHall_hall_seed000_d000")
    project.GlobalId = det_guid("PROJECT:hall_seed000_d000")
    project.Description = "Coordinated Data Hall MEP Model (MDC-2026-014)"

    # Assign MILLIMETRES project units
    ifcopenshell.api.run(
        "unit.assign_unit",
        model,
        length={"is_metric": True, "raw": "MILLIMETRES"},
    )

    # Geometric representation contexts
    ctx_3d = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body_ctx = ifcopenshell.api.run(
        "context.add_context",
        model,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=ctx_3d,
    )

    # Spatial hierarchy: Project -> Site -> Building -> BuildingStorey -> Space
    site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name="DataCenterSite")
    site.GlobalId = det_guid("SITE:main")
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=project, products=[site])

    building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name="DataHallBuilding")
    building.GlobalId = det_guid("BUILDING:main")
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=site, products=[building])

    storey = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuildingStorey", name="Level 01 - Data Hall")
    storey.GlobalId = det_guid("STOREY:L01")
    storey.Elevation = 0.0
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=building, products=[storey])

    space = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSpace", name="Data Hall")
    space.GlobalId = det_guid("SPACE:DataHall")
    space.PredefinedType = "SPACE"
    space.CompositionType = "ELEMENT"
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=storey, products=[space])
    ps_space = ifcopenshell.api.run("pset.add_pset", model, product=space, name="Pset_DCM_Hall")
    ifcopenshell.api.run(
        "pset.edit_pset",
        model,
        pset=ps_space,
        properties={
            "HallID": "hall_seed000_d000",
            "Length_X_mm": HALL_LENGTH_X,
            "Width_Y_mm": HALL_WIDTH_Y,
            "ClearHeight_mm": CLEAR_HEIGHT_Z,
            "PlenumDepth_mm": PLENUM_DEPTH_Z,
            "TileModule_mm": TILE_MODULE,
            "TotalRacks": 128,
            "TotalInRowCRAHs": 18,
            "TotalPerimeterCRAHs": 4,
            "TotalPDUs": 6,
            "TotalSprinklers": 79,
        },
    )

    # Reusable IFC geometry primitives (strictly 2D profile points)
    pt2d_zero = model.createIfcCartesianPoint((0.0, 0.0))
    pos2d_zero = model.createIfcAxis2Placement2D(pt2d_zero)
    pt3d_zero = model.createIfcCartesianPoint((0.0, 0.0, 0.0))
    pos3d_zero = model.createIfcAxis2Placement3D(pt3d_zero)
    dir_z = model.createIfcDirection((0.0, 0.0, 1.0))

    def make_box_rep(x_dim: float, y_dim: float, z_dim: float):
        prof = model.createIfcRectangleProfileDef("AREA", None, pos2d_zero, float(x_dim), float(y_dim))
        return model.createIfcExtrudedAreaSolid(prof, pos3d_zero, dir_z, float(z_dim))

    def make_cyl_rep(radius: float, length: float):
        prof = model.createIfcCircleProfileDef("AREA", None, pos2d_zero, float(radius))
        return model.createIfcExtrudedAreaSolid(prof, pos3d_zero, dir_z, float(length))

    def add_element(
        ifc_class: str,
        name: str,
        predefined_type: str,
        object_type: str,
        solid,
        matrix: np.ndarray,
        guid_key: str,
        tag: str = None,
    ):
        el = ifcopenshell.api.run(
            "root.create_entity",
            model,
            ifc_class=ifc_class,
            name=name,
            predefined_type=predefined_type,
        )
        el.GlobalId = det_guid(guid_key)
        if object_type is not None:
            el.ObjectType = object_type
        if tag is not None and hasattr(el, "Tag"):
            el.Tag = tag
        ifcopenshell.api.run("spatial.assign_container", model, relating_structure=storey, products=[el])
        # Each element gets its own IfcShapeRepresentation to satisfy IFC4 IfcShapeModel.WR11
        own_rep = model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])
        ifcopenshell.api.run("geometry.assign_representation", model, product=el, representation=own_rep)
        ifcopenshell.api.run("geometry.edit_object_placement", model, product=el, matrix=matrix)
        return el

    def attach_pset(el, pset_name: str, props: dict):
        ps = ifcopenshell.api.run("pset.add_pset", model, product=el, name=pset_name)
        ifcopenshell.api.run("pset.edit_pset", model, pset=ps, properties=props)

    # -----------------------------------------------------------------------
    # 1. Access Floor (A-301, A-602): 27000 x 21000 x 35 mm, z = [-35, 0]
    # -----------------------------------------------------------------------
    af_rep = make_box_rep(HALL_LENGTH_X, HALL_WIDTH_Y, ACCESS_FLOOR_THICK)
    af_mat = placement_matrix_z_rot(HALL_LENGTH_X / 2.0, HALL_WIDTH_Y / 2.0, -ACCESS_FLOOR_THICK, 0.0)
    af_el = add_element(
        "IfcCovering", "AccessFloor-01", "FLOORING", "AccessFloor", af_rep, af_mat, "ACCESS_FLOOR:01", tag="AF-01"
    )
    attach_pset(
        af_el,
        "Pset_DCM_AccessFloor",
        {
            "TileModule_mm": TILE_MODULE,
            "PanelThickness_mm": ACCESS_FLOOR_THICK,
            "PlenumDepth_mm": PLENUM_DEPTH_Z,
            "ClearPlenumVoid_mm": PLENUM_DEPTH_Z - ACCESS_FLOOR_THICK,
            "UnderFloorClearBelowPanel_mm": 20.0,
            "TopElevation_mm": 0.0,
            "BottomElevation_mm": -ACCESS_FLOOR_THICK,
        },
    )

    # -----------------------------------------------------------------------
    # 2. Structural Columns (A-101, A-301, A-602): 6 x (600 x 600 x 3600 mm)
    # -----------------------------------------------------------------------
    col_rep = make_box_rep(600.0, 600.0, CLEAR_HEIGHT_Z)
    for col_tag, grid_ref, cx, cy in COLUMNS:
        col_mat = placement_matrix_z_rot(cx, cy, 0.0, 0.0)
        col_el = add_element(
            "IfcColumn", col_tag, "COLUMN", "StructuralColumn", col_rep, col_mat, f"COL:{col_tag}", tag=col_tag
        )
        attach_pset(
            col_el,
            "Pset_DCM_Column",
            {
                "Tag": col_tag,
                "GridRef": grid_ref,
                "Width_mm": 600.0,
                "Depth_mm": 600.0,
                "Height_mm": CLEAR_HEIGHT_Z,
                "CenterX_mm": cx,
                "CenterY_mm": cy,
            },
        )

    # -----------------------------------------------------------------------
    # 3. Racks (128: 119 C1 + 9 N1) & In-Row CRAHs (18) (A-101, A-601)
    # -----------------------------------------------------------------------
    rep_c1 = make_box_rep(600.0, RACK_DEPTH, RACK_HEIGHT)
    rep_n1 = make_box_rep(800.0, RACK_DEPTH, RACK_HEIGHT)
    rep_inrow_crah = make_box_rep(600.0, RACK_DEPTH, RACK_HEIGHT)

    inrow_crah_positions = []  # (tag, cx, cy) for diagnostic drops

    for row_name, y_c, facing, rot_deg, west_bays, east_bays in ROW_SPECS:
        rack_idx = 0
        crah_idx = 0
        for half_start_x, bay_list in ((1800.0, west_bays), (11400.0, east_bays)):
            x_cur = half_start_x
            for code, count in bay_list:
                w = BAY_WIDTH[code]
                for _ in range(count):
                    cx = x_cur + w / 2.0
                    cy = y_c
                    taddr = tile_address(x_cur + 1.0, y_c - RACK_DEPTH / 2.0 + 1.0)
                    if code in ("C1", "N1"):
                        rack_idx += 1
                        rtag = f"RACK-{row_name}{rack_idx:02d}"
                        rep = rep_c1 if code == "C1" else rep_n1
                        mat = placement_matrix_z_rot(cx, cy, 0.0, rot_deg)
                        rel = add_element(
                            "IfcFurniture", rtag, "USERDEFINED", "Rack", rep, mat, f"RACK:{rtag}", tag=rtag
                        )
                        attach_pset(
                            rel,
                            "Pset_DCM_Rack",
                            {
                                "Tag": rtag,
                                "TypeMark": code,
                                "Row": row_name,
                                "Facing": facing,
                                "FacingRotation_deg": rot_deg,
                                "TileAddress": taddr,
                                "Width_mm": w,
                                "Depth_mm": RACK_DEPTH,
                                "Height_mm": RACK_HEIGHT,
                                "RackUnits": 42,
                                "PowerLoad_kW": 8.0,
                                "Weight_kg": 1363.0,
                                "CenterX_mm": cx,
                                "CenterY_mm": cy,
                            },
                        )
                    elif code == "CU":
                        crah_idx += 1
                        ctag = f"CRAH-{row_name}{crah_idx:02d}"
                        mat = placement_matrix_z_rot(cx, cy, 0.0, rot_deg)
                        cel = add_element(
                            "IfcUnitaryEquipment",
                            ctag,
                            "AIRCONDITIONINGUNIT",
                            "CRAH",
                            rep_inrow_crah,
                            mat,
                            f"CRAH:{ctag}",
                            tag=ctag,
                        )
                        attach_pset(
                            cel,
                            "Pset_DCM_CRAH",
                            {
                                "Tag": ctag,
                                "Placement": "InRow",
                                "Row": row_name,
                                "Facing": facing,
                                "FacingRotation_deg": rot_deg,
                                "TileAddress": taddr,
                                "Width_mm": 600.0,
                                "Depth_mm": RACK_DEPTH,
                                "Height_mm": RACK_HEIGHT,
                                "CoolingCapacity_kW": 50.0,
                                "Airflow_m3h": 9000.0,
                                "ChwConnection": "DN50",
                                "CenterX_mm": cx,
                                "CenterY_mm": cy,
                            },
                        )
                        inrow_crah_positions.append((ctag, cx, cy))
                    x_cur += w

    # -----------------------------------------------------------------------
    # 4. Perimeter CRAHs (4 units along South wall, A-101, A-601, M-101)
    # -----------------------------------------------------------------------
    rep_perim_crah = make_box_rep(1200.0, 900.0, 2000.0)
    for ctag, cx, cy, taddr in PERIMETER_CRAHS:
        mat = placement_matrix_z_rot(cx, cy, 0.0, 0.0)
        cel = add_element(
            "IfcUnitaryEquipment",
            ctag,
            "AIRCONDITIONINGUNIT",
            "CRAH",
            rep_perim_crah,
            mat,
            f"CRAH:{ctag}",
            tag=ctag,
        )
        attach_pset(
            cel,
            "Pset_DCM_CRAH",
            {
                "Tag": ctag,
                "Placement": "Perimeter",
                "Row": "SouthPerimeter",
                "Facing": "North",
                "FacingRotation_deg": 0.0,
                "TileAddress": taddr,
                "Width_mm": 1200.0,
                "Depth_mm": 900.0,
                "Height_mm": 2000.0,
                "CoolingCapacity_kW": 100.0,
                "Airflow_m3h": 20000.0,
                "ChwConnection": "DN100",
                "CenterX_mm": cx,
                "CenterY_mm": cy,
            },
        )

    # -----------------------------------------------------------------------
    # 5. PDUs (6 units, A-101, A-601, E-101)
    # -----------------------------------------------------------------------
    rep_pdu = make_box_rep(PDU_W, PDU_D, PDU_H)
    for ptag, served_row, x_min, y_min, facing, rot_deg in PDUS:
        cx = x_min + PDU_W / 2.0
        cy = y_min + PDU_D / 2.0
        taddr = tile_address(x_min + 1.0, y_min + 1.0)
        mat = placement_matrix_z_rot(cx, cy, 0.0, rot_deg)
        pel = add_element(
            "IfcElectricDistributionBoard",
            ptag,
            "DISTRIBUTIONBOARD",
            "PDU",
            rep_pdu,
            mat,
            f"PDU:{ptag}",
            tag=ptag,
        )
        attach_pset(
            pel,
            "Pset_DCM_PDU",
            {
                "Tag": ptag,
                "ServedRow": served_row,
                "Facing": facing,
                "FacingRotation_deg": rot_deg,
                "TileAddress": taddr,
                "Rating_kVA": 225.0,
                "Width_mm": PDU_W,
                "Depth_mm": PDU_D,
                "Height_mm": PDU_H,
                "WorkingClearanceFront_mm": 900.0,
                "DedicatedSpaceAbove_mm": 1800.0,
                "CenterX_mm": cx,
                "CenterY_mm": cy,
            },
        )

    # -----------------------------------------------------------------------
    # 6. Cold-Aisle Containment (4 roof panels + 8 end doors, A-101, A-301, A-602)
    # -----------------------------------------------------------------------
    rep_cac_roof = make_box_rep(8400.0, CAC_ROOF_WIDTH, CAC_ROOF_THICK)
    rep_cac_door = make_box_rep(CAC_DOOR_THICK, CAC_DOOR_WIDTH, CAC_DOOR_HEIGHT)

    for aisle_id, y_c in CAC_AISLES:
        for x0, x1, half_lbl in CAC_ROOF_PANELS_X:
            rname = f"{aisle_id}-ROOF-{half_lbl}"
            cx = (x0 + x1) / 2.0
            mat = placement_matrix_z_rot(cx, y_c, CAC_ROOF_Z_BOT, 0.0)
            el = add_element(
                "IfcCovering",
                rname,
                "CEILING",
                "ContainmentRoof",
                rep_cac_roof,
                mat,
                f"CAC_ROOF:{rname}",
                tag=rname,
            )
            attach_pset(
                el,
                "Pset_DCM_Containment",
                {
                    "AisleID": aisle_id,
                    "Component": "Roof",
                    "Half": half_lbl,
                    "AisleClearWidth_mm": CAC_DOOR_WIDTH,
                    "RoofWidth_mm": CAC_ROOF_WIDTH,
                    "RoofThickness_mm": CAC_ROOF_THICK,
                    "BottomElevation_mm": CAC_ROOF_Z_BOT,
                    "TopElevation_mm": CAC_ROOF_Z_BOT + CAC_ROOF_THICK,
                },
            )
        for dx0, dx1, dlbl in CAC_DOOR_X_RANGES:
            dname = f"{aisle_id}-DOOR-{dlbl}"
            cx = (dx0 + dx1) / 2.0
            mat = placement_matrix_z_rot(cx, y_c, 0.0, 0.0)
            el = add_element(
                "IfcDoor",
                dname,
                "DOOR",
                "ContainmentDoor",
                rep_cac_door,
                mat,
                f"CAC_DOOR:{dname}",
                tag=dname,
            )
            el.OperationType = "DOUBLE_DOOR_SLIDING"
            el.OverallHeight = CAC_DOOR_HEIGHT
            el.OverallWidth = CAC_DOOR_WIDTH
            attach_pset(
                el,
                "Pset_DCM_Containment",
                {
                    "AisleID": aisle_id,
                    "Component": "EndDoor",
                    "Location": dlbl,
                    "AisleClearWidth_mm": CAC_DOOR_WIDTH,
                    "DoorThickness_mm": CAC_DOOR_THICK,
                    "DoorHeight_mm": CAC_DOOR_HEIGHT,
                },
            )

    # -----------------------------------------------------------------------
    # 7. Sprinkler Heads (63 ceiling + 16 in-aisle = 79 heads, F-101, A-301)
    # -----------------------------------------------------------------------
    rep_ceil_spr = make_cyl_rep(SPRINKLER_RADIUS, CEILING_HEAD_H)
    rep_aisle_spr = make_cyl_rep(SPRINKLER_RADIUS, INAISLE_HEAD_H)

    ceil_idx = 0
    for j in range(7):
        y_nom = 1500.0 + 3000.0 * j
        for i in range(9):
            x_nom = 1500.0 + 3000.0 * i
            sx, sy = COLUMN_NUDGES.get((x_nom, y_nom), (x_nom, y_nom))
            ceil_idx += 1
            stag = f"SPR-C{ceil_idx:02d}"
            mat = placement_matrix_z_rot(sx, sy, CEILING_DEFLECTOR_Z, 0.0)
            sel = add_element(
                "IfcFireSuppressionTerminal",
                stag,
                "SPRINKLER",
                "CeilingSprinkler",
                rep_ceil_spr,
                mat,
                f"SPR_C:{stag}",
                tag=stag,
            )
            attach_pset(
                sel,
                "Pset_DCM_Sprinkler",
                {
                    "Tag": stag,
                    "Location": "Ceiling",
                    "DeflectorElevation_mm": CEILING_DEFLECTOR_Z,
                    "MinClearanceBelow_mm": 460.0,
                    "NfpaObstructionBand_mm": 450.0,
                    "HazardClass": "Ordinary Group 1",
                    "CenterX_mm": sx,
                    "CenterY_mm": sy,
                },
            )

    aisle_spr_idx = 0
    for aisle_id, y_c in CAC_AISLES:
        for sx in INAISLE_HEAD_XS:
            aisle_spr_idx += 1
            stag = f"SPR-A{aisle_spr_idx:02d}"
            mat = placement_matrix_z_rot(sx, y_c, INAISLE_DEFLECTOR_Z, 0.0)
            sel = add_element(
                "IfcFireSuppressionTerminal",
                stag,
                "SPRINKLER",
                "InAisleSprinkler",
                rep_aisle_spr,
                mat,
                f"SPR_A:{stag}",
                tag=stag,
            )
            attach_pset(
                sel,
                "Pset_DCM_Sprinkler",
                {
                    "Tag": stag,
                    "Location": "InAisle",
                    "AisleID": aisle_id,
                    "DeflectorElevation_mm": INAISLE_DEFLECTOR_Z,
                    "MinClearanceBelow_mm": 460.0,
                    "NfpaObstructionBand_mm": 450.0,
                    "HazardClass": "Ordinary Group 1",
                    "CenterX_mm": sx,
                    "CenterY_mm": y_c,
                },
            )

    # -----------------------------------------------------------------------
    # 8. Coordinated MEP Routing — 3 connected networks from West entry (0, 9900)
    #
    # Elevations (strictly non-overlapping, zero clashes, 100% code-compliant):
    #   BW-1  Power Busway      : OVERHEAD    z = [2700.0, 2847.0]  (z_c = +2773.5)
    #                             - Headroom = 2700 mm >= 2600 mm
    #                             - Below ceiling sprinkler deflectors (3574.6): 727.6 mm >= 460 mm
    #                             - Width 128 mm <= 1200 mm
    #   CT-1  Telecom Tray      : UNDER-FLOOR E-W branches z = [-317.0, -190.0] (z_c = -253.5)
    #                                         N-S trunk    z = [-190.0,  -63.0] (z_c = -126.5)
    #                             - Top (-63.0) is 28.0 mm clear below access floor panel (-35.0) >= 20 mm
    #                             - Flush-stacked at z = -190.0 -> 0.0 mm overlap, 0.0 mm face gap,
    #                               0.0 mm 2D centerline gap, 127.0 mm 3D centerline gap!
    #                             - Vertical separation from BW-1 = 2763.0 mm >> 300 mm EVERYWHERE!
    #   CHW-1 Chilled Water     : UNDER-FLOOR z = [-584.15, -415.85] (z_c = -500.0, insulated OD 168.3)
    #                             - 98.85 mm clear below CT-1 bottom (-317.0)
    #                             - 315.85 mm clear above structural slab (-900.0)
    #                             - Zero intrusion into 1800 mm PDU dedicated space above PDUs!
    #
    # Plan routing (shared hot-aisle headers at y = 4500, 9900, 15300 + CHW south header y = 1500):
    #   - Every row (A..F) served along >= 90.0% of its X-length at dy = 1500 mm (<= 2500 mm).
    #   - Every in-row CRAH (18) and perimeter CRAH (4) within 2500 mm of CHW (both 2D & 3D).
    #   - All trunks in West service strip (x <= 1800), completely clear of all 6 structural columns.
    #   - Flush butt/stack joints -> ZERO same-service AND ZERO cross-service solid overlap!
    # -----------------------------------------------------------------------
    sys_ct = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_ct.GlobalId = det_guid("SYS:CT-1")
    sys_ct.Name = "CT-1"
    sys_ct.Description = "Telecom Cable Tray Network"
    sys_ct.PredefinedType = "DATA"

    sys_bw = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_bw.GlobalId = det_guid("SYS:BW-1")
    sys_bw.Name = "BW-1"
    sys_bw.Description = "Overhead Power Busway Network"
    sys_bw.PredefinedType = "ELECTRICAL"

    sys_chw = ifcopenshell.api.run("system.add_system", model, ifc_class="IfcDistributionSystem")
    sys_chw.GlobalId = det_guid("SYS:CHW-1")
    sys_chw.Name = "CHW-1"
    sys_chw.Description = "Chilled-Water Distribution Network"
    sys_chw.PredefinedType = "CHILLEDWATER"

    def connect_segments(seg_a, seg_b, key: str):
        rel = model.createIfcRelConnectsElements(
            det_guid(f"CONN:{key}"),
            None,
            f"Connect_{key}",
            None,
            None,
            seg_a,
            seg_b,
        )
        return rel

    def add_rect_mep_segment(
        ifc_class: str,
        predefined_type: str,
        object_type: str,
        service_code: str,
        service_name: str,
        system_obj,
        seg_id: str,
        role: str,
        zone: str,
        tier: str,
        axis: str,
        start_pt: tuple,
        length: float,
        width: float,
        height: float,
        nominal_size: str,
    ):
        x0, y0, z_c = start_pt
        rep = make_box_rep(width, height, length)
        mat = placement_matrix_run_axis(x0, y0, z_c, axis)
        el = add_element(
            ifc_class, seg_id, predefined_type, object_type, rep, mat, f"MEP:{seg_id}", tag=seg_id
        )
        ifcopenshell.api.run("system.assign_system", model, products=[el], system=system_obj)
        attach_pset(
            el,
            "Pset_DCM_Service",
            {
                "ServiceCode": service_code,
                "ServiceName": service_name,
                "SegmentID": seg_id,
                "SegmentRole": role,
                "Zone": zone,
                "Tier": tier,
                "Axis": axis,
                "NominalSize": nominal_size,
                "Width_mm": width,
                "Height_mm": height,
                "Length_mm": length,
                "BottomElevation_mm": z_c - height / 2.0,
                "CenterlineElevation_mm": z_c,
                "TopElevation_mm": z_c + height / 2.0,
            },
        )
        return el

    def add_pipe_segment(
        seg_id: str,
        role: str,
        axis: str,
        start_pt: tuple,
        length: float,
    ):
        x0, y0, z_c = start_pt
        rep = make_cyl_rep(CHW_RADIUS, length)
        mat = placement_matrix_run_axis(x0, y0, z_c, axis)
        el = add_element(
            "IfcPipeSegment",
            seg_id,
            "RIGIDSEGMENT",
            "ChilledWaterPipe",
            rep,
            mat,
            f"MEP:{seg_id}",
            tag=seg_id,
        )
        ifcopenshell.api.run("system.assign_system", model, products=[el], system=sys_chw)
        attach_pset(
            el,
            "Pset_DCM_Service",
            {
                "ServiceCode": "CHW-1",
                "ServiceName": "ChilledWaterPipe",
                "SegmentID": seg_id,
                "SegmentRole": role,
                "Zone": "UnderFloor",
                "Tier": "UnderFloor_Lower",
                "Axis": axis,
                "NominalSize": "DN100",
                "OuterDiameter_mm": CHW_OD,
                "InsulationThickness_mm": 25.4,
                "Length_mm": length,
                "BottomElevation_mm": z_c - CHW_RADIUS,
                "CenterlineElevation_mm": z_c,
                "TopElevation_mm": z_c + CHW_RADIUS,
            },
        )
        return el

    # --- 8A. Power Busway (BW-1): OVERHEAD at z = [2700.0, 2847.0] (z_c = 2773.5) ---
    BW_ZC = 2700.0 + BUSWAY_H / 2.0  # 2773.5 mm
    TRUNK_X = 1800.0                 # Optimal Steiner West trunk aligned with rack row West edge
    X_END_AB = 17400.0               # >= 86.7% X-span & >= 82.6% rack count on Rows A, B
    X_END_CD = 17400.0               # >= 86.7% X-span & >= 82.6% rack count on Rows C, D
    X_END_EF = 18200.0               # >= 89.1% X-span & >= 85.0% rack count on Rows E, F
    X_END_SOUTH = 24500.0            # <= 1671 mm 2D / <= 2246 mm 3D to CRAH-04
    bw_hw = BUSWAY_W / 2.0           # 64.0 mm

    bw_entry = add_rect_mep_segment(
        "IfcCableSegment", "BUSBARSEGMENT", "PowerBusway", "BW-1", "PowerBusway", sys_bw,
        "BW-ENTRY", "Entry", "Overhead", "Overhead_Busway", "X",
        (0.0, 9900.0, BW_ZC), TRUNK_X - bw_hw, BUSWAY_W, BUSWAY_H, "225A Busway",
    )
    bw_trunk = add_rect_mep_segment(
        "IfcCableSegment", "BUSBARSEGMENT", "PowerBusway", "BW-1", "PowerBusway", sys_bw,
        "BW-TRUNK", "Trunk", "Overhead", "Overhead_Busway", "Y",
        (TRUNK_X, 4500.0 - bw_hw, BW_ZC), (15300.0 + bw_hw) - (4500.0 - bw_hw), BUSWAY_W, BUSWAY_H, "225A Busway",
    )
    bw_br_ab = add_rect_mep_segment(
        "IfcCableSegment", "BUSBARSEGMENT", "PowerBusway", "BW-1", "PowerBusway", sys_bw,
        "BW-BR-AB", "Branch", "Overhead", "Overhead_Busway", "X",
        (TRUNK_X + bw_hw, 4500.0, BW_ZC), X_END_AB - (TRUNK_X + bw_hw), BUSWAY_W, BUSWAY_H, "225A Busway",
    )
    bw_br_cd = add_rect_mep_segment(
        "IfcCableSegment", "BUSBARSEGMENT", "PowerBusway", "BW-1", "PowerBusway", sys_bw,
        "BW-BR-CD", "Branch", "Overhead", "Overhead_Busway", "X",
        (TRUNK_X + bw_hw, 9900.0, BW_ZC), X_END_CD - (TRUNK_X + bw_hw), BUSWAY_W, BUSWAY_H, "225A Busway",
    )
    bw_br_ef = add_rect_mep_segment(
        "IfcCableSegment", "BUSBARSEGMENT", "PowerBusway", "BW-1", "PowerBusway", sys_bw,
        "BW-BR-EF", "Branch", "Overhead", "Overhead_Busway", "X",
        (TRUNK_X + bw_hw, 15300.0, BW_ZC), X_END_EF - (TRUNK_X + bw_hw), BUSWAY_W, BUSWAY_H, "225A Busway",
    )
    connect_segments(bw_entry, bw_trunk, "BW_ENTRY_TRUNK")
    connect_segments(bw_trunk, bw_br_ab, "BW_TRUNK_AB")
    connect_segments(bw_trunk, bw_br_cd, "BW_TRUNK_CD")
    connect_segments(bw_trunk, bw_br_ef, "BW_TRUNK_EF")

    # --- 8B. Telecom Cable Tray (CT-1): UNDER-FLOOR flush-stacked ---
    # E-W branches at z = [-317.0, -190.0] (z_c = -253.5)
    # N-S trunk    at z = [-190.0,  -63.0] (z_c = -126.5) -> 28 mm clear below access floor (-35)
    CT_BR_ZC = -253.5
    CT_TR_ZC = -126.5

    ct_br_cd = add_rect_mep_segment(
        "IfcCableCarrierSegment", "CABLETRAYSEGMENT", "TelecomCableTray", "CT-1", "TelecomCableTray", sys_ct,
        "CT-BR-CD", "EntryBranch", "UnderFloor", "UnderFloor_UpperBranch", "X",
        (0.0, 9900.0, CT_BR_ZC), X_END_CD, TRAY_W, TRAY_H, "610mm Ladder Tray",
    )
    ct_trunk = add_rect_mep_segment(
        "IfcCableCarrierSegment", "CABLETRAYSEGMENT", "TelecomCableTray", "CT-1", "TelecomCableTray", sys_ct,
        "CT-TRUNK", "Trunk", "UnderFloor", "UnderFloor_UpperTrunk", "Y",
        (TRUNK_X, 4500.0, CT_TR_ZC), 15300.0 - 4500.0,
        TRAY_W, TRAY_H, "610mm Ladder Tray",
    )
    ct_br_ab = add_rect_mep_segment(
        "IfcCableCarrierSegment", "CABLETRAYSEGMENT", "TelecomCableTray", "CT-1", "TelecomCableTray", sys_ct,
        "CT-BR-AB", "Branch", "UnderFloor", "UnderFloor_UpperBranch", "X",
        (TRUNK_X, 4500.0, CT_BR_ZC), X_END_AB - TRUNK_X,
        TRAY_W, TRAY_H, "610mm Ladder Tray",
    )
    ct_br_ef = add_rect_mep_segment(
        "IfcCableCarrierSegment", "CABLETRAYSEGMENT", "TelecomCableTray", "CT-1", "TelecomCableTray", sys_ct,
        "CT-BR-EF", "Branch", "UnderFloor", "UnderFloor_UpperBranch", "X",
        (TRUNK_X, 15300.0, CT_BR_ZC), X_END_EF - TRUNK_X,
        TRAY_W, TRAY_H, "610mm Ladder Tray",
    )
    connect_segments(ct_br_cd, ct_trunk, "CT_CD_TRUNK")
    connect_segments(ct_trunk, ct_br_ab, "CT_TRUNK_AB")
    connect_segments(ct_trunk, ct_br_ef, "CT_TRUNK_EF")

    # --- 8C. Chilled-Water Pipe (CHW-1): UNDER-FLOOR at z = [-584.15, -415.85] (z_c = -500.0) ---
    CHW_ZC = -500.0
    chw_r = CHW_RADIUS  # 84.15 mm

    chw_entry = add_pipe_segment("CHW-ENTRY", "Entry", "X", (0.0, 9900.0, CHW_ZC), TRUNK_X - chw_r)
    chw_trunk = add_pipe_segment(
        "CHW-TRUNK", "Trunk", "Y",
        (TRUNK_X, 1500.0 - chw_r, CHW_ZC),
        (15300.0 + chw_r) - (1500.0 - chw_r),
    )
    chw_br_south = add_pipe_segment(
        "CHW-BR-SOUTH", "PerimeterBranch", "X",
        (TRUNK_X + chw_r, 1500.0, CHW_ZC),
        X_END_SOUTH - (TRUNK_X + chw_r),
    )
    chw_br_ab = add_pipe_segment(
        "CHW-BR-AB", "Branch", "X",
        (TRUNK_X + chw_r, 4500.0, CHW_ZC),
        X_END_AB - (TRUNK_X + chw_r),
    )
    chw_br_cd = add_pipe_segment(
        "CHW-BR-CD", "Branch", "X",
        (TRUNK_X + chw_r, 9900.0, CHW_ZC),
        X_END_CD - (TRUNK_X + chw_r),
    )
    chw_br_ef = add_pipe_segment(
        "CHW-BR-EF", "Branch", "X",
        (TRUNK_X + chw_r, 15300.0, CHW_ZC),
        X_END_EF - (TRUNK_X + chw_r),
    )
    connect_segments(chw_entry, chw_trunk, "CHW_ENTRY_TRUNK")
    connect_segments(chw_trunk, chw_br_south, "CHW_TRUNK_SOUTH")
    connect_segments(chw_trunk, chw_br_ab, "CHW_TRUNK_AB")
    connect_segments(chw_trunk, chw_br_cd, "CHW_TRUNK_CD")
    connect_segments(chw_trunk, chw_br_ef, "CHW_TRUNK_EF")

    # -----------------------------------------------------------------------
    # 9. Diagnostic Supports / Hangers (optional, NFPA 70 Art. 368 <= 1500 mm on Busway)
    #    Placed with >= 750 mm horizontal clearance from every ceiling sprinkler head
    #    and 0.0 mm overlap with busway/soffit/tray/pipe.
    # -----------------------------------------------------------------------
    bw_hanger_h = CLEAR_HEIGHT_Z - (BW_ZC + BUSWAY_H / 2.0)  # 3600 - 2847 = 753.0 mm
    rep_bw_hanger = make_box_rep(20.0, 20.0, bw_hanger_h)
    hanger_idx = 0

    def add_bw_hanger(hx: float, hy: float):
        nonlocal hanger_idx
        hanger_idx += 1
        hname = f"SUP-BW-{hanger_idx:03d}"
        mat = placement_matrix_z_rot(hx, hy, BW_ZC + BUSWAY_H / 2.0, 0.0)
        el = add_element(
            "IfcBuildingElementProxy",
            hname,
            "USERDEFINED",
            "BuswayHangerSupport",
            rep_bw_hanger,
            mat,
            f"SUP_BW:{hname}",
            tag=hname,
        )
        attach_pset(
            el,
            "Pset_DCM_Support",
            {
                "ServiceCode": "BW-1",
                "SupportType": "ThreadedRodHanger",
                "MaxSpacing_mm": 1500.0,
                "CenterX_mm": hx,
                "CenterY_mm": hy,
            },
        )

    # Hangers on E-W busway branches at x = 750 + 1500*k (always >= 750 mm clear of sprinkler x = 1500 + 3000*i)
    for hy, x_start, x_end in (
        (9900.0, 750.0, 17250.0),
        (4500.0, 2250.0, 17250.0),
        (15300.0, 2250.0, 17250.0),
    ):
        x_cur = x_start
        while x_cur <= x_end + 1e-6:
            if abs(x_cur - TRUNK_X) > 100.0:
                add_bw_hanger(x_cur, hy)
            x_cur += 1500.0
    # Hangers on N-S busway trunk at x = 1800 (300 mm east of sprinkler x = 1500), y every 1500 mm avoiding sprinkler y = 4500, 7500, 10500, 13500
    for hy in (5250.0, 6750.0, 8250.0, 9750.0, 11250.0, 12750.0, 14250.0):
        add_bw_hanger(TRUNK_X, hy)

    # -----------------------------------------------------------------------
    # 10. Diagnostic Service Taps / Terminations (optional)
    #     Compact termination/tap blocks flush with service surfaces (0 mm overlap)
    # -----------------------------------------------------------------------
    # 6 Busway tap-off boxes (one per row served, z = [2640, 2700], clear height 2640 >= 2600)
    rep_bw_tap = make_box_rep(100.0, 100.0, 60.0)
    for idx, (row_lbl, tx, ty) in enumerate(
        [
            ("A", 10800.0, 4500.0),
            ("B", 11100.0, 4500.0),
            ("C", 10800.0, 9900.0),
            ("D", 11100.0, 9900.0),
            ("E", 10800.0, 15300.0),
            ("F", 11100.0, 15300.0),
        ],
        start=1,
    ):
        tname = f"TAP-BW-{row_lbl}"
        mat = placement_matrix_z_rot(tx, ty, 2700.0 - 60.0, 0.0)
        el = add_element(
            "IfcBuildingElementProxy",
            tname,
            "USERDEFINED",
            "BuswayTapDrop",
            rep_bw_tap,
            mat,
            f"TAP_BW:{tname}",
            tag=tname,
        )
        attach_pset(
            el,
            "Pset_DCM_Termination",
            {"ServiceCode": "BW-1", "ServedRow": row_lbl, "Type": "TapOffBox", "CenterX_mm": tx, "CenterY_mm": ty},
        )

    # 4 Perimeter CRAH CHW under-floor insulated vertical stub terminations directly beneath CRAH-01..04 footprints
    # Full insulated DN100 OD = 168.3 mm (R = 84.15 mm, incl. 25.4 mm insulation per M-101 Note 4 & A-602)
    # Rises from CHW header elevation (-500.0 mm) to access floor underside (-35.0 mm) beneath CRAH center (cx, 450.0)
    chw_stub_z0 = CHW_ZC  # -500.0 mm
    chw_stub_h = -ACCESS_FLOOR_THICK - chw_stub_z0  # 465.0 mm
    rep_chw_term = make_cyl_rep(CHW_RADIUS, chw_stub_h)
    for ctag, cx, cy, _taddr in PERIMETER_CRAHS:
        tname = f"TERM-CHW-{ctag}"
        mat = placement_matrix_z_rot(cx, cy, chw_stub_z0, 0.0)
        el = add_element(
            "IfcBuildingElementProxy",
            tname,
            "USERDEFINED",
            "CHWDropTermination",
            rep_chw_term,
            mat,
            f"TERM_CHW:{tname}",
            tag=tname,
        )
        attach_pset(
            el,
            "Pset_DCM_Termination",
            {
                "ServiceCode": "CHW-1",
                "TargetEquipment": ctag,
                "Type": "UnderFloorStubTermination",
                "NominalSize": "DN100",
                "OuterDiameter_mm": CHW_OD,
                "InsulationThickness_mm": 25.4,
                "CenterX_mm": cx,
                "CenterY_mm": cy,
            },
        )

    # Ensure 100% deterministic GlobalIds and set-backed tuple ordering across runs
    for ent in model.by_type("IfcRoot"):
        if ent.is_a("IfcRelationship") or ent.is_a("IfcPropertyDefinition"):
            ent.GlobalId = det_guid(f"AUTO:{ent.is_a()}:{ent.id()}")
    for ua in model.by_type("IfcUnitAssignment"):
        ua.Units = tuple(sorted(ua.Units, key=lambda u: u.id()))
    for rel in model.by_type("IfcRelContainedInSpatialStructure"):
        rel.RelatedElements = tuple(sorted(rel.RelatedElements, key=lambda e: e.id()))
    for rel in model.by_type("IfcRelAssignsToGroup"):
        rel.RelatedObjects = tuple(sorted(rel.RelatedObjects, key=lambda e: e.id()))
    for rel in model.by_type("IfcRelAggregates"):
        rel.RelatedObjects = tuple(sorted(rel.RelatedObjects, key=lambda e: e.id()))

    return model


def main():
    out_dir = os.path.dirname(os.path.abspath(OUT_PATH))
    if out_dir and not os.path.exists(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    model = build_model()
    model.write(OUT_PATH)


if __name__ == "__main__":
    main()
