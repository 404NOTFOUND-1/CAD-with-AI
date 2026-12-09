"""Parametric Slotted Boss Bracket built from specs/slotted_boss_bracket.json.

Default dimensions (mm): plate thickness 15, boss +20 (total H=35), bounding box 130 x 85 x 35.
Exports .step, .stl, and GUI-ready .FCStd into --out-dir.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
SKILL_SCRIPTS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(PROJECT_ROOT)),
    "Skill", "freecad-python-modeling", "scripts",
)
if SKILL_SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS_DIR)

import common_export

common_export.bootstrap_freecad()

import FreeCAD as App
import Part

DEFAULT_SPEC_PATH = os.path.join(PROJECT_ROOT, "specs", "slotted_boss_bracket.json")


def load_spec(spec_path: str) -> dict:
    with open(spec_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _arc_midpoint(cx: float, cy: float, radius: float, a_start: float, a_end: float) -> App.Vector:
    a_mid = 0.5 * (a_start + a_end)
    return App.Vector(cx + radius * math.cos(a_mid), cy + radius * math.sin(a_mid), 0.0)


def build_outer_plate_face(p: dict) -> Part.Face:
    """Build the 7-segment G1-continuous outer profile on XY (Z=0)."""
    o1x, o1y = map(float, p["main_center"])
    r1 = float(p["main_outer_radius"])

    o4x, o4y = map(float, p["top_left_center"])
    r4 = float(p["top_left_outer_radius"])

    o3x, o3y = map(float, p["slot_right_center"])
    r3 = float(p["right_outer_radius"])

    r_fillet = float(p["concave_fillet_radius"])

    # 1. Left external common tangent between O1(r1) and O4(r4)
    vx, vy = o4x - o1x, o4y - o1y
    dist = math.hypot(vx, vy)
    ux, uy = vx / dist, vy / dist
    nlx, nly = -uy, ux  # left normal relative to O1 -> O4
    cos_t = (r1 - r4) / dist
    sin_t = math.sqrt(max(0.0, 1.0 - cos_t * cos_t))
    nx = cos_t * ux + sin_t * nlx
    ny = cos_t * uy + sin_t * nly

    p_tan1 = App.Vector(o1x + r1 * nx, o1y + r1 * ny, 0.0)
    p_tan4 = App.Vector(o4x + r4 * nx, o4y + r4 * ny, 0.0)

    # 2. Concave R50 fillet center: tangent to horizontal line y = o3y - r3 and externally tangent to O1(r1)
    y_bot_edge = o3y - r3
    yc = y_bot_edge - r_fillet
    dx_c = math.sqrt((r1 + r_fillet) ** 2 - (yc - o1y) ** 2)
    xc = o1x + dx_c

    p_fr = App.Vector(xc, y_bot_edge, 0.0)
    ratio = r1 / (r1 + r_fillet)
    p_fl = App.Vector(o1x + (xc - o1x) * ratio, o1y + (yc - o1y) * ratio, 0.0)

    # Key horizontal/extremal points
    p_top_left = App.Vector(o4x, o4y + r4, 0.0)
    p_top_right = App.Vector(o3x, o3y + r3, 0.0)
    p_right_tip = App.Vector(o3x + r3, o3y, 0.0)
    p_bot_right = App.Vector(o3x, y_bot_edge, 0.0)

    # Arc 1: O4 from p_tan4 clockwise to p_top_left
    a4_start = math.atan2(ny, nx)
    a4_end = math.pi / 2.0
    if a4_end >= a4_start:
        a4_end -= 2.0 * math.pi
    mid_arc4 = _arc_midpoint(o4x, o4y, r4, a4_start, a4_end)

    # Arc 5: Concave C50 from p_fr (pi/2) CCW to p_fl
    af_start = math.pi / 2.0
    af_end = math.atan2(p_fl.y - yc, p_fl.x - xc)
    if af_end <= af_start:
        af_end += 2.0 * math.pi
    mid_arc_fillet = _arc_midpoint(xc, yc, r_fillet, af_start, af_end)

    # Arc 6: O1 from p_fl clockwise around bottom/left to p_tan1
    a1_start = math.atan2(p_fl.y - o1y, p_fl.x - o1x)
    a1_end = math.atan2(ny, nx)
    while a1_end >= a1_start:
        a1_end -= 2.0 * math.pi
    mid_arc1 = _arc_midpoint(o1x, o1y, r1, a1_start, a1_end)

    edges = [
        Part.Arc(p_tan4, mid_arc4, p_top_left).toShape(),
        Part.LineSegment(p_top_left, p_top_right).toShape(),
        Part.Arc(p_top_right, p_right_tip, p_bot_right).toShape(),
        Part.LineSegment(p_bot_right, p_fr).toShape(),
        Part.Arc(p_fr, mid_arc_fillet, p_fl).toShape(),
        Part.Arc(p_fl, mid_arc1, p_tan1).toShape(),
        Part.LineSegment(p_tan1, p_tan4).toShape(),
    ]
    wire = Part.Wire(edges)
    return Part.Face(wire)


def build_stadium_slot_solid(
    x_left: float, y_left: float, x_right: float, y_right: float, width: float, z_min: float, height: float
) -> Part.Shape:
    """Build a stadium-shaped cutting solid along the X axis."""
    r = width / 2.0
    p1 = App.Vector(x_left, y_left + r, z_min)
    p2 = App.Vector(x_right, y_right + r, z_min)
    p_right_mid = App.Vector(x_right + r, y_right, z_min)
    p3 = App.Vector(x_right, y_right - r, z_min)
    p4 = App.Vector(x_left, y_left - r, z_min)
    p_left_mid = App.Vector(x_left - r, y_left, z_min)

    edges = [
        Part.LineSegment(p1, p2).toShape(),
        Part.Arc(p2, p_right_mid, p3).toShape(),
        Part.LineSegment(p3, p4).toShape(),
        Part.Arc(p4, p_left_mid, p1).toShape(),
    ]
    face = Part.Face(Part.Wire(edges))
    return face.extrude(App.Vector(0.0, 0.0, height))


def build_slotted_boss_bracket(spec: dict) -> Part.Shape:
    p = spec["parameters"]
    t_plate = float(p["plate_thickness"])
    h_boss = float(p["boss_height_above_plate"])
    total_h = t_plate + h_boss

    o1x, o1y = map(float, p["main_center"])
    r_boss = float(p["boss_diameter"]) / 2.0
    r_main_hole = float(p["main_hole_diameter"]) / 2.0

    o4x, o4y = map(float, p["top_left_center"])
    r_tl_hole = float(p["top_left_hole_diameter"]) / 2.0

    o2x, o2y = map(float, p["slot_left_center"])
    o3x, o3y = map(float, p["slot_right_center"])
    slot_w = float(p["slot_width"])

    # 1. Base plate + raised cylindrical boss (overlap 2 mm inside plate to avoid coplanar fuse)
    plate_solid = build_outer_plate_face(p).extrude(App.Vector(0.0, 0.0, t_plate))
    boss_overlap = 2.0
    boss_cyl = Part.makeCylinder(
        r_boss,
        h_boss + boss_overlap,
        App.Vector(o1x, o1y, t_plate - boss_overlap),
        App.Vector(0.0, 0.0, 1.0),
    )
    solid = plate_solid.fuse(boss_cyl).removeSplitter()

    # 2. Through-hole and slot cuts (extended 2 mm beyond top/bottom faces)
    margin = 2.0
    main_bore = Part.makeCylinder(
        r_main_hole,
        total_h + 2.0 * margin,
        App.Vector(o1x, o1y, -margin),
        App.Vector(0.0, 0.0, 1.0),
    )
    tl_hole = Part.makeCylinder(
        r_tl_hole,
        t_plate + 2.0 * margin,
        App.Vector(o4x, o4y, -margin),
        App.Vector(0.0, 0.0, 1.0),
    )
    slot_cut = build_stadium_slot_solid(
        o2x, o2y, o3x, o3y, slot_w, -margin, t_plate + 2.0 * margin
    )

    cutters = Part.makeCompound([main_bore, tl_hole, slot_cut])
    return solid.cut(cutters)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build SlottedBossBracket from JSON spec.")
    parser.add_argument("--spec", default=DEFAULT_SPEC_PATH, help="Path to JSON spec file.")
    parser.add_argument(
        "--out-dir",
        default=os.path.join(PROJECT_ROOT, "output"),
        help="Directory for exported .step, .stl, and .FCStd files.",
    )
    args = parser.parse_args()

    spec = load_spec(args.spec)
    export_cfg = spec.get("export", {})

    common_export.init_hidden_gui()
    doc = App.activeDocument() or App.newDocument("SlottedBossBracketDoc")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)
    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui
        Gui.updateGui()

    shape = build_slotted_boss_bracket(spec)
    part_obj = doc.addObject("Part::Feature", "SlottedBossBracket")
    part_obj.Shape = shape

    common_export.export_deliverables(
        doc=doc,
        target_obj=part_obj,
        out_dir=args.out_dir,
        basename=spec["part_name"],
        linear_deflection=float(export_cfg.get("stl_linear_deflection", 0.05)),
        angular_deflection=float(export_cfg.get("stl_angular_deflection", 0.1)),
        save_fcstd=bool(export_cfg.get("fcstd", True)),
    )


if __name__ == "__main__":
    main()
