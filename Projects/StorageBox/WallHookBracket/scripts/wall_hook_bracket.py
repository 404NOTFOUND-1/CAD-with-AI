"""Wall-mounted hook bracket for the WallStorageBox (FreeCAD 1.1.4).

The original storage box has two M4 keyhole slots on its back:
  * entry hole Ø9, slot width 4.6, slot travel 16 mm
  * 110 mm between the two keyholes
  * back wall + reinforcement pad = 5.4 mm of keyhole tunnel

This bracket replaces two individual wall screws with a single rigid plate:
  * 160 x 58 x 8 mm rounded plate, hidden behind the 200 x 75 mm box
  * two mushroom posts 110 mm apart, with a Ø4 shank and Ø8 head
  * four countersunk M4 wall-screw holes

The box is lifted over the two heads and lowered 16 mm, exactly as it would
slide onto two screws. The bracket is printed with its back on the bed and the
posts pointing up; no supports are needed.

Outputs:
  wall_hook_bracket.step / .stl     (print orientation)
  wall_hook_bracket.FCStd           (bracket + box assembly view)
  wall_hook_bracket_preview.png     (bracket alone)
  wall_hook_bracket_assembly.png    (ghosted box on the bracket)

Run:
  D:\\SOFTWARE\\FreeCAD\\bin\\python.exe wall_hook_bracket.py --out-dir <dir>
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

DEFAULT_SPEC_PATH = os.path.join(PROJECT_ROOT, "specs", "wall_hook_bracket.json")
DEFAULT_BOX_STEP = os.path.normpath(
    os.path.join(PROJECT_ROOT, "..", "WallStorageBox", "output", "wall_storage_box.step")
)
DEFAULT_DIVIDER_STEP = os.path.normpath(
    os.path.join(PROJECT_ROOT, "..", "WallStorageBox", "output", "divider.step")
)
EPS = 1e-6


# ---------------------------------------------------------------------------
# Spec helpers
# ---------------------------------------------------------------------------
def load_spec(spec_path: str) -> dict:
    with open(spec_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def derive(p: dict, interface: dict) -> dict:
    """Derive the post profile and screw layout from the interface values."""
    W = float(p["plate_width"])
    H = float(p["plate_height"])
    T = float(p["plate_thickness"])
    R = float(p["corner_radius"])
    spacing = float(p["post_spacing"])
    top_margin = float(p["post_top_margin"])
    shank_d = float(p["post_shank_diameter"])
    head_d = float(p["post_head_diameter"])
    head_t = float(p["post_head_thickness"])
    chamfer = float(p["post_head_chamfer"])
    screw_d = float(p["wall_screw_diameter"])
    cs_d = float(p["wall_screw_countersink_diameter"])
    inset_x = float(p["wall_screw_inset_x"])
    inset_y = float(p["wall_screw_inset_y"])
    tunnel = float(interface["box_back_wall_plus_pad"])

    post_x = [W / 2.0 - spacing / 2.0, W / 2.0 + spacing / 2.0]
    post_y = H - top_margin

    # The head shoulder sits just inside the box's keyhole pad; the box can
    # move 0.2 mm before the head catches, which keeps the slide free.
    head_back = T + tunnel + float(interface["post_shoulder_clearance"])
    head_front = head_back + head_t
    # The shank is deliberately straight: the keyhole slot is only 4.6 mm
    # wide, so any flared foot would collide with the slot walls inside the
    # box back. The straight Ø4 shank passes the slot with 0.3 mm per side.
    shank_start = T - 0.5
    shank_len = head_back - shank_start
    shank_r = shank_d / 2.0
    head_r = head_d / 2.0

    # Four countersunk wall screws, kept inboard of the edge posts.
    screws = [
        (inset_x, inset_y),
        (W - inset_x, inset_y),
        (inset_x, H - inset_y),
        (W - inset_x, H - inset_y),
    ]

    return {
        "W": W,
        "H": H,
        "T": T,
        "R": R,
        "spacing": spacing,
        "post_x": post_x,
        "post_y": post_y,
        "head_back": head_back,
        "head_front": head_front,
        "shank_start": shank_start,
        "shank_len": shank_len,
        "shank_r": shank_r,
        "head_r": head_r,
        "head_t": head_t,
        "chamfer": chamfer,
        "screws": screws,
        "screw_d": screw_d,
        "cs_d": cs_d,
        "cs_depth": (cs_d - screw_d) / 2.0,
        "inset_x": inset_x,
        "inset_y": inset_y,
        "tunnel": tunnel,
    }


def validate(p: dict, interface: dict, g: dict) -> None:
    def require(cond: bool, message: str) -> None:
        if not cond:
            raise ValueError(f"Invalid parameters: {message}")

    W, H, T, R = g["W"], g["H"], g["T"], g["R"]
    entry_d = float(interface["keyhole_entry_diameter"])
    slot_w = float(interface["keyhole_slot_width"])
    travel = float(interface["keyhole_travel"])
    spacing = float(interface["keyhole_spacing"])
    post_y = g["post_y"]
    head_r = g["head_r"]
    shank_r = g["shank_r"]
    head_back = g["head_back"]
    head_front = g["head_front"]
    cs_r = g["cs_d"] / 2.0
    screw_r = g["screw_d"] / 2.0

    require(W > 80.0 and H > 30.0 and T > 4.0, "plate is too small")
    require(0.0 < R < min(W, H) / 2.0, "corner_radius does not fit")
    require(0.0 < H - 2.0 * R, "plate is too short for the corner radii")
    require(abs(spacing - float(p["post_spacing"])) < 0.01, "interface and parameter post spacing differ")
    require(spacing < W - 2.0 * (head_r + 2.0), "posts do not fit on the plate")
    require(g["post_x"][0] - head_r > 1.0, "post head is too close to the plate edge")
    require(g["post_x"][1] + head_r < W - 1.0, "post head is too close to the plate edge")
    require(post_y - head_r > 1.0 and post_y + head_r < H - 1.0, "post head is too close to the plate edge")
    require(g["post_x"][0] + g["head_r"] < g["post_x"][1] - g["head_r"] - 2.0, "posts overlap")

    require(0.0 < shank_r < head_r, "shank must be smaller than the head")
    require(g["head_back"] > T + g["tunnel"], "head shoulder does not reach through the box wall")
    require(g["shank_len"] > 1.0, "shank is too short")
    require(0.0 < g["chamfer"] < g["head_t"] - 0.2, "head chamfer is too large")
    require(head_front - T < 12.0, "post is too long for the box interior")
    require(g["head_front"] < head_back + 3.0, "head is too thick")

    # Keyhole fit: the head passes the entry, the shank passes the slot, but
    # the head cannot pass the slot.
    require(g["head_r"] * 2.0 < entry_d, "post head does not fit through the keyhole entry")
    require(g["shank_r"] * 2.0 < slot_w, "post shank does not fit the keyhole slot")
    require(g["head_r"] * 2.0 > slot_w + 2.0, "post head is too small to retain the box")
    fit = float(interface["post_fit_clearance"])
    require((slot_w - g["shank_r"] * 2.0) / 2.0 >= fit - 0.05, "shank/slot clearance is below the interface fit")
    require((entry_d - g["head_r"] * 2.0) / 2.0 >= fit, "head/entry clearance is below the interface fit")
    require(travel > 0.0, "keyhole travel must be positive")
    slot_top = float(interface["box_keyhole_slot_top"])
    pad_bottom = float(interface["box_keyhole_pad_bottom"])
    pad_top = float(interface["box_keyhole_pad_top"])
    post_center = slot_top - shank_r
    require(post_center > pad_bottom + head_r + 1.0, "post is below the keyhole pad")
    require(post_center + head_r < pad_top - 1.0, "post head is above the keyhole pad")

    # Wall screws: countersink must not break through, and holes must clear
    # both the corner radii and the posts.
    require(g["cs_depth"] < T - 1.0, "countersink is too deep for the plate")
    require(g["inset_x"] > cs_r + 1.0, "wall screw is too close to the plate edge")
    require(g["inset_y"] > cs_r + 1.0, "wall screw is too close to the plate edge")
    for sx, sy in g["screws"]:
        require(sx > cs_r + 1.0 and sx < W - cs_r - 1.0, "wall screw is outside the plate")
        require(sy > cs_r + 1.0 and sy < H - cs_r - 1.0, "wall screw is outside the plate")
        for px in g["post_x"]:
            dist = ((sx - px) ** 2 + (sy - g["post_y"]) ** 2) ** 0.5
            require(dist > cs_r + g["head_r"] + 0.5, "wall screw collides with a post")


# ---------------------------------------------------------------------------
# Geometry
# ---------------------------------------------------------------------------
def build_plate(g: dict) -> Part.Shape:
    plate = Part.makeBox(g["W"], g["H"], g["T"])
    edges = []
    for edge in plate.Edges:
        if not isinstance(edge.Curve, Part.Line):
            continue
        if abs(abs(edge.Curve.Direction.z) - 1.0) > 1e-6:
            continue
        bb = edge.BoundBox
        if bb.XLength < 1e-6 and bb.YLength < 1e-6:
            edges.append(edge)
    if len(edges) != 4:
        raise RuntimeError(f"Expected 4 vertical plate edges, found {len(edges)}")
    return plate.makeFillet(g["R"], edges)


def build_post(g: dict, x: float, y: float) -> Part.Shape:
    shank = Part.makeCylinder(
        g["shank_r"],
        g["shank_len"],
        App.Vector(x, y, g["shank_start"]),
        App.Vector(0.0, 0.0, 1.0),
    )
    head_cyl_len = g["head_t"] - g["chamfer"]
    head_cyl = Part.makeCylinder(
        g["head_r"],
        head_cyl_len,
        App.Vector(x, y, g["head_back"]),
        App.Vector(0.0, 0.0, 1.0),
    )
    head_cone = Part.makeCone(
        g["head_r"],
        g["head_r"] - g["chamfer"],
        g["chamfer"],
        App.Vector(x, y, g["head_back"] + head_cyl_len),
        App.Vector(0.0, 0.0, 1.0),
    )
    return shank.fuse(head_cyl).fuse(head_cone).removeSplitter()


def validate_lattice(g: dict, lattice: dict) -> None:
    if not lattice or not bool(lattice.get("enabled", False)):
        return

    def require(cond: bool, message: str) -> None:
        if not cond:
            raise ValueError(f"Invalid lattice parameters: {message}")

    W, H, R = g["W"], g["H"], g["R"]
    a = float(lattice["hex_across_flats"])
    web = float(lattice["web"])
    border = float(lattice["border"])
    require(a > 4.0, "hex_across_flats is too small")
    require(web > 1.2, "lattice web is too thin")
    require(border >= R, "lattice border is inside the plate corner radius")
    require(float(lattice["lower_y_min"]) > border, "lower lattice starts too low")
    require(float(lattice["lower_y_max"]) < g["post_y"] - a, "lower lattice reaches the posts")
    require(float(lattice["lower_y_max"]) < H - border, "lower lattice reaches the top edge")
    require(float(lattice["upper_x_min"]) > border and float(lattice["upper_x_max"]) < W - border,
            "upper lattice is outside the plate")
    require(float(lattice["upper_y_min"]) >= float(lattice["lower_y_max"]) + 2.0,
            "upper and lower lattice regions overlap")
    require(float(lattice["upper_y_max"]) <= H - border + 1e-6, "upper lattice reaches the top edge")


def _hex_cells(
    u_min: float,
    u_max: float,
    v_min: float,
    v_max: float,
    across_flats: float,
    web: float,
) -> list[tuple[float, float]]:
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


def _hex_plate_cutter(x: float, y: float, across_flats: float, thickness: float) -> Part.Shape:
    radius = across_flats / math.sqrt(3.0)
    pts = [
        App.Vector(
            x + radius * math.cos(k * math.pi / 3.0),
            y + radius * math.sin(k * math.pi / 3.0),
            -1.0,
        )
        for k in range(6)
    ]
    face = Part.Face(Part.makePolygon(pts + [pts[0]]))
    return face.extrude(App.Vector(0.0, 0.0, thickness + 2.0))


def _bracket_lattice_cutters(g: dict, lattice: dict) -> list[Part.Shape]:
    a = float(lattice["hex_across_flats"])
    web = float(lattice["web"])
    border = float(lattice["border"])
    hex_r = a / math.sqrt(3.0)
    keepout = hex_r + max(g["head_r"], g["cs_d"] / 2.0) + 5.0
    cells: list[tuple[float, float]] = []

    lower_y0 = float(lattice["lower_y_min"])
    lower_y1 = float(lattice["lower_y_max"])
    lower_x0 = g["R"] + border
    lower_x1 = g["W"] - g["R"] - border
    cells.extend(_hex_cells(lower_x0, lower_x1, lower_y0, lower_y1, a, web))

    upper_y0 = float(lattice["upper_y_min"])
    upper_y1 = float(lattice["upper_y_max"])
    cells.extend(
        _hex_cells(
            float(lattice["upper_x_min"]),
            float(lattice["upper_x_max"]),
            upper_y0,
            upper_y1,
            a,
            web,
        )
    )

    cutters: list[Part.Shape] = []
    for x, y in cells:
        if any(math.hypot(x - px, y - g["post_y"]) < keepout for px in g["post_x"]):
            continue
        if any(math.hypot(x - sx, y - sy) < keepout for sx, sy in g["screws"]):
            continue
        cutters.append(_hex_plate_cutter(x, y, a, g["T"]))
    return cutters


def build_bracket(g: dict, lattice: dict | None = None) -> Part.Shape:
    shape = build_plate(g)
    posts = [build_post(g, x, g["post_y"]) for x in g["post_x"]]
    shape = shape.fuse(Part.makeCompound(posts)).removeSplitter()

    cutters = []
    for sx, sy in g["screws"]:
        cutters.append(
            Part.makeCylinder(
                g["screw_d"] / 2.0,
                g["T"] + 2.0,
                App.Vector(sx, sy, -1.0),
                App.Vector(0.0, 0.0, 1.0),
            )
        )
        # 90 degree countersink, open at the front face of the plate.
        cutters.append(
            Part.makeCone(
                g["cs_d"] / 2.0,
                g["screw_d"] / 2.0,
                g["cs_depth"],
                App.Vector(sx, sy, g["T"]),
                App.Vector(0.0, 0.0, -1.0),
            )
        )
        cutters.append(
            Part.makeCylinder(
                g["cs_d"] / 2.0,
                1.0,
                App.Vector(sx, sy, g["T"]),
                App.Vector(0.0, 0.0, 1.0),
            )
        )

    shape = shape.cut(Part.makeCompound(cutters)).removeSplitter()

    if lattice and bool(lattice.get("enabled", False)):
        lattice_cutters = _bracket_lattice_cutters(g, lattice)
        if lattice_cutters:
            shape = shape.cut(Part.makeCompound(lattice_cutters)).removeSplitter()

    if shape.isNull() or not shape.isValid():
        raise RuntimeError("Bracket shape is null or invalid")
    try:
        shape.check(True)
    except Exception as exc:  # noqa: BLE001 - surface the B-Rep problem
        raise RuntimeError(f"Bracket failed B-Rep check: {exc}") from exc
    if len(shape.Solids) != 1:
        raise RuntimeError(f"Bracket should be 1 solid, got {len(shape.Solids)}")
    return shape


# ---------------------------------------------------------------------------
# Export / display
# ---------------------------------------------------------------------------
def export_step_stl(obj, out_dir: str, basename: str, linear: float, angular: float) -> dict[str, str]:
    step_path = os.path.join(out_dir, f"{basename}.step")
    stl_path = os.path.join(out_dir, f"{basename}.stl")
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


def style_object(obj, rgb: tuple[float, float, float], transparency: int = 0) -> None:
    if not getattr(App, "GuiUp", False):
        return
    view = getattr(obj, "ViewObject", None)
    if view is None:
        return
    view.ShapeColor = rgb
    view.LineColor = (0.15, 0.15, 0.15)
    view.Transparency = transparency


def add_divider_set(doc, shape, xs, y: float, z: float, rgb, prefix: str = "Divider"):
    """Add two divider objects at the given X positions."""
    objects = []
    for index, x in enumerate(xs):
        obj = doc.addObject("Part::Feature", f"{prefix}_{index + 1}")
        obj.Shape = shape
        obj.Placement.Base = App.Vector(float(x), y, z)
        style_object(obj, rgb)
        objects.append(obj)
    return objects


def _settle_gui(seconds: float = 0.8) -> None:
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


def save_preview(doc, path: str, width: int = 1600, height: int = 1200) -> bool:
    view = set_view(doc, "isometric")
    if view is None:
        return False
    try:
        view.saveImage(path, width, height, "White")
        if os.path.isfile(path):
            _crop_preview(path)
        return os.path.isfile(path)
    except Exception as exc:  # noqa: BLE001 - preview is optional
        print(f"[WARN] Preview render failed: {exc}")
        return False


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> int:
    parser = argparse.ArgumentParser(description="Build the wall hook bracket for WallStorageBox.")
    parser.add_argument("--spec", default=DEFAULT_SPEC_PATH, help="Path to the JSON spec.")
    parser.add_argument(
        "--out-dir",
        default=os.path.join(PROJECT_ROOT, "output"),
        help="Directory for .step, .stl, .FCStd and preview files.",
    )
    parser.add_argument("--box-step", default=DEFAULT_BOX_STEP, help="WallStorageBox STEP for the assembly view.")
    parser.add_argument("--divider-step", default=None, help="Divider STEP for the assembly view.")
    parser.add_argument("--no-box", action="store_true", help="Build the bracket without the assembly view.")
    parser.add_argument("--no-divider", action="store_true", help="Exclude dividers from the assembly view.")
    parser.add_argument("--no-fcstd", action="store_true", help="Skip the .FCStd export.")
    parser.add_argument("--no-preview", action="store_true", help="Skip the preview PNGs.")
    args = parser.parse_args()

    spec = load_spec(args.spec)
    p = spec["parameters"]
    interface = spec.get("interface", {})
    lattice = spec.get("lattice", {})
    g = derive(p, interface)
    validate(p, interface, g)
    validate_lattice(g, lattice)

    export_cfg = spec.get("export", {})
    linear = float(export_cfg.get("stl_linear_deflection", 0.05))
    angular = float(export_cfg.get("stl_angular_deflection", 0.1))

    common_export.init_hidden_gui()
    doc = App.activeDocument() or App.newDocument("WallHookBracket")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)
    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui

        Gui.updateGui()

    bracket_shape = build_bracket(g, lattice)
    bracket_obj = doc.addObject("Part::Feature", "WallHookBracket")
    bracket_obj.Shape = bracket_shape
    doc.recompute()

    os.makedirs(args.out_dir, exist_ok=True)
    bracket_files = export_step_stl(bracket_obj, args.out_dir, spec["part_name"], linear, angular)

    style_object(bracket_obj, (0.95, 0.55, 0.20))
    preview_paths = []
    if not args.no_preview and bool(export_cfg.get("preview_png", True)):
        path = os.path.join(args.out_dir, "wall_hook_bracket_preview.png")
        if save_preview(doc, path):
            preview_paths.append(path)

    # ---- assembly with the storage box and its two dividers ----------------
    assembly = spec.get("assembly", {})
    divider_xs = [float(v) for v in assembly.get("divider_x", [65.56, 132.24])]
    divider_z = float(assembly.get("divider_z", 3.0))
    divider_rgb = (0.86, 0.62, 0.32)

    box_obj = None
    box_cut_obj = None
    divider_shape = None
    divider_cut_objs = []
    box_path = os.path.normpath(args.box_step)
    cut_tool = None
    if not args.no_box and os.path.isfile(box_path):
        try:
            box_shape = Part.read(box_path)
            if not box_shape.isNull():
                box_obj = doc.addObject("Part::Feature", "StorageBox")
                box_obj.Shape = box_shape
                # The box back rests on the bracket's front face.
                box_obj.Placement.Base = App.Vector(0.0, -g["T"], 0.0)
                style_object(box_obj, (0.82, 0.83, 0.85), transparency=80)
                doc.recompute()

                if not args.no_divider:
                    divider_path = args.divider_step or spec.get("target_divider", DEFAULT_DIVIDER_STEP)
                    divider_path = os.path.normpath(divider_path)
                    if not os.path.isabs(divider_path):
                        divider_path = os.path.normpath(os.path.join(PROJECT_ROOT, divider_path))
                    if os.path.isfile(divider_path):
                        try:
                            divider_shape = Part.read(divider_path)
                            if divider_shape.isNull():
                                divider_shape = None
                        except Exception as exc:  # noqa: BLE001 - dividers are optional
                            print(f"[WARN] Could not load the divider STEP: {exc}")
                            divider_shape = None
                    else:
                        print(f"[WARN] Divider STEP not found: {divider_path}")

                # For the assembly image, render a half-depth section so the
                # posts, keyhole pads and dividers are visible.
                if not args.no_preview and getattr(App, "GuiUp", False):
                    if getattr(box_obj, "ViewObject", None) is not None:
                        box_obj.ViewObject.Visibility = False
                    cut_tool = Part.makeBox(260.0, 55.0, 100.0, App.Vector(-30.0, -10.0, -10.0))
                    cut_shape = box_shape.cut(cut_tool)
                    if cut_shape.isValid() and len(cut_shape.Solids) == 1:
                        box_cut_obj = doc.addObject("Part::Feature", "StorageBox_Section")
                        box_cut_obj.Shape = cut_shape
                        box_cut_obj.Placement.Base = box_obj.Placement.Base
                        style_object(box_cut_obj, (0.82, 0.83, 0.85), transparency=0)
                        doc.recompute()
                    if divider_shape is not None:
                        cut_divider_shape = divider_shape.cut(cut_tool)
                        if cut_divider_shape.isValid() and len(cut_divider_shape.Solids) == 1:
                            divider_cut_objs = add_divider_set(
                                doc,
                                cut_divider_shape,
                                divider_xs,
                                -g["T"],
                                divider_z,
                                divider_rgb,
                                "Divider_Section",
                            )
                            doc.recompute()
        except Exception as exc:  # noqa: BLE001 - assembly is optional
            print(f"[WARN] Could not load the box STEP for the assembly view: {exc}")
            box_obj = None

    # The shank's top must sit against the top edge of the keyhole slot, so the
    # post centre is one shank radius below the slot top.
    post_center_z = float(interface["box_keyhole_slot_top"]) - g["shank_r"]
    bracket_bottom_z = post_center_z - g["post_y"]
    bracket_obj.Placement = App.Placement(
        App.Vector(
            float(assembly.get("bracket_left_x", 20.0)),
            float(assembly.get("wall_plane_y", 90.0)),
            bracket_bottom_z,
        ),
        App.Rotation(App.Vector(1.0, 0.0, 0.0), 90.0),
    )
    doc.recompute()

    if box_obj is not None and not args.no_preview and bool(export_cfg.get("preview_png", True)):
        path = os.path.join(args.out_dir, "wall_hook_bracket_assembly.png")
        if save_preview(doc, path):
            preview_paths.append(path)

    # Drop the temporary section, restore the full box, and add the two full
    # dividers for the .FCStd assembly.
    for obj in divider_cut_objs:
        doc.removeObject(obj.Name)
    divider_cut_objs = []
    if box_cut_obj is not None:
        doc.removeObject(box_cut_obj.Name)
        box_cut_obj = None
    if box_obj is not None and getattr(App, "GuiUp", False):
        if getattr(box_obj, "ViewObject", None) is not None:
            box_obj.ViewObject.Visibility = True
    if box_obj is not None and divider_shape is not None:
        add_divider_set(doc, divider_shape, divider_xs, -g["T"], divider_z, divider_rgb, "Divider")
    doc.recompute()

    # Return to the assembly's hero view before saving the .FCStd.
    set_view(doc, "isometric")
    fcstd_path = os.path.join(args.out_dir, f"{spec['part_name']}.FCStd")
    if not args.no_fcstd:
        if _active_view(doc) is None:
            print(
                "[WARN] No active 3D view in this process; keeping the existing "
                ".FCStd (run the script directly in FreeCAD's Python to refresh it)."
            )
        else:
            doc.saveAs(fcstd_path)
            for backup in glob.glob(os.path.join(args.out_dir, "*.FCBak")):
                try:
                    os.remove(backup)
                except OSError:
                    pass

    bb = bracket_shape.BoundBox
    print("[OK] Wall hook bracket for WallStorageBox")
    print(f"     bracket size    : {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm")
    print(f"     bracket volume  : {bracket_shape.Volume / 1000.0:.1f} cm^3")
    print(f"     post spacing    : {g['spacing']:.2f} mm")
    print(f"     post protrusion : {g['head_front'] - g['T']:.2f} mm")
    print(f"     head shoulder   : {g['head_back'] - g['T']:.2f} mm from plate front")
    print(
        f"     box drop        : "
        f"{post_center_z - float(interface['keyhole_entry_z']):.2f} mm after sliding down"
    )
    print(f"     STEP            : {bracket_files['step']}")
    print(f"     STL             : {bracket_files['stl']}")
    if box_obj is not None:
        print(f"     box assembly    : {box_path}")
    if os.path.isfile(fcstd_path):
        print(f"     FCStd           : {fcstd_path}")
    for path in preview_paths:
        print(f"     preview         : {path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
