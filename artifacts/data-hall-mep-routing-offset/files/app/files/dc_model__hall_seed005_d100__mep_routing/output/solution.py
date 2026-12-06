"""Coordinated IFC4 BIM model & clash-free MEP routing for dc_model hall_seed005_d100.

Self-contained deterministic builder using only ifcopenshell==0.8.4, numpy, and
the Python standard library. All hall geometry, schedules, elevations, and code
constraints reconciled from drawing sheets A-101, A-301, A-601, A-602, M-101,
E-101, and F-101 are baked in as literals.

Usage:
    python3 output/solution.py [output_ifc_path]
"""

from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from typing import Dict, List, Sequence, Tuple

import ifcopenshell
import ifcopenshell.api
import ifcopenshell.guid
import numpy as np

# ---------------------------------------------------------------------------
# Output paths
# ---------------------------------------------------------------------------
_DEFAULT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(_DEFAULT_DIR, "model.ifc")
RECON_PATH = os.path.join(os.path.dirname(os.path.abspath(OUT_PATH)), "reconciliation.json")

# ---------------------------------------------------------------------------
# Reconciled Drawing Constants (all lengths & elevations in mm; Z=0 = FF)
# ---------------------------------------------------------------------------
ROOM_POLYGON_MM: List[Tuple[float, float]] = [
    (0.0, 0.0),
    (27000.0, 0.0),
    (27000.0, 15600.0),
    (18600.0, 15600.0),
    (18600.0, 24000.0),
    (0.0, 24000.0),
]

Z_STRUCTURAL_SLAB_BOT = -800.0
Z_STRUCTURAL_SLAB_TOP = -600.0
Z_ACCESS_FLOOR_BOT = -35.0
Z_ACCESS_FLOOR_TOP = 0.0
Z_CLEAR_HEIGHT = 2600.0
Z_CEILING_SOFFIT = 3050.0
Z_CEILING_SLAB_TOP = 3250.0
Z_CEILING_SPRINKLER_DEFLECTOR = 3024.6  # 25.4 mm below +3050 soffit
Z_INAISLE_SPRINKLER_DEFLECTOR = 1890.0  # 110 mm below CAC-BC roof underside (+2000)

TILE_PITCH_MM = 600.0
STRUCTURAL_GRID_PITCH_MM = 7200.0
STRUCTURAL_GRID_OFFSET_MM = 150.0

# Service entry datum from M-101 & E-101 (West wall)
SERVICE_ENTRY_XY = (0.0, 12470.0)

# 8 Structural Columns inside L-shaped room (600 x 600 x 3050 mm, Z = 0..3050)
COLUMNS_SPEC: List[Tuple[str, float, float]] = [
    ("COL-A1", 7050.0, 7050.0),
    ("COL-B1", 14250.0, 7050.0),
    ("COL-C1", 21450.0, 7050.0),
    ("COL-A2", 7050.0, 14250.0),
    ("COL-B2", 14250.0, 14250.0),
    ("COL-C2", 21450.0, 14250.0),
    ("COL-A3", 7050.0, 21450.0),
    ("COL-B3", 14250.0, 21450.0),
]
COLUMN_SIZE_MM = 600.0

# Cabinet row definitions from A-101 & A-601
# (row_name, y_south, depth, facing, west_seq_from_1800, east_seq_from_12600)
ROW_LAYOUT_SPEC: List[Tuple[str, float, float, str, List[str], List[str]]] = [
    (
        "A",
        2400.0,
        1200.0,
        "SOUTH",
        ["C1"] * 4 + ["CU"] + ["C1"] * 4 + ["N1"] + ["C1"] * 4 + ["CU"],
        ["C1"] * 7 + ["SP", "CU"] + ["C1"] * 6,
    ),
    (
        "B",
        5400.0,
        1070.0,
        "NORTH",
        ["C2"] * 4 + ["CU"] + ["C2"] * 3 + ["GAP1200"] + ["C2"] * 2 + ["N2"] * 2 + ["CU"],
        ["C2"] * 2 + ["GAP1200"] + ["C2"] * 3 + ["CU", "SP"] + ["C2"] * 5,
    ),
    (
        "C",
        7800.0,
        1200.0,
        "SOUTH",
        ["C1"] * 4 + ["CU"] + ["C1"] * 3 + ["GAP1200"] + ["C1"] * 2 + ["CU"] + ["C1"] * 2,
        ["N1", "GAP1200"] + ["C1"] * 4 + ["SP", "CU"] + ["C1"] * 4,
    ),
    (
        "D",
        10800.0,
        1070.0,
        "NORTH",
        ["C2"] * 5 + ["CU"] + ["C2"] * 3 + ["N2"] * 2 + ["C2"] * 3 + ["CU"],
        ["C2"] * 8 + ["SP", "CU"] + ["C2"] * 6,
    ),
]

CABINET_HEIGHT_MM = 2000.0

# 4 Perimeter CRAHs (A-601: 1200 W x 900 D x 2000 H, 100 kW, 20000 m3/h, DN100, North)
PERIMETER_CRAHS_SPEC: List[Tuple[str, str, float, float, float, float, str]] = [
    ("CRAH-01", "B01", 600.0, 0.0, 1200.0, 900.0, "NORTH"),
    ("CRAH-02", "P01", 9000.0, 0.0, 1200.0, 900.0, "NORTH"),
    ("CRAH-03", "AC01", 16800.0, 0.0, 1200.0, 900.0, "NORTH"),
    ("CRAH-04", "AQ01", 25200.0, 0.0, 1200.0, 900.0, "NORTH"),
]

# 4 PDUs (A-601, A-101 Note 8 & E-101: 762 W x 813 D x 1959 H, 225 kVA, 1800 mm dedicated space above)
# Per A-101 Note 8: each PDU is set with its front flush with the front face of the row it serves:
#   PDU-01 (SOUTH, Row A front Y=2400):  Y = 2400..3213  (SW corner 23400, 2400 in tile AN05)
#   PDU-02 (NORTH, Row B front Y=6470):  Y = 5657..6470  (SW corner 22800, 5657 in tile AM10)
#   PDU-03 (SOUTH, Row C front Y=7800):  Y = 7800..8613  (SW corner 22200, 7800 in tile AL14)
#   PDU-04 (NORTH, Row D front Y=11870): Y = 11057..11870 (SW corner 24000, 11057 in tile AO19)
PDUS_SPEC: List[Tuple[str, str, str, float, float, str]] = [
    ("PDU-01", "Row A", "AN05", 23400.0, 2400.0, "SOUTH"),
    ("PDU-02", "Row B", "AM10", 22800.0, 5657.0, "NORTH"),
    ("PDU-03", "Row C", "AL14", 22200.0, 7800.0, "SOUTH"),
    ("PDU-04", "Row D", "AO19", 24000.0, 11057.0, "NORTH"),
]
PDU_W_MM, PDU_D_MM, PDU_H_MM = 762.0, 813.0, 1959.0

# Cold-Aisle Containment CAC-BC (A-101 & A-602)
# 4 roof panels: Y = 6370..7900 (1530 W), Z = 2000..2055.5 (55.5 thick)
CAC_ROOFS_SPEC: List[Tuple[str, float, float]] = [
    ("CAC-BC-ROOF-1", 1800.0, 6750.0),
    ("CAC-BC-ROOF-2", 7350.0, 11200.0),
    ("CAC-BC-ROOF-3", 12600.0, 13950.0),
    ("CAC-BC-ROOF-4", 14550.0, 21000.0),
]
CAC_ROOF_Y0, CAC_ROOF_Y1 = 6370.0, 7900.0
CAC_ROOF_Z0, CAC_ROOF_THK = 2000.0, 55.5

# 4 end doors: 60 thick x 1330 wide (Y = 6470..7800) x 2055.5 high (Z = 0..2055.5)
CAC_DOORS_SPEC: List[Tuple[str, float, float]] = [
    ("CAC-BC-DOOR-1", 1740.0, 1800.0),
    ("CAC-BC-DOOR-2", 11200.0, 11260.0),
    ("CAC-BC-DOOR-3", 12540.0, 12600.0),
    ("CAC-BC-DOOR-4", 21000.0, 21060.0),
]
CAC_DOOR_Y0, CAC_DOOR_Y1 = 6470.0, 7800.0
CAC_DOOR_H = 2055.5

# Relocated ceiling sprinkler heads near NE notch (F-101 Note 6)
SPRINKLER_RELOCATIONS: Dict[Tuple[float, float], Tuple[float, float]] = {
    (18750.0, 13750.0): (18750.0, 14350.0),
    (23750.0, 13750.0): (23750.0, 14350.0),
    (26250.0, 13750.0): (26250.0, 14350.0),
    (16250.0, 16250.0): (17350.0, 16250.0),
    (16250.0, 18750.0): (17350.0, 18750.0),
    (16250.0, 21250.0): (17350.0, 21250.0),
    (16250.0, 23750.0): (17350.0, 23750.0),
}

