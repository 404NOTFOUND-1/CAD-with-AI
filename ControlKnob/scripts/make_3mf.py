"""Repack a built knob mesh into a copy of the original Bambu Studio 3MF project.

The original ``control_knob.3mf`` is a slicer project: geometry lives in
``3D/Objects/object_1.model`` while the plate/filament/process settings live in
``Metadata/*``.  Only the mesh object is replaced, so the result keeps the original
print settings and opens ready-to-slice in Bambu Studio.

The mesh is written in the *original object frame* (front face at z = -9), which is why
only object_1.model changes and the assembly transform (0 0 9) stays valid.

Usage:
    python make_3mf.py --source control_knob.3mf --mesh output/knob.stl \
        --out output/knob.3mf
"""

from __future__ import annotations

import argparse
import math
import os
import re
import struct
import sys
import zipfile
import xml.etree.ElementTree as ET

OBJECT_PATH = "3D/Objects/object_1.model"
SETTINGS_PATH = "Metadata/model_settings.config"


def load_stl(path: str):
    with open(path, "rb") as fh:
        data = fh.read()
    n = struct.unpack("<I", data[80:84])[0]
    verts, tris = [], []
    off = 84
    for _ in range(n):
        v = struct.unpack("<12f", data[off:off + 48])
        base = len(verts)
        verts.extend([(v[3], v[4], v[5]), (v[6], v[7], v[8]), (v[9], v[10], v[11])])
        tris.append((base, base + 1, base + 2))
        off += 50
    return verts, tris


def weld(verts, tris, tol=1e-5):
    index, uniq = {}, []
    for v in verts:
        key = (round(v[0] / tol), round(v[1] / tol), round(v[2] / tol))
        if key not in index:
            index[key] = len(uniq)
            uniq.append(v)
    return uniq, [tuple(index[(round(v[0] / tol), round(v[1] / tol), round(v[2] / tol))]
                       for v in (verts[a], verts[b], verts[c])) for a, b, c in tris]


def mesh_xml(verts, tris, z_offset: float) -> str:
    lines = []
    for x, y, z in verts:
        lines.append('     <vertex x="%.6f" y="%.6f" z="%.6f"/>' % (x, y, z + z_offset))
    tri_lines = ['     <triangle v1="%d" v2="%d" v3="%d"/>' % t for t in tris]
    return "\n".join(lines), "\n".join(tri_lines)


def build_object_model(source_xml: str, vlines: str, tlines: str) -> str:
    head, rest = source_xml.split("<vertices>", 1)
    _, tail = rest.split("</triangles>", 1)
    return (head + "<vertices>\n" + vlines + "\n    </vertices>\n    <triangles>\n"
            + tlines + "\n    </triangles>" + tail)


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", required=True, help="original Bambu project .3mf")
    ap.add_argument("--mesh", required=True, help="built model .stl (front face at z=0)")
    ap.add_argument("--out", required=True)
    ap.add_argument("--z-offset", type=float, default=-9.0,
                    help="shift applied when writing the object frame (default -9)")
    args = ap.parse_args(argv)

    verts, tris = load_stl(args.mesh)
    verts, tris = weld(verts, tris)
    zmin = min(v[2] for v in verts) + args.z_offset
    zmax = max(v[2] for v in verts) + args.z_offset
    print(f"[mesh] {len(verts)} welded verts, {len(tris)} triangles, "
          f"z {zmin:.3f}..{zmax:.3f} (object frame)")

    vlines, tlines = mesh_xml(verts, tris, args.z_offset)

    with zipfile.ZipFile(args.source) as zin:
        entries = {i.filename: (i, zin.read(i.filename)) for i in zin.infolist()}

    src_obj = entries[OBJECT_PATH][1].decode("utf-8")
    new_obj = build_object_model(src_obj, vlines, tlines)
    ET.fromstring(new_obj.encode("utf-8"))  # well-formedness check

    out_entries = {}
    for name, (info, data) in entries.items():
        if name == OBJECT_PATH:
            data = new_obj.encode("utf-8")
        elif name == SETTINGS_PATH:
            txt = data.decode("utf-8")
            txt = re.sub(r'face_count="\d+"', 'face_count="%d"' % len(tris), txt)
            data = txt.encode("utf-8")
        out_entries[name] = data

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with zipfile.ZipFile(args.out, "w", zipfile.ZIP_DEFLATED) as zout:
        for name, data in out_entries.items():
            zout.writestr(name, data)
    print(f"[out] {args.out} ({os.path.getsize(args.out)} bytes, "
          f"{len(out_entries)} entries)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
