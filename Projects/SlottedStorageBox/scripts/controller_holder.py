"""Parametric Dual-Tier Game Controller Holder built from specs/controller_holder.json.

Mates coaxially with specs/slotted_slider.json via two M3 countersunk screws
(60.0 mm vertical pitch) and supports two full-size game controllers with
138.0 mm tier pitch (127.0 mm clear arm-to-arm opening) so controllers never touch.

Coordinate convention:
  - X: centered on spine/crossbars ([-35.0, +35.0])
  - Y: flat back mounting face at Y = 0 (slider at Y >= 0), cradle arms extend into -Y
  - Z: bottom edge of spine at Z = 0, upward (+Z)

Exports controller_holder.step, controller_holder.stl, and assembly-view controller_holder.FCStd.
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

DEFAULT_SPEC_PATH = os.path.join(PROJECT_ROOT, "specs", "controller_holder.json")


def load_spec(spec_path: str) -> dict:
    with open(spec_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _resolve_path(path_str: str) -> str:
    if os.path.isabs(path_str):
        return path_str
    return os.path.normpath(os.path.join(PROJECT_ROOT, path_str))


def _arc_xz(cx: float, cz: float, r: float, a0: float, a1: float, y: float) -> Part.Edge:
    def pt(a: float) -> App.Vector:
        return App.Vector(cx + r * math.cos(a), y, cz + r * math.sin(a))

    return Part.Arc(pt(a0), pt(0.5 * (a0 + a1)), pt(a1)).toShape()


def _arc_yz(cy: float, cz: float, r: float, a0: float, a1: float, x: float) -> Part.Edge:
    def pt(a: float) -> App.Vector:
        return App.Vector(x, cy + r * math.cos(a), cz + r * math.sin(a))

    return Part.Arc(pt(a0), pt(0.5 * (a0 + a1)), pt(a1)).toShape()


def validate_params(p: dict, slider_spec: dict) -> None:
    def require(cond: bool, msg: str) -> None:
        if not cond:
            raise ValueError(f"Invalid controller_holder parameter: {msg}")

    spine_w = float(p["spine_width"])
    spine_h = float(p["spine_height"])
    spine_t = float(p["spine_thickness"])
    spine_r = float(p["spine_corner_radius"])

    require(spine_w >= 40.0 and spine_h >= 180.0, "spine too small for dual-tier controller layout")
    require(spine_t >= 5.5, "spine_thickness must be >= 5.5 mm for recessed M3 fasteners")
    require(0.0 < spine_r < 0.5 * spine_w, "invalid spine_corner_radius")

    si = p["slider_interface"]
    sp = slider_spec["parameters"]
    slider_w = float(sp["plate_width"])
    slider_l = float(sp["plate_length"])
    center_z = float(si["slider_center_z"])
    spacing = float(si["m3_hole_spacing"])

    require(spine_w >= slider_w, f"spine_width ({spine_w}) must be >= slider plate_width ({slider_w})")
    require(center_z - 0.5 * slider_l >= 0.0 and center_z + 0.5 * slider_l <= spine_h,
            "slider extends beyond spine [0, spine_height]")

    m3_cfg = sp.get("m3_countersunk_holes", {})
    require(bool(m3_cfg.get("enabled", False)), "slider spec must have m3_countersunk_holes enabled")
    positions = m3_cfg.get("positions_xy", [])
    require(len(positions) == 2, "expected 2 M3 hole positions in slider spec")
    slider_dy = abs(float(positions[0][1]) - float(positions[1][1]))
    require(abs(slider_dy - spacing) < 0.01,
            f"m3_hole_spacing ({spacing}) does not match slider spec ({slider_dy})")

    fastener_type = str(si.get("fastener_type", "hex_nut"))
    require(fastener_type in ("hex_nut", "heat_set_insert"), f"unsupported fastener_type: {fastener_type}")
    if fastener_type == "hex_nut":
        wall_behind = float(si["wall_behind_nut"])
        require(1.8 <= wall_behind <= spine_t - 2.4, "wall_behind_nut must leave >= 2.4 mm nut pocket depth")
    else:
        hs_d = float(si["heat_set_depth"])
        require(0.0 < hs_d <= spine_t, "heat_set_depth exceeds spine_thickness")

    tiers = p["tiers"]
    saddles = sorted(float(z) for z in tiers["tier_z_saddles"])
    require(len(saddles) == 2, "expected 2 tiers in tier_z_saddles")
    z1, z2 = saddles
    tier_pitch = z2 - z1
    require(tier_pitch >= 125.0,
            f"tier pitch ({tier_pitch:.1f} mm) must be >= 125.0 mm so controllers do not collide")

    outer_w = float(tiers["crossbar_outer_width"])
    flare_z = float(tiers["crossbar_flare_z"])
    arm_w = float(tiers["arm_width"])
    arm_t = float(tiers["arm_thickness"])
    trough_d = float(tiers["trough_depth"])
    lip_run = float(tiers["lip_run_45"])
    r_tip = float(tiers["tip_radius"])
    r_elbow = float(tiers["outer_elbow_radius"])

    require(outer_w > spine_w, "crossbar_outer_width must exceed spine_width")
    require(outer_w - 2.0 * arm_w >= 36.0, "inner gap between twin cradle arms must be >= 36.0 mm")
    require(arm_w >= 8.0 and arm_t >= 8.0 and trough_d >= 32.0, "cradle arms too small for controllers")
    require(lip_run >= 8.0 and r_tip >= 2.0 and r_elbow >= 3.0, "invalid hook tip/elbow radii")

    z1_bot = z1 - arm_t
    z2_bot = z2 - arm_t
    require(z1_bot - flare_z >= spine_r + 1.0, "lower crossbar flare reaches bottom spine corner radius")
    require(z2 + flare_z <= spine_h - spine_r - 1.0, "upper crossbar flare reaches top spine corner radius")

    # Ensure M3 holes stay strictly inside spine clear of crossbar flares
    hole_zs = [center_z + float(pos[1]) for pos in positions]
    for hz in hole_zs:
        require(z1 + flare_z + 5.0 <= hz <= z2_bot - flare_z - 5.0,
                f"M3 hole at Z={hz:.1f} overlaps crossbar flare zone")

    wc = p.get("weight_cutout", {})
    if bool(wc.get("enabled", False)):
        wc_w = float(wc["width"])
        wc_h = float(wc["height"])
        wc_r = float(wc["corner_radius"])
        require(wc_w <= spine_w - 16.0 and wc_w > 2.0 * wc_r and wc_h > 2.0 * wc_r,
                "invalid spine weight_cutout dimensions")
        z_low, z_high = min(hole_zs), max(hole_zs)
        require(center_z - 0.5 * wc_h >= z_low + 6.0 and center_z + 0.5 * wc_h <= z_high - 6.0,
                "weight_cutout too close to M3 mounting holes")


def build_backplate(p: dict) -> Part.Shape:
    """Build unified vertical spine + dual flared crossbars extruded into -Y."""
    hw_s = float(p["spine_width"]) / 2.0
    H = float(p["spine_height"])
    T = float(p["spine_thickness"])
    r = float(p["spine_corner_radius"])

    tiers = p["tiers"]
    z1_top, z2_top = sorted(float(z) for z in tiers["tier_z_saddles"])
    arm_t = float(tiers["arm_thickness"])
    z1_bot = z1_top - arm_t
    z2_bot = z2_top - arm_t
    hw_b = float(tiers["crossbar_outer_width"]) / 2.0
    fz = float(tiers["crossbar_flare_z"])

    y = 0.0
    edges = [
        Part.LineSegment(App.Vector(-hw_s + r, y, 0.0), App.Vector(hw_s - r, y, 0.0)).toShape(),
        _arc_xz(hw_s - r, r, r, 1.5 * math.pi, 2.0 * math.pi, y),
        Part.LineSegment(App.Vector(hw_s, y, r), App.Vector(hw_s, y, z1_bot - fz)).toShape(),
        Part.LineSegment(App.Vector(hw_s, y, z1_bot - fz), App.Vector(hw_b, y, z1_bot)).toShape(),
        Part.LineSegment(App.Vector(hw_b, y, z1_bot), App.Vector(hw_b, y, z1_top)).toShape(),
        Part.LineSegment(App.Vector(hw_b, y, z1_top), App.Vector(hw_s, y, z1_top + fz)).toShape(),
        Part.LineSegment(App.Vector(hw_s, y, z1_top + fz), App.Vector(hw_s, y, z2_bot - fz)).toShape(),
        Part.LineSegment(App.Vector(hw_s, y, z2_bot - fz), App.Vector(hw_b, y, z2_bot)).toShape(),
        Part.LineSegment(App.Vector(hw_b, y, z2_bot), App.Vector(hw_b, y, z2_top)).toShape(),
        Part.LineSegment(App.Vector(hw_b, y, z2_top), App.Vector(hw_s, y, z2_top + fz)).toShape(),
        Part.LineSegment(App.Vector(hw_s, y, z2_top + fz), App.Vector(hw_s, y, H - r)).toShape(),
        _arc_xz(hw_s - r, H - r, r, 0.0, 0.5 * math.pi, y),
        Part.LineSegment(App.Vector(hw_s - r, y, H), App.Vector(-hw_s + r, y, H)).toShape(),
        _arc_xz(-hw_s + r, H - r, r, 0.5 * math.pi, math.pi, y),
        Part.LineSegment(App.Vector(-hw_s, y, H - r), App.Vector(-hw_s, y, z2_top + fz)).toShape(),
        Part.LineSegment(App.Vector(-hw_s, y, z2_top + fz), App.Vector(-hw_b, y, z2_top)).toShape(),
        Part.LineSegment(App.Vector(-hw_b, y, z2_top), App.Vector(-hw_b, y, z2_bot)).toShape(),
        Part.LineSegment(App.Vector(-hw_b, y, z2_bot), App.Vector(-hw_s, y, z2_bot - fz)).toShape(),
        Part.LineSegment(App.Vector(-hw_s, y, z2_bot - fz), App.Vector(-hw_s, y, z1_top + fz)).toShape(),
        Part.LineSegment(App.Vector(-hw_s, y, z1_top + fz), App.Vector(-hw_b, y, z1_top)).toShape(),
        Part.LineSegment(App.Vector(-hw_b, y, z1_top), App.Vector(-hw_b, y, z1_bot)).toShape(),
        Part.LineSegment(App.Vector(-hw_b, y, z1_bot), App.Vector(-hw_s, y, z1_bot - fz)).toShape(),
        Part.LineSegment(App.Vector(-hw_s, y, z1_bot - fz), App.Vector(-hw_s, y, r)).toShape(),
        _arc_xz(-hw_s + r, r, r, math.pi, 1.5 * math.pi, y),
    ]
    face = Part.Face(Part.Wire(edges))
    return face.extrude(App.Vector(0.0, -T, 0.0))


def build_cradle_arm(x_min: float, arm_width: float, z_s: float, p: dict) -> Part.Shape:
    """Build one support-free controller cradle arm with 45-deg upturned front lip."""
    T = float(p["spine_thickness"])
    tiers = p["tiers"]
    arm_t = float(tiers["arm_thickness"])
    trough_d = float(tiers["trough_depth"])
    lip_run = float(tiers["lip_run_45"])
    r_tip = float(tiers["tip_radius"])
    r_elbow = float(tiers["outer_elbow_radius"])

    y_embed = -T + 2.0
    y_floor = -T - trough_d
    z_bot = z_s - arm_t

    s2 = math.sqrt(2.0) / 2.0
    y_in_top = y_floor - lip_run
    z_in_top = z_s + lip_run

    cy_tip = y_in_top - r_tip * s2
    cz_tip = z_in_top - r_tip * s2
    y_out_top = cy_tip - r_tip * s2
    z_out_top = cz_tip - r_tip * s2

    # Outer 45-deg line: y + z = c_line; circle of radius r_elbow tangent to z=z_bot & line
    c_line = y_out_top + z_out_top
    cz_elbow = z_bot + r_elbow
    cy_elbow = c_line + r_elbow * math.sqrt(2.0) - cz_elbow
    y_e1 = cy_elbow
    z_e1 = z_bot
    y_e2 = cy_elbow - r_elbow * s2
    z_e2 = cz_elbow - r_elbow * s2

    x = x_min
    edges = [
        Part.LineSegment(App.Vector(x, y_embed, z_bot), App.Vector(x, y_e1, z_e1)).toShape(),
        _arc_yz(cy_elbow, cz_elbow, r_elbow, 1.5 * math.pi, 1.25 * math.pi, x),
        Part.LineSegment(App.Vector(x, y_e2, z_e2), App.Vector(x, y_out_top, z_out_top)).toShape(),
        _arc_yz(cy_tip, cz_tip, r_tip, 1.25 * math.pi, 0.25 * math.pi, x),
        Part.LineSegment(App.Vector(x, y_in_top, z_in_top), App.Vector(x, y_floor, z_s)).toShape(),
        Part.LineSegment(App.Vector(x, y_floor, z_s), App.Vector(x, y_embed, z_s)).toShape(),
        Part.LineSegment(App.Vector(x, y_embed, z_s), App.Vector(x, y_embed, z_bot)).toShape(),
    ]
    face = Part.Face(Part.Wire(edges))
    return face.extrude(App.Vector(arm_width, 0.0, 0.0))


def build_rounded_slot_xz(cx: float, cz: float, width: float, height: float, r: float, y_start: float, y_end: float) -> Part.Shape:
    """Build a rounded rectangular cutout in X-Z extruded along Y."""
    hx = 0.5 * width
    hz = 0.5 * height
    edges = [
        Part.LineSegment(App.Vector(cx - hx + r, y_start, cz - hz), App.Vector(cx + hx - r, y_start, cz - hz)).toShape(),
        _arc_xz(cx + hx - r, cz - hz + r, r, 1.5 * math.pi, 2.0 * math.pi, y_start),
        Part.LineSegment(App.Vector(cx + hx, y_start, cz - hz + r), App.Vector(cx + hx, y_start, cz + hz - r)).toShape(),
        _arc_xz(cx + hx - r, cz + hz - r, r, 0.0, 0.5 * math.pi, y_start),
        Part.LineSegment(App.Vector(cx + hx - r, y_start, cz + hz), App.Vector(cx - hx + r, y_start, cz + hz)).toShape(),
        _arc_xz(cx - hx + r, cz + hz - r, r, 0.5 * math.pi, math.pi, y_start),
        Part.LineSegment(App.Vector(cx - hx, y_start, cz + hz - r), App.Vector(cx - hx, y_start, cz - hz + r)).toShape(),
        _arc_xz(cx - hx + r, cz - hz + r, r, math.pi, 1.5 * math.pi, y_start),
    ]
    face = Part.Face(Part.Wire(edges))
    return face.extrude(App.Vector(0.0, y_end - y_start, 0.0))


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


def build_controller_holder(spec: dict, slider_spec: dict) -> Part.Shape:
    p = spec["parameters"]
    validate_params(p, slider_spec)

    T = float(p["spine_thickness"])
    tiers = p["tiers"]
    hw_b = float(tiers["crossbar_outer_width"]) / 2.0
    arm_w = float(tiers["arm_width"])

    # 1. Backplate (spine + flared crossbars)
    solid = build_backplate(p)

    # 2. Four twin cradle arms across two tiers
    arms = []
    for z_s in tiers["tier_z_saddles"]:
        arms.append(build_cradle_arm(-hw_b, arm_w, float(z_s), p))
        arms.append(build_cradle_arm(hw_b - arm_w, arm_w, float(z_s), p))
    solid = solid.fuse(Part.makeCompound(arms)).removeSplitter()

    # 3. Cutouts: optional central weight-saving slot + coaxial M3 mounting holes
    si = p["slider_interface"]
    center_z = float(si["slider_center_z"])
    cutters = []

    wc = p.get("weight_cutout", {})
    if bool(wc.get("enabled", False)):
        cutters.append(
            build_rounded_slot_xz(
                0.0,
                center_z,
                float(wc["width"]),
                float(wc["height"]),
                float(wc["corner_radius"]),
                2.0,
                -T - 2.0,
            )
        )

    m3_positions = slider_spec["parameters"]["m3_countersunk_holes"]["positions_xy"]
    fastener_type = str(si.get("fastener_type", "hex_nut"))
    for pos in m3_positions:
        hx = -float(pos[0])
        hz = center_z + float(pos[1])
        if fastener_type == "hex_nut":
            hole_d = float(si["m3_clearance_diameter"])
            wall_behind = float(si["wall_behind_nut"])
            nut_af = float(si["hex_nut_across_flats"])
            cutters.append(
                Part.makeCylinder(
                    hole_d / 2.0,
                    T + 4.0,
                    App.Vector(hx, 2.0, hz),
                    App.Vector(0.0, -1.0, 0.0),
                )
            )
            cutters.append(build_hex_nut_pocket_y(hx, hz, nut_af, -wall_behind, -T - 2.0))
        else:
            hs_d = float(si["heat_set_diameter"])
            hs_depth = float(si["heat_set_depth"])
            cutters.append(
                Part.makeCylinder(
                    hs_d / 2.0,
                    hs_depth + 2.0,
                    App.Vector(hx, 2.0, hz),
                    App.Vector(0.0, -1.0, 0.0),
                )
            )

    if cutters:
        solid = solid.cut(Part.makeCompound(cutters)).removeSplitter()

    return solid


def build_mated_slider(spec: dict, slider_spec: dict) -> Part.Shape:
    center_z = float(spec["parameters"]["slider_interface"]["slider_center_z"])
    slider_shape = slotted_slider.build_slotted_slider(slider_spec)
    rot = App.Rotation(App.Vector(1.0, 0.0, 0.0), -90.0).multiply(
        App.Rotation(App.Vector(0.0, 0.0, 1.0), 180.0)
    )
    placement = App.Placement(App.Vector(0.0, 0.0, center_z), rot)
    mated = slider_shape.copy()
    mated.Placement = placement
    return mated


def main() -> None:
    parser = argparse.ArgumentParser(description="Build dual-tier ControllerHolder matching SlottedSlider.")
    parser.add_argument("--spec", default=DEFAULT_SPEC_PATH, help="Path to controller_holder JSON spec.")
    parser.add_argument(
        "--out-dir",
        default=os.path.join(PROJECT_ROOT, "output"),
        help="Directory for exported .step, .stl, and .FCStd files.",
    )
    parser.add_argument(
        "--assembly-stl",
        default=None,
        help="Optional output path for combined ControllerHolder + SlottedSlider_Mated STL preview.",
    )
    args = parser.parse_args()

    spec = load_spec(args.spec)
    slider_spec_path = _resolve_path(spec["parameters"]["slider_interface"]["slider_spec_path"])
    slider_spec = load_spec(slider_spec_path)
    export_cfg = spec.get("export", {})
    lin_defl = float(export_cfg.get("stl_linear_deflection", 0.05))
    ang_defl = float(export_cfg.get("stl_angular_deflection", 0.1))

    common_export.init_hidden_gui()
    doc = App.activeDocument() or App.newDocument("ControllerHolderDoc")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)
    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui

        Gui.updateGui()

    holder_shape = build_controller_holder(spec, slider_spec)
    slider_mated = build_mated_slider(spec, slider_spec)

    overlap = holder_shape.common(slider_mated).Volume
    if overlap > 1e-3:
        raise RuntimeError(f"Interference detected between ControllerHolder and SlottedSlider: {overlap:.4f} mm^3")
    print(f"[CHECK] Assembly interference volume = {overlap:.6f} mm^3 (0 interference)")

    holder_obj = doc.addObject("Part::Feature", "ControllerHolder")
    holder_obj.Shape = holder_shape

    try:
        Part.setStaticValue("write.surfacecurve.mode", 1)
    except Exception:
        pass

    common_export.export_deliverables(
        doc=doc,
        target_obj=holder_obj,
        out_dir=args.out_dir,
        basename=spec["part_name"],
        linear_deflection=lin_defl,
        angular_deflection=ang_defl,
        save_fcstd=False,
    )

    slider_obj = doc.addObject("Part::Feature", "SlottedSlider_Mated")
    slider_obj.Shape = slider_mated
    if getattr(App, "GuiUp", False):
        holder_obj.ViewObject.ShapeColor = (0.85, 0.88, 0.92)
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
        compound = Part.makeCompound([holder_shape, slider_mated])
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
