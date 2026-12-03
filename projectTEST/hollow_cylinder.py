"""Parametric cross-lattice hollow cylinder (OD 50 mm, H 25 mm, ID 30 mm) for FreeCAD 1.1.4.

Exports:
- hollow_cylinder.step
- hollow_cylinder.stl
- hollow_cylinder.FCStd
"""

from __future__ import annotations

import argparse
import math
import os
import sys

FREECAD_BIN = os.environ.get("FREECAD_BIN", r"D:\SOFTWARE\FreeCAD\bin")
if os.path.isdir(FREECAD_BIN) and FREECAD_BIN not in sys.path:
    sys.path.insert(0, FREECAD_BIN)

import FreeCAD as App
import MeshPart
import Part

PARAMS = {
    "outer_diameter": 50.0,       # 50 mm
    "inner_diameter": 30.0,       # 30 mm (radius 15 mm)
    "height": 25.0,               # 25 mm
    "cut_margin": 0.5,            # mm extension on both Z ends to avoid coplanar cut issues
    "rim_height": 2.5,            # solid top and bottom ring height (mm)
    "lattice_columns": 12,        # circumferential repeats
    "lattice_rows": 2,            # vertical primary rows (3 staggered layers total)
    "lattice_open_ratio": 0.68,   # cutout span ratio vs. cell half-pitch
    "radial_cut_margin_in": 1.0,  # radial extension past inner wall (mm)
    "radial_cut_margin_out": 0.75,# radial extension past outer wall (mm)
    "stl_linear_deflection": 0.05,
    "stl_angular_deflection": 0.1,
}


def build_diamond_frustum(
    half_ang: float, half_z: float, r_in: float, r_out: float
) -> Part.Shape:
    """Build one radial diamond-frustum cutting tool centered on +X at z=0."""

    def diamond_wire(r: float) -> Part.Wire:
        pts = [
            App.Vector(r, 0.0, -half_z),
            App.Vector(r * math.cos(half_ang), r * math.sin(half_ang), 0.0),
            App.Vector(r, 0.0, half_z),
            App.Vector(r * math.cos(-half_ang), r * math.sin(-half_ang), 0.0),
            App.Vector(r, 0.0, -half_z),
        ]
        return Part.makePolygon(pts)

    return Part.makeLoft([diamond_wire(r_in), diamond_wire(r_out)], True, True)


def build_hollow_cylinder(p: dict) -> Part.Shape:
    """Build a coaxial hollow cylinder with staggered radial diamond cross-lattice wall."""
    outer_r = p["outer_diameter"] / 2.0
    inner_r = p["inner_diameter"] / 2.0
    h = p["height"]
    margin = p["cut_margin"]

    outer_cyl = Part.makeCylinder(
        outer_r, h, App.Vector(0.0, 0.0, 0.0), App.Vector(0.0, 0.0, 1.0)
    )
    inner_cutter = Part.makeCylinder(
        inner_r,
        h + 2.0 * margin,
        App.Vector(0.0, 0.0, -margin),
        App.Vector(0.0, 0.0, 1.0),
    )
    shell = outer_cyl.cut(inner_cutter)

    rim_h = p["rim_height"]
    n_cols = p["lattice_columns"]
    n_rows = p["lattice_rows"]
    ratio = p["lattice_open_ratio"]

    work_h = h - 2.0 * rim_h
    row_step = work_h / n_rows
    col_angle = 2.0 * math.pi / n_cols

    half_ang = ratio * (col_angle / 2.0)
    half_z = ratio * (row_step / 2.0)
    r_cut_in = max(1.0, inner_r - p["radial_cut_margin_in"])
    r_cut_out = outer_r + p["radial_cut_margin_out"]

    base_cutter = build_diamond_frustum(half_ang, half_z, r_cut_in, r_cut_out)
    cutters = []
    num_layers = n_rows * 2 - 1
    z_start = rim_h + row_step / 2.0
    for layer in range(num_layers):
        z_c = z_start + layer * (row_step / 2.0)
        ang_offset = (col_angle / 2.0) if (layer % 2 == 1) else 0.0
        for col in range(n_cols):
            ang_deg = math.degrees(col * col_angle + ang_offset)
            cutter = base_cutter.copy()
            cutter.rotate(App.Vector(0.0, 0.0, 0.0), App.Vector(0.0, 0.0, 1.0), ang_deg)
            cutter.translate(App.Vector(0.0, 0.0, z_c))
            cutters.append(cutter)

    return shell.cut(Part.makeCompound(cutters))


def init_hidden_gui() -> bool:
    """Initialize a hidden FreeCAD GUI so saved .FCStd files include GuiDocument.xml."""
    if getattr(App, "GuiUp", False):
        return True
    try:
        import FreeCADGui as Gui
        Gui.showMainWindow()
        mw = Gui.getMainWindow()
        if mw is not None:
            mw.hide()
        return bool(getattr(App, "GuiUp", False))
    except Exception:
        return False


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build hollow cylinder (OD 50 mm, ID 30 mm, H 25 mm) and export STEP/STL/FCStd."
    )
    parser.add_argument(
        "--out-dir",
        default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "output"),
        help="Output directory for exported files.",
    )
    args = parser.parse_args()

    already_gui = bool(getattr(App, "GuiUp", False))
    init_hidden_gui()

    doc = App.activeDocument() or App.newDocument("HollowCylinderDoc")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)
    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui
        Gui.updateGui()

    shape = build_hollow_cylinder(PARAMS)
    part_obj = doc.addObject("Part::Feature", "HollowCylinder")
    part_obj.Shape = shape
    doc.recompute()

    os.makedirs(args.out_dir, exist_ok=True)
    step_path = os.path.join(args.out_dir, "hollow_cylinder.step")
    stl_path = os.path.join(args.out_dir, "hollow_cylinder.stl")
    fcstd_path = os.path.join(args.out_dir, "hollow_cylinder.FCStd")

    Part.export([part_obj], step_path)
    mesh = MeshPart.meshFromShape(
        Shape=part_obj.Shape,
        LinearDeflection=PARAMS["stl_linear_deflection"],
        AngularDeflection=PARAMS["stl_angular_deflection"],
        Relative=False,
    )
    mesh.write(stl_path)

    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui
        gdoc = Gui.getDocument(doc.Name)
        if gdoc and gdoc.activeView():
            view = gdoc.activeView()
            view.viewIsometric()
            view.fitAll()
            Gui.updateGui()
        elif already_gui:
            Gui.SendMsgToActiveView("ViewFit")

    doc.saveAs(fcstd_path)


if __name__ == "__main__":
    main()
