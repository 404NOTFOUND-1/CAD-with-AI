"""Knurled press-fit control knob (D-shaft), parametrised.

Reverse-engineered from the supplied control_knob.3mf (Bambu Studio project) so the
part can be regenerated and re-dimensioned in FreeCAD instead of editing a mesh.

Two independent ways to make the knurled wall longer:

* ``cup_extension_above_boss`` - the wall rises past the shaft boss and turns the knob
  into a cup (the delivered version: +5 mm, inner Ø20).  The boss, D-bore and bore
  depth keep their exact position and size, so only the wall grows.
* ``wall_extra`` - the wall also grows downwards on the front-face side (0 here).

The D-bore entry chamfer (0.65 high, 0.337 radial, 27.4 deg) is applied to **both** the
arc side and the flat side, otherwise the flat keeps a sharp 90 deg edge at the mouth and
a D-shaft is hard to start into (``bore_flat_entry_chamfer: false`` restores the old
behaviour).

With both wall options at 0 the shape reproduces the reference model (volume within
0.1 % of the original mesh).  Frame:  z = 0 at the front (grip) face, +z towards the
shaft side.

Run headless:
    D:\\SOFTWARE\\FreeCAD\\bin\\python.exe scripts\\control_knob.py --out-dir output ^
        --spec specs\\control_knob.json [--cup 8 --cup-id 18]
"""

from __future__ import annotations

import argparse
import json
import math
import os
import sys

FREECAD_BIN = os.environ.get("FREECAD_BIN", r"D:\SOFTWARE\FreeCAD\bin")
if os.path.isdir(FREECAD_BIN) and FREECAD_BIN not in sys.path:
    sys.path.insert(0, FREECAD_BIN)

import FreeCAD as App  # noqa: E402
import Part  # noqa: E402

SKILL_SCRIPTS = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))),
    "Skill", "freecad-python-modeling", "scripts",
)


def _export(doc, obj, out_dir: str, basename: str, lin: float, ang: float) -> dict:
    """Export .step/.stl (+ GUI-ready .FCStd) using the skill helper when available."""
    try:
        if SKILL_SCRIPTS not in sys.path:
            sys.path.insert(0, SKILL_SCRIPTS)
        from common_export import export_deliverables  # type: ignore

        return export_deliverables(
            doc, obj, out_dir, basename,
            linear_deflection=lin, angular_deflection=ang, save_fcstd=True,
        )
    except Exception as exc:  # pragma: no cover - fallback keeps the script standalone
        print(f"[warn] common_export unavailable ({exc}); using local exporter")
        import MeshPart

        doc.recompute()
        os.makedirs(out_dir, exist_ok=True)
        step_path = os.path.join(out_dir, f"{basename}.step")
        stl_path = os.path.join(out_dir, f"{basename}.stl")
        Part.export([obj], step_path)
        mesh = MeshPart.meshFromShape(
            Shape=obj.Shape, LinearDeflection=lin,
            AngularDeflection=ang, Relative=False,
        )
        mesh.write(stl_path)
        return {"step": step_path, "stl": stl_path}


