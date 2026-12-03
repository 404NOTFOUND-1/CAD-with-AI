"""Example 3: Concentric Cylinders & X/Z Multi-Plane Section Slicing in FreeCAD 1.1.4.

Inspired by the reference workflow:
1. Build D30x70 and D50x80 cylinders (forming a stepped hollow sleeve solid for valid export).
2. Create 5 X-direction slicing planes (CX_0..4) and 5 Z-direction slicing planes (CZ_0..4).
3. Compute exact intersection section contours via Shape.section().
4. Export the solid assembly to .step and .stl (plus section contours to .step).
"""

from __future__ import annotations

import argparse
import os
import sys

FREECAD_BIN = os.environ.get("FREECAD_BIN", r"D:\SOFTWARE\FreeCAD\bin")
if os.path.isdir(FREECAD_BIN) and FREECAD_BIN not in sys.path:
    sys.path.insert(0, FREECAD_BIN)

import FreeCAD as App
import MeshPart
import Part

PARAMS = {
    "inner_diameter": 30.0,
    "inner_height": 70.0,
    "outer_diameter": 50.0,
    "outer_height": 80.0,
    "x_slice_count": 5,
    "x_slice_start": -10.0,
    "x_slice_step": 5.0,
    "z_slice_count": 5,
    "z_slice_start": 10.0,
    "z_slice_step": 12.0,
    "stl_linear_deflection": 0.05,
    "stl_angular_deflection": 0.1,
}


def build_and_slice(doc, p: dict):
    r_inner = p["inner_diameter"] / 2.0
    r_outer = p["outer_diameter"] / 2.0

    # Outer D50x80 cylinder minus concentric D30x70 bore (from z=10 to z=80, or through-step)
    outer_cyl = Part.makeCylinder(r_outer, p["outer_height"], App.Vector(0, 0, 0))
    # Extend top by +1 mm to avoid coplanar face artifact at z=80
    inner_cutter = Part.makeCylinder(
        r_inner, p["inner_height"] + 1.0, App.Vector(0, 0, p["outer_height"] - p["inner_height"])
    )
    sleeve_shape = outer_cyl.cut(inner_cutter)

    sleeve_obj = doc.addObject("Part::Feature", "SteppedSleeve")
    sleeve_obj.Shape = sleeve_shape

    # 5 X-direction section planes and resulting intersection contours
    # Note: Part.makePlane(..., dir=(1,0,0)) spans Y in [pnt.y - length, pnt.y], so start at y=+60
    x_contours = []
    for i in range(p["x_slice_count"]):
        x_pos = p["x_slice_start"] + i * p["x_slice_step"]
        plane = Part.makePlane(120.0, 120.0, App.Vector(x_pos, 60.0, -10.0), App.Vector(1, 0, 0))
        sec = sleeve_shape.section(plane)
        if not sec.isNull() and len(sec.Edges) > 0:
            sec_obj = doc.addObject("Part::Feature", f"SectionX_{i}")
            sec_obj.Shape = sec
            x_contours.append(sec_obj)

    # 5 Z-direction section planes and resulting intersection contours
    z_contours = []
    for i in range(p["z_slice_count"]):
        z_pos = p["z_slice_start"] + i * p["z_slice_step"]
        plane = Part.makePlane(120.0, 120.0, App.Vector(-60.0, -60.0, z_pos), App.Vector(0, 0, 1))
        sec = sleeve_shape.section(plane)
        if not sec.isNull() and len(sec.Edges) > 0:
            sec_obj = doc.addObject("Part::Feature", f"SectionZ_{i}")
            sec_obj.Shape = sec
            z_contours.append(sec_obj)

    doc.recompute()
    return sleeve_obj, x_contours + z_contours


def main() -> None:
    parser = argparse.ArgumentParser(description="Build stepped cylinder sleeve, slice X/Z sections, export STEP/STL.")
    parser.add_argument("--out-dir", default=os.path.join(os.path.dirname(__file__), "output"))
    args = parser.parse_args()

    doc = App.activeDocument() or App.newDocument("SectionSlicingCylinders")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)

    sleeve_obj, contour_objs = build_and_slice(doc, PARAMS)

    os.makedirs(args.out_dir, exist_ok=True)
    step_path = os.path.join(args.out_dir, "slicing_cylinders.step")
    contours_step_path = os.path.join(args.out_dir, "slicing_contours.step")
    stl_path = os.path.join(args.out_dir, "slicing_cylinders.stl")

    Part.export([sleeve_obj], step_path)
    if contour_objs:
        Part.export(contour_objs, contours_step_path)

    mesh = MeshPart.meshFromShape(
        Shape=sleeve_obj.Shape,
        LinearDeflection=PARAMS["stl_linear_deflection"],
        AngularDeflection=PARAMS["stl_angular_deflection"],
        Relative=False,
    )
    mesh.write(stl_path)

    if getattr(App, "GuiUp", False):
        import FreeCADGui as Gui
        Gui.SendMsgToActiveView("ViewFit")


if __name__ == "__main__":
    main()
