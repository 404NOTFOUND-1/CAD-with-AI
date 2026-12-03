"""Example 2: Parametric Flange using PartDesign + Sketcher in FreeCAD 1.1.4.

Demonstrates:
- Finding Body Origin planes/axes by Role
- Sketcher.AttachmentSupport (FreeCAD 1.0+ / 1.1 API) + AttachmentOffset
- PartDesign::Pad, PartDesign::Pocket, PartDesign::PolarPattern, PartDesign::Chamfer
- Exporting the Body (not intermediate features) to .step and .stl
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
import PartDesign  # noqa: F401
import Sketcher

PARAMS = {
    "flange_od": 110.0,
    "flange_thickness": 10.0,
    "hub_od": 54.0,
    "hub_height": 14.0,
    "bore_id": 28.0,
    "bolt_pcd": 84.0,
    "bolt_hole_d": 9.0,
    "bolt_count": 6,
    "bore_chamfer": 1.2,
    "stl_linear_deflection": 0.05,
    "stl_angular_deflection": 0.1,
}


def get_origin_feature(body, role: str):
    return [o for o in body.Origin.OriginFeatures if o.Role == role][0]


def build_flange(doc, p: dict):
    body = doc.addObject("PartDesign::Body", "FlangeBody")
    xy_plane = get_origin_feature(body, "XY_Plane")
    z_axis = get_origin_feature(body, "Z_Axis")

    # 1. Base flange disc with central bore
    sk_base = body.newObject("Sketcher::SketchObject", "BaseFlangeSketch")
    sk_base.AttachmentSupport = [(xy_plane, "")]
    sk_base.MapMode = "FlatFace"

    g_od = sk_base.addGeometry(
        Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), p["flange_od"] / 2.0), False
    )
    g_id = sk_base.addGeometry(
        Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), p["bore_id"] / 2.0), False
    )
    sk_base.addConstraint(Sketcher.Constraint("Coincident", g_od, 3, -1, 1))
    sk_base.addConstraint(Sketcher.Constraint("Radius", g_od, p["flange_od"] / 2.0))
    sk_base.addConstraint(Sketcher.Constraint("Coincident", g_id, 3, -1, 1))
    sk_base.addConstraint(Sketcher.Constraint("Radius", g_id, p["bore_id"] / 2.0))

    pad_base = body.newObject("PartDesign::Pad", "FlangePad")
    pad_base.Profile = sk_base
    pad_base.Length = p["flange_thickness"]

    # 2. Raised hub offset from XY_Plane (avoids topological naming dependence on faces)
    sk_hub = body.newObject("Sketcher::SketchObject", "HubSketch")
    sk_hub.AttachmentSupport = [(xy_plane, "")]
    sk_hub.MapMode = "FlatFace"
    sk_hub.AttachmentOffset = App.Placement(
        App.Vector(0, 0, p["flange_thickness"]), App.Rotation()
    )

    g_hub = sk_hub.addGeometry(
        Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), p["hub_od"] / 2.0), False
    )
    g_hub_id = sk_hub.addGeometry(
        Part.Circle(App.Vector(0, 0, 0), App.Vector(0, 0, 1), p["bore_id"] / 2.0), False
    )
    sk_hub.addConstraint(Sketcher.Constraint("Coincident", g_hub, 3, -1, 1))
    sk_hub.addConstraint(Sketcher.Constraint("Radius", g_hub, p["hub_od"] / 2.0))
    sk_hub.addConstraint(Sketcher.Constraint("Coincident", g_hub_id, 3, -1, 1))
    sk_hub.addConstraint(Sketcher.Constraint("Radius", g_hub_id, p["bore_id"] / 2.0))

    pad_hub = body.newObject("PartDesign::Pad", "HubPad")
    pad_hub.Profile = sk_hub
    pad_hub.Length = p["hub_height"]
    doc.recompute()

    # 3. Chamfer top bore edge on HubPad using geometric predicate
    total_h = p["flange_thickness"] + p["hub_height"]
    bore_r = p["bore_id"] / 2.0
    edge_names = []
    for idx, edge in enumerate(pad_hub.Shape.Edges, start=1):
        if isinstance(edge.Curve, Part.Circle):
            if (
                abs(edge.Curve.Center.z - total_h) < 1e-4
                and abs(edge.Curve.Radius - bore_r) < 1e-4
            ):
                edge_names.append(f"Edge{idx}")

    if edge_names:
        chamfer = body.newObject("PartDesign::Chamfer", "BoreChamfer")
        chamfer.Base = (pad_hub, edge_names)
        chamfer.ChamferType = "Equal distance"
        chamfer.Size = p["bore_chamfer"]
        doc.recompute()

    # 4. Single bolt hole positioned on top face of flange, cut downward ThroughAll
    sk_bolt = body.newObject("Sketcher::SketchObject", "BoltHoleSketch")
    sk_bolt.AttachmentSupport = [(xy_plane, "")]
    sk_bolt.MapMode = "FlatFace"
    sk_bolt.AttachmentOffset = App.Placement(
        App.Vector(0, 0, p["flange_thickness"]), App.Rotation()
    )

    pcd_r = p["bolt_pcd"] / 2.0
    g_bolt = sk_bolt.addGeometry(
        Part.Circle(App.Vector(pcd_r, 0, 0), App.Vector(0, 0, 1), p["bolt_hole_d"] / 2.0), False
    )
    sk_bolt.addConstraint(Sketcher.Constraint("PointOnObject", g_bolt, 3, -1))
    sk_bolt.addConstraint(Sketcher.Constraint("DistanceX", -1, 1, g_bolt, 3, pcd_r))
    sk_bolt.addConstraint(Sketcher.Constraint("Radius", g_bolt, p["bolt_hole_d"] / 2.0))

    pocket_bolt = body.newObject("PartDesign::Pocket", "BoltHolePocket")
    pocket_bolt.Profile = sk_bolt
    pocket_bolt.Type = "ThroughAll"

    # 5. Polar pattern of bolt holes around Z axis
    polar = body.newObject("PartDesign::PolarPattern", "BoltPattern")
    polar.Originals = [pocket_bolt]
    polar.Axis = (z_axis, [""])
    polar.Angle = 360.0
    polar.Occurrences = p["bolt_count"]
    body.Tip = polar

    doc.recompute()
    return body


def main() -> None:
    parser = argparse.ArgumentParser(description="Build parametric PartDesign flange and export STEP/STL.")
    parser.add_argument("--out-dir", default=os.path.join(os.path.dirname(__file__), "output"))
    args = parser.parse_args()

    doc = App.activeDocument() or App.newDocument("ParametricFlange")
    for obj in list(doc.Objects):
        doc.removeObject(obj.Name)

    body = build_flange(doc, PARAMS)

    os.makedirs(args.out_dir, exist_ok=True)
    step_path = os.path.join(args.out_dir, "flange.step")
    stl_path = os.path.join(args.out_dir, "flange.stl")

    Part.export([body], step_path)
    mesh = MeshPart.meshFromShape(
        Shape=body.Shape,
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