def build(p: dict):
    """Build the knob as a single Part solid."""
    # start the (hidden) GUI first so doc.saveAs() writes GuiDocument.xml
    try:
        if SKILL_SCRIPTS not in sys.path:
            sys.path.insert(0, SKILL_SCRIPTS)
        from common_export import init_hidden_gui  # type: ignore

        init_hidden_gui()
    except Exception as exc:  # pragma: no cover
        print(f"[warn] hidden GUI init unavailable ({exc})")

    doc = App.newDocument("control_knob")

    r_out = p["outer_diameter"] / 2.0
    wall_extra = p["wall_extra"]
    body_h = p["body_height"] + wall_extra          # knurled sleeve length
    boss_r = p["boss_diameter"] / 2.0
    boss_h = p["boss_height"]
    z_top = body_h + boss_h                          # boss / shaft-entry face

    # Optional cup: the knurled wall rises past the boss, which stays untouched.
    cup_ext = p.get("cup_extension_above_boss", 0.0)
    cup_rin = p.get("cup_inner_diameter", 0.0) / 2.0
    z_rim = z_top + cup_ext if cup_ext > 0.0 else body_h

    # ---- 1. plain sleeve -------------------------------------------------------
    sleeve = Part.makeCylinder(r_out, z_rim, App.Vector(0, 0, 0), App.Vector(0, 0, 1))

    # ---- 2. front-face chamfer (cone revolved around the rim) -------------------
    # Cut before the flutes: doing it afterwards shreds the cone into per-flute
    # slivers and the resulting STEP fails a BOP round-trip check.
    ch_h = p["front_chamfer_height"]
    ch_rad = p["front_chamfer_radial"]
    slope = ch_rad / ch_h
    keep_cone = Part.makeCone(
        r_out - ch_rad - slope,          # extrapolated 1 mm below the front face
        r_out,
        ch_h + 1.0,
        App.Vector(0, 0, -1.0),
        App.Vector(0, 0, 1),
    )
    outside = Part.makeCylinder(
        r_out + 5.0, ch_h + 1.0, App.Vector(0, 0, -1.0), App.Vector(0, 0, 1)
    ).cut(keep_cone)
    sleeve = sleeve.cut(outside)

    # ---- 3. 16 vertical flutes (they start just above the chamfer) -------------
    flute_r = p["flute_cutter_radius"]
    flute_axis = r_out - p["flute_depth"] + flute_r   # cutter axis radius
    z_flute = ch_h + p.get("flute_start_step", 0.05)
    cutters = []
    for k in range(p["flute_count"]):
        a = 2.0 * math.pi * k / p["flute_count"]
        cutters.append(
            Part.makeCylinder(
                flute_r, z_rim + 1.0 - z_flute,
                App.Vector(flute_axis * math.cos(a), flute_axis * math.sin(a), z_flute),
                App.Vector(0, 0, 1),
            )
        )
    sleeve = sleeve.cut(cutters[0].fuse(cutters[1:]))

    # ---- 3b. cup cavity (only when the wall is extended past the boss) --------
    if cup_ext > 0.0:
        cavity = Part.makeCylinder(
            cup_rin, z_rim + 1.0 - body_h, App.Vector(0, 0, body_h), App.Vector(0, 0, 1)
        )
        sleeve = sleeve.cut(cavity)

    # ---- 4. shaft boss (added after the cavity so it stays intact) ------------
    boss = Part.makeCylinder(boss_r, boss_h, App.Vector(0, 0, body_h), App.Vector(0, 0, 1))
    knob = sleeve.fuse(boss)

    # ---- 5. D-shaped bore (blind, entry chamfer on BOTH the arc and the flat) --
    bore_r = p["bore_diameter"] / 2.0
    cham_h = p["bore_entry_chamfer_height"]
    cham_rad = p["bore_entry_chamfer_radius"] - bore_r     # radial size of the chamfer
    z_floor = z_top - p["bore_depth"]
    z_cham = z_top - cham_h

    bore = Part.makeCylinder(bore_r, z_cham - z_floor, App.Vector(0, 0, z_floor))
    bore = bore.fuse(
        Part.makeCone(bore_r, p["bore_entry_chamfer_radius"], cham_h, App.Vector(0, 0, z_cham))
    )

    # Flat key: x > off0 (vertical) below the chamfer, then flared outward by the same
    # chamfer size as the arc side - otherwise the flat side keeps a sharp 90 deg edge at
    # the mouth and the D-shaft is hard to start into.
    # "bore_across_flats" is the more natural spec: across-flat = bore_r + offset
    off0 = p.get("bore_across_flats", 0.0) - bore_r if p.get("bore_across_flats") else p["bore_flat_offset"]
    flat_chamfer = cham_rad if p.get("bore_flat_entry_chamfer", True) else 0.0
    off1 = off0 + flat_chamfer
    eps = 1e-9
    slope = flat_chamfer / max(cham_h, eps)
    z_lo = z_floor - 1.0
    z_hi = z_top + 1.0
    outline = [(off0, z_lo)]
    if flat_chamfer > 1e-9:
        outline += [(off0, z_cham), (off1, z_top), (off1 + slope, z_hi)]
    else:
        outline += [(off0, z_hi)]
    outline += [(r_out + 10.0, z_hi), (r_out + 10.0, z_lo)]
    poly = [App.Vector(x, 0.0, z) for x, z in outline]
    wire = Part.makePolygon(poly + [poly[0]])
    face = Part.Face(Part.Wire(wire.Edges))
    flat_tool = face.extrude(App.Vector(0, 40.0, 0))
    flat_tool.translate(App.Vector(0, -20.0, 0))

    knob = knob.cut(bore.cut(flat_tool))

    # ---- 6. front-face position indicator notch (flat orientation mark) -------
    if p.get("indicator_notch", False):
        notch = Part.makeBox(
            r_out + 10.0 - p["notch_inner_x"], p["notch_width"], p["notch_depth"],
            App.Vector(p["notch_inner_x"], -p["notch_width"] / 2.0, 0.0),
        )
        knob = knob.cut(notch)

    knob = knob.removeSplitter()
    obj = doc.addObject("Part::Feature", "ControlKnob")
    obj.Shape = knob
    doc.recompute()
    return doc, obj, {"body_h": body_h, "z_top": z_top, "z_floor": z_floor,
                      "z_rim": z_rim, "cup_ext": cup_ext, "cup_rin": cup_rin,
                      "bore_r": bore_r, "flat_off": off0, "flat_off_mouth": off1,
                      "cham_h": cham_h, "cham_rad": cham_rad,
                      "bore_depth": p["bore_depth"]}