# 10 In-aisle sprinkler heads under CAC-BC roof (Y = 7135, Z_def = 1890)
INAISLE_SPRINKLER_XS: List[float] = [
    2300.0,
    4275.0,
    6250.0,
    7850.0,
    10900.0,
    13275.0,
    15050.0,
    16867.0,
    18683.0,
    20500.0,
]
INAISLE_SPRINKLER_Y = 7135.0
SPRINKLER_RADIUS_MM = 25.0

# ---------------------------------------------------------------------------
# Under-Floor Plenum MEP Routing Specification (Z in [-600, -55])
# Per A-602 Detail 4: overhead soffit (+3050) minus sprinkler deflector (25.4)
# minus 460 mm standoff = +2564.6 < +2600 min clear height -> no overhead
# pathway zone; A-602 Schedule permits OVERHEAD OR PLENUM for all 3 services;
# F-101 Note 7: NO SPRINKLERS BELOW ACCESS FLOOR.
# All segments are straight, axis-aligned, and flush butt-jointed (0.0 mm
# overlap, 0.0 mm gap).
# ---------------------------------------------------------------------------
TRAY_W_MM, TRAY_H_MM = 683.0, 127.0
TRAY_Z_CL = -148.5  # Z in [-212.0, -85.0] (50 mm below -35 floor underside; 20 mm drops top at -65.0 <= -55.0)

BUS_W_MM, BUS_H_MM = 128.0, 147.0
BUS_Z_CL = -158.5  # Z in [-232.0, -85.0] (50 mm below -35 floor underside; 20 mm taps top at -65.0 <= -55.0)

CHW_BARE_OD_MM = 114.3
CHW_INSUL_MM = 25.4
CHW_COORD_OD_MM = 168.3  # ASTM C585 jacket OD per M-101 Note 4
CHW_RADIUS_MM = CHW_COORD_OD_MM / 2.0  # 84.15 mm
CHW_Z_CL = -490.0  # Z in [-574.15, -405.85] (25.85 mm clear above -600 slab)

# Segment tuples: (tag, axis, start_xyz_mm, length_mm)
# start_xyz_mm is the centreline start along the positive axis direction.
TRAY_SEGMENTS: List[Tuple[str, str, Tuple[float, float, float], float]] = [
    ("CT-SEG-01", "X", (0.0, 12840.0, TRAY_Z_CL), 2141.5),       # X: 0..2141.5
    ("CT-SEG-02", "Y", (1800.0, 10541.5, TRAY_Z_CL), 1957.0),    # Y: 10541.5..12498.5
    ("CT-SEG-03", "X", (1458.5, 10200.0, TRAY_Z_CL), 18483.0),   # X: 1458.5..19941.5
    ("CT-SEG-04", "Y", (19600.0, 5141.5, TRAY_Z_CL), 4717.0),    # Y: 5141.5..9858.5
    ("CT-SEG-05", "X", (1800.0, 4800.0, TRAY_Z_CL), 18141.5),    # X: 1800.0..19941.5
]
TRAY_CONNECTIONS: List[Tuple[int, int]] = [(0, 1), (1, 2), (2, 3), (3, 4)]

BUS_SEGMENTS: List[Tuple[str, str, Tuple[float, float, float], float]] = [
    ("BW-SEG-01", "X", (0.0, 12100.0, BUS_Z_CL), 664.0),         # X: 0..664
    ("BW-SEG-02", "Y", (600.0, 3936.0, BUS_Z_CL), 8100.0),       # Y: 3936..12036
    ("BW-SEG-03", "X", (664.0, 9400.0, BUS_Z_CL), 18136.0),      # X: 664..18800
    ("BW-SEG-04", "X", (664.0, 4000.0, BUS_Z_CL), 18736.0),      # X: 664..19400
]
BUS_CONNECTIONS: List[Tuple[int, int]] = [(0, 1), (1, 2), (1, 3)]

CHW_SEGMENTS: List[Tuple[str, str, Tuple[float, float, float], float]] = [
    ("CHW-SEG-01", "X", (0.0, 12470.0, CHW_Z_CL), 1284.15),      # X: 0..1284.15
    ("CHW-SEG-02", "Y", (1200.0, 1715.85, CHW_Z_CL), 10670.0),   # Y: 1715.85..12385.85
    ("CHW-SEG-03", "X", (1284.15, 1800.0, CHW_Z_CL), 23515.85),  # X: 1284.15..24800.0
    ("CHW-SEG-04", "X", (1284.15, 4468.0, CHW_Z_CL), 17715.85),  # X: 1284.15..19000.0
    ("CHW-SEG-05", "X", (1284.15, 9868.0, CHW_Z_CL), 17715.85),  # X: 1284.15..19000.0
]
CHW_CONNECTIONS: List[Tuple[int, int]] = [(0, 1), (1, 2), (1, 3), (1, 4)]


# ---------------------------------------------------------------------------
# Deterministic Helpers & Geometry Utilities
# ---------------------------------------------------------------------------
def det_guid(key: str) -> str:
    """Deterministic IFC4 GlobalId derived from a stable string key."""
    return ifcopenshell.guid.compress(hashlib.md5(key.encode("utf-8")).hexdigest())


def tile_address(x_mm: float, y_mm: float) -> str:
    """Convert floor (x, y) in mm to A-101 tile address (e.g. D05, AN05)."""
    col_idx = int(round(x_mm / TILE_PITCH_MM))
    row_idx = int(round(y_mm / TILE_PITCH_MM)) + 1
    if col_idx < 26:
        col_str = chr(ord("A") + col_idx)
    else:
        col_str = "A" + chr(ord("A") + (col_idx - 26))
    return f"{col_str}{row_idx:02d}"


def facing_matrix(cx_mm: float, cy_mm: float, z0_mm: float, facing: str) -> np.ndarray:
    """4x4 placement matrix (translations in metres) rotating about footprint centre.

    Local +Y points North (+Y) at 0 deg; facing SOUTH (-Y) rotates 180 deg around Z.
    """
    m = np.eye(4, dtype=float)
    if facing == "SOUTH":
        m[0, 0] = -1.0
        m[1, 1] = -1.0
    elif facing == "NORTH":
        pass
    elif facing == "EAST":
        m[0, 0], m[0, 1] = 0.0, 1.0
        m[1, 0], m[1, 1] = -1.0, 0.0
    elif facing == "WEST":
        m[0, 0], m[0, 1] = 0.0, -1.0
        m[1, 0], m[1, 1] = 1.0, 0.0
    else:
        raise ValueError(f"Unknown facing: {facing}")
    m[0, 3] = cx_mm / 1000.0
    m[1, 3] = cy_mm / 1000.0
    m[2, 3] = z0_mm / 1000.0
    return m


def segment_matrix(axis: str, sx_mm: float, sy_mm: float, sz_mm: float) -> np.ndarray:
    """4x4 placement matrix (metres) aligning local +Z extrusion along +X or +Y.

    Local +Y aligns with world +Z (height), local +X is transverse width, det=+1.
    """
    m = np.eye(4, dtype=float)
    if axis == "X":
        # col0=(0,1,0), col1=(0,0,1), col2=(1,0,0)
        m[:3, :3] = np.array(
            [
                [0.0, 0.0, 1.0],
                [1.0, 0.0, 0.0],
                [0.0, 1.0, 0.0],
            ],
            dtype=float,
        )
    elif axis == "Y":
        # col0=(-1,0,0), col1=(0,0,1), col2=(0,1,0)
        m[:3, :3] = np.array(
            [
                [-1.0, 0.0, 0.0],
                [0.0, 0.0, 1.0],
                [0.0, 1.0, 0.0],
            ],
            dtype=float,
        )
    elif axis == "Z":
        pass
    else:
        raise ValueError(f"Unsupported axis: {axis}")
    m[0, 3] = sx_mm / 1000.0
    m[1, 3] = sy_mm / 1000.0
    m[2, 3] = sz_mm / 1000.0
    return m


def seg_bbox_xy(
    axis: str, start: Tuple[float, float, float], length: float, half_w: float
) -> Tuple[float, float, float, float]:
    sx, sy, _ = start
    if axis == "X":
        return (sx, sy - half_w, sx + length, sy + half_w)
    if axis == "Y":
        return (sx - half_w, sy, sx + half_w, sy + length)
    return (sx - half_w, sy - half_w, sx + half_w, sy + half_w)


def box_gap_xy(
    b1: Tuple[float, float, float, float], b2: Tuple[float, float, float, float]
) -> Tuple[float, float]:
    dx = max(0.0, max(b1[0] - b2[2], b2[0] - b1[2]))
    dy = max(0.0, max(b1[1] - b2[3], b2[1] - b1[3]))
    return dx, dy


def pt_to_seg_xy(px: float, py: float, axis: str, start: Tuple[float, float, float], length: float) -> float:
    ax, ay, _ = start
    bx, by = (ax + length, ay) if axis == "X" else (ax, ay + length)
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy
    if l2 <= 0.0:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2))
    return math.hypot(px - (ax + t * vx), py - (ay + t * vy))


