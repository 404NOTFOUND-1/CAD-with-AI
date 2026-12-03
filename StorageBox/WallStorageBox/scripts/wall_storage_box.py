"""Parametric wall-mounted storage box for FreeCAD 1.1.4.

Design
------
Open-top wall box with a sloped front rim (low at the front, high at the wall),
rounded outer vertical corners, two M4 keyhole mounts with reinforcement pads
inside the back wall, and two pairs of vertical grooves for removable dividers.

Coordinates are millimetres: X = width, Y = depth (front opening at y=0, wall
side at y=outer_depth), Z = height (bottom face at z=0).

The script builds two printable parts:
  * wall_storage_box : the box body
  * divider          : one removable divider (printed twice)

Outputs (in --out-dir):
  wall_storage_box.step / .stl
  divider.step / .stl
  wall_storage_box.FCStd  (box + two placed dividers, GUI-ready)
  wall_storage_box_preview.png / _top.png / _side.png
  (previews require a GUI view; the .FCStd is kept if no view exists)

Run:
  D:\\SOFTWARE\\FreeCAD\\bin\\python.exe wall_storage_box.py --out-dir <dir>
"""

from __future__ import annotations

import argparse
import glob
import json
import math
import os
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import common_export

common_export.bootstrap_freecad()

import FreeCAD as App
import MeshPart
import Part

DEFAULT_SPEC_PATH = os.path.join(PROJECT_ROOT, "specs", "wall_storage_box.json")
EPS = 1e-6


