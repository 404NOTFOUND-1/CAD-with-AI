"""Design preview renderer for FreeCAD models: shaded isometric views, real sections
and before/after comparison sheets.

Why this exists
---------------
`.step` / `.stl` / `.FCStd` are the deliverables, but they do not show *at a glance*
what a model looks like or what changed between two revisions.  This script turns an
exported mesh (or a STEP solid) into review-ready PNGs:

* ``iso``      shaded axonometric view (painter's algorithm + backface culling)
* ``front``/``side``/``top``  orthographic silhouettes of the same shading
* ``section``  a *real* cross-section (plane/triangle intersection, welded into closed
               loops, material filled, holes punched white) instead of a guess
* ``compare``  two models side by side (sections overlaid + isometric pair), with the
               measured height/size delta printed for review

It is intentionally dependency-light: only Pillow is required (FreeCAD 1.1.4 bundles
Pillow 12).  STEP input additionally needs FreeCAD's Python.

Usage
-----
    # single model: iso + section at y=0
    python render_preview.py output/knob.stl --out-dir preview \
        --section y0 --title "旋钮 总高 18.0"

    # before/after sheet
    python render_preview.py new.stl old.stl --out-dir preview \
        --label-a "上一版" --label-b "本版" --section y0 --dims

    # STEP input (run with the FreeCAD interpreter)
    D:\\SOFTWARE\\FreeCAD\\bin\\python.exe render_preview.py part.step --views iso,front

Exit code: 0 on success, 1 on failure (missing input, unreadable mesh, no Pillow).
"""

from __future__ import annotations

import argparse
import math
import os
import re
import struct
import sys
import zipfile

WELD = 1e-6
VIEWS = ("iso", "front", "side", "top")

# --------------------------------------------------------------------------- #
# mesh input
# --------------------------------------------------------------------------- #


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
    count = struct.unpack("<I", data[80:84])[0]
    verts, tris = [], []
    off = 84
    for _ in range(count):
        vals = struct.unpack("<12f", data[off:off + 48])
        base = len(verts)
        verts.extend([(vals[3], vals[4], vals[5]), (vals[6], vals[7], vals[8]),
                      (vals[9], vals[10], vals[11])])
        tris.append((base, base + 1, base + 2))
        off += 50
    return verts, tris


def load_3mf(path: str):
    """Read the first mesh object of a 3MF package (Bambu/Prusa/plain 3MF)."""
    with zipfile.ZipFile(path) as zf:
        names = zf.namelist()
        candidates = [n for n in names if n.startswith("3D/Objects/") and n.endswith(".model")]
        if not candidates:
            candidates = [n for n in names if n == "3D/3dmodel.model"]
        if not candidates:
            raise ValueError(f"no mesh object found inside {path}")
        txt = zf.read(candidates[0]).decode("utf-8", "ignore")
    verts = [(float(a), float(b), float(c)) for a, b, c in re.findall(
        r'<vertex x="([-\d.eE+]+)" y="([-\d.eE+]+)" z="([-\d.eE+]+)"', txt)]
    tris = [(int(a), int(b), int(c)) for a, b, c in re.findall(
        r'<triangle v1="(\d+)" v2="(\d+)" v3="(\d+)"', txt)]
    if not tris:
        raise ValueError(f"no triangles found inside {path}")
    return verts, tris


def load_step(path: str, deflection: float = 0.05):
    """Tessellate a STEP/IGES solid through FreeCAD."""
    bin_dir = os.environ.get("FREECAD_BIN", r"D:\SOFTWARE\FreeCAD\bin")
    if os.path.isdir(bin_dir) and bin_dir not in sys.path:
        sys.path.insert(0, bin_dir)
    try:
        import FreeCAD  # noqa: F401  (must come first: it sets up Mod/* on sys.path)
        import Part
        import MeshPart
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "STEP input needs FreeCAD's Python, e.g. "
            f"{os.path.join(bin_dir, 'python.exe')} — import error: {exc}")
    shape = Part.read(path)
    mesh = MeshPart.meshFromShape(Shape=shape, LinearDeflection=deflection,
                                  AngularDeflection=0.2, Relative=False)
    pts, facets = mesh.Topology           # (vectors, index triples)
    verts = [(p.x, p.y, p.z) for p in pts]
    tris = [(int(a), int(b), int(c)) for a, b, c in facets]
    return verts, tris