def nearest_pt_on_network(
    px: float,
    py: float,
    segments: Sequence[Tuple[str, str, Tuple[float, float, float], float]],
) -> Tuple[float, float, float, str]:
    """Return (dist_mm, nx_mm, ny_mm, seg_tag) for closest point on segment network."""
    best = (1e18, 0.0, 0.0, "")
    for tag, axis, start, length in segments:
        ax, ay, _ = start
        bx, by = (ax + length, ay) if axis == "X" else (ax, ay + length)
        vx, vy = bx - ax, by - ay
        l2 = vx * vx + vy * vy
        t = max(0.0, min(1.0, ((px - ax) * vx + (py - ay) * vy) / l2)) if l2 > 0 else 0.0
        nx, ny = ax + t * vx, ay + t * vy
        d = math.hypot(px - nx, py - ny)
        if d < best[0]:
            best = (d, nx, ny, tag)
    return best


def create_rect_solid(
    model: ifcopenshell.file,
    body_ctx,
    x_dim: float,
    y_dim: float,
    depth: float,
):
    pos2d = model.createIfcAxis2Placement2D(model.createIfcCartesianPoint((0.0, 0.0)))
    profile = model.createIfcRectangleProfileDef("AREA", None, pos2d, float(x_dim), float(y_dim))
    pos3d = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    direction = model.createIfcDirection((0.0, 0.0, 1.0))
    solid = model.createIfcExtrudedAreaSolid(profile, pos3d, direction, float(depth))
    return model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])


def create_circle_solid(
    model: ifcopenshell.file,
    body_ctx,
    radius: float,
    depth: float,
):
    pos2d = model.createIfcAxis2Placement2D(model.createIfcCartesianPoint((0.0, 0.0)))
    profile = model.createIfcCircleProfileDef("AREA", None, pos2d, float(radius))
    pos3d = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    direction = model.createIfcDirection((0.0, 0.0, 1.0))
    solid = model.createIfcExtrudedAreaSolid(profile, pos3d, direction, float(depth))
    return model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])


def create_polygon_solid(
    model: ifcopenshell.file,
    body_ctx,
    pts_2d: Sequence[Tuple[float, float]],
    depth: float,
):
    # Strictly 2D IfcCartesianPoint instances for profile curve (IFC4 EXPRESS rule)
    closed = list(pts_2d) + [pts_2d[0]]
    ifc_pts = [model.createIfcCartesianPoint((float(x), float(y))) for x, y in closed]
    poly = model.createIfcPolyline(ifc_pts)
    profile = model.createIfcArbitraryClosedProfileDef("AREA", None, poly)
    pos3d = model.createIfcAxis2Placement3D(model.createIfcCartesianPoint((0.0, 0.0, 0.0)))
    direction = model.createIfcDirection((0.0, 0.0, 1.0))
    solid = model.createIfcExtrudedAreaSolid(profile, pos3d, direction, float(depth))
    return model.createIfcShapeRepresentation(body_ctx, "Body", "SweptSolid", [solid])


def add_pset(model: ifcopenshell.file, product, name: str, props: Dict[str, object]) -> None:
    pset = ifcopenshell.api.run("pset.add_pset", model, product=product, name=name)
    pset.GlobalId = det_guid(f"pset:{product.GlobalId}:{name}")
    ifcopenshell.api.run("pset.edit_pset", model, pset=pset, properties=props)


def create_element(
    model: ifcopenshell.file,
    storey,
    ifc_class: str,
    name: str,
    predefined_type: str | None = None,
    object_type: str | None = None,
    tag: str | None = None,
):
    kwargs = {"ifc_class": ifc_class, "name": name}
    if predefined_type is not None:
        kwargs["predefined_type"] = predefined_type
    el = ifcopenshell.api.run("root.create_entity", model, **kwargs)
    el.GlobalId = det_guid(f"el:{ifc_class}:{name}")
    if object_type is not None:
        el.ObjectType = object_type
    if tag is not None and hasattr(el, "Tag"):
        el.Tag = tag
    ifcopenshell.api.run("spatial.assign_container", model, relating_structure=storey, products=[el])
    return el


# ---------------------------------------------------------------------------
# Expanded Layout Builders
# ---------------------------------------------------------------------------
def build_racks_and_inrow_crahs() -> Tuple[List[dict], List[dict]]:
    racks: List[dict] = []
    inrow_crahs: List[dict] = []
    for row_name, y0, depth, facing, west_seq, east_seq in ROW_LAYOUT_SPEC:
        ri = 0
        ci = 0
        for start_x, seq in [(1800.0, west_seq), (12600.0, east_seq)]:
            x = start_x
            for code in seq:
                if code in ("C1", "C2", "N1", "N2"):
                    w = 600.0 if code in ("C1", "C2") else 800.0
                    ri += 1
                    racks.append(
                        {
                            "tag": f"RACK-{row_name}{ri:02d}",
                            "row": row_name,
                            "type": code,
                            "x": x,
                            "y": y0,
                            "w": w,
                            "d": depth,
                            "h": CABINET_HEIGHT_MM,
                            "facing": facing,
                            "tile": tile_address(x, y0),
                        }
                    )
                    x += w
                elif code == "CU":
                    w = 600.0
                    ci += 1
                    inrow_crahs.append(
                        {
                            "tag": f"CRAH-{row_name}{ci:02d}",
                            "row": row_name,
                            "placement": "InRow",
                            "x": x,
                            "y": y0,
                            "w": w,
                            "d": depth,
                            "h": CABINET_HEIGHT_MM,
                            "facing": facing,
                            "tile": tile_address(x, y0),
                            "capacity_kw": 50.0,
                            "airflow_m3h": 9000.0,
                            "pipe_size": "DN50",
                        }
                    )
                    x += w
                elif code == "SP":
                    x += 600.0
                elif code == "GAP1200":
                    x += 1200.0
                else:
                    raise ValueError(f"Unknown row token: {code}")
    return racks, inrow_crahs


def build_sprinklers() -> List[dict]:
    heads: List[dict] = []
    idx = 0
    for j in range(10):
        y = 1250.0 + 2500.0 * j
        for i in range(11):
            x = 1250.0 + 2500.0 * i
            if x > 18600.0 and y > 15600.0:
                continue
            idx += 1
            relocated = (x, y) in SPRINKLER_RELOCATIONS
            rx, ry = SPRINKLER_RELOCATIONS.get((x, y), (x, y))
            heads.append(
                {
                    "tag": f"SPR-C{idx:03d}",
                    "zone": "Ceiling",
                    "x": rx,
                    "y": ry,
                    "z_def": Z_CEILING_SPRINKLER_DEFLECTOR,
                    "z_top": Z_CEILING_SOFFIT,
                    "relocated": relocated,
                }
            )
    for k, x in enumerate(INAISLE_SPRINKLER_XS, start=1):
        heads.append(
            {
                "tag": f"SPR-A{k:03d}",
                "zone": "InAisle",
                "x": x,
                "y": INAISLE_SPRINKLER_Y,
                "z_def": Z_INAISLE_SPRINKLER_DEFLECTOR,
                "z_top": CAC_ROOF_Z0,
                "relocated": False,
            }
        )
    return heads


def compute_tray_busway_min_sep() -> float:
    min_sep = 1e18
    for _, ax1, s1, l1 in TRAY_SEGMENTS:
        b1 = seg_bbox_xy(ax1, s1, l1, TRAY_W_MM / 2.0)
        for _, ax2, s2, l2 in BUS_SEGMENTS:
            b2 = seg_bbox_xy(ax2, s2, l2, BUS_W_MM / 2.0)
            dx, dy = box_gap_xy(b1, b2)
            min_sep = min(min_sep, max(dx, dy))
    return min_sep


def compute_support_stations(
    segments: Sequence[Tuple[str, str, Tuple[float, float, float], float]],
    max_spacing: float,
    avoid_boxes_xy: Sequence[Tuple[float, float, float, float]],
    post_half_w: float = 20.0,
    end_margin: float = 150.0,
) -> Tuple[List[Tuple[str, float, float]], float]:
    """Compute clash-free support (x, y) stations along segments and worst unsupported span."""
    stations: List[Tuple[str, float, float]] = []
    worst_span = 0.0
    for tag, axis, start, length in segments:
        sx, sy, _ = start
        if length <= 2.0 * end_margin:
            pts_t = [length / 2.0]
        else:
            span_len = length - 2.0 * end_margin
            n_intervals = max(1, int(math.ceil(span_len / max_spacing)))
            pts_t = [end_margin + span_len * k / n_intervals for k in range(n_intervals + 1)]

        # Nudge any station that would clash with avoid_boxes_xy (e.g. CHW crossings)
        adjusted_t: List[float] = []
        for t in pts_t:
            chosen = t
            for delta in (0.0, 140.0, -140.0, 220.0, -220.0, 300.0, -300.0):
                cand = max(60.0, min(length - 60.0, t + delta))
                cx = sx + cand if axis == "X" else sx
                cy = sy if axis == "X" else sy + cand
                pbox = (cx - post_half_w - 40.0, cy - post_half_w - 40.0, cx + post_half_w + 40.0, cy + post_half_w + 40.0)
                if all(max(*box_gap_xy(pbox, ab)) > 0.0 for ab in avoid_boxes_xy):
                    chosen = cand
                    break
            adjusted_t.append(chosen)

        adjusted_t.sort()
        # Evaluate max span including ends
        spans = [adjusted_t[0], length - adjusted_t[-1]] + [
            adjusted_t[k + 1] - adjusted_t[k] for k in range(len(adjusted_t) - 1)
        ]
        worst_span = max(worst_span, max(spans))
        for t in adjusted_t:
            cx = sx + t if axis == "X" else sx
            cy = sy if axis == "X" else sy + t
            stations.append((tag, cx, cy))
    return stations, worst_span