def main(argv: list[str]) -> int:
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    ap = argparse.ArgumentParser(description="Knurled control knob (parametric).")
    ap.add_argument("--spec", default=os.path.join(root, "specs", "control_knob.json"))
    ap.add_argument("--out-dir", default=os.path.join(root, "output"))
    ap.add_argument("--wall-extra", type=float, default=None,
                    help="override wall_extra (mm): extra length on the front-face side")
    ap.add_argument("--cup", type=float, default=None,
                    help="override cup_extension_above_boss (mm): wall length above the boss")
    ap.add_argument("--cup-id", type=float, default=None,
                    help="override cup_inner_diameter (mm)")
    ap.add_argument("--bore", type=float, default=None,
                    help="override bore_diameter (mm), e.g. 6.0 for a light press fit")
    ap.add_argument("--across-flat", type=float, default=None,
                    help="override the bore across-flat size (mm), e.g. 4.5 for an EC11")
    ap.add_argument("--body", type=float, default=None,
                    help="override body_height (mm): solid wall under the boss "
                         "(floor thickness = body + boss_h - bore_depth)")
    ap.add_argument("--no-flat-chamfer", action="store_true",
                    help="leave the flat side of the bore un-chamfered (old behaviour)")
    args = ap.parse_args(argv)

    with open(args.spec, encoding="utf-8") as fh:
        spec = json.load(fh)
    if args.wall_extra is not None:
        spec["wall_extra"] = args.wall_extra
    if args.cup is not None:
        spec["cup_extension_above_boss"] = args.cup
    if args.cup_id is not None:
        spec["cup_inner_diameter"] = args.cup_id
    if args.bore is not None:
        spec["bore_diameter"] = args.bore
    if args.across_flat is not None:
        spec["bore_across_flats"] = args.across_flat
    if args.body is not None:
        spec["body_height"] = args.body
    if args.no_flat_chamfer:
        spec["bore_flat_entry_chamfer"] = False

    doc, obj, info = build(spec)
    shape = obj.Shape
    bb = shape.BoundBox

    if len(shape.Solids) != 1:
        raise SystemExit(f"expected 1 solid, got {len(shape.Solids)}")
    if not shape.isValid():
        raise SystemExit("invalid B-Rep shape")
    shape.check(True)

    print(f"[knob] front-side extra={spec['wall_extra']:+.2f} mm  "
          f"solid wall={info['body_h']:.2f}  boss top={info['z_top']:.2f}  "
          f"rim={info['z_rim']:.2f}  front floor={info['z_floor']:.2f} mm")
    if info["cup_ext"] > 0:
        print(f"[knob] cup: inner Ø{2 * info['cup_rin']:.2f}, "
              f"wall {info['cup_ext']:.2f} mm above the boss top")
    print(f"[knob] D-bore: Ø{2 * info['bore_r']:.3f}, across-flat "
          f"{info['bore_r'] + info['flat_off']:.3f}, depth {info['bore_depth']:.2f}; "
          f"rim→bore floor {info['z_rim'] - info['z_floor']:.2f} mm of shaft can be swallowed")
    print(f"[knob] entry chamfer {info['cham_h']:.2f} high: arc R{info['bore_r']:.3f}→"
          f"R{info['bore_r'] + info['cham_rad']:.3f}, flat {info['flat_off']:.3f}→"
          f"{info['flat_off_mouth']:.3f} (across-flat {info['bore_r'] + info['flat_off']:.3f}"
          f"→{info['bore_r'] + info['flat_off_mouth']:.3f} at the mouth)")
    if info["z_floor"] < 1.5:
        print("[warn] bore floor thinner than 1.5 mm - increase body_height")
    print(f"[knob] volume={shape.Volume:.3f} mm^3  "
          f"bbox={bb.XLength:.3f} x {bb.YLength:.3f} x {bb.ZLength:.3f}  "
          f"(z {bb.ZMin:.3f}..{bb.ZMax:.3f})  faces={len(shape.Faces)}")

    base = spec.get("part_name", "control_knob")
    if abs(spec["wall_extra"]) > 1e-9:
        base += f"_front_plus_{spec['wall_extra']:g}mm"
    if info["cup_ext"] > 0:
        base += f"_collar_plus_{info['cup_ext']:g}mm_id{2 * info['cup_rin']:g}"
    base += f"_h{info['z_rim']:g}mm"
    out = _export(doc, obj, args.out_dir, base,
                  spec["facet_linear_deflection"], spec["facet_angular_deflection"])
    for k, v in out.items():
        print(f"[out] {k}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
