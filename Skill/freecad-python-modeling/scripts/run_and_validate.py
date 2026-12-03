"""Run a FreeCAD Python modeling script headlessly and validate geometry & exports.

Usage:
    D:\\SOFTWARE\\FreeCAD\\bin\\python.exe run_and_validate.py <script.py> ^
        --out-dir <dir> [--expect-step a.step] [--expect-stl a.stl] [-- <script args>]
"""

from __future__ import annotations

import argparse
import glob
import os
import runpy
import sys
import traceback
import zipfile

FREECAD_BIN = os.environ.get("FREECAD_BIN", r"D:\SOFTWARE\FreeCAD\bin")
if os.path.isdir(FREECAD_BIN) and FREECAD_BIN not in sys.path:
    sys.path.insert(0, FREECAD_BIN)

import FreeCAD as App
import Mesh
import Part

SKIP_SHAPE_TYPE_PREFIXES = ("App::Origin", "App::Plane", "App::Line", "App::Point")


def _fmt_bbox(bb) -> str:
    return (
        f"({bb.XMin:.2f}..{bb.XMax:.2f}, "
        f"{bb.YMin:.2f}..{bb.YMax:.2f}, "
        f"{bb.ZMin:.2f}..{bb.ZMax:.2f}) "
        f"[{bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f}]"
    )


def validate_documents() -> list[str]:
    errors: list[str] = []
    docs = App.listDocuments()
    if not docs:
        print("[INFO] No open FreeCAD documents remaining after script execution.")
        return errors

    for doc_name, doc in docs.items():
        print(f"[DOC] {doc_name} ({len(doc.Objects)} objects)")
        for obj in doc.Objects:
            state = list(getattr(obj, "State", []))
            if any(s in ("Invalid", "Error") for s in state):
                errors.append(f"Object {doc_name}.{obj.Name} ({obj.TypeId}) has bad state: {state}")

            if obj.TypeId.startswith(SKIP_SHAPE_TYPE_PREFIXES):
                continue

            if not hasattr(obj, "Shape"):
                continue

            shape = obj.Shape
            if shape.isNull():
                # Sketches or helper features with empty shape can still be invalid if errored
                continue

            valid = shape.isValid()
            if not valid:
                errors.append(f"Shape {doc_name}.{obj.Name} ({obj.TypeId}) isValid() == False")

            if len(shape.Solids) > 0:
                try:
                    shape.check(True)
                except Exception as exc:
                    errors.append(f"BRep check failed on {doc_name}.{obj.Name}: {exc}")

                print(
                    f"  - {obj.Name} ({obj.TypeId}): "
                    f"valid={valid}, solids={len(shape.Solids)}, "
                    f"vol={shape.Volume:.3f}, area={shape.Area:.3f}, "
                    f"bbox={_fmt_bbox(shape.BoundBox)}"
                )
            else:
                print(
                    f"  - {obj.Name} ({obj.TypeId}): "
                    f"valid={valid}, solids=0, edges={len(shape.Edges)}, "
                    f"bbox={_fmt_bbox(shape.BoundBox)}"
                )
    return errors


def validate_step(path: str) -> list[str]:
    errors: list[str] = []
    if not os.path.isfile(path):
        return [f"STEP file missing: {path}"]
    size = os.path.getsize(path)
    if size == 0:
        return [f"STEP file is empty: {path}"]

    try:
        shape = Part.read(path)
    except Exception as exc:
        return [f"Failed to read STEP {path}: {exc}"]

    if shape.isNull():
        return [f"STEP shape is null: {path}"]

    valid = shape.isValid()
    if not valid:
        errors.append(f"STEP shape isValid() == False: {path}")

    if len(shape.Solids) > 0:
        try:
            shape.check(True)
        except Exception as exc:
            errors.append(f"STEP BRep check failed ({path}): {exc}")

    print(
        f"[STEP] {path} ({size} bytes): valid={valid}, "
        f"solids={len(shape.Solids)}, faces={len(shape.Faces)}, "
        f"edges={len(shape.Edges)}, vol={shape.Volume:.3f}, "
        f"bbox={_fmt_bbox(shape.BoundBox)}"
    )
    return errors


def validate_stl(path: str) -> list[str]:
    errors: list[str] = []
    if not os.path.isfile(path):
        return [f"STL file missing: {path}"]
    size = os.path.getsize(path)
    if size == 0:
        return [f"STL file is empty: {path}"]

    try:
        mesh = Mesh.Mesh(path)
    except Exception as exc:
        return [f"Failed to read STL {path}: {exc}"]

    if mesh.CountFacets <= 0:
        errors.append(f"STL has 0 facets: {path}")

    print(
        f"[STL]  {path} ({size} bytes): facets={mesh.CountFacets}, "
        f"points={mesh.CountPoints}, isSolid={mesh.isSolid()}, "
        f"vol={mesh.Volume:.3f}, bbox={_fmt_bbox(mesh.BoundBox)}"
    )
    return errors


