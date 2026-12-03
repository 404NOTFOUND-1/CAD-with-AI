"""Compare a built knob mesh with the reference 3MF mesh via cross-sections.

Both inputs are triangle soups.  For a set of heights the plane is intersected, the
resulting segments are welded into closed loops and the enclosed (signed) areas plus
outer/inner radii are reported, so a rebuilt B-Rep can be checked against the original
mesh without depending on tessellation style.

Usage:
    python compare_with_reference.py --reference <object_1.model> --mesh <knob.stl> \
        --drop -9
"""

from __future__ import annotations

import argparse
import math
import re
import struct
import sys
from collections import defaultdict

WELD = 1e-6


def load_3mf_model(path: str):
    """Read vertices/triangles from a .3mf package or a raw .model XML file."""
    if path.lower().endswith(".3mf"):
        import zipfile

        with zipfile.ZipFile(path) as zf:
            name = "3D/Objects/object_1.model"
            if name not in zf.namelist():
                name = [n for n in zf.namelist() if n.endswith(".model")
                        and n.startswith("3D/Objects")][0]
            txt = zf.read(name).decode("utf-8", "ignore")
    else:
        txt = open(path, encoding="utf-8", errors="ignore").read()
    verts = [
        (float(a), float(b), float(c))
        for a, b, c in re.findall(
            r'<vertex x="([-\d.eE+]+)" y="([-\d.eE+]+)" z="([-\d.eE+]+)"', txt)
    ]
    tris = [
        (int(a), int(b), int(c))
        for a, b, c in re.findall(r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', txt)
    ]
    return verts, tris


def load_stl(path: str):
    with open(path, "rb") as fh:
        data = fh.read()
    if data[:5].lower() == b"solid" and data.find(b"facet") in range(0, 400):
        txt = data.decode("utf-8", "ignore")
        verts, tris = [], []
        for block in re.findall(r"facet\s+normal.*?endfacet", txt, re.S):
            pts = re.findall(r"vertex\s+([-\d.eE+]+)\s+([-\d.eE+]+)\s+([-\d.eE+]+)", block)
            if len(pts) == 3:
                base = len(verts)
                verts.extend(tuple(float(v) for v in p) for p in pts)
                tris.append((base, base + 1, base + 2))
        return verts, tris
    n = struct.unpack("<I", data[80:84])[0]
    verts, tris = [], []
    off = 84
    for _ in range(n):
        vals = struct.unpack("<12f", data[off:off + 48])
        base = len(verts)
        verts.extend([(vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8]),
                      (vals[9], vals[10], vals[11])])
        tris.append((base, base + 1, base + 2))
        off += 50
    return verts, tris


def _segments_at_z(verts, tris, z):
    segs = []
    for i0, i1, i2 in tris:
        p, q, r = verts[i0], verts[i1], verts[i2]
        pts = []
        for a, b in ((p, q), (q, r), (r, p)):
            da, db = a[2] - z, b[2] - z
            if (da < 0 < db) or (db < 0 < da):
                t = da / (da - db)
                pts.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
        if len(pts) == 2:
            segs.append(pts)
    return segs


def _loops(segs):
    """Weld segment endpoints and walk closed loops."""
    def key(p):
        return (round(p[0] / WELD), round(p[1] / WELD))

    adj = defaultdict(list)
    for i, (a, b) in enumerate(segs):
        ka, kb = key(a), key(b)
        if ka == kb:
            continue
        adj[ka].append((kb, i))
        adj[kb].append((ka, i))

    used = set()
    loops = []
    for start in list(adj):
        if not adj[start]:
            continue
        path = [start]
        cur = start
        while True:
            nxt = None
            for nb, i in adj[cur]:
                if i not in used:
                    used.add(i)
                    nxt = nb
                    break
            if nxt is None:
                break
            path.append(nxt)
            cur = nxt
            if cur == start:
                break
        if len(path) > 2:
            loops.append([(k[0] * WELD, k[1] * WELD) for k in path])
    return loops


def _loop_area(loop):
    a = 0.0
    for i in range(len(loop) - 1):
        a += loop[i][0] * loop[i + 1][1] - loop[i + 1][0] * loop[i][1]
    return a / 2.0


def section(verts, tris, z):
    loops = _loops(_segments_at_z(verts, tris, z))
    loops = [l for l in loops if abs(_loop_area(l)) > 1e-6]
    loops.sort(key=lambda l: abs(_loop_area(l)), reverse=True)
    return loops


def summarize(loops):
    """(material area, outer radius max, bore radius max) for one cross-section.

    Loop winding is arbitrary (it depends on how the walk started), so the material
    area is taken as |outer loop| minus the |nested loops|.
    """
    if not loops:
        return 0.0, 0.0, 0.0
    areas = [abs(_loop_area(l)) for l in loops]
    total = areas[0] - sum(areas[1:])
    outer = 0.0
    bore = 0.0
    for l in loops:
        rr = [math.hypot(p[0], p[1]) for p in l]
        if max(rr) > 8.0:
            outer = max(outer, max(rr))
        elif max(rr) < 6.0:
            bore = max(bore, max(rr))
    return abs(total), outer, bore


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--reference", required=True)
    ap.add_argument("--mesh", required=True)
    ap.add_argument("--drop", type=float, default=0.0,
                    help="mesh_z = reference_z + drop")
    ap.add_argument("--levels", default="-8.9,-8.5,-8.0,-5,-2,0,2,4,5,5.7,6,8,8.3,8.9")
    args = ap.parse_args(argv)

    rv, rt = load_3mf_model(args.reference)
    mv, mt = load_stl(args.mesh)
    print(f"reference: {len(rv)} verts / {len(rt)} tris")
    print(f"mesh     : {len(mv)} verts / {len(mt)} tris")
    print(f"\n{'ref z':>6} {'mesh z':>6} {'ref area':>9} {'mesh area':>9} {'d%':>7} "
          f"{'ref rout':>8} {'mesh rout':>9} {'ref rbore':>9} {'mesh rbore':>10}")
    worst = 0.0
    for raw in args.levels.split(","):
        zr = float(raw)
        zm = zr + args.drop
        ar, ro, rb = summarize(section(rv, rt, zr))
        am, mo, mb = summarize(section(mv, mt, zm))
        d = (am - ar) / ar * 100.0 if ar else 0.0
        worst = max(worst, abs(d))
        print(f"{zr:6.2f} {zm:6.2f} {ar:9.2f} {am:9.2f} {d:+7.2f} "
              f"{ro:8.3f} {mo:9.3f} {rb:9.3f} {mb:10.3f}")
    print(f"\nworst |darea| = {worst:.2f} %")
    return 0 if worst < 3.0 else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