def load_mesh(path: str):
    ext = os.path.splitext(path)[1].lower()
    if ext == ".stl":
        return load_stl(path)
    if ext == ".3mf":
        return load_3mf(path)
    if ext in (".step", ".stp", ".igs", ".iges"):
        return load_step(path)
    raise ValueError(f"unsupported input format: {ext} (use .stl / .3mf / .step)")


def bbox(verts):
    xs = [v[0] for v in verts]
    ys = [v[1] for v in verts]
    zs = [v[2] for v in verts]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def normalize(verts, align: str = "zmin"):
    """Center in X/Y and put the lowest point at z = 0, so models can be compared."""
    (x0, y0, z0), (x1, y1, z1) = bbox(verts)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    if align == "zmin":
        cz = z0
    elif align == "zmid":
        cz = (z0 + z1) / 2.0
    else:
        cz = 0.0
    return [(v[0] - cx, v[1] - cy, v[2] - cz) for v in verts]


# --------------------------------------------------------------------------- #
# plane sections
# --------------------------------------------------------------------------- #


def section_segments(verts, tris, axis: int, value: float):
    """Intersect a triangle soup with the plane ``coord[axis] == value``."""
    a1, a2 = [i for i in range(3) if i != axis]
    segs = []
    for i0, i1, i2 in tris:
        pts = []
        for a, b in ((verts[i0], verts[i1]), (verts[i1], verts[i2]), (verts[i2], verts[i0])):
            da, db = a[axis] - value, b[axis] - value
            if (da < 0 < db) or (db < 0 < da):
                t = da / (da - db)
                pts.append((a[a1] + t * (b[a1] - a[a1]), a[a2] + t * (b[a2] - a[a2])))
        if len(pts) == 2:
            segs.append(pts)
    return segs


def chain_loops(segs):
    """Weld segment endpoints and walk them into closed loops."""
    def key(p):
        return (round(p[0] / WELD), round(p[1] / WELD))

    adj = {}
    for i, (a, b) in enumerate(segs):
        adj.setdefault(key(a), []).append((key(b), i))
        adj.setdefault(key(b), []).append((key(a), i))
    used, loops = set(), []
    for start in list(adj):
        path, cur = [start], start
        while True:
            nxt = None
            for nb, i in adj.get(cur, []):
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
    loops.sort(key=lambda l: -abs(loop_area(l)))
    return loops


def loop_area(loop):
    a = 0.0
    for i in range(len(loop) - 1):
        a += loop[i][0] * loop[i + 1][1] - loop[i + 1][0] * loop[i][1]
    return a / 2.0


def loops_extent(loops):
    pts = [p for l in loops for p in l]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts))


# --------------------------------------------------------------------------- #
# canvas / text
# --------------------------------------------------------------------------- #

CJK_FONTS = (
    r"C:\Windows\Fonts\msyh.ttc",
    r"C:\Windows\Fonts\msyhl.ttc",
    r"C:\Windows\Fonts\simhei.ttf",
    r"C:\Windows\Fonts\simsun.ttc",
    "/System/Library/Fonts/PingFang.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
    "/usr/share/fonts/truetype/arphic/uming.ttc",
)


class Fonts:
    """Resolve CJK-capable fonts; fall back to Pillow's default (latin only)."""

    def __init__(self, lang: str = "zh"):
        from PIL import ImageFont
        self._ImageFont = ImageFont
        self.path = next((p for p in CJK_FONTS if os.path.isfile(p)), None)
        self.lang = lang if (lang == "en" or self.path) else "en"
        self.cache = {}

    def get(self, size: int):
        if size not in self.cache:
            if self.path:
                try:
                    self.cache[size] = self._ImageFont.truetype(self.path, size)
                except Exception:
                    self.cache[size] = self._ImageFont.load_default()
            else:
                self.cache[size] = self._ImageFont.load_default()
        return self.cache[size]

    def t(self, zh: str, en: str) -> str:
        return zh if self.lang == "zh" else en


