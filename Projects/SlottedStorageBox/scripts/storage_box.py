"""Parametric Storage Box body built from specs/storage_box.json.

Mates coaxially with specs/slotted_slider.json via two M3 countersunk screws
(60.0 mm vertical pitch) and includes two vertically arranged, support-free
left-side exterior hooks.

Coordinate convention:
  - X: centered on box body ([-outer_width/2, +outer_width/2]; left = -X)
  - Y: front exterior face at Y = 0, back wall exterior at Y = outer_depth
  - Z: bottom exterior face at Z = 0, upward (+Z)

Exports storage_box.step, storage_box.stl, and assembly-view storage_box.FCStd.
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
for path in (SKILL_SCRIPTS_DIR, SCRIPT_DIR):
    if path not in sys.path:
        sys.path.insert(0, path)

import common_export
import slotted_slider

common_export.bootstrap_freecad()

import FreeCAD as App
import MeshPart
import Part

DEFAULT_SPEC_PATH = os.path.join(PROJECT_ROOT, "specs", "storage_box.json")


def load_spec(spec_path: str) -> dict:
    with open(spec_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _resolve_path(path_str: str) -> str:
    if os.path.isabs(path_str):
        return path_str
    return os.path.normpath(os.path.join(PROJECT_ROOT, path_str))


def _arc_pt_xy(cx: float, cy: float, r: float, angle_rad: float, z: float) -> App.Vector:
    return App.Vector(cx + r * math.cos(angle_rad), cy + r * math.sin(angle_rad), z)


def _quarter_arc_xy(cx: float, cy: float, r: float, a0: float, a1: float, z: float) -> Part.Edge:
    return Part.Arc(
        _arc_pt_xy(cx, cy, r, a0, z),
        _arc_pt_xy(cx, cy, r, 0.5 * (a0 + a1), z),
        _arc_pt_xy(cx, cy, r, a1, z),
    ).toShape()


def _arc_xz(cx: float, cz: float, r: float, a0: float, a1: float, y: float) -> Part.Edge:
    def pt(a: float) -> App.Vector:
        return App.Vector(cx + r * math.cos(a), y, cz + r * math.sin(a))

    return Part.Arc(pt(a0), pt(0.5 * (a0 + a1)), pt(a1)).toShape()


def _hook_wall_foot_z(hook_cfg: dict, z0: float) -> float:
    """Return Z where the 45-degree gusset meets the left exterior wall X = -W/2."""
    reach = float(hook_cfg["reach_x"])
    r_heel = float(hook_cfg["outer_heel_radius"])
    s2 = math.sqrt(2.0) / 2.0
    dx_tan = reach - r_heel + r_heel * s2
    z_tan = z0 + 3.0 - r_heel * s2
    return z_tan - dx_tan


def _hook_top_z(hook_cfg: dict, z0: float) -> float:
    tip_r = float(hook_cfg["tip_thickness"]) / 2.0
    return z0 + float(hook_cfg["tip_center_z_offset"]) + tip_r


def validate_params(p: dict, slider_spec: dict) -> None:
    def require(cond: bool, msg: str) -> None:
        if not cond:
            raise ValueError(f"Invalid storage_box parameter: {msg}")

    W = float(p["outer_width"])
    D = float(p["outer_depth"])
    H_back = float(p["back_height"])
    H_front = float(p["front_height"])
    t_wall = float(p["wall_thickness"])
    t_bot = float(p["bottom_thickness"])
    R_out = float(p["outer_corner_radius"])

    require(W > 40.0 and D > 30.0, "box width and depth must be > 40 x 30 mm")
    require(H_back > H_front > t_bot > 0.0, "must satisfy back_height > front_height > bottom_thickness > 0")
    require(R_out > t_wall > 1.2, "outer_corner_radius must exceed wall_thickness > 1.2 mm")
    require(2.0 * R_out < min(W, D), "outer_corner_radius too large for box footprint")

    si = p["slider_interface"]
    sp = slider_spec["parameters"]
    slider_l = float(sp["plate_length"])
    slider_w = float(sp["plate_width"])
    center_z = float(si["slider_center_z"])
    spacing = float(si["m3_hole_spacing"])

    require(slider_w <= W - 2.0 * R_out, "slider width exceeds flat back region between corner radii")
    require(center_z - 0.5 * slider_l >= 0.0 and center_z + 0.5 * slider_l <= H_back,
            "slider extends beyond box vertical bounds [0, back_height]")

    m3_cfg = sp.get("m3_countersunk_holes", {})
    require(bool(m3_cfg.get("enabled", False)), "slider spec must have m3_countersunk_holes enabled")
    positions = m3_cfg.get("positions_xy", [])
    require(len(positions) == 2, "expected 2 M3 hole positions in slider spec")
    slider_dy = abs(float(positions[0][1]) - float(positions[1][1]))
    require(abs(slider_dy - spacing) < 0.01,
            f"m3_hole_spacing ({spacing}) does not match slider spec ({slider_dy})")

    pad_w = float(si["pad_width"])
    pad_t = float(si["pad_thickness"])
    pad_r = float(si["pad_corner_radius"])
    pad_top_z = float(si["pad_top_z"])
    total_back_t = t_wall + pad_t
    require(pad_w > 12.0 and pad_w <= W - 2.0 * R_out, "pad_width must fit inside flat back interior")
    require(pad_t > 1.0 and pad_r >= 0.0 and pad_r < pad_t, "pad_corner_radius must be < pad_thickness")
    max_hole_z = max(center_z + float(pos[1]) for pos in positions)
    require(pad_top_z >= max_hole_z + 8.0, "pad_top_z too close to upper M3 hole")
    z_rim_at_pad = H_front + (H_back - H_front) * ((D - total_back_t) / D)
    require(pad_top_z < z_rim_at_pad - 2.0, "pad_top_z reaches sloped top rim")

    fastener_type = str(si.get("fastener_type", "hex_nut"))
    require(fastener_type in ("hex_nut", "heat_set_insert"), f"unsupported fastener_type: {fastener_type}")
    if fastener_type == "hex_nut":
        nut_d = float(si["hex_nut_pocket_depth"])
        require(0.0 < nut_d < total_back_t - 1.8, "hex_nut_pocket_depth leaves < 1.8 mm wall behind nut")
    else:
        hs_d = float(si["heat_set_depth"])
        require(0.0 < hs_d <= total_back_t, "heat_set_depth exceeds total back wall + pad thickness")

    hooks = p.get("left_hooks", {})
    if bool(hooks.get("enabled", False)):
        y_c = float(hooks["y_center"])
        w_y = float(hooks["width_y"])
        reach = float(hooks["reach_x"])
        tip_t = float(hooks["tip_thickness"])
        r_heel = float(hooks["outer_heel_radius"])
        saddle_r = (reach - tip_t) / 2.0
        require(y_c - 0.5 * w_y >= R_out and y_c + 0.5 * w_y <= D - R_out,
                "hooks must sit on flat left wall between corner fillets")
        require(saddle_r > 1.0 and r_heel > 0.5 and tip_t > 2.0, "invalid hook cross-section dimensions")

        z0_list = sorted(float(z) for z in hooks["z0_positions"])
        z_rim_hook = H_front + (H_back - H_front) * ((y_c + 0.5 * w_y) / D)
        for idx, z0 in enumerate(z0_list):
            foot_z = _hook_wall_foot_z(hooks, z0)
            top_z = _hook_top_z(hooks, z0)
            require(foot_z >= 2.0, f"hook {idx} gusset foot ({foot_z:.2f}) too close to Z=0")
            require(top_z <= z_rim_hook - 3.0, f"hook {idx} top ({top_z:.2f}) too close to sloped rim ({z_rim_hook:.2f})")
            if idx > 0:
                prev_top = _hook_top_z(hooks, z0_list[idx - 1])
                require(foot_z >= prev_top + 4.0, "vertical gap between adjacent hooks is < 4.0 mm")


def build_back_pad(W: float, D: float, t_wall: float, t_bot: float, si: dict) -> Part.Shape:
    """Build internal vertical mounting spine with rounded inner corners."""
    hw = float(si["pad_width"]) / 2.0
    pad_t = float(si["pad_thickness"])
    r = float(si["pad_corner_radius"])
    y_back = D - t_wall + 1.0  # embed 1.0 mm into back wall
    y_front = D - t_wall - pad_t
    z_start = max(0.5, t_bot - 1.0)
    z_end = float(si["pad_top_z"])

    if r <= 1e-6:
        return Part.makeBox(2.0 * hw, y_back - y_front, z_end - z_start, App.Vector(-hw, y_front, z_start))

    edges = [
        Part.LineSegment(App.Vector(-hw, y_back, z_start), App.Vector(-hw, y_front + r, z_start)).toShape(),
        _quarter_arc_xy(-hw + r, y_front + r, r, math.pi, 1.5 * math.pi, z_start),
        Part.LineSegment(App.Vector(-hw + r, y_front, z_start), App.Vector(hw - r, y_front, z_start)).toShape(),
        _quarter_arc_xy(hw - r, y_front + r, r, 1.5 * math.pi, 2.0 * math.pi, z_start),
        Part.LineSegment(App.Vector(hw, y_front + r, z_start), App.Vector(hw, y_back, z_start)).toShape(),
        Part.LineSegment(App.Vector(hw, y_back, z_start), App.Vector(-hw, y_back, z_start)).toShape(),
    ]
    face = Part.Face(Part.Wire(edges))
    return face.extrude(App.Vector(0.0, 0.0, z_end - z_start))


def build_left_hook(W: float, t_wall: float, hook_cfg: dict, z0: float) -> Part.Shape:
    """Build one 45-deg support-free exterior hook attached to left wall X = -W/2."""
    x_wall = -0.5 * W
    embed = min(1.5, 0.6 * t_wall)
    x_in = x_wall + embed

    y_c = float(hook_cfg["y_center"])
    w_y = float(hook_cfg["width_y"])
    y0 = y_c - 0.5 * w_y

    reach = float(hook_cfg["reach_x"])
    tip_t = float(hook_cfg["tip_thickness"])
    r_tip = tip_t / 2.0
    r_heel = float(hook_cfg["outer_heel_radius"])
    lip_h = float(hook_cfg["lip_vertical_height"])
    tip_cz_off = float(hook_cfg["tip_center_z_offset"])
    saddle_r = (reach - tip_t) / 2.0

    x_tip_out = x_wall - reach
    x_tip_c = x_tip_out + r_tip
    x_tip_in = x_tip_out + tip_t
    x_saddle_c = x_tip_in + saddle_r
    x_heel_c = x_tip_out + r_heel

    z_heel_c = z0 + 3.0
    z_tip_c = z0 + tip_cz_off
    z_lip_bot = z_tip_c - lip_h

    s2 = math.sqrt(2.0) / 2.0
    x_tan = x_heel_c - r_heel * s2
    z_tan = z_heel_c - r_heel * s2
    z_foot = z_tan - (x_in - x_tan)

    edges = [
        Part.LineSegment(App.Vector(x_in, y0, z_foot), App.Vector(x_tan, y0, z_tan)).toShape(),
        _arc_xz(x_heel_c, z_heel_c, r_heel, 1.25 * math.pi, math.pi, y0),
        Part.LineSegment(App.Vector(x_tip_out, y0, z_heel_c), App.Vector(x_tip_out, y0, z_tip_c)).toShape(),
        _arc_xz(x_tip_c, z_tip_c, r_tip, math.pi, 0.0, y0),
        Part.LineSegment(App.Vector(x_tip_in, y0, z_tip_c), App.Vector(x_tip_in, y0, z_lip_bot)).toShape(),
        _arc_xz(x_saddle_c, z_lip_bot, saddle_r, math.pi, 2.0 * math.pi, y0),
        Part.LineSegment(App.Vector(x_wall, y0, z_lip_bot), App.Vector(x_in, y0, z_lip_bot)).toShape(),
        Part.LineSegment(App.Vector(x_in, y0, z_lip_bot), App.Vector(x_in, y0, z_foot)).toShape(),
    ]
    face = Part.Face(Part.Wire(edges))
    return face.extrude(App.Vector(0.0, w_y, 0.0))


def build_hex_nut_pocket_y(cx: float, cz: float, across_flats: float, y_start: float, y_end: float) -> Part.Shape:
    """Build a flat-top/flat-bottom hexagon prism along -Y (from y_start to y_end)."""
    r_hex = across_flats / math.sqrt(3.0)
    pts = []
    for k in range(6):
        ang = math.radians(60.0 * k)
        pts.append(App.Vector(cx + r_hex * math.cos(ang), y_start, cz + r_hex * math.sin(ang)))
    edges = [Part.LineSegment(pts[i], pts[(i + 1) % 6]).toShape() for i in range(6)]
    face = Part.Face(Part.Wire(edges))
    return face.extrude(App.Vector(0.0, y_end - y_start, 0.0))


def build_storage_box(spec: dict, slider_spec: dict) -> Part.Shape:
    p = spec["parameters"]
    validate_params(p, slider_spec)

    W = float(p["outer_width"])
    D = float(p["outer_depth"])
    H_back = float(p["back_height"])
    H_front = float(p["front_height"])
    t_wall = float(p["wall_thickness"])
    t_bot = float(p["bottom_thickness"])
    R_out = float(p["outer_corner_radius"])
    R_in = R_out - t_wall

    # 1. Outer rounded-rectangle block cut by sloped top wedge
    outer_face = slotted_slider.build_rounded_rect_face(-0.5 * W, 0.5 * W, 0.0, D, R_out, 0.0)
    solid = outer_face.extrude(App.Vector(0.0, 0.0, H_back + 2.0))

    slope = (H_back - H_front) / D
    y_w0, y_w1 = -5.0, D + 5.0
    z_w0 = H_front + slope * y_w0
    z_w1 = H_front + slope * y_w1
    z_w_top = H_back + 10.0
    wedge_pts = [
        App.Vector(-0.5 * W - 5.0, y_w0, z_w0),
        App.Vector(-0.5 * W - 5.0, y_w1, z_w1),
        App.Vector(-0.5 * W - 5.0, y_w1, z_w_top),
        App.Vector(-0.5 * W - 5.0, y_w0, z_w_top),
    ]
    wedge_edges = [Part.LineSegment(wedge_pts[i], wedge_pts[(i + 1) % 4]).toShape() for i in range(4)]
    wedge = Part.Face(Part.Wire(wedge_edges)).extrude(App.Vector(W + 10.0, 0.0, 0.0))
    solid = solid.cut(wedge).removeSplitter()

    # 2. Inner cavity cutout
    inner_face = slotted_slider.build_rounded_rect_face(
        -0.5 * W + t_wall, 0.5 * W - t_wall, t_wall, D - t_wall, R_in, t_bot
    )
    cavity = inner_face.extrude(App.Vector(0.0, 0.0, H_back + 5.0))
    solid = solid.cut(cavity).removeSplitter()

    # 3. Internal M3 mounting spine
    si = p["slider_interface"]
    pad = build_back_pad(W, D, t_wall, t_bot, si)
    solid = solid.fuse(pad).removeSplitter()

    # 4. Left-side support-free hooks
    hooks_cfg = p.get("left_hooks", {})
    if bool(hooks_cfg.get("enabled", False)):
        hook_solids = [build_left_hook(W, t_wall, hooks_cfg, float(z0)) for z0 in hooks_cfg["z0_positions"]]
        solid = solid.fuse(Part.makeCompound(hook_solids)).removeSplitter()

    # 5. Coaxial M3 mounting holes + hex nut pockets / heat-set bores
    center_z = float(si["slider_center_z"])
    pad_t = float(si["pad_thickness"])
    total_back_t = t_wall + pad_t
    m3_positions = slider_spec["parameters"]["m3_countersunk_holes"]["positions_xy"]
    fastener_type = str(si.get("fastener_type", "hex_nut"))

    cutters = []
    for pos in m3_positions:
        hx = -float(pos[0])  # slider rotated 180 deg around local Z -> X negated
        hz = center_z + float(pos[1])
        if fastener_type == "hex_nut":
            hole_d = float(si["m3_clearance_diameter"])
            nut_af = float(si["hex_nut_across_flats"])
            nut_depth = float(si["hex_nut_pocket_depth"])
            y_nut_seat = D - total_back_t + nut_depth
            cutters.append(
                Part.makeCylinder(
                    hole_d / 2.0,
                    total_back_t + 4.0,
                    App.Vector(hx, D + 2.0, hz),
                    App.Vector(0.0, -1.0, 0.0),
                )
            )
            cutters.append(build_hex_nut_pocket_y(hx, hz, nut_af, y_nut_seat, D - total_back_t - 2.0))
        else:
            hs_d = float(si["heat_set_diameter"])
            hs_depth = float(si["heat_set_depth"])
            cutters.append(
                Part.makeCylinder(
                    hs_d / 2.0,
                    hs_depth + 2.0,
                    App.Vector(hx, D + 2.0, hz),
                    App.Vector(0.0, -1.0, 0.0),
                )
            )

    if cutters:
        solid = solid.cut(Part.makeCompound(cutters)).removeSplitter()

    return solid


def build_mated_slider(spec: dict, slider_spec: dict) -> Part.Shape:
    p = spec["parameters"]
    D = float(p["outer_depth"])
    center_z = float(p["slider_interface"]["slider_center_z"])
    slider_shape = slotted_slider.build_slotted_slider(slider_spec)
    rot = App.Rotation(App.Vector(1.0, 0.0, 0.0), -90.0).multiply(
        App.Rotation(App.Vector(0.0, 0.0, 1.0), 180.0)
    )
    placement = App.Placement(App.Vector(0.0, D, center_z), rot)
    mated = slider_shape.copy()
    mated.Placement = placement
    return mated


def main() -> None:
    parser = argparse.ArgumentParser(description="Build StorageBox matching SlottedSlider.")
    parser.add_argument("--spec", default=DEFAULT_SPEC_PATH, help="Path to storage_box JSON spec.")
    parser.add_argument(
        "--out-dir",
        default=os.path.join(PROJECT_ROOT, "output"),
        help="Directory for exported .step, .stl, and .FCStd files.",
    )
    parser.add_argument(
        "--assembly-stl",
        default=None,
        help="Optional output path for combined StorageBox + SlottedSlider_Mated STL preview.",
    )
    args = parser.parse_args()

    spec = load_spec(args.spec)
    slider_spec_path = _resolve_path(spec["parameters"]["slider_interface"]["slider_spec_path"])
    slider_spec = load_spec(slider_spec_path)
    export_cfg = spec.get("export", {})
    lin_defl = float(export_cfg.get("stl_linear_deflection", 0.05))
    ang_defl = float(export_cfg.get("stl_angular_deflection", 0.1))

    common_export.init_hidden_gui()
    doc = App.activeDocument() or App.newDocument("StorageBoxDoc")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)
    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui

        Gui.updateGui()

    box_shape = build_storage_box(spec, slider_spec)
    slider_mated = build_mated_slider(spec, slider_spec)

    overlap = box_shape.common(slider_mated).Volume
    if overlap > 1e-3:
        raise RuntimeError(f"Interference detected between StorageBox and SlottedSlider: {overlap:.4f} mm^3")
    print(f"[CHECK] Assembly interference volume = {overlap:.6f} mm^3 (0 interference)")

    box_obj = doc.addObject("Part::Feature", "StorageBox")
    box_obj.Shape = box_shape

    try:
        Part.setStaticValue("write.surfacecurve.mode", 1)
    except Exception:
        pass

    # Export StorageBox standalone .step and .stl first
    common_export.export_deliverables(
        doc=doc,
        target_obj=box_obj,
        out_dir=args.out_dir,
        basename=spec["part_name"],
        linear_deflection=lin_defl,
        angular_deflection=ang_defl,
        save_fcstd=False,
    )

    # Add mated slider into document before saving GUI-ready .FCStd assembly view
    slider_obj = doc.addObject("Part::Feature", "SlottedSlider_Mated")
    slider_obj.Shape = slider_mated
    if getattr(App, "GuiUp", False):
        box_obj.ViewObject.ShapeColor = (0.85, 0.88, 0.92)
        slider_obj.ViewObject.ShapeColor = (0.30, 0.56, 0.82)

    doc.recompute()
    if bool(export_cfg.get("fcstd", True)):
        fcstd_path = os.path.join(args.out_dir, f"{spec['part_name']}.FCStd")
        if getattr(App, "GuiUp", False):
            import FreeCADGui as Gui

            gdoc = Gui.getDocument(doc.Name)
            if gdoc and gdoc.activeView():
                view = gdoc.activeView()
                view.viewIsometric()
                view.fitAll()
                Gui.updateGui()
        doc.saveAs(fcstd_path)

    if args.assembly_stl:
        os.makedirs(os.path.dirname(os.path.abspath(args.assembly_stl)), exist_ok=True)
        compound = Part.makeCompound([box_shape, slider_mated])
        mesh = MeshPart.meshFromShape(
            Shape=compound,
            LinearDeflection=lin_defl,
            AngularDeflection=ang_defl,
            Relative=False,
        )
        mesh.write(args.assembly_stl)
        print(f"[ASM]  Wrote assembly preview STL: {args.assembly_stl}")


if __name__ == "__main__":
    main()
