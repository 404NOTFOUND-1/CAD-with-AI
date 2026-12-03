"""Example 1: Parametric L-Bracket using Part (B-Rep / CSG) in FreeCAD 1.1.4.

Demonstrates:
- Top-level PARAMS dictionary
- Coplanar-safe boolean cuts (+1 mm margin)
- Geometric predicate edge selection for fillets (no hardcoded edge indices)
- Headless-safe GUI handling + .step & .stl export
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
    "base_length": 80.0,
    "base_width": 50.0,
    "thickness": 8.0,
    "wall_height": 60.0,
    "gusset_length": 36.0,
    "gusset_height": 36.0,
    "gusset_thickness": 8.0,
    "hole_diameter": 8.5,
    "hole_edge_offset": 15.0,
    "outer_fillet_radius": 6.0,
    "stl_linear_deflection": 0.05,
    "stl_angular_deflection": 0.1,
}


def build_bracket(p: dict) -> Part.Shape:
    t = p["thickness"]
    bl = p["base_length"]
    bw = p["base_width"]
    wh = p["wall_height"]

    # 1. Base plate and vertical back wall
    base = Part.makeBox(bl, bw, t, App.Vector(0, 0, 0))
    wall = Part.makeBox(t, bw, wh, App.Vector(0, 0, 0))
    bracket = base.fuse(wall)

    # 2. Central triangular stiffening gusset
    gy = (bw - p["gusset_thickness"]) / 2.0
    gusset_pts = [
        App.Vector(t, gy, t),
        App.Vector(t + p["gusset_length"], gy, t),
        App.Vector(t, gy, t + p["gusset_height"]),
        App.Vector(t, gy, t),
    ]
    gusset_face = Part.Face(Part.makePolygon(gusset_pts))
    gusset = gusset_face.extrude(App.Vector(0, p["gusset_thickness"], 0))
    bracket = bracket.fuse(gusset).removeSplitter()

    # 3. Two mounting holes on base plate (extend +1 mm on both sides to avoid coplanar cut issues)
    r_hole = p["hole_diameter"] / 2.0
    hx = bl - p["hole_edge_offset"]
    for hy in (p["hole_edge_offset"], bw - p["hole_edge_offset"]):
        cutter = Part.makeCylinder(
            r_hole, t + 2.0, App.Vector(hx, hy, -1.0), App.Vector(0, 0, 1)
        )
        bracket = bracket.cut(cutter)

    # 4. Select outer vertical corners of base plate via geometric predicates
    fillet_edges = []
    for edge in bracket.Edges:
        bb = edge.BoundBox
        is_vertical = bb.XLength < 1e-4 and bb.YLength < 1e-4 and abs(bb.ZLength - t) < 1e-3
        at_front_x = abs(bb.Center.x - bl) < 1e-4
        at_side_y = abs(bb.Center.y) < 1e-4 or abs(bb.Center.y - bw) < 1e-4
        if is_vertical and at_front_x and at_side_y:
            fillet_edges.append(edge)

    if fillet_edges:
        bracket = bracket.makeFillet(p["outer_fillet_radius"], fillet_edges)

    return bracket


def main() -> None:
    parser = argparse.ArgumentParser(description="Build parametric L-bracket and export STEP/STL.")
    parser.add_argument("--out-dir", default=os.path.join(os.path.dirname(__file__), "output"))
    args = parser.parse_args()

    doc = App.activeDocument() or App.newDocument("ParametricBracket")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)

    shape = build_bracket(PARAMS)
    part_obj = doc.addObject("Part::Feature", "ParametricBracket")
    part_obj.Shape = shape
    doc.recompute()

    os.makedirs(args.out_dir, exist_ok=True)
    step_path = os.path.join(args.out_dir, "parametric_bracket.step")
    stl_path = os.path.join(args.out_dir, "parametric_bracket.stl")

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
        Gui.SendMsgToActiveView("ViewFit")


if __name__ == "__main__":
    main()