def _pil():
    try:
        from PIL import Image, ImageDraw, ImageFilter  # noqa: F401
    except Exception as exc:  # pragma: no cover
        raise RuntimeError(
            "Pillow is required for preview rendering (FreeCAD 1.1.4 bundles it). "
            f"pip install pillow  —  import error: {exc}")
    return True


# --------------------------------------------------------------------------- #
# 3D shading
# --------------------------------------------------------------------------- #

ISO_BASIS = {
    # (yaw, pitch) per named view; basis rows = right, up, toward-viewer
    "iso": (34.0, 24.0),
    "front": (0.0, 0.0),
    "side": (90.0, 0.0),
    "top": (0.0, 90.0),
}


def view_basis(view: str):
    yaw, pitch = ISO_BASIS[view]
    cY, sY = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
    cP, sP = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    if view == "top":
        return [(1.0, 0.0, 0.0), (0.0, 1.0, 0.0), (0.0, 0.0, 1.0)]
    return [(-sY, cY, 0.0),
            (-sP * cY, -sP * sY, cP),
            (cP * cY, cP * sY, sP)]


def edge_style(enabled: bool):
    """Triangle outline colour for the technical look, or None for smooth shading."""
    return (38, 38, 44) if enabled else None


def render_shaded(verts, tris, view="iso", size=720, ss=2, margin=None,
                  light=((0.42, -0.38, 0.82), (-0.45, 0.35, 0.35)),
                  bg=(252, 252, 253), outline=None):
    """Painter's-algorithm shaded render (orthographic) with 2x supersampling."""
    from PIL import Image, ImageDraw

    if margin is None:
        margin = max(8.0, size * 0.07)      # keep the silhouette inside the frame
    R = view_basis(view)
    S = size * ss
    img = Image.new("RGB", (S, S), bg)
    d = ImageDraw.Draw(img)

    def proj(p):
        # screen +y is "up"; to_px flips it for the pixel grid
        return (p[0] * R[0][0] + p[1] * R[0][1] + p[2] * R[0][2],
                p[0] * R[1][0] + p[1] * R[1][1] + p[2] * R[1][2])

    proj_pts = [proj(v) for v in verts]
    u0 = min(p[0] for p in proj_pts)
    u1 = max(p[0] for p in proj_pts)
    v0 = min(p[1] for p in proj_pts)
    v1 = max(p[1] for p in proj_pts)
    scale = (S - 2 * margin * ss) / max(u1 - u0, v1 - v0, 1e-6)
    cx, cy = (u0 + u1) / 2.0, (v0 + v1) / 2.0

    def to_px(p):
        return (S / 2 + (p[0] - cx) * scale, S / 2 - (p[1] - cy) * scale)

    lights = []
    for L in light:
        n = math.sqrt(sum(c * c for c in L)) or 1.0
        lights.append(tuple(c / n for c in L))

    faces = []
    for i0, i1, i2 in tris:
        p, q, r = verts[i0], verts[i1], verts[i2]
        e1 = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
        e2 = (r[0] - p[0], r[1] - p[1], r[2] - p[2])
        n = (e1[1] * e2[2] - e1[2] * e2[1],
             e1[2] * e2[0] - e1[0] * e2[2],
             e1[0] * e2[1] - e1[1] * e2[0])
        ln = math.sqrt(sum(c * c for c in n))
        if ln < 1e-12:
            continue
        n = (n[0] / ln, n[1] / ln, n[2] / ln)
        facing = n[0] * R[2][0] + n[1] * R[2][1] + n[2] * R[2][2]
        if facing <= 0.02:
            continue
        depth = sum((pt[0] * R[2][0] + pt[1] * R[2][1] + pt[2] * R[2][2])
                    for pt in (p, q, r)) / 3.0
        sh = 0.30
        for k, L in enumerate(lights):
            sh += (0.55 if k == 0 else 0.18) * max(0.0, n[0] * L[0] + n[1] * L[1] + n[2] * L[2])
        c = int(40 + 200 * min(1.0, sh))
        faces.append((depth, [to_px(proj(p)), to_px(proj(q)), to_px(proj(r))],
                      (c, c + 5, min(255, c + 10))))
    faces.sort(key=lambda f: f[0])
    for _, pts, col in faces:
        d.polygon(pts, fill=col, outline=outline)
    if ss != 1:
        img = img.resize((size, size), Image.LANCZOS)
    return img