# ---------------------------------------------------------------------------
# Main Model Builder
# ---------------------------------------------------------------------------
def build_model() -> Tuple[ifcopenshell.file, dict]:
    model = ifcopenshell.api.run("project.create_file", version="IFC4")

    # Root project & units (millimetre project units)
    project = ifcopenshell.api.run(
        "root.create_entity", model, ifc_class="IfcProject", name="Meridian Data Center - Phase 1"
    )
    project.GlobalId = det_guid("project:hall_seed005_d100")
    project.LongName = "Data Hall hall_seed005_d100 Coordinated MEP Model"
    ifcopenshell.api.run("unit.assign_unit", model, length={"is_metric": True, "raw": "MILLIMETRE"})

    # Representation contexts
    model_ctx = ifcopenshell.api.run("context.add_context", model, context_type="Model")
    body_ctx = ifcopenshell.api.run(
        "context.add_context",
        model,
        context_type="Model",
        context_identifier="Body",
        target_view="MODEL_VIEW",
        parent=model_ctx,
    )
    footprint_ctx = ifcopenshell.api.run(
        "context.add_context",
        model,
        context_type="Plan",
        context_identifier="FootPrint",
        target_view="PLAN_VIEW",
        parent=model_ctx,
    )

    # Spatial hierarchy: Project -> Site -> Building -> BuildingStorey -> Space
    site = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcSite", name="Meridian Site")
    site.GlobalId = det_guid("site:main")
    building = ifcopenshell.api.run("root.create_entity", model, ifc_class="IfcBuilding", name="Data Center Hall")
    building.GlobalId = det_guid("building:main")
    storey = ifcopenshell.api.run(
        "root.create_entity", model, ifc_class="IfcBuildingStorey", name="Level 01 - Data Hall"
    )
    storey.GlobalId = det_guid("storey:L01")
    storey.Elevation = 0.0

    space = ifcopenshell.api.run(
        "root.create_entity", model, ifc_class="IfcSpace", predefined_type="INTERNAL", name="Data Hall"
    )
    space.GlobalId = det_guid("space:hall_seed005_d100")
    space.LongName = "Data Hall seed005_d100"
    space.CompositionType = "ELEMENT"

    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=project, products=[site])
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=site, products=[building])
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=building, products=[storey])
    ifcopenshell.api.run("aggregate.assign_object", model, relating_object=storey, products=[space])

    # Set deterministic world identity placements on spatial hierarchy
    for sp_el in (site, building, storey, space):
        ifcopenshell.api.run("geometry.edit_object_placement", model, product=sp_el, matrix=np.eye(4))

    # 2D FootPrint representation on IfcSpace (non-solid so never falsely triggers 3D clashes)
    closed_room = ROOM_POLYGON_MM + [ROOM_POLYGON_MM[0]]
    fp_pts = [model.createIfcCartesianPoint((float(x), float(y))) for x, y in closed_room]
    fp_curve = model.createIfcPolyline(fp_pts)
    fp_rep = model.createIfcShapeRepresentation(footprint_ctx, "FootPrint", "Curve2D", [fp_curve])
    ifcopenshell.api.run("geometry.assign_representation", model, product=space, representation=fp_rep)

    # -----------------------------------------------------------------------
    # 1. Slabs: Access Floor (-35..0), Structural Slab (-800..-600), Ceiling (+3050..+3250)
    # -----------------------------------------------------------------------
    access_floor = create_element(
        model, storey, "IfcSlab", "AccessFloor", predefined_type="FLOOR", object_type="AccessFloor", tag="AF-01"
    )
    ifcopenshell.api.run(
        "geometry.assign_representation",
        model,
        product=access_floor,
        representation=create_polygon_solid(model, body_ctx, ROOM_POLYGON_MM, Z_ACCESS_FLOOR_TOP - Z_ACCESS_FLOOR_BOT),
    )
    ifcopenshell.api.run(
        "geometry.edit_object_placement",
        model,
        product=access_floor,
        matrix=facing_matrix(0.0, 0.0, Z_ACCESS_FLOOR_BOT, "NORTH"),
    )
    add_pset(
        model,
        access_floor,
        "Pset_DCM_AccessFloor",
        {
            "TilePitch_mm": TILE_PITCH_MM,
            "PanelThickness_mm": 35.0,
            "TopElevation_mm": Z_ACCESS_FLOOR_TOP,
            "BottomElevation_mm": Z_ACCESS_FLOOR_BOT,
            "PlenumClearDepth_mm": 565.0,
            "UnderFloorPathwayTopMax_mm": -55.0,
        },
    )

    struct_slab = create_element(
        model,
        storey,
        "IfcSlab",
        "StructuralSlab",
        predefined_type="BASESLAB",
        object_type="StructuralSlab",
        tag="SLAB-01",
    )
    ifcopenshell.api.run(
        "geometry.assign_representation",
        model,
        product=struct_slab,
        representation=create_polygon_solid(
            model, body_ctx, ROOM_POLYGON_MM, Z_STRUCTURAL_SLAB_TOP - Z_STRUCTURAL_SLAB_BOT
        ),
    )
    ifcopenshell.api.run(
        "geometry.edit_object_placement",
        model,
        product=struct_slab,
        matrix=facing_matrix(0.0, 0.0, Z_STRUCTURAL_SLAB_BOT, "NORTH"),
    )

    ceiling_slab = create_element(
        model, storey, "IfcSlab", "CeilingSlab", predefined_type="ROOF", object_type="CeilingSlab", tag="CEIL-01"
    )
    ifcopenshell.api.run(
        "geometry.assign_representation",
        model,
        product=ceiling_slab,
        representation=create_polygon_solid(
            model, body_ctx, ROOM_POLYGON_MM, Z_CEILING_SLAB_TOP - Z_CEILING_SOFFIT
        ),
    )
    ifcopenshell.api.run(
        "geometry.edit_object_placement",
        model,
        product=ceiling_slab,
        matrix=facing_matrix(0.0, 0.0, Z_CEILING_SOFFIT, "NORTH"),
    )

    # -----------------------------------------------------------------------
    # 2. Structural Columns (8 x 600 x 600 x 3050 mm, Z = 0..3050)
    # -----------------------------------------------------------------------
    for tag, cx, cy in COLUMNS_SPEC:
        col = create_element(
            model,
            storey,
            "IfcColumn",
            tag,
            predefined_type="COLUMN",
            object_type="StructuralColumn",
            tag=tag,
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=col,
            representation=create_rect_solid(model, body_ctx, COLUMN_SIZE_MM, COLUMN_SIZE_MM, Z_CEILING_SOFFIT),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=col, matrix=facing_matrix(cx, cy, 0.0, "NORTH")
        )
        add_pset(
            model,
            col,
            "Pset_DCM_Column",
            {
                "Tag": tag,
                "CenterX_mm": cx,
                "CenterY_mm": cy,
                "Width_mm": COLUMN_SIZE_MM,
                "Depth_mm": COLUMN_SIZE_MM,
                "Height_mm": Z_CEILING_SOFFIT,
            },
        )

    # -----------------------------------------------------------------------
    # 3. Racks (94) & In-Row CRAHs (12) + Perimeter CRAHs (4)
    # -----------------------------------------------------------------------
    racks_data, inrow_crahs_data = build_racks_and_inrow_crahs()
    assert len(racks_data) == 94
    assert len(inrow_crahs_data) == 12

    for rk in racks_data:
        rack_el = create_element(
            model,
            storey,
            "IfcFurniture",
            rk["tag"],
            predefined_type="USERDEFINED",
            object_type="Rack",
            tag=rk["tag"],
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=rack_el,
            representation=create_rect_solid(model, body_ctx, rk["w"], rk["d"], rk["h"]),
        )
        cx = rk["x"] + rk["w"] / 2.0
        cy = rk["y"] + rk["d"] / 2.0
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=rack_el, matrix=facing_matrix(cx, cy, 0.0, rk["facing"])
        )
        add_pset(
            model,
            rack_el,
            "Pset_DCM_Rack",
            {
                "Tag": rk["tag"],
                "Row": rk["row"],
                "CabinetType": rk["type"],
                "TileAddress": rk["tile"],
                "Width_mm": rk["w"],
                "Depth_mm": rk["d"],
                "Height_mm": rk["h"],
                "RackUnits": 42,
                "FrontFaces": rk["facing"],
                "PowerLoad_kW": 8.0,
                "Weight_kg": 1363.0,
            },
        )

    all_crahs_data: List[dict] = []
    for tag, tile, x, y, w, d, facing in PERIMETER_CRAHS_SPEC:
        all_crahs_data.append(
            {
                "tag": tag,
                "row": "Perimeter",
                "placement": "Perimeter",
                "x": x,
                "y": y,
                "w": w,
                "d": d,
                "h": CABINET_HEIGHT_MM,
                "facing": facing,
                "tile": tile,
                "capacity_kw": 100.0,
                "airflow_m3h": 20000.0,
                "pipe_size": "DN100",
            }
        )
    all_crahs_data.extend(inrow_crahs_data)
    assert len(all_crahs_data) == 16

    for cr in all_crahs_data:
        cx = cr["x"] + cr["w"] / 2.0
        cy = cr["y"] + cr["d"] / 2.0
        chw_dist, _, _, _ = nearest_pt_on_network(cx, cy, CHW_SEGMENTS)
        crah_el = create_element(
            model,
            storey,
            "IfcUnitaryEquipment",
            cr["tag"],
            predefined_type="AIRHANDLER",
            object_type="CRAH" if cr["placement"] == "Perimeter" else "InRowCRAH",
            tag=cr["tag"],
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=crah_el,
            representation=create_rect_solid(model, body_ctx, cr["w"], cr["d"], cr["h"]),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=crah_el, matrix=facing_matrix(cx, cy, 0.0, cr["facing"])
        )
        add_pset(
            model,
            crah_el,
            "Pset_DCM_CRAH",
            {
                "Tag": cr["tag"],
                "Placement": cr["placement"],
                "Row": cr["row"],
                "TileAddress": cr["tile"],
                "Width_mm": cr["w"],
                "Depth_mm": cr["d"],
                "Height_mm": cr["h"],
                "Capacity_kW": cr["capacity_kw"],
                "Airflow_m3h": cr["airflow_m3h"],
                "FrontFaces": cr["facing"],
                "PipeSize": cr["pipe_size"],
                "NearestCHWDistance_mm": round(chw_dist, 1),
            },
        )

    # -----------------------------------------------------------------------
    # 4. PDUs (4 x 762 x 813 x 1959 mm)
    # -----------------------------------------------------------------------
    pdu_diag: Dict[str, dict] = {}
    for tag, serves_row, tile, px, py, facing in PDUS_SPEC:
        cx = px + PDU_W_MM / 2.0
        cy = py + PDU_D_MM / 2.0
        pbox = (px, py, px + PDU_W_MM, py + PDU_D_MM)
        min_xy_chw = 1e18
        for _, ax, st, ln in CHW_SEGMENTS:
            cbox = seg_bbox_xy(ax, st, ln, CHW_RADIUS_MM)
            dx, dy = box_gap_xy(pbox, cbox)
            min_xy_chw = min(min_xy_chw, math.hypot(dx, dy))
        vert_delta_from_top = round(PDU_H_MM - (CHW_Z_CL + CHW_RADIUS_MM), 1)
        pdu_diag[tag] = {
            "horizontal_clearance_to_chw_mm": round(min_xy_chw, 1),
            "vertical_offset_below_pdu_top_mm": vert_delta_from_top,
            "chw_in_dedicated_space_above_pdu": False,
        }
        pdu_el = create_element(
            model,
            storey,
            "IfcElectricDistributionBoard",
            tag,
            predefined_type="DISTRIBUTIONBOARD",
            object_type="PDU",
            tag=tag,
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=pdu_el,
            representation=create_rect_solid(model, body_ctx, PDU_W_MM, PDU_D_MM, PDU_H_MM),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement", model, product=pdu_el, matrix=facing_matrix(cx, cy, 0.0, facing)
        )
        add_pset(
            model,
            pdu_el,
            "Pset_DCM_PDU",
            {
                "Tag": tag,
                "ServesRow": serves_row,
                "TileAddress": tile,
                "Width_mm": PDU_W_MM,
                "Depth_mm": PDU_D_MM,
                "Height_mm": PDU_H_MM,
                "Rating_kVA": 225.0,
                "FrontFaces": facing,
                "WorkingSpace_mm": 900.0,
                "DedicatedSpaceAbove_mm": 1800.0,
                "CHWInDedicatedSpace": False,
                "CHWHorizontalClearance_mm": round(min_xy_chw, 1),
                "CHWVerticalOffsetBelowTop_mm": vert_delta_from_top,
            },
        )

    # -----------------------------------------------------------------------
    # 5. Cold-Aisle Containment CAC-BC (4 Roof Panels + 4 End Doors)
    # -----------------------------------------------------------------------
    roof_w = CAC_ROOF_Y1 - CAC_ROOF_Y0  # 1530 mm
    for tag, x0, x1 in CAC_ROOFS_SPEC:
        panel_len = x1 - x0
        el = create_element(
            model,
            storey,
            "IfcPlate",
            tag,
            predefined_type="USERDEFINED",
            object_type="ContainmentRoof",
            tag=tag,
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_rect_solid(model, body_ctx, panel_len, roof_w, CAC_ROOF_THK),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=facing_matrix(0.5 * (x0 + x1), 0.5 * (CAC_ROOF_Y0 + CAC_ROOF_Y1), CAC_ROOF_Z0, "NORTH"),
        )
        add_pset(
            model,
            el,
            "Pset_DCM_Containment",
            {
                "Tag": "CAC-BC",
                "PanelTag": tag,
                "Contains": "Rows B / C",
                "ElementRole": "RoofPanel",
                "Length_mm": panel_len,
                "Width_mm": roof_w,
                "Thickness_mm": CAC_ROOF_THK,
                "UndersideElevation_mm": CAC_ROOF_Z0,
            },
        )

    door_w = CAC_DOOR_Y1 - CAC_DOOR_Y0  # 1330 mm
    for tag, x0, x1 in CAC_DOORS_SPEC:
        el = create_element(
            model,
            storey,
            "IfcDoor",
            tag,
            predefined_type="DOOR",
            object_type="ContainmentDoor",
            tag=tag,
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_rect_solid(model, body_ctx, 60.0, door_w, CAC_DOOR_H),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=facing_matrix(0.5 * (x0 + x1), 0.5 * (CAC_DOOR_Y0 + CAC_DOOR_Y1), 0.0, "NORTH"),
        )
        add_pset(
            model,
            el,
            "Pset_DCM_Containment",
            {
                "Tag": "CAC-BC",
                "DoorTag": tag,
                "Contains": "Rows B / C",
                "ElementRole": "EndDoor",
                "Thickness_mm": 60.0,
                "Width_mm": door_w,
                "Height_mm": CAC_DOOR_H,
            },
        )

    # -----------------------------------------------------------------------
    # 6. Sprinkler Heads (94 Ceiling + 10 In-Aisle = 104)
    # -----------------------------------------------------------------------
    sprinklers_data = build_sprinklers()
    assert len(sprinklers_data) == 104

    tray_top = TRAY_Z_CL + TRAY_H_MM / 2.0
    bus_top = BUS_Z_CL + BUS_H_MM / 2.0
    chw_top = CHW_Z_CL + CHW_RADIUS_MM

    for sp in sprinklers_data:
        el = create_element(
            model,
            storey,
            "IfcFireSuppressionTerminal",
            sp["tag"],
            predefined_type="SPRINKLER",
            object_type="SprinklerHead",
            tag=sp["tag"],
        )
        spr_h = (Z_CEILING_SOFFIT - Z_CEILING_SPRINKLER_DEFLECTOR) if sp["zone"] == "Ceiling" else (CAC_ROOF_Z0 - Z_INAISLE_SPRINKLER_DEFLECTOR)
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_circle_solid(model, body_ctx, SPRINKLER_RADIUS_MM, spr_h),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=facing_matrix(sp["x"], sp["y"], sp["z_def"], "NORTH"),
        )
        clr_tray = round(sp["z_def"] - tray_top, 1)
        clr_bus = round(sp["z_def"] - bus_top, 1)
        clr_chw = round(sp["z_def"] - chw_top, 1)
        add_pset(
            model,
            el,
            "Pset_DCM_Sprinkler",
            {
                "Tag": sp["tag"],
                "Zone": sp["zone"],
                "DeflectorElevation_mm": sp["z_def"],
                "StandoffRequired_mm": 460.0,
                "Relocated": sp["relocated"],
                "VerticalClearanceToTray_mm": clr_tray,
                "VerticalClearanceToBusway_mm": clr_bus,
                "VerticalClearanceToCHW_mm": clr_chw,
                "MinServiceVerticalClearance_mm": min(clr_tray, clr_bus, clr_chw),
            },
        )

    # -----------------------------------------------------------------------
    # 7. Three Routed Under-Floor MEP Services
    # -----------------------------------------------------------------------
    tray_total_len = sum(s[3] for s in TRAY_SEGMENTS)
    bus_total_len = sum(s[3] for s in BUS_SEGMENTS)
    chw_total_len = sum(s[3] for s in CHW_SEGMENTS)
    min_tray_bus_sep = compute_tray_busway_min_sep()

    sys_tray = ifcopenshell.api.run(
        "system.add_system", model, ifc_class="IfcDistributionSystem"
    )
    sys_tray.GlobalId = det_guid("system:CT-1")
    sys_tray.Name = "CT-1 Telecom Cable Tray"
    sys_tray.PredefinedType = "DATA"

    sys_bus = ifcopenshell.api.run(
        "system.add_system", model, ifc_class="IfcDistributionSystem"
    )
    sys_bus.GlobalId = det_guid("system:BW-1")
    sys_bus.Name = "BW-1 Power Busway"
    sys_bus.PredefinedType = "ELECTRICAL"

    sys_chw = ifcopenshell.api.run(
        "system.add_system", model, ifc_class="IfcDistributionSystem"
    )
    sys_chw.GlobalId = det_guid("system:CHW-1")
    sys_chw.Name = "CHW-1 Chilled Water"
    sys_chw.PredefinedType = "CHILLEDWATER"

    def connect_segments(el_list: List[object], pairs: Sequence[Tuple[int, int]], prefix: str) -> None:
        for idx_k, (a_i, b_i) in enumerate(pairs, start=1):
            rel = model.createIfcRelConnectsElements(
                det_guid(f"conn:{prefix}:{idx_k}"),
                None,
                f"{prefix}-CONN-{idx_k:02d}",
                "Butt-joint network connection",
                None,
                el_list[a_i],
                el_list[b_i],
            )
            _ = rel

    # 7a. Telecom Cable Tray (CT-1)
    tray_els = []
    for tag, axis, start, length in TRAY_SEGMENTS:
        el = create_element(
            model,
            storey,
            "IfcCableCarrierSegment",
            tag,
            predefined_type="CABLELADDERSEGMENT",
            object_type="CableTray",
            tag=tag,
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_rect_solid(model, body_ctx, TRAY_W_MM, TRAY_H_MM, length),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=segment_matrix(axis, *start),
        )
        ifcopenshell.api.run("system.assign_system", model, products=[el], system=sys_tray)
        add_pset(
            model,
            el,
            "Pset_DCM_Routing",
            {
                "Service": "Telecom",
                "PathwayTag": "CT-1",
                "Zone": "UnderFloorPlenum",
                "Axis": axis,
                "SegmentLength_mm": round(length, 2),
                "Width_mm": TRAY_W_MM,
                "Height_mm": TRAY_H_MM,
                "TierElevation_mm": TRAY_Z_CL,
                "BottomElevation_mm": TRAY_Z_CL - TRAY_H_MM / 2.0,
                "TopElevation_mm": TRAY_Z_CL + TRAY_H_MM / 2.0,
                "MinSeparationToBusway_mm": round(min_tray_bus_sep, 1),
                "UnderFloorLengthTotal_mm": round(tray_total_len, 1),
                "OverheadLengthTotal_mm": 0.0,
            },
        )
        tray_els.append(el)
    connect_segments(tray_els, TRAY_CONNECTIONS, "CT")

    # 7b. Power Busway (BW-1)
    bus_els = []
    for tag, axis, start, length in BUS_SEGMENTS:
        el = create_element(
            model,
            storey,
            "IfcCableSegment",
            tag,
            predefined_type="BUSBARSEGMENT",
            object_type="Busway",
            tag=tag,
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_rect_solid(model, body_ctx, BUS_W_MM, BUS_H_MM, length),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=segment_matrix(axis, *start),
        )
        ifcopenshell.api.run("system.assign_system", model, products=[el], system=sys_bus)
        add_pset(
            model,
            el,
            "Pset_DCM_Routing",
            {
                "Service": "Power",
                "PathwayTag": "BW-1",
                "Zone": "UnderFloorPlenum",
                "Axis": axis,
                "SegmentLength_mm": round(length, 2),
                "Width_mm": BUS_W_MM,
                "Height_mm": BUS_H_MM,
                "TierElevation_mm": BUS_Z_CL,
                "BottomElevation_mm": BUS_Z_CL - BUS_H_MM / 2.0,
                "TopElevation_mm": BUS_Z_CL + BUS_H_MM / 2.0,
                "MinSeparationToTray_mm": round(min_tray_bus_sep, 1),
                "MaxSupportSpacingRequired_mm": 1500.0,
                "UnderFloorLengthTotal_mm": round(bus_total_len, 1),
                "OverheadLengthTotal_mm": 0.0,
            },
        )
        bus_els.append(el)
    connect_segments(bus_els, BUS_CONNECTIONS, "BW")

    # 7c. Chilled-Water Pipe (CHW-1, DN100 bare OD 114.3, ASTM C585 insulated OD 168.3)
    chw_els = []
    for tag, axis, start, length in CHW_SEGMENTS:
        el = create_element(
            model,
            storey,
            "IfcPipeSegment",
            tag,
            predefined_type="RIGIDSEGMENT",
            object_type="ChilledWaterPipe",
            tag=tag,
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_circle_solid(model, body_ctx, CHW_RADIUS_MM, length),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=segment_matrix(axis, *start),
        )
        ifcopenshell.api.run("system.assign_system", model, products=[el], system=sys_chw)
        add_pset(
            model,
            el,
            "Pset_DCM_Routing",
            {
                "Service": "ChilledWater",
                "PathwayTag": "CHW-1",
                "Zone": "UnderFloorPlenum",
                "Axis": axis,
                "SegmentLength_mm": round(length, 2),
                "NominalDiameter_mm": 100.0,
                "BareOuterDiameter_mm": CHW_BARE_OD_MM,
                "InsulationThickness_mm": CHW_INSUL_MM,
                "CoordinatedJacketOD_mm": CHW_COORD_OD_MM,
                "TierElevation_mm": CHW_Z_CL,
                "BottomElevation_mm": round(CHW_Z_CL - CHW_RADIUS_MM, 2),
                "TopElevation_mm": round(CHW_Z_CL + CHW_RADIUS_MM, 2),
                "UnderFloorLengthTotal_mm": round(chw_total_len, 1),
                "OverheadLengthTotal_mm": 0.0,
            },
        )
        chw_els.append(el)
    connect_segments(chw_els, CHW_CONNECTIONS, "CHW")

    # -----------------------------------------------------------------------
    # 8. Support / Hanger Elements (Additional Requirement 4 — clash-free)
    # -----------------------------------------------------------------------
    chw_xy_boxes = [seg_bbox_xy(ax, st, ln, CHW_RADIUS_MM) for _, ax, st, ln in CHW_SEGMENTS]

    # Busway supports (E-101 max 1500 mm -> target 1350 mm, nudged clear of CHW crossings)
    bus_sup_pts, bus_max_span = compute_support_stations(BUS_SEGMENTS, 1350.0, chw_xy_boxes, post_half_w=20.0)
    bus_sup_h = (BUS_Z_CL - BUS_H_MM / 2.0) - Z_STRUCTURAL_SLAB_TOP  # 388.0 mm
    for k, (seg_tag, sx, sy) in enumerate(bus_sup_pts, start=1):
        el = create_element(
            model,
            storey,
            "IfcBuildingElementProxy",
            f"SUP-BW-{k:03d}",
            predefined_type="USERDEFINED",
            object_type="BuswaySupport",
            tag=f"SUP-BW-{k:03d}",
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_rect_solid(model, body_ctx, 40.0, 40.0, bus_sup_h),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=facing_matrix(sx, sy, Z_STRUCTURAL_SLAB_TOP, "NORTH"),
        )
        add_pset(
            model,
            el,
            "Pset_DCM_Support",
            {
                "SupportsService": "Power",
                "ParentSegment": seg_tag,
                "MaxSpanLimit_mm": 1500.0,
                "AchievedMaxSpan_mm": round(bus_max_span, 1),
            },
        )

    # Cable Tray supports (1800 mm target, nudged clear of CHW crossings)
    tray_sup_pts, tray_max_span = compute_support_stations(TRAY_SEGMENTS, 1800.0, chw_xy_boxes, post_half_w=20.0)
    tray_sup_h = (TRAY_Z_CL - TRAY_H_MM / 2.0) - Z_STRUCTURAL_SLAB_TOP  # 408.0 mm
    for k, (seg_tag, sx, sy) in enumerate(tray_sup_pts, start=1):
        el = create_element(
            model,
            storey,
            "IfcBuildingElementProxy",
            f"SUP-CT-{k:03d}",
            predefined_type="USERDEFINED",
            object_type="CableTraySupport",
            tag=f"SUP-CT-{k:03d}",
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_rect_solid(model, body_ctx, 40.0, 40.0, tray_sup_h),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=facing_matrix(sx, sy, Z_STRUCTURAL_SLAB_TOP, "NORTH"),
        )
        add_pset(
            model,
            el,
            "Pset_DCM_Support",
            {
                "SupportsService": "Telecom",
                "ParentSegment": seg_tag,
                "AchievedMaxSpan_mm": round(tray_max_span, 1),
            },
        )

    # CHW pipe saddle supports (2400 mm target)
    chw_sup_pts, chw_max_span = compute_support_stations(CHW_SEGMENTS, 2400.0, [], post_half_w=30.0)
    chw_sup_h = (CHW_Z_CL - CHW_RADIUS_MM) - Z_STRUCTURAL_SLAB_TOP  # 25.85 mm
    for k, (seg_tag, sx, sy) in enumerate(chw_sup_pts, start=1):
        el = create_element(
            model,
            storey,
            "IfcBuildingElementProxy",
            f"SUP-CHW-{k:03d}",
            predefined_type="USERDEFINED",
            object_type="PipeSupport",
            tag=f"SUP-CHW-{k:03d}",
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_rect_solid(model, body_ctx, 60.0, 60.0, chw_sup_h),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=facing_matrix(sx, sy, Z_STRUCTURAL_SLAB_TOP, "NORTH"),
        )
        add_pset(
            model,
            el,
            "Pset_DCM_Support",
            {
                "SupportsService": "ChilledWater",
                "ParentSegment": seg_tag,
                "AchievedMaxSpan_mm": round(chw_max_span, 1),
            },
        )

    # -----------------------------------------------------------------------
    # 9. Service Drops / Terminations (Additional Requirement 5 — clash-free)
    # -----------------------------------------------------------------------
    # 16 Telecom Cable Tray drops (4 per row along CT-SEG-05 & CT-SEG-03)
    drop_xs_ab = [4000.0, 9000.0, 14000.0, 18400.0]
    drop_xs_cd = [4000.0, 9000.0, 14000.0, 18400.0]
    tray_drop_count = 0
    for row_pair, y_pos, xs in [("AB", 4800.0, drop_xs_ab), ("CD", 10200.0, drop_xs_cd)]:
        for x_pos in xs:
            for side_idx, row_lbl in enumerate(row_pair):
                tray_drop_count += 1
                dy = -160.0 if side_idx == 0 else 160.0
                el = create_element(
                    model,
                    storey,
                    "IfcBuildingElementProxy",
                    f"DROP-CT-{row_lbl}{tray_drop_count:02d}",
                    predefined_type="USERDEFINED",
                    object_type="CableTrayDrop",
                    tag=f"DROP-CT-{tray_drop_count:02d}",
                )
                ifcopenshell.api.run(
                    "geometry.assign_representation",
                    model,
                    product=el,
                    representation=create_rect_solid(model, body_ctx, 100.0, 100.0, 20.0),
                )
                ifcopenshell.api.run(
                    "geometry.edit_object_placement",
                    model,
                    product=el,
                    matrix=facing_matrix(x_pos, y_pos + dy, tray_top, "NORTH"),
                )
                add_pset(
                    model,
                    el,
                    "Pset_DCM_Termination",
                    {"Service": "Telecom", "ServesRow": row_lbl, "Kind": "Drop"},
                )

    # 16 Power Busway tap-off boxes (4 per row along BW-SEG-04 & BW-SEG-03)
    bus_tap_count = 0
    for row_pair, y_pos, xs in [("AB", 4000.0, [4000.0, 9000.0, 14000.0, 18200.0]), ("CD", 9400.0, [4000.0, 9000.0, 14000.0, 18200.0])]:
        for x_pos in xs:
            for side_idx, row_lbl in enumerate(row_pair):
                bus_tap_count += 1
                dx = -120.0 if side_idx == 0 else 120.0
                el = create_element(
                    model,
                    storey,
                    "IfcBuildingElementProxy",
                    f"TAP-BW-{row_lbl}{bus_tap_count:02d}",
                    predefined_type="USERDEFINED",
                    object_type="BuswayTap",
                    tag=f"TAP-BW-{bus_tap_count:02d}",
                )
                ifcopenshell.api.run(
                    "geometry.assign_representation",
                    model,
                    product=el,
                    representation=create_rect_solid(model, body_ctx, 80.0, 80.0, 20.0),
                )
                ifcopenshell.api.run(
                    "geometry.edit_object_placement",
                    model,
                    product=el,
                    matrix=facing_matrix(x_pos + dx, y_pos, bus_top, "NORTH"),
                )
                add_pset(
                    model,
                    el,
                    "Pset_DCM_Termination",
                    {"Service": "Power", "ServesRow": row_lbl, "Kind": "Tap"},
                )

    # 16 CHW Terminations (1 per CRAH, sitting cleanly on top of CHW pipe barrel)
    chw_seg_map = {t: (ax, st, ln) for t, ax, st, ln in CHW_SEGMENTS}
    used_term_pts: List[Tuple[float, float]] = []
    for k, cr in enumerate(all_crahs_data, start=1):
        cx = cr["x"] + cr["w"] / 2.0
        cy = cr["y"] + cr["d"] / 2.0
        dist, nx, ny, seg_tag = nearest_pt_on_network(cx, cy, CHW_SEGMENTS)
        sax, sst, sln = chw_seg_map[seg_tag]
        if sax == "X":
            nx = max(sst[0] + 60.0, min(sst[0] + sln - 60.0, nx))
        else:
            ny = max(sst[1] + 60.0, min(sst[1] + sln - 60.0, ny))
        for delta in (0.0, 120.0, -120.0, 240.0, -240.0):
            cand_x = nx + delta if sax == "X" else nx
            cand_y = ny if sax == "X" else ny + delta
            if all(math.hypot(cand_x - ux, cand_y - uy) >= 100.0 for ux, uy in used_term_pts):
                nx, ny = cand_x, cand_y
                break
        used_term_pts.append((nx, ny))
        el = create_element(
            model,
            storey,
            "IfcBuildingElementProxy",
            f"TERM-CHW-{cr['tag']}",
            predefined_type="USERDEFINED",
            object_type="ChilledWaterTermination",
            tag=f"TERM-CHW-{k:02d}",
        )
        ifcopenshell.api.run(
            "geometry.assign_representation",
            model,
            product=el,
            representation=create_rect_solid(model, body_ctx, 80.0, 80.0, 40.0),
        )
        ifcopenshell.api.run(
            "geometry.edit_object_placement",
            model,
            product=el,
            matrix=facing_matrix(nx, ny, chw_top, "NORTH"),
        )
        add_pset(
            model,
            el,
            "Pset_DCM_Termination",
            {
                "Service": "ChilledWater",
                "ServesEquipment": cr["tag"],
                "ParentSegment": seg_tag,
                "HorizontalDistanceToCRAH_mm": round(dist, 1),
                "Kind": "Termination",
            },
        )

    # -----------------------------------------------------------------------
    # 10. Hall-Level Summary Pset_DCM_Hall on IfcSpace
    # -----------------------------------------------------------------------
    add_pset(
        model,
        space,
        "Pset_DCM_Hall",
        {
            "HallId": "hall_seed005_d100",
            "RoomWidth_mm": 27000.0,
            "RoomDepth_mm": 24000.0,
            "NECutoutWidth_mm": 8400.0,
            "NECutoutDepth_mm": 8400.0,
            "TilePitch_mm": TILE_PITCH_MM,
            "StructuralGridPitch_mm": STRUCTURAL_GRID_PITCH_MM,
            "StructuralGridOffset_mm": STRUCTURAL_GRID_OFFSET_MM,
            "ClearHeight_mm": Z_CLEAR_HEIGHT,
            "SoffitElevation_mm": Z_CEILING_SOFFIT,
            "StructuralSlabTop_mm": Z_STRUCTURAL_SLAB_TOP,
            "AccessFloorThickness_mm": 35.0,
            "CabinetCount": len(racks_data),
            "CRAHCount": len(all_crahs_data),
            "PDUCount": len(PDUS_SPEC),
            "SprinklerCount": len(sprinklers_data),
            "TrayUnderFloorLength_mm": round(tray_total_len, 1),
            "TrayOverheadLength_mm": 0.0,
            "BuswayUnderFloorLength_mm": round(bus_total_len, 1),
            "BuswayOverheadLength_mm": 0.0,
            "CHWUnderFloorLength_mm": round(chw_total_len, 1),
            "CHWOverheadLength_mm": 0.0,
            "MinTrayBuswaySeparation_mm": round(min_tray_bus_sep, 1),
            "BuswayMaxUnsupportedSpan_mm": round(bus_max_span, 1),
            "SupportCount": len(bus_sup_pts) + len(tray_sup_pts) + len(chw_sup_pts),
            "TerminationCount": tray_drop_count + bus_tap_count + len(all_crahs_data),
        },
    )

    # -----------------------------------------------------------------------
    # 11. Drawing-Note Reconciliation Log (Additional Requirement 6)
    # -----------------------------------------------------------------------
    reconciliation = {
        "hall_id": "hall_seed005_d100",
        "routing_strategy": "All three MEP services routed in the under-floor plenum (Z in [-600, -55] mm) per A-602 Detail 4, A-602 Pathway Section Schedule (OVERHEAD OR PLENUM), A-301 Note 3, and F-101 Note 7.",
        "service_length_split_mm": {
            "telecom_cable_tray": {"under_floor": round(tray_total_len, 1), "overhead": 0.0, "tier_z_mm": TRAY_Z_CL},
            "power_busway": {"under_floor": round(bus_total_len, 1), "overhead": 0.0, "tier_z_mm": BUS_Z_CL},
            "chilled_water_pipe": {"under_floor": round(chw_total_len, 1), "overhead": 0.0, "tier_z_mm": CHW_Z_CL},
            "total_all_services": round(tray_total_len + bus_total_len + chw_total_len, 1),
        },
        "achieved_clearances_mm": {
            "min_ceiling_sprinkler_to_tray_or_busway": round(Z_CEILING_SPRINKLER_DEFLECTOR - max(tray_top, bus_top), 1),
            "min_inaisle_sprinkler_to_tray_or_busway": round(Z_INAISLE_SPRINKLER_DEFLECTOR - max(tray_top, bus_top), 1),
            "min_tray_busway_separation_any_axis": round(min_tray_bus_sep, 1),
            "min_service_below_access_floor_underside": round(Z_ACCESS_FLOOR_BOT - max(tray_top, bus_top), 1),
            "min_drop_or_tap_below_access_floor_underside": round(Z_ACCESS_FLOOR_BOT - (max(tray_top, bus_top) + 20.0), 1),
            "min_chw_above_structural_slab": round((CHW_Z_CL - CHW_RADIUS_MM) - Z_STRUCTURAL_SLAB_TOP, 1),
            "pdu_chw_clearances": pdu_diag,
        },
        "supports_and_terminations": {
            "busway_supports_count": len(bus_sup_pts),
            "busway_max_unsupported_span_mm": round(bus_max_span, 1),
            "tray_supports_count": len(tray_sup_pts),
            "chw_supports_count": len(chw_sup_pts),
            "tray_drops_count": tray_drop_count,
            "busway_taps_count": bus_tap_count,
            "chw_terminations_count": len(all_crahs_data),
        },
        "drawing_notes": [
            {"sheet": "A-101", "note": "L-shaped hall 27000 x 24000 mm with 8400 x 8400 mm NE cutout", "applied": "Modeled exact 6-vertex L-polygon for IfcSpace footprint and access/structural/ceiling slabs."},
            {"sheet": "A-101", "note": "Floor tile pitch 600 x 600 mm; structural grid 7200 mm offset 150 mm (columns at 7050, 14250, 21450)", "applied": "Placed 8 structural columns (600x600x3050) on offset grid and omitted 2-tile (1200 mm) cabinet bays in Rows B and C to clear columns without shifting racks off tile grid."},
            {"sheet": "A-101", "note": "1200 mm clear circulation cross-aisle (X = 11400..12600)", "applied": "East half of Rows A-D re-registered at X = 12600 mm; CAC-BC split across cross-aisle with end doors at X = 11200..11260 and 12540..12600."},
            {"sheet": "A-101", "note": "Note 8: each PDU is set with its front flush with the front face of the row it serves", "applied": "PDU-01 (SOUTH) Y=2400..3213 flush with Row A front (2400); PDU-02 (NORTH) Y=5657..6470 flush with Row B front (6470); PDU-03 (SOUTH) Y=7800..8613 flush with Row C front (7800); PDU-04 (NORTH) Y=11057..11870 flush with Row D front (11870)."},
            {"sheet": "A-301", "note": "Structural slab top -600 mm; access floor -35..0 mm (35 mm thick); clear height +2600 mm; ceiling soffit +3050 mm", "applied": "Enforced exact Z datums; zero MEP routed inside Z = 0..2600 mm clear height."},
            {"sheet": "A-301", "note": "Note 3: under-floor pathway zone -600 to -55 mm (20 mm min below -35 mm panel underside per ANSI/TIA-942-B 8.6.2)", "applied": "All under-floor MEP segment tops <= -85.0 mm (50 mm below -35 mm underside) and all attached drops/taps top <= -65.0 mm (30 mm below -35 mm underside, 10 mm clear below the -55 mm pathway limit)."},
            {"sheet": "A-301", "note": "Note 4: columns run full height 0 to +3050 mm", "applied": "All 8 columns extruded Z = 0..3050 mm; under-floor MEP also routed >= 1208 mm clear of column footprints in XY."},
            {"sheet": "A-301", "note": "Note 6: access-floor pedestals and stringers not modelled", "applied": "Omitted access-floor pedestals/stringers per note."},
            {"sheet": "A-601", "note": "94 cabinets (44 C1 600x1200, 2 N1 800x1200, 44 C2 600x1070, 4 N2 800x1070, all H=2000, 42U, 8 kW, 1363 kg)", "applied": "All 94 racks modeled as IfcFurniture/USERDEFINED/Rack with facing rotations about footprint centre and Pset_DCM_Rack."},
            {"sheet": "A-601", "note": "16 CRAHs (4 perimeter 1200x900x2000 100 kW + 12 in-row 600x1200/1070x2000 50 kW)", "applied": "All 16 CRAHs modeled as IfcUnitaryEquipment/AIRHANDLER with CHW header centerline within 1680.0 mm (< 2500 mm) of every unit."},
            {"sheet": "A-601", "note": "4 PDUs (762x813x1959, 225 kVA, 900 mm front working space, 1800 mm dedicated electrical space above per NFPA 70 110.26(E))", "applied": "All 4 PDUs modeled as IfcElectricDistributionBoard/DISTRIBUTIONBOARD/PDU; CHW routed below floor and >= 515 mm clear horizontally of every PDU footprint."},
            {"sheet": "A-602", "note": "CAC-BC containment: 4 roof panels 1530 W x 55.5 thick, underside +2000 mm; 4 end doors 60 x 2055.5 mm", "applied": "Modeled 4 roof panels (IfcPlate) spanning X = 1800..6750, 7350..11200, 12600..13950, 14550..21000 and 4 flush end doors (IfcDoor) with 0 mm clash."},
            {"sheet": "A-602", "note": "Detail 4: ceiling deflector +3024.6 mm minus 460 mm standoff = +2564.6 mm < +2600 mm clear height (no overhead pathway zone)", "applied": "Routed all three services in under-floor plenum where permitted by A-602 Pathway Section Schedule (OVERHEAD OR PLENUM) and F-101 Note 7."},
            {"sheet": "A-602", "note": "CT-1 Telecom cable tray 683 x 127 mm, 300 mm min separation from power (ANSI/TIA-942 7.3.1 Table 2)", "applied": f"Modeled 683x127 mm ladder tray at Z_CL = {TRAY_Z_CL} mm (Z = -212..-85 mm); achieved {round(min_tray_bus_sep, 1)} mm minimum separation from busway on at least one axis (>= 300 mm)."},
            {"sheet": "E-101", "note": "BW-1 Power busway 128 x 147 mm from West entry (0, 12470), max support spacing 1500 mm (NFPA 70 Art. 368)", "applied": f"Modeled 128x147 mm busway at Z_CL = {BUS_Z_CL} mm (Z = -232..-85 mm) with {len(bus_sup_pts)} under-floor supports achieving {round(bus_max_span, 1)} mm max unsupported span (< 1500 mm)."},
            {"sheet": "M-101", "note": "CHW-1 DN100 steel pipe bare OD 114.3 mm, 25.4 mm min insulation (ASHRAE 90.1), ASTM C585 jacket OD 168.3 mm coordinated for clash", "applied": "Modeled circular IfcPipeSegment with coordinated OD = 168.3 mm (R = 84.15 mm) at Z_CL = -490.0 mm (>= 25.85 mm clear above -600 mm slab, >= 173.85 mm below busway, >= 193.85 mm below tray)."},
            {"sheet": "F-101", "note": "94 ceiling pendent sprinklers (2500 mm grid, 7 relocated near NE notch, deflector +3024.6 mm) + 10 in-aisle heads under CAC-BC (Y=7135, deflector +1890 mm); 460 mm standoff + NFPA 13 obstruction rule; no sprinklers below access floor", "applied": "Modeled all 104 heads as IfcFireSuppressionTerminal/SPRINKLER; achieved >= 1975.0 mm clearance below in-aisle deflectors and >= 3109.6 mm below ceiling deflectors (zero obstructions)."},
        ],
    }

    # Canonicalize unit & relationship member ordering + GlobalIds for 100% deterministic output
    for ua in model.by_type("IfcUnitAssignment"):
        ua.Units = tuple(sorted(ua.Units, key=lambda u: (u.is_a(), getattr(u, "UnitType", ""))))
    for r_idx, rel in enumerate(model.by_type("IfcRelationship"), start=1):
        rel.GlobalId = det_guid(f"rel:{rel.is_a()}:{r_idx}")
        if rel.is_a("IfcRelContainedInSpatialStructure") and rel.RelatedElements:
            rel.RelatedElements = tuple(sorted(rel.RelatedElements, key=lambda e: e.id()))
        elif rel.is_a("IfcRelAssignsToGroup") and rel.RelatedObjects:
            rel.RelatedObjects = tuple(sorted(rel.RelatedObjects, key=lambda e: e.id()))

    return model, reconciliation


def main() -> None:
    model, reconciliation = build_model()
    os.makedirs(os.path.dirname(os.path.abspath(OUT_PATH)), exist_ok=True)
    model.write(OUT_PATH)
    with open(RECON_PATH, "w", encoding="utf-8") as fh:
        json.dump(reconciliation, fh, indent=2)


if __name__ == "__main__":
    main()
