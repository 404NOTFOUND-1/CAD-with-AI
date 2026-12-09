"""Parametric Slotted Slider built from specs/slotted_slider.json.

Mates with the left female track shown in drawings/slider_reference.jpg.
Includes a material-saving recessed central channel, central through-window,
and M3 90-degree countersunk mounting holes for attaching accessories.

Coordinate convention:
  - X: centered on plate width ([-plate_width/2, +plate_width/2])
  - Y: centered on plate length ([-plate_length/2, +plate_length/2], +Y = top)
  - Z: bottom back mounting face at Z = 0, T-rail mating face upward (+Z)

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
    os.path.dirname(os.path.dirname(PROJECT_ROOT)), "Skill", "freecad-python-modeling", "scripts"
)
if SKILL_SCRIPTS_DIR not in sys.path:
    sys.path.insert(0, SKILL_SCRIPTS_DIR)

import common_export

common_export.bootstrap_freecad()

import FreeCAD as App
import Part

DEFAULT_SPEC_PATH = os.path.join(PROJECT_ROOT, "specs", "slotted_slider.json")


def load_spec(spec_path: str) -> dict:
    with open(spec_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def validate_params(p: dict) -> None:
    plate_w = float(p["plate_width"])
    plate_l = float(p["plate_length"])
    base_t = float(p["base_thickness"])
    plate_r = float(p.get("plate_corner_radius", 0.0))

    neck_w = float(p["neck_width"])
    neck_h = float(p["neck_height"])
    wing_w = float(p["wing_width"])
    wing_t = float(p["wing_thickness"])

    segmented = bool(p.get("segmented_wings", True))
    top_margin = float(p["rail_top_margin"])
    upper_len = float(p["upper_wing_length"])
    gap_len = float(p["wing_gap_length"])
    lower_len = float(p["lower_wing_length"])
    wing_r = float(p.get("wing_corner_radius", 0.0))

    if not (plate_w > wing_w > neck_w > 0.0):
        raise ValueError(
            f"Expected plate_width > wing_width > neck_width > 0, got {plate_w}, {wing_w}, {neck_w}"
        )
    if base_t <= 0.0 or neck_h <= 0.0 or wing_t <= 0.0:
        raise ValueError("Thicknesses and heights (base_thickness, neck_height, wing_thickness) must be > 0.")
    if plate_r < 0.0 or plate_r * 2.0 >= min(plate_w, plate_l):
        raise ValueError(f"Invalid plate_corner_radius={plate_r} for {plate_w} x {plate_l} plate.")

    overhang = (wing_w - neck_w) / 2.0
    if wing_r < 0.0:
        raise ValueError("wing_corner_radius must be >= 0.")
    if segmented and wing_r > 0.0 and wing_r >= overhang - 0.05:
        raise ValueError(
            f"wing_corner_radius ({wing_r}) must be < wing overhang - 0.05 ({overhang - 0.05:.3f})."
        )
    if segmented:
        if upper_len <= 2.0 * wing_r or lower_len <= 2.0 * wing_r or gap_len <= 0.0:
            raise ValueError("Segmented wing and gap lengths must be positive and exceed 2 * wing_corner_radius.")

    total_rail_len = upper_len + gap_len + lower_len
    if top_margin < 0.0 or top_margin + total_rail_len >= plate_l:
        raise ValueError(
            f"Rail span (top_margin + total_rail_len = {top_margin + total_rail_len}) must fit inside plate_length ({plate_l})."
        )

    y_t = 0.5 * plate_l - top_margin
    y_b = y_t - total_rail_len

    hollow = p.get("hollow", {})
    hollow_on = bool(hollow.get("enabled", False))
    win_on = False
    win_w = 0.0
    win_l = 0.0
    pocket_w = neck_w
    y_p_min = y_b
    y_p_max = y_t

    if hollow_on:
        wall = float(hollow["pocket_wall_thickness"])
        pocket_r = float(hollow.get("pocket_corner_radius", 0.0))
        if wall < 1.5:
            raise ValueError(f"hollow.pocket_wall_thickness ({wall}) must be >= 1.5 mm.")
        pocket_w = neck_w - 2.0 * wall
        pocket_l = total_rail_len - 2.0 * wall
        y_p_min = y_b + wall
        y_p_max = y_t - wall
        if pocket_r < 0.0 or pocket_w <= 2.0 * pocket_r or pocket_l <= 2.0 * pocket_r:
            raise ValueError(
                f"Pocket dimensions ({pocket_w} x {pocket_l}) must exceed 2 * pocket_corner_radius ({2.0 * pocket_r})."
            )

        win_on = bool(hollow.get("through_window_enabled", False))
        if win_on:
            win_w = float(hollow["through_window_width"])
            win_l = float(hollow["through_window_length"])
            win_r = float(hollow.get("through_window_corner_radius", 0.0))
            if not (0.0 < win_w <= pocket_w - 0.2):
                raise ValueError(
                    f"through_window_width ({win_w}) must satisfy 0 < win_w <= pocket_w - 0.2 ({pocket_w - 0.2:.2f})."
                )
            if win_r < 0.0 or win_w <= 2.0 * win_r or win_l <= 2.0 * win_r:
                raise ValueError("Through-window dimensions must exceed 2 * through_window_corner_radius.")
            if win_l >= pocket_l - 2.0:
                raise ValueError(f"through_window_length ({win_l}) must be < pocket_l - 2.0 ({pocket_l - 2.0:.2f}).")

    m3 = p.get("m3_countersunk_holes", {})
    if bool(m3.get("enabled", False)):
        hole_d = float(m3["hole_diameter"])
        cs_d = float(m3["countersink_diameter"])
        cs_angle = float(m3.get("countersink_angle_deg", 90.0))
        if not (cs_d > hole_d > 0.0) or cs_angle <= 0.0 or cs_angle >= 180.0:
            raise ValueError("Invalid M3 countersunk hole diameters or angle.")
        cs_depth = (cs_d - hole_d) / (2.0 * math.tan(math.radians(cs_angle / 2.0)))
        if cs_depth >= base_t - 0.5:
            raise ValueError(
                f"Countersink depth ({cs_depth:.2f}) must be < base_thickness - 0.5 ({base_t - 0.5:.2f})."
            )

        cs_r = cs_d / 2.0
        for pos in m3.get("positions_xy", []):
            hx, hy = float(pos[0]), float(pos[1])
            if hollow_on:
                if abs(hx) + cs_r > 0.5 * pocket_w - 1.0:
                    raise ValueError(f"M3 hole at ({hx}, {hy}) too close to pocket side walls.")
                if hy < y_p_min + cs_r + 1.0 or hy > y_p_max - cs_r - 1.0:
                    raise ValueError(f"M3 hole at ({hx}, {hy}) too close to pocket end walls.")
                if win_on and abs(hx) < 0.5 * win_w + cs_r:
                    if abs(hy) - cs_r < 0.5 * win_l + 2.0:
                        raise ValueError(f"M3 hole at ({hx}, {hy}) interferes with central through-window.")
            else:
                if abs(hx) + cs_r > 0.5 * plate_w - 2.0 or abs(hy) + cs_r > 0.5 * plate_l - 2.0:
                    raise ValueError(f"M3 hole at ({hx}, {hy}) too close to outer plate edge.")


def _arc_pt(cx: float, cy: float, r: float, angle_rad: float, z: float) -> App.Vector:
    return App.Vector(cx + r * math.cos(angle_rad), cy + r * math.sin(angle_rad), z)


def _quarter_arc(cx: float, cy: float, r: float, a0: float, a1: float, z: float) -> Part.Edge:
    p0 = _arc_pt(cx, cy, r, a0, z)
    pm = _arc_pt(cx, cy, r, 0.5 * (a0 + a1), z)
    p1 = _arc_pt(cx, cy, r, a1, z)
    return Part.Arc(p0, pm, p1).toShape()


def build_rounded_rect_face(
    x_min: float, x_max: float, y_min: float, y_max: float, radius: float, z: float
) -> Part.Face:
    """Build a CCW closed rounded-rectangle Part.Face on plane Z=z."""
    if radius <= 1e-6:
        pts = [
            App.Vector(x_min, y_min, z),
            App.Vector(x_max, y_min, z),
            App.Vector(x_max, y_max, z),
            App.Vector(x_min, y_max, z),
        ]
        edges = [Part.LineSegment(pts[i], pts[(i + 1) % 4]).toShape() for i in range(4)]
        return Part.Face(Part.Wire(edges))

    r = radius
    edges = [
        Part.LineSegment(App.Vector(x_min + r, y_min, z), App.Vector(x_max - r, y_min, z)).toShape(),
        _quarter_arc(x_max - r, y_min + r, r, -0.5 * math.pi, 0.0, z),
        Part.LineSegment(App.Vector(x_max, y_min + r, z), App.Vector(x_max, y_max - r, z)).toShape(),
        _quarter_arc(x_max - r, y_max - r, r, 0.0, 0.5 * math.pi, z),
        Part.LineSegment(App.Vector(x_max - r, y_max, z), App.Vector(x_min + r, y_max, z)).toShape(),
        _quarter_arc(x_min + r, y_max - r, r, 0.5 * math.pi, math.pi, z),
        Part.LineSegment(App.Vector(x_min, y_max - r, z), App.Vector(x_min, y_min + r, z)).toShape(),
        _quarter_arc(x_min + r, y_min + r, r, math.pi, 1.5 * math.pi, z),
    ]
    return Part.Face(Part.Wire(edges))


def build_segmented_flange_face(
    hw: float,
    hn: float,
    y_t: float,
    y_u: float,
    y_l: float,
    y_b: float,
    r: float,
    z: float,
) -> Part.Face:
    """Build the 20-edge (or 12-edge if r==0) CCW closed flange face on plane Z=z."""
    if r <= 1e-6:
        pts = [
            App.Vector(hw, y_t, z),
            App.Vector(-hw, y_t, z),
            App.Vector(-hw, y_u, z),
            App.Vector(-hn, y_u, z),
            App.Vector(-hn, y_l, z),
            App.Vector(-hw, y_l, z),
            App.Vector(-hw, y_b, z),
            App.Vector(hw, y_b, z),
            App.Vector(hw, y_l, z),
            App.Vector(hn, y_l, z),
            App.Vector(hn, y_u, z),
            App.Vector(hw, y_u, z),
        ]
        n = len(pts)
        edges = [Part.LineSegment(pts[i], pts[(i + 1) % n]).toShape() for i in range(n)]
        return Part.Face(Part.Wire(edges))

    edges = [
        Part.LineSegment(App.Vector(hw - r, y_t, z), App.Vector(-hw + r, y_t, z)).toShape(),
        _quarter_arc(-hw + r, y_t - r, r, 0.5 * math.pi, math.pi, z),
        Part.LineSegment(App.Vector(-hw, y_t - r, z), App.Vector(-hw, y_u + r, z)).toShape(),
        _quarter_arc(-hw + r, y_u + r, r, math.pi, 1.5 * math.pi, z),
        Part.LineSegment(App.Vector(-hw + r, y_u, z), App.Vector(-hn, y_u, z)).toShape(),
        Part.LineSegment(App.Vector(-hn, y_u, z), App.Vector(-hn, y_l, z)).toShape(),
        Part.LineSegment(App.Vector(-hn, y_l, z), App.Vector(-hw + r, y_l, z)).toShape(),
        _quarter_arc(-hw + r, y_l - r, r, 0.5 * math.pi, math.pi, z),
        Part.LineSegment(App.Vector(-hw, y_l - r, z), App.Vector(-hw, y_b + r, z)).toShape(),
        _quarter_arc(-hw + r, y_b + r, r, math.pi, 1.5 * math.pi, z),
        Part.LineSegment(App.Vector(-hw + r, y_b, z), App.Vector(hw - r, y_b, z)).toShape(),
        _quarter_arc(hw - r, y_b + r, r, 1.5 * math.pi, 2.0 * math.pi, z),
        Part.LineSegment(App.Vector(hw, y_b + r, z), App.Vector(hw, y_l - r, z)).toShape(),
        _quarter_arc(hw - r, y_l - r, r, 0.0, 0.5 * math.pi, z),
        Part.LineSegment(App.Vector(hw - r, y_l, z), App.Vector(hn, y_l, z)).toShape(),
        Part.LineSegment(App.Vector(hn, y_l, z), App.Vector(hn, y_u, z)).toShape(),
        Part.LineSegment(App.Vector(hn, y_u, z), App.Vector(hw - r, y_u, z)).toShape(),
        _quarter_arc(hw - r, y_u + r, r, -0.5 * math.pi, 0.0, z),
        Part.LineSegment(App.Vector(hw, y_u + r, z), App.Vector(hw, y_t - r, z)).toShape(),
        _quarter_arc(hw - r, y_t - r, r, 0.0, 0.5 * math.pi, z),
    ]
    return Part.Face(Part.Wire(edges))


def build_stadium_slot_y(
    cx: float, cy: float, width: float, length: float, z_min: float, height: float
) -> Part.Shape:
    """Build a vertical stadium-shaped cutter oriented along Y."""
    r = width / 2.0
    half_straight = max(0.0, 0.5 * length - r)
    if half_straight <= 1e-6:
        return Part.makeCylinder(r, height, App.Vector(cx, cy, z_min), App.Vector(0.0, 0.0, 1.0))

    y_top = cy + half_straight
    y_bot = cy - half_straight
    edges = [
        Part.LineSegment(App.Vector(cx + r, y_bot, z_min), App.Vector(cx + r, y_top, z_min)).toShape(),
        Part.Arc(
            App.Vector(cx + r, y_top, z_min),
            App.Vector(cx, y_top + r, z_min),
            App.Vector(cx - r, y_top, z_min),
        ).toShape(),
        Part.LineSegment(App.Vector(cx - r, y_top, z_min), App.Vector(cx - r, y_bot, z_min)).toShape(),
        Part.Arc(
            App.Vector(cx - r, y_bot, z_min),
            App.Vector(cx, y_bot - r, z_min),
            App.Vector(cx + r, y_bot, z_min),
        ).toShape(),
    ]
    face = Part.Face(Part.Wire(edges))
    return face.extrude(App.Vector(0.0, 0.0, height))


def build_slotted_slider(spec: dict) -> Part.Shape:
    p = spec["parameters"]
    validate_params(p)

    plate_w = float(p["plate_width"])
    plate_l = float(p["plate_length"])
    base_t = float(p["base_thickness"])
    plate_r = float(p.get("plate_corner_radius", 1.5))

    neck_w = float(p["neck_width"])
    neck_h = float(p["neck_height"])
    wing_w = float(p["wing_width"])
    wing_t = float(p["wing_thickness"])

    segmented = bool(p.get("segmented_wings", True))
    top_margin = float(p["rail_top_margin"])
    upper_len = float(p["upper_wing_length"])
    gap_len = float(p["wing_gap_length"])
    lower_len = float(p["lower_wing_length"])
    wing_r = float(p.get("wing_corner_radius", 2.0))

    hw = wing_w / 2.0
    hn = neck_w / 2.0

    y_t = 0.5 * plate_l - top_margin
    y_u = y_t - upper_len
    y_l = y_u - gap_len
    y_b = y_l - lower_len
    total_rail_len = y_t - y_b

    # 1. Base plate (Z in [0, base_t])
    base_face = build_rounded_rect_face(
        -0.5 * plate_w, 0.5 * plate_w, -0.5 * plate_l, 0.5 * plate_l, plate_r, 0.0
    )
    base_solid = base_face.extrude(App.Vector(0.0, 0.0, base_t))

    # 2. T-rail neck with slight Z overlap into base plate and top flange to prevent coplanar boolean issues
    overlap_bot = min(0.5, base_t * 0.4)
    overlap_top = min(0.3, wing_t * 0.4)
    neck_solid = Part.makeBox(
        neck_w,
        total_rail_len,
        neck_h + overlap_bot + overlap_top,
        App.Vector(-hn, y_b, base_t - overlap_bot),
    )

    # 3. Top locking flange (Z in [base_t + neck_h, base_t + neck_h + wing_t])
    z_flange = base_t + neck_h
    if segmented:
        flange_face = build_segmented_flange_face(hw, hn, y_t, y_u, y_l, y_b, wing_r, z_flange)
    else:
        flange_face = build_rounded_rect_face(-hw, hw, y_b, y_t, wing_r, z_flange)
    flange_solid = flange_face.extrude(App.Vector(0.0, 0.0, wing_t))

    solid = base_solid.fuse(neck_solid).fuse(flange_solid).removeSplitter()

    # 4a. Material-saving recessed central pocket along T-rail spine (Z from base_t upward)
    hollow = p.get("hollow", {})
    if bool(hollow.get("enabled", False)):
        wall = float(hollow["pocket_wall_thickness"])
        pocket_w = neck_w - 2.0 * wall
        pocket_r = float(hollow.get("pocket_corner_radius", 2.0))
        pocket_face = build_rounded_rect_face(
            -0.5 * pocket_w, 0.5 * pocket_w, y_b + wall, y_t - wall, pocket_r, base_t
        )
        pocket_cutter = pocket_face.extrude(App.Vector(0.0, 0.0, neck_h + wing_t + 2.0))
        solid = solid.cut(pocket_cutter).removeSplitter()

        # 4b. Central through-window between mounting pads
        if bool(hollow.get("through_window_enabled", False)):
            win_w = float(hollow["through_window_width"])
            win_l = float(hollow["through_window_length"])
            win_r = float(hollow.get("through_window_corner_radius", 3.0))
            win_face = build_rounded_rect_face(
                -0.5 * win_w, 0.5 * win_w, -0.5 * win_l, 0.5 * win_l, win_r, -2.0
            )
            win_cutter = win_face.extrude(App.Vector(0.0, 0.0, base_t + 4.0))
            solid = solid.cut(win_cutter).removeSplitter()

    # 4c. M3 countersunk mounting holes (countersink opens toward +Z inside the recessed channel)
    m3 = p.get("m3_countersunk_holes", {})
    if bool(m3.get("enabled", False)):
        hole_d = float(m3["hole_diameter"])
        cs_d = float(m3["countersink_diameter"])
        cs_angle = float(m3.get("countersink_angle_deg", 90.0))
        cs_depth = (cs_d - hole_d) / (2.0 * math.tan(math.radians(cs_angle / 2.0)))

        m3_cutters = []
        for pos in m3.get("positions_xy", []):
            hx, hy = float(pos[0]), float(pos[1])
            m3_cutters.append(
                Part.makeCylinder(
                    hole_d / 2.0,
                    base_t + 2.0,
                    App.Vector(hx, hy, -1.0),
                    App.Vector(0.0, 0.0, 1.0),
                )
            )
            m3_cutters.append(
                Part.makeCone(
                    cs_d / 2.0,
                    hole_d / 2.0,
                    cs_depth,
                    App.Vector(hx, hy, base_t),
                    App.Vector(0.0, 0.0, -1.0),
                )
            )
            m3_cutters.append(
                Part.makeCylinder(
                    cs_d / 2.0,
                    1.5,
                    App.Vector(hx, hy, base_t),
                    App.Vector(0.0, 0.0, 1.0),
                )
            )
        if m3_cutters:
            solid = solid.cut(Part.makeCompound(m3_cutters)).removeSplitter()

    # 4d. Optional vertical mounting screw slots
    if bool(p.get("include_screw_slots", False)):
        slot_w = float(p["slot_width"])
        slot_l = float(p["slot_length"])
        total_h = base_t + neck_h + wing_t
        margin_z = 2.0
        cutters = []
        for dist_from_top in p.get("slot_centers_from_top", []):
            cy = 0.5 * plate_l - float(dist_from_top)
            cutters.append(
                build_stadium_slot_y(0.0, cy, slot_w, slot_l, -margin_z, total_h + 2.0 * margin_z)
            )
        if cutters:
            solid = solid.cut(Part.makeCompound(cutters)).removeSplitter()

    return solid


def main() -> None:
    parser = argparse.ArgumentParser(description="Build SlottedSlider from JSON spec.")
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
    doc = App.activeDocument() or App.newDocument("SlottedSliderDoc")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)
    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui

        Gui.updateGui()

    shape = build_slotted_slider(spec)
    part_obj = doc.addObject("Part::Feature", "SlottedSlider")
    part_obj.Shape = shape

    try:
        Part.setStaticValue("write.surfacecurve.mode", 1)
    except Exception:
        pass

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