# --------------------------------------------------------------------------- #
# 2D figure helpers
# --------------------------------------------------------------------------- #


class Sheet:
    """White sheet with pixel/point helpers and a title/note block."""

    def __init__(self, width, height, fonts: Fonts, ss=2):
        from PIL import Image, ImageDraw
        self.ss = ss
        self.w, self.h = width * ss, height * ss
        self.img = Image.new("RGB", (self.w, self.h), "white")
        self.d = ImageDraw.Draw(self.img)
        self.f = fonts

    def finish(self):
        if self.ss != 1:
            from PIL import Image
            self.img = self.img.resize((self.w // self.ss, self.h // self.ss), Image.LANCZOS)
        return self.img

    def text(self, x, y, s, size=15, fill=(30, 30, 40), anchor="la"):
        self.d.text((x * self.ss, y * self.ss), s, font=self.f.get(int(size * self.ss)),
                    fill=fill, anchor=anchor)

    def text_w(self, s, size=15):
        return self.d.textlength(s, font=self.f.get(int(size * self.ss))) / self.ss

    def line(self, pts, fill=(40, 44, 52), width=2):
        self.d.line([(p[0] * self.ss, p[1] * self.ss) for p in pts],
                    fill=fill, width=int(width * self.ss))

    def poly(self, pts, fill=None, outline=None, width=2):
        self.d.polygon([(p[0] * self.ss, p[1] * self.ss) for p in pts],
                       fill=fill, outline=outline, width=int(width * self.ss))

    def rect(self, x0, y0, x1, y1, fill=None, outline=None, width=1):
        self.d.rectangle([x0 * self.ss, y0 * self.ss, x1 * self.ss, y1 * self.ss],
                         fill=fill, outline=outline, width=int(width * self.ss))

    def hdim(self, x0, x1, y, label, col=(30, 30, 30), size=13):
        self.line([(x0, y - 6), (x0, y + 6)], fill=col, width=1)
        self.line([(x1, y - 6), (x1, y + 6)], fill=col, width=1)
        self.line([(x0, y), (x1, y)], fill=col, width=1)
        tw = self.text_w(label, size)
        xm = (x0 + x1) / 2
        self.rect(xm - tw / 2 - 3, y - 9, xm + tw / 2 + 3, y + 8, fill="white")
        self.text(xm, y - 1, label, size=size, fill=col, anchor="mm")

    def vdim(self, y0, y1, x, label, col=(30, 30, 30), size=13):
        self.line([(x - 6, y0), (x + 6, y0)], fill=col, width=1)
        self.line([(x - 6, y1), (x + 6, y1)], fill=col, width=1)
        self.line([(x, y0), (x, y1)], fill=col, width=1)
        # rotated label, centred on the dimension line
        from PIL import Image, ImageDraw
        tw = self.text_w(label, size)
        tmp = Image.new("RGBA", (int((tw + 8) * self.ss), int((size + 6) * self.ss)),
                        (255, 255, 255, 0))
        ImageDraw.Draw(tmp).text((2 * self.ss, 1 * self.ss), label,
                                 font=self.f.get(int(size * self.ss)), fill=col)
        tmp = tmp.rotate(90, expand=True)
        yc = (y0 + y1) / 2.0
        self.img.paste(tmp, (int(x * self.ss - tmp.width / 2),
                             int(yc * self.ss - tmp.height / 2)), tmp)


def draw_section(sheet: Sheet, loops, map_fn, color=(24, 128, 60), fill=(212, 240, 221),
                 width=2, outline_only=False):
    """Fill the largest loop and punch nested loops white (material cross-section)."""
    for i, loop in enumerate(loops):
        pts = [map_fn(*p) for p in loop]
        if outline_only:
            sheet.line(pts, fill=color, width=1)
            continue
        sheet.poly(pts, fill=fill if i == 0 else (255, 255, 255),
                   outline=color, width=width)


# --------------------------------------------------------------------------- #
# figure builders
# --------------------------------------------------------------------------- #


def figure_single(verts, tris, args, fonts: Fonts):
    """One model: section panel + shaded view panel (or just the requested views)."""
    sheet = Sheet(1180, 760, fonts, args.ss)
    outs = {}

    loops = None
    axis_names = {"x0": (0, 0.0), "y0": (1, 0.0)}
    if args.section in axis_names:
        axis, value = axis_names[args.section]
        loops = chain_loops(section_segments(verts, tris, axis, value))
    elif args.section.startswith("z"):
        axis = 2
        value = float(args.section[1:].lstrip(":=") or 0.0)
        loops = chain_loops(section_segments(verts, tris, axis, value))

    if args.section != "off" and not loops:
        print(f"[warn] section {args.section} misses the model - try another plane, "
              "or --no-normalize to keep the original coordinates", file=sys.stderr)

    if loops:
        x0, x1, y0, y1 = loops_extent(loops)
        top, bottom = 120.0, 700.0                       # drawing band under the title
        s = min((1180 - 200) / max(x1 - x0, 1e-6),
                (bottom - top) / max(y1 - y0, 1e-6))
        ox = max(100.0, (1180.0 - (x1 - x0) * s) / 2.0) - x0 * s
        oy = top + (bottom - top - (y1 - y0) * s) / 2.0 + y1 * s

        def mp(u, v):
            return (ox + u * s, oy - v * s)

        draw_section(sheet, loops, mp)
        if args.dims:
            sheet.hdim(mp(x0, y0)[0], mp(x1, y0)[0], oy + 46, "%.2f" % (x1 - x0))
            sheet.vdim(mp(x0, y0)[1], mp(x0, y1)[1], mp(x0, y0)[0] - 44, "%.2f" % (y1 - y0))
        sheet.text(40, 22, args.title or fonts.t("剖面", "Section"), 22)
        sub = args.subtitle or fonts.t("真实截面（%s），单位 mm" % args.section,
                                       "true section (%s), mm" % args.section)
        sheet.text(40, 52, sub, 14, (74, 74, 84))
        outs["section"] = sheet.finish()

    iso_img = render_shaded(verts, tris, "iso", size=min(args.size, 700), ss=args.ss,
                            outline=edge_style(args.edges))
    return outs, iso_img


def figure_compare(verts_a, tris_a, verts_b, tris_b, args, fonts: Fonts):
    """Before/after sheet: two real sections (B overlaid with A's outline) + dims."""
    W = 1240
    sheet = Sheet(W, 880, fonts, args.ss)

    axis_names = {"x0": (0, 0.0), "y0": (1, 0.0)}
    if args.section in axis_names:
        axis, value = axis_names[args.section]
    else:
        axis, value = 1, 0.0
    loops_a = chain_loops(section_segments(verts_a, tris_a, axis, value))
    loops_b = chain_loops(section_segments(verts_b, tris_b, axis, value))

    ext_a = loops_extent(loops_a)
    ext_b = loops_extent(loops_b)
    x0 = min(ext_a[0], ext_b[0])
    x1 = max(ext_a[1], ext_b[1])
    y0 = min(ext_a[2], ext_b[2])
    y1 = max(ext_a[3], ext_b[3])

    left, right, gap = 96.0, 96.0, 80.0          # margins + gap between the panels
    panel_w = (W - left - right - gap) / 2.0
    s = min(panel_w / max(x1 - x0, 1e-6), 540.0 / max(y1 - y0, 1e-6))

    base_y = 640.0
    pa_x0 = left + (panel_w - (x1 - x0) * s) / 2.0
    pb_x0 = left + panel_w + gap + (panel_w - (x1 - x0) * s) / 2.0

    def mp_a(u, v):
        return (pa_x0 + (u - x0) * s, base_y - (v - y0) * s)

    def mp_b(u, v):
        return (pb_x0 + (u - x0) * s, base_y - (v - y0) * s)

    draw_section(sheet, loops_a, mp_a, color=(55, 62, 78), fill=(223, 229, 238))
    draw_section(sheet, loops_b, mp_b, color=(24, 128, 60), fill=(212, 240, 221))
    for loop in loops_a:
        sheet.line([mp_b(*p) for p in loop], fill=(150, 156, 166), width=1)

    sheet.text(40, 22, args.label_a or fonts.t("(a) 模型 A", "(a) model A"), 21)
    sheet.text(pb_x0, 22, args.label_b or fonts.t("(b) 模型 B", "(b) model B"), 21)

    if args.dims:
        for mp, ext, side in ((mp_a, ext_a, -1), (mp_b, ext_b, +1)):
            sheet.hdim(mp(ext[0], ext[2])[0], mp(ext[1], ext[2])[0],
                       base_y + 44, "%.2f" % (ext[1] - ext[0]))
            edge = ext[0] if side < 0 else ext[1]
            sheet.vdim(mp(edge, ext[2])[1], mp(edge, ext[3])[1],
                       mp(edge, ext[2])[0] + side * 42, "%.2f" % (ext[3] - ext[2]))

    # delta annotation (both models bottom-aligned)
    ha, hb = ext_a[3] - ext_a[2], ext_b[3] - ext_b[2]
    dh = hb - ha
    note = fonts.t("高度 %.2f → %.2f（Δ %+.2f mm）" % (ha, hb, dh),
                   "height %.2f -> %.2f (delta %+.2f mm)" % (ha, hb, dh))
    sheet.text(pb_x0, 54, note, 15, (180, 88, 10) if abs(dh) > 1e-9 else (74, 74, 84))

    for i, line in enumerate(args.note):
        sheet.text(40, base_y + 96 + i * 24, line, 14, (96, 96, 106))
    return sheet


# --------------------------------------------------------------------------- #
# main
# --------------------------------------------------------------------------- #


def main(argv):
    ap = argparse.ArgumentParser(
        description="Render design preview images (shaded views, real sections, A/B sheets).")
    ap.add_argument("input", help="model file: .stl / .3mf / .step")
    ap.add_argument("compare", nargs="?", help="optional 'before' model for an A/B sheet")
    ap.add_argument("--out-dir", default="preview")
    ap.add_argument("--prefix", default=None, help="output file name prefix (default: input stem)")
    ap.add_argument("--views", default="iso", help="comma separated: iso,front,side,top")
    ap.add_argument("--section", default="y0",
                    help="section plane: y0 (default) / x0 / z<value> / off")
    ap.add_argument("--dims", action="store_true", help="annotate overall dimensions")
    ap.add_argument("--title", default=None)
    ap.add_argument("--subtitle", default=None)
    ap.add_argument("--label-a", default=None)
    ap.add_argument("--label-b", default=None)
    ap.add_argument("--note", action="append", default=[], help="bottom note line (repeatable)")
    ap.add_argument("--size", type=int, default=720, help="shaded view size in px")
    ap.add_argument("--ss", type=int, default=2, help="supersampling factor (2 = antialiased)")
    ap.add_argument("--edges", action="store_true",
                    help="draw triangle edges (technical look; default is smooth shading)")
    ap.add_argument("--lang", default="zh", choices=["zh", "en"])
    ap.add_argument("--no-normalize", action="store_true",
                    help="keep the original coordinates (default: centre X/Y, zmin = 0)")
    args = ap.parse_args(argv)

    _pil()
    fonts = Fonts(args.lang)
    if not fonts.path:
        print("[warn] no CJK font found - labels fall back to English")
    if args.section not in ("off", "x0", "y0") and not args.section.startswith("z"):
        print("[FAIL] --section must be off / x0 / y0 / z<value>", file=sys.stderr)
        return 1

    if not os.path.isfile(args.input):
        print(f"[FAIL] input not found: {args.input}", file=sys.stderr)
        return 1
    try:
        verts_b, tris_b = load_mesh(args.input)
    except Exception as exc:
        print(f"[FAIL] cannot read {args.input}: {exc}", file=sys.stderr)
        return 1
    if not args.no_normalize:
        verts_b = normalize(verts_b, "zmin")

    os.makedirs(args.out_dir, exist_ok=True)
    stem = args.prefix or os.path.splitext(os.path.basename(args.input))[0]
    written = []

    if args.compare:
        if not os.path.isfile(args.compare):
            print(f"[FAIL] comparison input not found: {args.compare}", file=sys.stderr)
            return 1
        try:
            verts_a, tris_a = load_mesh(args.compare)
        except Exception as exc:
            print(f"[FAIL] cannot read {args.compare}: {exc}", file=sys.stderr)
            return 1
        if not args.no_normalize:
            verts_a = normalize(verts_a, "zmin")
        sheet = figure_compare(verts_a, tris_a, verts_b, tris_b, args, fonts)
        path = os.path.join(args.out_dir, "compare_section.png")
        sheet.finish().save(path)
        written.append(path)

        # isometric pair
        side = max(360, int(args.size * 0.78))
        a = render_shaded(verts_a, tris_a, "iso", size=side, ss=args.ss,
                          outline=edge_style(args.edges))
        b = render_shaded(verts_b, tris_b, "iso", size=side, ss=args.ss,
                          outline=edge_style(args.edges))
        from PIL import Image, ImageDraw
        pair = Image.new("RGB", (a.width + b.width + 30, max(a.height, b.height) + 46), "white")
        pair.paste(a, (10, 40))
        pair.paste(b, (a.width + 20, 40))
        d = ImageDraw.Draw(pair)
        la = args.label_a or fonts.t("(a) 模型 A", "(a) model A")
        lb = args.label_b or fonts.t("(b) 模型 B", "(b) model B")
        d.text((16, 12), la, font=fonts.get(16), fill=(20, 20, 26))
        d.text((a.width + 26, 12), lb, font=fonts.get(16), fill=(20, 92, 38))
        path = os.path.join(args.out_dir, "compare_iso.png")
        pair.save(path)
        written.append(path)
    else:
        outs, iso_img = figure_single(verts_b, tris_b, args, fonts)
        if "section" in outs:
            path = os.path.join(args.out_dir, "section.png")
            outs["section"].save(path)
            written.append(path)
        views = [v.strip() for v in args.views.split(",") if v.strip()]
        unknown = [v for v in views if v not in ISO_BASIS]
        if unknown:
            print(f"[FAIL] unknown view(s): {', '.join(unknown)} "
                  f"(choose from {', '.join(VIEWS)})", file=sys.stderr)
            return 1
        for view in views:
            if view == "iso":
                img = iso_img
            else:
                img = render_shaded(verts_b, tris_b, view, size=args.size, ss=args.ss,
                                    outline=edge_style(args.edges))
            path = os.path.join(args.out_dir, f"{stem}_{view}.png")
            img.save(path)
            written.append(path)

    for p in written:
        print(f"[out] {p} ({os.path.getsize(p)} bytes)")
    lo, hi = bbox(verts_b)
    print("[size] %.2f x %.2f x %.2f mm" % (hi[0] - lo[0], hi[1] - lo[1], hi[2] - lo[2]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
