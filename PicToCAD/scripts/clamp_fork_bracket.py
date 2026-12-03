"""Parametric clamp-fork bracket built from PicToCAD specs/clamp_fork_bracket.json.

Default dimensions (mm): A=52, B=70, C=80, D=62.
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
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import common_export

common_export.bootstrap_freecad()

import FreeCAD as App
import Part

DEFAULT_SPEC_PATH = os.path.join(PROJECT_ROOT, "specs", "clamp_fork_bracket.json")


def load_spec(spec_path: str) -> dict:
    with open(spec_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def build_right_fork_solid(r_main: float, b_dist: float, r_tip: float, z_min: float, fork_h: float) -> Part.Shape:
    """Build the solid XY tangent hull extruded along +Z before U-slot and bore cuts."""
    cos_a = (r_main - r_tip) / b_dist
    sin_a = math.sqrt(max(0.0, 1.0 - cos_a * cos_a))

    t1_top = App.Vector(r_main * cos_a, r_main * sin_a, z_min)
    t1_bot = App.Vector(r_main * cos_a, -r_main * sin_a, z_min)
    t2_top = App.Vector(b_dist + r_tip * cos_a, r_tip * sin_a, z_min)
    t2_bot = App.Vector(b_dist + r_tip * cos_a, -r_tip * sin_a, z_min)

    left_mid = App.Vector(-r_main, 0.0, z_min)
    right_mid = App.Vector(b_dist + r_tip, 0.0, z_min)

    edges = [
        Part.Arc(t1_top, left_mid, t1_bot).toShape(),
        Part.LineSegment(t1_bot, t2_bot).toShape(),
        Part.Arc(t2_bot, right_mid, t2_top).toShape(),
        Part.LineSegment(t2_top, t1_top).toShape(),
    ]
    wire = Part.Wire(edges)
    face = Part.Face(wire)
    return face.extrude(App.Vector(0.0, 0.0, fork_h))


def build_left_lug_solid(r_main: float, d_dist: float, lug_r: float, z_center: float, width_y: float) -> Part.Shape:
    """Build the left clamping lug in XZ extruded symmetrically along Y."""
    y_start = -width_y / 2.0
    x_right = -(r_main - 6.0)  # extend safely inside outer cylinder wall before bore cut

    p_top_right = App.Vector(x_right, y_start, z_center + lug_r)
    p_top_tan = App.Vector(-d_dist, y_start, z_center + lug_r)
    p_tip = App.Vector(-d_dist - lug_r, y_start, z_center)
    p_bot_tan = App.Vector(-d_dist, y_start, z_center - lug_r)
    p_bot_right = App.Vector(x_right, y_start, z_center - lug_r)

    edges = [
        Part.LineSegment(p_top_right, p_top_tan).toShape(),
        Part.Arc(p_top_tan, p_tip, p_bot_tan).toShape(),
        Part.LineSegment(p_bot_tan, p_bot_right).toShape(),
        Part.LineSegment(p_bot_right, p_top_right).toShape(),
    ]
    wire = Part.Wire(edges)
    face = Part.Face(wire)
    return face.extrude(App.Vector(0.0, width_y, 0.0))


def build_top_rib_solid(
    r_main: float,
    z_top_rib: float,
    x_span: float,
    z_fork_top: float,
    thickness_y: float,
) -> Part.Shape:
    """Build the triangular top rib between the cylinder wall and upper fork plate."""
    y_start = -thickness_y / 2.0
    x_outer = r_main
    x_end = r_main + x_span
    slope = (z_top_rib - z_fork_top) / (x_outer - x_end)  # negative slope

    # Extend 2 mm inward past r_main so curved cylinder wall is cleanly penetrated across Y=[-3, 3]
    x_in = r_main - 2.0
    z_in = z_top_rib + slope * (x_in - x_outer)
    z_bot = z_fork_top - 2.0

    pts = [
        App.Vector(x_in, y_start, z_bot),
        App.Vector(x_end, y_start, z_bot),
        App.Vector(x_end, y_start, z_fork_top),
        App.Vector(x_in, y_start, z_in),
        App.Vector(x_in, y_start, z_bot),
    ]
    face = Part.Face(Part.makePolygon(pts))
    return face.extrude(App.Vector(0.0, thickness_y, 0.0))


def build_clamp_fork_bracket(spec: dict) -> Part.Shape:
    p = spec["parameters"]
    a_od = float(p["A"])
    b_dist = float(p["B"])
    c_height = float(p["C"])
    d_dist = float(p["D"])

    base = spec["base_geometry"]
    r_in = float(base["inner_diameter"]) / 2.0
    r_out = a_od / 2.0
    slot_w = float(base["split_slot_width"])

    left_feat = next(f for f in spec["features"] if f["id"] == "left_clamping_lug")
    right_feat = next(f for f in spec["features"] if f["id"] == "right_fork_arm")
    rib_feat = next(f for f in spec["features"] if f["id"] == "top_rib")

    # 1. Additive solid bodies (prior to bore & slot subtractions)
    outer_cyl = Part.makeCylinder(r_out, c_height, App.Vector(0.0, 0.0, 0.0), App.Vector(0.0, 0.0, 1.0))

    fork_h = float(right_feat["total_height_z"])
    fork_z_min = (c_height - fork_h) / 2.0
    fork_z_max = fork_z_min + fork_h
    fork_r_tip = float(right_feat["outer_radius"])
    fork_arm = build_right_fork_solid(r_out, b_dist, fork_r_tip, fork_z_min, fork_h)

    lug_r = float(left_feat["outer_radius"])
    lug_z_center = c_height - float(left_feat["center_z_from_top"])
    lug_width = float(left_feat["total_width_y"])
    left_lug = build_left_lug_solid(r_out, d_dist, lug_r, lug_z_center, lug_width)

    rib_z_top = c_height - float(rib_feat["top_offset_from_cylinder_top"])
    rib_span = float(rib_feat["horizontal_span_from_cylinder_od"])
    rib_thick = float(rib_feat["thickness_y"])
    top_rib = build_top_rib_solid(r_out, rib_z_top, rib_span, fork_z_max, rib_thick)

    solid = outer_cyl.multiFuse([fork_arm, left_lug, top_rib]).removeSplitter()

    # 2. Subtractive cuts (extended slightly beyond boundaries to prevent coplanar degeneracy)
    margin = 2.0

    # Central bore (Ø50 through full height)
    bore_cut = Part.makeCylinder(
        r_in, c_height + 2.0 * margin, App.Vector(0.0, 0.0, -margin), App.Vector(0.0, 0.0, 1.0)
    )

    # Left split slot (width 3 mm along -X from axis through leftmost tip)
    x_slot_min = -(d_dist + lug_r + margin)
    split_cut = Part.makeBox(
        abs(x_slot_min),
        slot_w,
        c_height + 2.0 * margin,
        App.Vector(x_slot_min, -slot_w / 2.0, -margin),
    )

    # Left lug horizontal through hole (Ø15 along Y)
    lug_hole_r = float(left_feat["hole_diameter"]) / 2.0
    lug_hole_cut = Part.makeCylinder(
        lug_hole_r,
        lug_width + 2.0 * margin,
        App.Vector(-d_dist, -(lug_width / 2.0 + margin), lug_z_center),
        App.Vector(0.0, 1.0, 0.0),
    )

    # Right fork horizontal U-slot (height 20 mm, depth 45 mm from rightmost tip)
    u_slot_h = float(right_feat["slot_height_z"])
    u_slot_depth = float(right_feat["slot_depth_from_right_tip"])
    x_right_tip = b_dist + fork_r_tip
    x_u_start = x_right_tip - u_slot_depth
    u_slot_cut = Part.makeBox(
        u_slot_depth + margin,
        2.0 * r_out + 2.0 * margin,
        u_slot_h,
        App.Vector(x_u_start, -(r_out + margin), (c_height - u_slot_h) / 2.0),
    )

    # Right fork vertical through hole (Ø15 along Z)
    fork_hole_r = float(right_feat["hole_diameter"]) / 2.0
    fork_hole_cut = Part.makeCylinder(
        fork_hole_r,
        fork_h + 2.0 * margin,
        App.Vector(b_dist, 0.0, fork_z_min - margin),
        App.Vector(0.0, 0.0, 1.0),
    )

    cutters = Part.makeCompound([bore_cut, split_cut, lug_hole_cut, u_slot_cut, fork_hole_cut])
    return solid.cut(cutters)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build clamp-fork bracket from PicToCAD spec.")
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
    doc = App.activeDocument() or App.newDocument("ClampForkBracketDoc")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)
    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui
        Gui.updateGui()

    shape = build_clamp_fork_bracket(spec)
    part_obj = doc.addObject("Part::Feature", "ClampForkBracket")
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