def validate_fcstd(path: str) -> list[str]:
    errors: list[str] = []
    if not os.path.isfile(path):
        return [f"FCStd file missing: {path}"]
    size = os.path.getsize(path)
    if size == 0:
        return [f"FCStd file is empty: {path}"]

    try:
        with zipfile.ZipFile(path, "r") as zf:
            names = set(zf.namelist())
    except Exception as exc:
        return [f"Failed to read FCStd zip {path}: {exc}"]

    has_doc = "Document.xml" in names
    has_gui = "GuiDocument.xml" in names
    has_thumb = "thumbnails/Thumbnail.png" in names
    if not has_doc:
        errors.append(f"FCStd missing Document.xml: {path}")
    if not has_gui:
        errors.append(
            f"FCStd missing GuiDocument.xml (model may not display on open in GUI): {path}"
        )

    print(
        f"[FCSTD] {path} ({size} bytes): entries={len(names)}, "
        f"hasDoc={has_doc}, hasGuiDoc={has_gui}, hasThumbnail={has_thumb}"
    )
    return errors


def main() -> int:
    parser = argparse.ArgumentParser(description="Execute FreeCAD Python script and validate outputs.")
    parser.add_argument("script", help="Path to the FreeCAD Python modeling script.")
    parser.add_argument("--out-dir", help="Output directory to scan for .step, .stl and .FCStd files.")
    parser.add_argument("--expect-step", action="append", default=[], help="Expected .step file path.")
    parser.add_argument("--expect-stl", action="append", default=[], help="Expected .stl file path.")
    parser.add_argument("--expect-fcstd", action="append", default=[], help="Expected .FCStd file path.")

    raw_argv = sys.argv[1:]
    if "--" in raw_argv:
        sep_idx = raw_argv.index("--")
        runner_argv = raw_argv[:sep_idx]
        forwarded = raw_argv[sep_idx + 1 :]
    else:
        runner_argv = raw_argv
        forwarded = []

    args = parser.parse_args(runner_argv)

    script_path = os.path.abspath(args.script)
    if not os.path.isfile(script_path):
        print(f"[FAIL] Script not found: {script_path}")
        return 1

    script_dir = os.path.dirname(script_path)
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)

    old_argv = sys.argv
    old_stdout = sys.stdout
    old_stderr = sys.stderr
    sys.argv = [script_path, *forwarded]

    errors: list[str] = []
    try:
        print(f"[RUN] {script_path} {' '.join(forwarded)}")
        runpy.run_path(script_path, run_name="__main__")
    except SystemExit as exc:
        if exc.code not in (None, 0):
            errors.append(f"Script exited with code {exc.code}")
    except Exception:
        traceback.print_exc()
        errors.append("Unhandled exception while executing script")
    finally:
        sys.argv = old_argv
        sys.stdout = old_stdout
        sys.stderr = old_stderr

    try:
        errors.extend(validate_documents())

        step_files = [os.path.abspath(p) for p in args.expect_step]
        stl_files = [os.path.abspath(p) for p in args.expect_stl]
        fcstd_files = [os.path.abspath(p) for p in args.expect_fcstd]

        if args.out_dir:
            out_dir = os.path.abspath(args.out_dir)
            if not step_files:
                step_files = sorted(
                    glob.glob(os.path.join(out_dir, "*.step"))
                    + glob.glob(os.path.join(out_dir, "*.stp"))
                )
            if not stl_files:
                stl_files = sorted(glob.glob(os.path.join(out_dir, "*.stl")))
            if not fcstd_files and os.path.isdir(out_dir):
                seen_norm: set[str] = set()
                for entry in sorted(os.listdir(out_dir)):
                    if entry.lower().endswith(".fcstd"):
                        full = os.path.abspath(os.path.join(out_dir, entry))
                        norm = os.path.normcase(full)
                        if norm not in seen_norm:
                            seen_norm.add(norm)
                            fcstd_files.append(full)

            if not step_files:
                errors.append(f"No .step files found in {out_dir}")
            if not stl_files:
                errors.append(f"No .stl files found in {out_dir}")

        for p in step_files:
            errors.extend(validate_step(p))
        for p in stl_files:
            errors.extend(validate_stl(p))
        for p in fcstd_files:
            errors.extend(validate_fcstd(p))
    finally:
        for doc_name in list(App.listDocuments().keys()):
            App.closeDocument(doc_name)

    if errors:
        print("\n[FAIL] Validation failed:")
        for err in errors:
            print(f"  * {err}")
        return 1

    print("\n[PASS] Script executed cleanly and all geometry/export checks passed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