# ---------------------------------------------------------------------------
# Spec helpers
# ---------------------------------------------------------------------------
def load_spec(spec_path: str) -> dict:
    with open(spec_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def _slope_z(y: float, depth: float, back_h: float, front_h: float) -> float:
    """Height of the sloped top rim at depth position y."""
    return front_h + (back_h - front_h) * y / depth


def _keyhole_centers(width: float, spacing: float) -> list[float]:
    return [width / 2.0 - spacing / 2.0, width / 2.0 + spacing / 2.0]


def _pad_geometry(p: dict) -> dict:
    """Derive the reinforcement-pad envelope from the keyhole parameters."""
    pad_h = float(p["keyhole_pad_height"])
    pad_z1 = float(p["keyhole_entry_z"]) + float(p["keyhole_travel"]) + 7.0
    pad_z0 = pad_z1 - pad_h
    return {"z0": pad_z0, "z1": pad_z1, "height": pad_h}


def validate_parameters(p: dict) -> None:
    W = float(p["outer_width"])
    D = float(p["outer_depth"])
    H = float(p["back_height"])
    h = float(p["front_height"])
    t = float(p["wall_thickness"])
    bt = float(p["bottom_thickness"])
    R = float(p["corner_radius"])
    dt = float(p["divider_thickness"])
    gw = float(p["groove_width"])
    gd = float(p["groove_depth"])
    clear = float(p["divider_side_clearance"])
    top_clear = float(p["divider_top_clearance"])
    spacing = float(p["keyhole_spacing"])
    entry_d = float(p["keyhole_entry_diameter"])
    slot_w = float(p["keyhole_slot_width"])
    entry_z = float(p["keyhole_entry_z"])
    travel = float(p["keyhole_travel"])
    pad_w = float(p["keyhole_pad_width"])
    pad_t = float(p["keyhole_pad_thickness"])
    ratios = [float(v) for v in p["divider_positions_ratio"]]

    def require(cond: bool, message: str) -> None:
        if not cond:
            raise ValueError(f"Invalid parameters: {message}")

    require(W > 40.0 and D > 30.0 and H > 20.0, "box is too small")
    require(0.0 < h < H, "front_height must be smaller than back_height")
    require(0.0 < t < min(W, D) / 2.0, "wall_thickness does not fit")
    require(0.0 < bt < H / 2.0, "bottom_thickness does not fit")
    require(0.0 < R < min(W, D) / 2.0, "corner_radius does not fit")
    require(R > t + 0.5, "corner_radius must be larger than wall thickness")
    require(0.0 < dt < gw, "divider must be thinner than its groove")
    require(gw - dt >= 2.0 * clear - EPS, "groove/divider clearance is inconsistent")
    require(0.0 < gd < t, "groove_depth must be smaller than wall_thickness")
    require(0.0 < clear < gd, "side clearance leaves no engagement")
    require(0.0 < slot_w < entry_d, "keyhole slot must be narrower than its entry")
    require(travel > 0.0, "keyhole_travel must be positive")
    require(entry_d > 8.0, "keyhole entry must clear an M4 screw head")
    require(pad_w > entry_d + 6.0, "keyhole pad is too narrow")
    require(pad_t > 0.8, "keyhole pad is too thin")
    require(0.0 < top_clear < h, "divider_top_clearance does not fit")
    require(spacing > pad_w + 2.0, "keyhole spacing is too small for the pads")
    require(len(ratios) == 2, "exactly two divider positions are required")

    # Keyhole pads must fit on the back wall and stay clear of divider grooves.
    pad = _pad_geometry(p)
    require(pad["z0"] > bt + 2.0, "keyhole pad reaches below the floor")
    require(pad["z1"] < H - 2.0, "keyhole pad reaches above the back rim")
    require(pad["z0"] < entry_z - entry_d / 2.0 - 1.0,
            "keyhole pad does not cover the bottom of the entry hole")
    groove_intervals = []
    for r in ratios:
        require(0.0 < r < 1.0, "divider position ratio must be inside (0, 1)")
        x = r * W
        require(x - gw / 2.0 > t + 0.5 and x + gw / 2.0 < W - t - 0.5,
                "divider groove is outside the cavity")
        groove_intervals.append((x - gw / 2.0, x + gw / 2.0))
    for xc in _keyhole_centers(W, spacing):
        require(xc - pad_w / 2.0 > t + 1.0, "keyhole pad is outside the cavity")
        require(xc + pad_w / 2.0 < W - t - 1.0, "keyhole pad is outside the cavity")
        for g0, g1 in groove_intervals:
            require(xc + pad_w / 2.0 < g0 - 1.0 or xc - pad_w / 2.0 > g1 + 1.0,
                    "keyhole pad collides with a divider groove")

    # Divider ends must reach into the grooves without poking through a wall.
    y_front = t - (gd - clear)
    y_back = D - t + (gd - clear)
    require(y_front > 0.5, "divider front engagement is too deep")
    require(y_back < D - 0.5, "divider rear engagement is too deep")
    require(_slope_z(y_back, D, H, h) - bt - top_clear > 5.0,
            "divider would be too short")


def validate_lattice(p: dict, lattice: dict) -> None:
    if not lattice or not bool(lattice.get("enabled", False)):
        return

    def require(cond: bool, message: str) -> None:
        if not cond:
            raise ValueError(f"Invalid lattice parameters: {message}")

    W = float(p["outer_width"])
    D = float(p["outer_depth"])
    h = float(p["front_height"])
    a = float(lattice["hex_across_flats"])
    web = float(lattice["web"])
    border = float(lattice["border"])
    require(a > 4.0, "hex_across_flats is too small")
    require(web > 1.2, "lattice web is too thin")
    require(border > 2.0, "lattice border is too small")
    require(border < h / 2.0, "lattice border is too large")
    for key, limit in (
        ("front_z_min", h),
        ("front_z_max", h),
        ("side_z_min", h),
        ("side_z_max", h),
        ("divider_z_min", h),
        ("divider_z_max", h),
    ):
        require(0.0 < float(lattice[key]) < limit, f"{key} is outside the wall")
    for key, limit in (
        ("side_y_min", D),
        ("side_y_max", D),
        ("divider_y_min", D),
        ("divider_y_max", D),
    ):
        require(0.0 < float(lattice[key]) < limit, f"{key} is outside the box depth")
    require(float(lattice["front_z_min"]) + a < h - 1.0, "front lattice is too close to the rim")
    require(float(lattice["front_z_max"]) < h - border + 1e-6, "front lattice is too close to the rim")
    require(float(lattice["side_z_max"]) < h - border + 1e-6, "side lattice is too close to the rim")
    require(float(lattice["divider_z_max"]) < h - border + 1e-6,
            "divider lattice is too close to the rim")
    require(float(lattice["side_y_min"]) > float(p["corner_radius"]) + border - 1e-6,
            "side lattice is too close to the front corner")
    require(float(lattice["side_y_max"]) < D - float(p["corner_radius"]) + 1e-6,
            "side lattice is too close to the back corner")

    floor = lattice.get("floor", {})
    if floor and bool(floor.get("enabled", False)):
        fdepth = float(floor["depth"])
        require(fdepth > 0.0, "floor pocket depth must be positive")
        require(fdepth < float(p["bottom_thickness"]) - 0.8,
                "floor pocket leaves less than 0.8 mm of material")
        require(float(floor["hex_across_flats"]) > 4.0, "floor hex is too small")
        require(float(floor["border"]) > 2.0, "floor lattice border is too small")


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------
def _rounded_rect_face(
    width: float,
    depth: float,
    radius: float,
    x0: float = 0.0,
    y0: float = 0.0,
    z0: float = 0.0,
) -> Part.Face:
    """Closed rounded-rectangle face in the XY plane (counter-clockwise)."""
    W = float(width)
    D = float(depth)
    r = float(radius)

    def p(x: float, y: float) -> App.Vector:
        return App.Vector(x0 + x, y0 + y, z0)

    if r <= EPS:
        pts = [p(0.0, 0.0), p(W, 0.0), p(W, D), p(0.0, D), p(0.0, 0.0)]
        return Part.Face(Part.makePolygon(pts))

    c = r * math.sqrt(0.5)
    edges = [
        Part.LineSegment(p(r, 0.0), p(W - r, 0.0)).toShape(),
        Part.Arc(p(W - r, 0.0), p(W - r + c, r - c), p(W, r)).toShape(),
        Part.LineSegment(p(W, r), p(W, D - r)).toShape(),
        Part.Arc(p(W, D - r), p(W - r + c, D - r + c), p(W - r, D)).toShape(),
        Part.LineSegment(p(W - r, D), p(r, D)).toShape(),
        Part.Arc(p(r, D), p(r - c, D - r + c), p(0.0, D - r)).toShape(),
        Part.LineSegment(p(0.0, D - r), p(0.0, r)).toShape(),
        Part.Arc(p(0.0, r), p(r - c, r - c), p(r, 0.0)).toShape(),
    ]
    wire = Part.Wire(edges)
    if not wire.isClosed():
        raise RuntimeError("Rounded-rectangle wire is not closed")
    return Part.Face(wire)


def _slope_wedge_solid(W: float, D: float, H: float, h: float, margin: float) -> Part.Shape:
    """Solid covering everything above the sloped top plane."""
    slope = (H - h) / D
    pts = [
        App.Vector(-margin, -margin, h - slope * margin),
        App.Vector(-margin, D + margin, H + slope * margin),
        App.Vector(-margin, D + margin, H + margin),
        App.Vector(-margin, -margin, H + margin),
    ]
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return face.extrude(App.Vector(W + 2.0 * margin, 0.0, 0.0))


def _hex_cells(
    u_min: float,
    u_max: float,
    v_min: float,
    v_max: float,
    across_flats: float,
    web: float,
) -> list[tuple[float, float]]:
    """Staggered flat-top hexagon centres inside a rectangle."""
    radius = across_flats / math.sqrt(3.0)
    pitch_u = 1.5 * radius + web
    pitch_v = across_flats + web
    cells: list[tuple[float, float]] = []
    column = 0
    u = u_min + radius
    while u <= u_max - radius + 1e-6:
        v = v_min + across_flats / 2.0
        if column % 2:
            v += pitch_v / 2.0
        while v <= v_max - across_flats / 2.0 + 1e-6:
            cells.append((u, v))
            v += pitch_v
        u += pitch_u
        column += 1
    return cells


def _hex_cutter(
    plane: str,
    u: float,
    v: float,
    across_flats: float,
    start: float,
    thickness: float,
) -> Part.Shape:
    """Hexagonal prism through a wall, with 1 mm margin on both sides."""
    radius = across_flats / math.sqrt(3.0)
    offsets = [
        (radius * math.cos(k * math.pi / 3.0), radius * math.sin(k * math.pi / 3.0))
        for k in range(6)
    ]
    if plane == "xz":
        pts = [App.Vector(u + du, start, v + dv) for du, dv in offsets]
        direction = App.Vector(0.0, thickness + 2.0, 0.0)
    elif plane == "yz":
        pts = [App.Vector(start, u + du, v + dv) for du, dv in offsets]
        direction = App.Vector(thickness + 2.0, 0.0, 0.0)
    elif plane == "xy":
        pts = [App.Vector(u + du, v + dv, start) for du, dv in offsets]
        direction = App.Vector(0.0, 0.0, thickness + 2.0)
    else:
        raise ValueError(f"Unknown lattice plane: {plane}")
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return face.extrude(direction)


def _box_lattice_cutters(p: dict, lattice: dict) -> list[Part.Shape]:
    W = float(p["outer_width"])
    D = float(p["outer_depth"])
    t = float(p["wall_thickness"])
    R = float(p["corner_radius"])
    gw = float(p["groove_width"])
    ratios = [float(v) for v in p["divider_positions_ratio"]]
    a = float(lattice["hex_across_flats"])
    web = float(lattice["web"])
    border = float(lattice["border"])
    hex_r = a / math.sqrt(3.0)
    cutters: list[Part.Shape] = []

    # Front wall, kept clear of the two divider slots and the rounded corners.
    for x, z in _hex_cells(
        R + border,
        W - R - border,
        float(lattice["front_z_min"]),
        float(lattice["front_z_max"]),
        a,
        web,
    ):
        if any(abs(x - ratio * W) < hex_r + gw / 2.0 + 3.0 for ratio in ratios):
            continue
        cutters.append(_hex_cutter("xz", x, z, a, -1.0, t))

    # Two side walls.
    for y, z in _hex_cells(
        float(lattice["side_y_min"]),
        float(lattice["side_y_max"]),
        float(lattice["side_z_min"]),
        float(lattice["side_z_max"]),
        a,
        web,
    ):
        cutters.append(_hex_cutter("yz", y, z, a, -1.0, t))
        cutters.append(_hex_cutter("yz", y, z, a, W - t - 1.0, t))

    # Shallow hex pockets on the inside of the floor. They leave 1.8 mm of the
    # 3 mm floor and keep solid strips under the divider slots.
    floor = lattice.get("floor", {})
    if floor and bool(floor.get("enabled", False)):
        fa = float(floor["hex_across_flats"])
        fweb = float(floor["web"])
        fborder = float(floor["border"])
        fdepth = float(floor["depth"])
        bt = float(p["bottom_thickness"])
        floor_r = fa / math.sqrt(3.0)
        for x, y in _hex_cells(fborder, W - fborder, fborder, D - fborder, fa, fweb):
            if any(abs(x - ratio * W) < floor_r + 6.0 for ratio in ratios):
                continue
            cutters.append(_hex_cutter("xy", x, y, fa, bt - fdepth, fdepth))

    return cutters


def _divider_lattice_cutters(p: dict, lattice: dict) -> list[Part.Shape]:
    dt = float(p["divider_thickness"])
    a = float(lattice["hex_across_flats"])
    web = float(lattice["web"])
    cutters: list[Part.Shape] = []
    for y, z in _hex_cells(
        float(lattice["divider_y_min"]),
        float(lattice["divider_y_max"]),
        float(lattice["divider_z_min"]),
        float(lattice["divider_z_max"]),
        a,
        web,
    ):
        cutters.append(_hex_cutter("yz", y, z, a, -1.0, dt))
    return cutters


def build_box(p: dict, lattice: dict | None = None) -> Part.Shape:
    W = float(p["outer_width"])
    D = float(p["outer_depth"])
    H = float(p["back_height"])
    h = float(p["front_height"])
    t = float(p["wall_thickness"])
    bt = float(p["bottom_thickness"])
    R = float(p["corner_radius"])
    spacing = float(p["keyhole_spacing"])
    entry_d = float(p["keyhole_entry_diameter"])
    slot_w = float(p["keyhole_slot_width"])
    entry_z = float(p["keyhole_entry_z"])
    travel = float(p["keyhole_travel"])
    pad_w = float(p["keyhole_pad_width"])
    pad_t = float(p["keyhole_pad_thickness"])
    gw = float(p["groove_width"])
    gd = float(p["groove_depth"])
    ratios = [float(v) for v in p["divider_positions_ratio"]]

    margin = 2.0

    # 1. Rounded plan prism, then cut the sloped top (front low, back high).
    shape = _rounded_rect_face(W, D, R).extrude(App.Vector(0.0, 0.0, H))
    shape = shape.cut(_slope_wedge_solid(W, D, H, h, margin))
    _check_stage_valid(shape, "sloped outer body")

    # 2. Hollow it with an inward-offset rounded rectangle; R - t keeps the
    #    wall thickness constant around the corners.
    cavity = _rounded_rect_face(W - 2.0 * t, D - 2.0 * t, R - t, t, t, bt).extrude(
        App.Vector(0.0, 0.0, H + margin - bt)
    )
    shape = shape.cut(cavity)
    _check_stage_valid(shape, "open-top shell")

    # 3. Fuse the two keyhole reinforcement pads into the back wall.
    pad = _pad_geometry(p)
    pads = []
    for xc in _keyhole_centers(W, spacing):
        pads.append(
            Part.makeBox(
                pad_w,
                pad_t + 0.6,
                pad["height"],
                App.Vector(xc - pad_w / 2.0, D - t - pad_t, pad["z0"]),
            )
        )
    shape = shape.fuse(Part.makeCompound(pads)).removeSplitter()
    _check_stage_valid(shape, "keyhole pad fuse")

    # 4. Cut the vertical divider grooves in the front and back walls.
    cutters = []
    z_bottom = bt - 0.2
    z_height = H + margin - z_bottom
    for ratio in ratios:
        xc = ratio * W
        x0 = xc - gw / 2.0
        cutters.append(Part.makeBox(gw, gd, z_height, App.Vector(x0, t - gd, z_bottom)))
        cutters.append(Part.makeBox(gw, gd, z_height, App.Vector(x0, D - t, z_bottom)))

    # 5. Cut the keyhole slots through pads and back wall.
    entry_r = entry_d / 2.0
    y0 = D - t - pad_t - margin
    y_len = (D + margin) - y0
    slot_top = entry_z + travel
    for xc in _keyhole_centers(W, spacing):
        bore = Part.makeCylinder(
            entry_r,
            y_len,
            App.Vector(xc, y0, entry_z),
            App.Vector(0.0, 1.0, 0.0),
        )
        slot = Part.makeBox(
            slot_w,
            y_len,
            slot_top - entry_z,
            App.Vector(xc - slot_w / 2.0, y0, entry_z),
        )
        cutters.append(bore.fuse(slot))

    shape = shape.cut(Part.makeCompound(cutters)).removeSplitter()
    _check_stage_valid(shape, "grooves + keyholes")

    if lattice and bool(lattice.get("enabled", False)):
        lattice_cutters = _box_lattice_cutters(p, lattice)
        if lattice_cutters:
            shape = shape.cut(Part.makeCompound(lattice_cutters)).removeSplitter()
            _check_stage_valid(shape, "wall lattice")

    if not shape.isValid():
        raise RuntimeError("Final box shape is invalid")
    _check_single_solid(shape, "box")
    bb = shape.BoundBox
    if abs(bb.XLength - W) > 1e-3 or abs(bb.YLength - D) > 1e-3 or abs(bb.ZLength - H) > 1e-3:
        raise RuntimeError(
            f"Box bounding box {bb.XLength:.3f} x {bb.YLength:.3f} x {bb.ZLength:.3f} "
            f"does not match {W:.3f} x {D:.3f} x {H:.3f}"
        )
    return shape


def build_divider(p: dict, lattice: dict | None = None) -> Part.Shape:
    D = float(p["outer_depth"])
    H = float(p["back_height"])
    h = float(p["front_height"])
    t = float(p["wall_thickness"])
    bt = float(p["bottom_thickness"])
    dt = float(p["divider_thickness"])
    gd = float(p["groove_depth"])
    clear = float(p["divider_side_clearance"])
    top_clear = float(p["divider_top_clearance"])

    y_front = t - (gd - clear)
    y_back = D - t + (gd - clear)
    z_front = _slope_z(y_front, D, H, h) - bt - top_clear
    z_back = _slope_z(y_back, D, H, h) - bt - top_clear

    pts = [
        App.Vector(0.0, y_front, 0.0),
        App.Vector(0.0, y_back, 0.0),
        App.Vector(0.0, y_back, z_back),
        App.Vector(0.0, y_front, z_front),
    ]
    shape = Part.Face(Part.makePolygon(pts + [pts[0]])).extrude(App.Vector(dt, 0.0, 0.0))

    if lattice and bool(lattice.get("enabled", False)):
        lattice_cutters = _divider_lattice_cutters(p, lattice)
        if lattice_cutters:
            shape = shape.cut(Part.makeCompound(lattice_cutters)).removeSplitter()
            _check_stage_valid(shape, "divider lattice")

    if not shape.isValid():
        raise RuntimeError("Divider shape is invalid")
    _check_single_solid(shape, "divider")
    return shape


def _check_stage_valid(shape: Part.Shape, stage: str) -> None:
    if not shape.isValid():
        raise RuntimeError(f"{stage}: invalid shape")


def _check_single_solid(shape: Part.Shape, name: str) -> None:
    if shape.isNull() or not shape.isValid():
        raise RuntimeError(f"{name} is null or invalid")
    try:
        shape.check(True)
    except Exception as exc:  # noqa: BLE001 - surface the B-Rep problem
        raise RuntimeError(f"{name} failed B-Rep check: {exc}") from exc
    if len(shape.Solids) != 1:
        raise RuntimeError(f"{name} should contain exactly 1 solid, got {len(shape.Solids)}")


# ---------------------------------------------------------------------------
# Export / display
# ---------------------------------------------------------------------------
def export_step_stl(obj, out_dir: str, basename: str, linear: float, angular: float) -> dict[str, str]:
    step_path = os.path.join(out_dir, f"{basename}.step")
    stl_path = os.path.join(out_dir, f"{basename}.stl")
    # FreeCAD defaults to "write.surfacecurve.mode" = 0, which omits pcurves.
    # STEP files with inclined planes cutting cylindrical corner faces then fail
    # a strict BOP check after re-import. Mode 1 writes the pcurves so the
    # exported STEP round-trips cleanly.
    Part.setStaticValue("write.surfacecurve.mode", 1)
    Part.export([obj], step_path)
    mesh = MeshPart.meshFromShape(
        Shape=obj.Shape,
        LinearDeflection=linear,
        AngularDeflection=angular,
        Relative=False,
    )
    mesh.write(stl_path)
    return {"step": step_path, "stl": stl_path}


def style_object(obj, rgb: tuple[float, float, float]) -> None:
    if not getattr(App, "GuiUp", False):
        return
    view = getattr(obj, "ViewObject", None)
    if view is None:
        return
    view.ShapeColor = rgb
    view.LineColor = (0.15, 0.15, 0.15)
    view.Transparency = 0


def _settle_gui(seconds: float = 0.8) -> None:
    """Let FreeCAD's animated camera changes finish in a hidden GUI."""
    if not getattr(App, "GuiUp", False):
        return
    try:
        from PySide6 import QtWidgets

        deadline = time.time() + seconds
        while time.time() < deadline:
            QtWidgets.QApplication.processEvents()
            time.sleep(0.02)
    except Exception:  # noqa: BLE001 - best effort only
        pass
    try:
        import FreeCADGui as Gui

        Gui.updateGui()
    except Exception:  # noqa: BLE001
        pass


def _active_view(doc):
    if not getattr(App, "GuiUp", False):
        return None
    import FreeCADGui as Gui

    gui_doc = Gui.getDocument(doc.Name)
    if gui_doc is None:
        return None
    view = gui_doc.activeView()
    if view is None:
        views = gui_doc.mdiViewsOfType("Gui::View3DInventor")
        view = views[0] if views else None
    return view


def set_view(doc, orientation: str = "isometric"):
    """Switch the 3D view and fit the model, waiting for camera animation."""
    view = _active_view(doc)
    if view is None:
        return None
    if orientation == "top":
        view.viewTop()
    elif orientation == "right":
        view.viewRight()
    elif orientation == "front":
        view.viewFront()
    else:
        view.viewIsometric()
    _settle_gui(0.9)
    view.fitAll()
    _settle_gui(0.4)
    return view


def _crop_preview(path: str, margin_ratio: float = 0.06) -> None:
    """Trim the white border so the part fills the preview frame."""
    try:
        from PIL import Image, ImageChops

        image = Image.open(path).convert("RGB")
        background = Image.new("RGB", image.size, (255, 255, 255))
        bbox = ImageChops.difference(image, background).getbbox()
        if bbox is None:
            return
        pad = int(max(image.size) * margin_ratio)
        box = (
            max(0, bbox[0] - pad),
            max(0, bbox[1] - pad),
            min(image.width, bbox[2] + pad),
            min(image.height, bbox[3] + pad),
        )
        image.crop(box).save(path)
    except Exception:  # noqa: BLE001 - cropping is optional
        pass


def save_preview(doc, path: str, orientation: str = "isometric", width: int = 1600, height: int = 1200) -> bool:
    view = set_view(doc, orientation)
    if view is None:
        return False
    try:
        view.saveImage(path, width, height, "White")
        if os.path.isfile(path):
            _crop_preview(path)
        return os.path.isfile(path)
    except Exception as exc:  # noqa: BLE001 - preview is a nice-to-have
        print(f"[WARN] Preview render failed: {exc}")
        return False


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="Build the parametric wall storage box.")
    parser.add_argument("--spec", default=DEFAULT_SPEC_PATH, help="Path to the JSON spec.")
    parser.add_argument(
        "--out-dir",
        default=os.path.join(PROJECT_ROOT, "output"),
        help="Directory for .step, .stl, .FCStd and preview files.",
    )
    parser.add_argument("--no-fcstd", action="store_true", help="Skip the .FCStd export.")
    parser.add_argument("--no-preview", action="store_true", help="Skip the preview PNGs.")
    args = parser.parse_args()

    spec = load_spec(args.spec)
    p = spec["parameters"]
    lattice = spec.get("lattice", {})
    validate_parameters(p)
    validate_lattice(p, lattice)

    W = float(p["outer_width"])
    bt = float(p["bottom_thickness"])
    dt = float(p["divider_thickness"])
    ratios = [float(v) for v in p["divider_positions_ratio"]]
    export_cfg = spec.get("export", {})
    linear = float(export_cfg.get("stl_linear_deflection", 0.05))
    angular = float(export_cfg.get("stl_angular_deflection", 0.1))

    common_export.init_hidden_gui()
    doc = App.activeDocument() or App.newDocument("WallStorageBox")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)
    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui

        Gui.updateGui()

    box_shape = build_box(p, lattice)
    divider_shape = build_divider(p, lattice)

    box_obj = doc.addObject("Part::Feature", "WallStorageBox")
    box_obj.Shape = box_shape
    divider_obj = doc.addObject("Part::Feature", "Divider_1")
    divider_obj.Shape = divider_shape
    doc.recompute()

    os.makedirs(args.out_dir, exist_ok=True)
    box_files = export_step_stl(box_obj, args.out_dir, spec["part_name"], linear, angular)
    divider_files = export_step_stl(divider_obj, args.out_dir, "divider", linear, angular)

    # Place both dividers in the grooves for the FCStd assembly view.
    divider_obj.Placement.Base = App.Vector(ratios[0] * W - dt / 2.0, 0.0, bt)
    divider_obj2 = doc.addObject("Part::Feature", "Divider_2")
    divider_obj2.Shape = divider_shape
    divider_obj2.Placement.Base = App.Vector(ratios[1] * W - dt / 2.0, 0.0, bt)
    doc.recompute()

    style_object(box_obj, (0.82, 0.83, 0.85))
    style_object(divider_obj, (0.95, 0.55, 0.20))
    style_object(divider_obj2, (0.95, 0.55, 0.20))

    fcstd_path = os.path.join(args.out_dir, f"{spec['part_name']}.FCStd")
    preview_paths = []
    if not args.no_preview and bool(export_cfg.get("preview_png", True)):
        for filename, orientation in (
            ("wall_storage_box_preview.png", "isometric"),
            ("wall_storage_box_top.png", "top"),
            ("wall_storage_box_side.png", "right"),
        ):
            path = os.path.join(args.out_dir, filename)
            if save_preview(doc, path, orientation):
                preview_paths.append(path)

    # Image rendering can reset view-provider colors and leaves the camera on
    # the last preview angle, so restyle and return to the hero view before
    # writing the .FCStd that the user will open.
    style_object(box_obj, (0.82, 0.83, 0.85))
    style_object(divider_obj, (0.95, 0.55, 0.20))
    style_object(divider_obj2, (0.95, 0.55, 0.20))
    set_view(doc, "isometric")

    if not args.no_fcstd:
        if _active_view(doc) is None:
            print(
                "[WARN] No active 3D view in this process; keeping the existing "
                ".FCStd (run the script directly in FreeCAD's Python to refresh it)."
            )
        else:
            doc.saveAs(fcstd_path)
            # FreeCAD writes a timestamped .FCBak next to the saved document.
            for backup in glob.glob(os.path.join(args.out_dir, "*.FCBak")):
                try:
                    os.remove(backup)
                except OSError:
                    pass

    bb = box_shape.BoundBox
    print("[OK] Parametric wall storage box")
    print(f"     outer size      : {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm")
    print(f"     box volume      : {box_shape.Volume / 1000.0:.1f} cm^3")
    print(f"     divider volume  : {divider_shape.Volume / 1000.0:.1f} cm^3")
    print(f"     STEP            : {box_files['step']}")
    print(f"     STL             : {box_files['stl']}")
    print(f"     divider STEP    : {divider_files['step']}")
    print(f"     divider STL     : {divider_files['stl']}")
    if os.path.isfile(fcstd_path):
        print(f"     FCStd           : {fcstd_path}")
    for path in preview_paths:
        print(f"     preview         : {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

