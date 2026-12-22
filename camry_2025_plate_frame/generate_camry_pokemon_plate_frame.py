"""Parametric 2-piece Clean Layered 3D California license plate frame for
2025 Toyota Camry LE (Hybrid).

Middle-Ground 3D Layered Diorama (100% pure Build123d B-Rep CAD):
  - Clean tiered 3D Pokemon (Bulbasaur..Sprigatito) in ONE continuous overlapping
    chain across X = 0:
      * Back row:  Z = 0..5.0 mm (flat on bed, zero supports) + raised 3D inner cushion tier Z = 5.0..5.9 mm
      * Front row: Z = 0..6.2 mm + raised 3D inner cushion tier Z = 6.2..7.2 mm
      * Clean bold vector interior line-art carved 1.5 mm deep (no tiny speckles)
  - Route-1 Corner Mounds + Curved Leaves (mirrored Left & Right); background oak trees
    removed so plate numbers stay fully unobstructed (California CVC 5201).
  - Slim rounded U-tabs (13.0 mm wide, 3.0 mm solid wall around Ø7.0 mm M6 holes) keep
    both top registration stickers (month & year) and "California" unobstructed.

Fits Bambu Lab A1 mini (180 x 180 x 180 mm): <= 167.0 x 164.7 x 7.2 mm per half.
Print orientation: Face-up (Z = 0 flat on build plate), zero supports.
"""

from __future__ import annotations

import math
import os
import struct
from collections import Counter

import numpy as np
from PIL import Image, ImageFilter

from build123d import (
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Kind,
    Locations,
    Mode,
    Plane,
    Polygon,
    RectangleRounded,
    chamfer,
    export_stl,
    extrude,
    offset,
)


# ---------------------------------------------------------------------------
# STL Reader & Validator
# ---------------------------------------------------------------------------

def _read_binary_stl(path):
    tris = []
    with open(path, "rb") as f:
        f.read(80)
        count = struct.unpack("<I", f.read(4))[0]
        for _ in range(count):
            data = struct.unpack("<12fH", f.read(50))
            tris.append((
                (data[3], data[4], data[5]),
                (data[6], data[7], data[8]),
                (data[9], data[10], data[11]),
            ))
    return tris


def _validate_mesh(tris):
    verts = {}
    edge_counts = Counter()
    signed_vol = 0.0
    xs, ys, zs = [], [], []

    def vid(p):
        key = (round(p[0], 4), round(p[1], 4), round(p[2], 4))
        if key not in verts:
            verts[key] = len(verts)
        return verts[key]

    for p1, p2, p3 in tris:
        v1, v2, v3 = vid(p1), vid(p2), vid(p3)
        for a, b in ((v1, v2), (v2, v3), (v3, v1)):
            edge_counts[(min(a, b), max(a, b))] += 1
        signed_vol += (
            p1[0] * (p2[1] * p3[2] - p2[2] * p3[1])
            - p1[1] * (p2[0] * p3[2] - p2[2] * p3[0])
            + p1[2] * (p2[0] * p3[1] - p2[1] * p3[0])
        ) / 6.0
        for p in (p1, p2, p3):
            xs.append(p[0])
            ys.append(p[1])
            zs.append(p[2])

    boundary = sum(1 for c in edge_counts.values() if c == 1)
    non_manifold = sum(1 for c in edge_counts.values() if c > 2)
    return {
        "triangles": len(tris),
        "vertices": len(verts),
        "volume_cm3": signed_vol / 1000.0,
        "bbox_mm": (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs)),
        "boundary_edges": boundary,
        "non_manifold_edges": non_manifold,
    }


# ---------------------------------------------------------------------------
# Smooth Marching Squares Contour Extractor (Clean Vector Polygons)
# ---------------------------------------------------------------------------

def _douglas_peucker(pts, tol):
    if len(pts) <= 3:
        return pts
    a, b = pts[0], pts[-1]
    dx, dy = b[0] - a[0], b[1] - a[1]
    norm = math.hypot(dx, dy)
    max_d = -1.0
    idx = 0
    for i in range(1, len(pts) - 1):
        p = pts[i]
        if norm < 1e-12:
            d = math.hypot(p[0] - a[0], p[1] - a[1])
        else:
            d = abs(dy * p[0] - dx * p[1] + b[0] * a[1] - b[1] * a[0]) / norm
        if d > max_d:
            max_d = d
            idx = i
    if max_d > tol:
        left = _douglas_peucker(pts[:idx + 1], tol)
        right = _douglas_peucker(pts[idx:], tol)
        return left[:-1] + right
    return [a, b]


def _marching_squares_loops(field: np.ndarray, level: float = 0.501) -> list[list[tuple[float, float]]]:
    h, w = field.shape
    segs = {}

    def interp(v1, v2):
        dv = v2 - v1
        if abs(dv) < 1e-9:
            return 0.5
        return max(0.02, min(0.98, (level - v1) / dv))

    def qkey(pt):
        return (round(pt[0], 4), round(pt[1], 4))

    TABLE = {
        0: [], 1: [(3, 2)], 2: [(2, 1)], 3: [(3, 1)],
        4: [(1, 0)], 5: [(3, 0), (1, 2)], 6: [(2, 0)], 7: [(3, 0)],
        8: [(0, 3)], 9: [(0, 2)], 10: [(0, 1), (2, 3)], 11: [(0, 1)],
        12: [(1, 3)], 13: [(1, 2)], 14: [(2, 3)], 15: [],
    }

    for r in range(h - 1):
        for c in range(w - 1):
            tl, tr, br, bl = field[r, c], field[r, c + 1], field[r + 1, c + 1], field[r + 1, c]
            code = (
                (8 if tl >= level else 0)
                | (4 if tr >= level else 0)
                | (2 if br >= level else 0)
                | (1 if bl >= level else 0)
            )
            pairs = TABLE[code]
            if not pairs:
                continue

            def edge_pt(e):
                if e == 0:
                    return (c + interp(tl, tr), float(r))
                if e == 1:
                    return (float(c + 1), r + interp(tr, br))
                if e == 2:
                    return (c + interp(bl, br), float(r + 1))
                return (float(c), r + interp(tl, bl))

            for e0, e1 in pairs:
                p0 = qkey(edge_pt(e0))
                p1 = qkey(edge_pt(e1))
                if p0 != p1:
                    segs.setdefault(p0, []).append(p1)

    loops = []
    used = set()
    for start, nxts in segs.items():
        for nxt in nxts:
            if (start, nxt) in used:
                continue
            loop = [start]
            cur = nxt
            used.add((start, cur))
            while cur != start:
                loop.append(cur)
                cand = [p for p in segs.get(cur, []) if (cur, p) not in used]
                if not cand:
                    break
                nxt_p = cand[0]
                used.add((cur, nxt_p))
                cur = nxt_p
            if cur == start and len(loop) >= 4:
                loops.append(loop)
    return loops


def _fill_holes(mask: np.ndarray) -> np.ndarray:
    h, w = mask.shape
    padded = np.zeros((h + 2, w + 2), dtype=bool)
    padded[1:-1, 1:-1] = mask
    visited = np.zeros_like(padded)
    stack = [(0, 0)]
    visited[0, 0] = True
    while stack:
        y, x = stack.pop()
        for ny, nx in ((y - 1, x), (y + 1, x), (y, x - 1), (y, x + 1)):
            if 0 <= ny < h + 2 and 0 <= nx < w + 2 and not visited[ny, nx] and not padded[ny, nx]:
                visited[ny, nx] = True
                stack.append((ny, nx))
    return (~visited)[1:-1, 1:-1]


def _poly_signed_area(pts):
    n = len(pts)
    return 0.5 * sum(
        pts[i][0] * pts[(i + 1) % n][1] - pts[(i + 1) % n][0] * pts[i][1]
        for i in range(n)
    )


def _extract_pokemon_tiered(
    png_path: str,
    target_h_mm: float,
    rotate_deg: float = 0.0,
    mirror_x: bool = False,
    min_detail_mm2: float = 0.45,
):
    """Return (outer_mm, inner_cushion_mm, foot_mm, details_cut_mm, details_keep_mm, width_mm)."""
    im = Image.open(png_path).convert("RGBA")
    if mirror_x:
        im = im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if abs(rotate_deg) > 0.1:
        im = im.rotate(rotate_deg, resample=Image.Resampling.BICUBIC, expand=True)
    arr = np.array(im)
    ys, xs = np.where(arr[:, :, 3] > 128)
    crop = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    cw, ch = crop.size
    px_per_mm = 4.5
    nh = max(60, int(round(target_h_mm * px_per_mm)))
    nw = max(24, int(round(cw * nh / ch)))
    pad = 16

    crop_r = crop.resize((nw, nh), Image.Resampling.BILINEAR)
    rgba = np.zeros((nh + 2 * pad, nw + 2 * pad, 4), dtype=np.uint8)
    rgba[pad:pad + nh, pad:pad + nw] = np.array(crop_r)

    op = rgba[:, :, 3] > 110
    op_clean = _fill_holes(op)

    # 1. Clean outer silhouette contour
    op_blur = np.array(
        Image.fromarray((op_clean * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.1))
    ) / 255.0
    outer_loops = _marching_squares_loops(op_blur, 0.501)
    outer_px = max(outer_loops, key=lambda lp: abs(_poly_signed_area(lp)))

    # 2. Inner raised cushion tier (eroded ~1.6 mm inward -> gives clean 3D stepped volume!)
    k_inner = int(round(1.6 * px_per_mm * 2.0)) | 1
    inner_mask = np.array(
        Image.fromarray((op_clean * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(max(3, k_inner)))
    ) > 128
    inner_blur = np.array(
        Image.fromarray((inner_mask * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.5))
    ) / 255.0
    inner_loops_px = _marching_squares_loops(inner_blur, 0.501)

    # 3. Contoured lower ankle/foot support (bottom ~38% dilated +1.9 mm)
    foot_cutoff_r = pad + int(round(0.62 * nh))
    lower_only = op_clean.copy()
    lower_only[:foot_cutoff_r, :] = False
    k_foot = int(round(1.9 * px_per_mm * 2.0)) | 1
    foot_dil = np.array(
        Image.fromarray((lower_only * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(max(3, k_foot)))
    ) > 128
    foot_dil[:pad + int(round(0.56 * nh)), :] = False
    foot_dil = _fill_holes(foot_dil)
    foot_blur = np.array(
        Image.fromarray((foot_dil * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=1.5))
    ) / 255.0
    foot_loops = _marching_squares_loops(foot_blur, 0.501)
    foot_px = max(foot_loops, key=lambda lp: abs(_poly_signed_area(lp))) if foot_loops else outer_px

    # 4. Clean bold interior line-art (skip tiny noisy specks < 0.45 mm^2)
    rgb = rgba[:, :, :3].astype(np.float32)
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    lum_filled = np.where(op_clean, lum, 210.0)
    lum_blur = np.array(
        Image.fromarray(np.clip(lum_filled, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=4.5))
    ).astype(np.float32)

    op_eroded = np.array(
        Image.fromarray((op_clean * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(5))
    ) > 128
    raw_lines = op_eroded & ((lum < lum_blur - 20.0) | (lum < 54.0))
    lines_dil = np.array(
        Image.fromarray((raw_lines * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    ) > 128
    lines_dil &= op_eroded
    lines_blur = np.array(
        Image.fromarray((lines_dil * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=0.85))
    ) / 255.0
    detail_loops_px = _marching_squares_loops(lines_blur, 0.501)

    oxs = [p[0] for p in outer_px]
    oys = [p[1] for p in outer_px]
    cx_px = 0.5 * (min(oxs) + max(oxs))
    bot_px = max(oys)
    mm_per_px = target_h_mm / (max(oys) - min(oys))
    width_mm = (max(oxs) - min(oxs)) * mm_per_px

    def to_mm(loop_px, dp_tol, min_area_mm2=0.0):
        pts = [((p[0] - cx_px) * mm_per_px, (bot_px - p[1]) * mm_per_px) for p in loop_px]
        simp = _douglas_peucker(pts + [pts[0]], dp_tol)[:-1]
        if len(simp) < 3 or abs(_poly_signed_area(simp)) < min_area_mm2:
            return None
        if _poly_signed_area(simp) < 0:
            simp = list(reversed(simp))
        return simp

    outer_mm = to_mm(outer_px, 0.16, 5.0)
    inner_cushions_mm = []
    for lp in inner_loops_px:
        if _poly_signed_area(lp) >= 0:
            pm = to_mm(lp, 0.20, 5.0)
            if pm is not None:
                inner_cushions_mm.append(pm)
    foot_mm = to_mm(foot_px, 0.25, 4.0)

    details_cut_mm = []
    details_keep_mm = []
    for lp in detail_loops_px:
        area_px = _poly_signed_area(lp)
        pm = to_mm(lp, 0.14, min_detail_mm2)
        if pm is not None:
            if area_px >= 0:
                details_cut_mm.append(pm)
            else:
                details_keep_mm.append(pm)

    return outer_mm, inner_cushions_mm, foot_mm, details_cut_mm, details_keep_mm, width_mm


# ---------------------------------------------------------------------------
# Illustrative Vector Scenery & Simplified Pokemon Berries
# ---------------------------------------------------------------------------

def _curved_leaf_poly(bx: float, by: float, length: float, width: float, angle_deg: float, bend: float):
    ang = math.radians(angle_deg)
    ca, sa = math.cos(ang), math.sin(ang)

    def rot(lx, ly):
        return (bx + lx * ca - ly * sa, by + lx * sa + ly * ca)

    steps = 10
    left_pts, right_pts = [], []
    for i in range(steps + 1):
        t = i / steps
        sx = bend * (t ** 1.7)
        sy = length * t
        hw = 0.5 * width * math.sin(math.pi * (t ** 0.72))
        if i == 0:
            hw = 0.28 * width
        left_pts.append(rot(sx - hw, sy))
        right_pts.append(rot(sx + hw, sy))
    return left_pts + list(reversed(right_pts[1:-1]))


def _rolling_ground_poly(x0: float, x1: float, y_bot: float, y_base: float):
    pts = [(x0, y_bot), (x1, y_bot)]
    n = 72
    for i in range(n + 1):
        t = 1.0 - i / n
        x = x0 + t * (x1 - x0)
        norm_x = x / 115.0
        hill = 5.5 * math.exp(-0.85 * (norm_x ** 2))
        undulation = 1.3 * math.sin(x * 0.055) + 0.7 * math.cos(x * 0.11)
        edge_fade = max(0.0, min(1.0, (151.0 - abs(x)) / 18.0))
        y = y_base + edge_fade * (hill + undulation)
        pts.append((x, y))
    return pts


def _pecha_heart_poly(cx: float, cy: float, r: float, mirror_sign: float = 1.0):
    """Smooth illustrative Pecha Berry peach/heart silhouette centered at (cx, cy)."""
    pts = []
    n = 36
    for i in range(n):
        t = 2.0 * math.pi * i / n
        # Stylized plump heart-peach curve
        hx = 0.92 * (math.sin(t) ** 3) * r * mirror_sign
        hy = (0.78 * math.cos(t) - 0.24 * math.cos(2 * t) - 0.08 * math.cos(3 * t)) * r
        pts.append((cx + hx, cy + hy + 0.12 * r))
    return pts


def _add_illustrative_berries(bush_z: float):
    """Carve 3 bold, solid-recessed illustrative Pokemon berries directly INSIDE
    the 3 front bush mounds on BOTH Left and Right sides (mirrored symmetrically).
    Solid 1.5 mm deep berry pockets with raised inner seeds/clefts give crisp,
    high-contrast shadows without tiny wireframe lines or offset badge rings.
    """
    engrave_d = 1.5

    # 1. OUTER MOUND (±140.0, -86.5): ORAN BERRY
    #    Solid carved plump berry + 2 crown leaves, with 3 raised spots inside
    for s in (-1.0, 1.0):
        bx, by = s * 140.0, -86.8
        with BuildSketch(Plane.XY.offset(bush_z)) as sk:
            with Locations((bx, by - 0.6)):
                Circle(4.5)
            Polygon(*_curved_leaf_poly(bx, by + 3.1, 4.0, 3.0, s * 30.0, -s * 0.9))
            Polygon(*_curved_leaf_poly(bx, by + 3.1, 3.8, 2.8, -s * 26.0, s * 0.8))
            # Leave 3 solid raised berry spots inside the carved pocket
            for dx, dy in ((-1.6 * s, 0.4), (1.7 * s, 0.7), (0.1 * s, -1.7)):
                with Locations((bx + dx, by - 0.6 + dy)):
                    Circle(0.85, mode=Mode.SUBTRACT)
        extrude(sk.sketch, amount=-engrave_d, mode=Mode.SUBTRACT)

    # 2. MIDDLE BIG MOUND (±125.5, -86.5): PECHA BERRY
    #    Solid carved heart-peach + 2 crown leaves, with a raised curved cleft ridge
    for s in (-1.0, 1.0):
        bx, by = s * 125.5, -86.7
        cleft = _curved_leaf_poly(bx - s * 0.25, by - 3.6, 5.4, 0.95, -s * 6.0, s * 1.1)
        with BuildSketch(Plane.XY.offset(bush_z)) as sk:
            Polygon(*_pecha_heart_poly(bx, by - 0.5, 5.4, s))
            Polygon(*_curved_leaf_poly(bx + s * 0.4, by + 3.1, 4.2, 3.0, s * 32.0, -s * 1.0))
            Polygon(*_curved_leaf_poly(bx - s * 0.4, by + 3.0, 3.5, 2.6, -s * 36.0, s * 0.8))
            Polygon(*cleft, mode=Mode.SUBTRACT)
        extrude(sk.sketch, amount=-engrave_d, mode=Mode.SUBTRACT)

    # 3. INNER MOUND (±111.0, -87.0): CHERI BERRY
    #    Solid carved twin cherries + arched stems + top leaf
    for s in (-1.0, 1.0):
        bx, by = s * 111.0, -87.0
        with BuildSketch(Plane.XY.offset(bush_z)) as sk:
            with Locations((bx - 2.3 * s, by - 1.5)):
                Circle(2.5)
            with Locations((bx + 2.3 * s, by - 1.2)):
                Circle(2.4)
            Polygon(*_curved_leaf_poly(bx - 2.1 * s, by + 0.2, 4.6, 1.25, -s * 24.0, s * 1.1))
            Polygon(*_curved_leaf_poly(bx + 2.1 * s, by + 0.4, 4.3, 1.25, s * 22.0, -s * 1.0))
            Polygon(*_curved_leaf_poly(bx, by + 3.8, 3.9, 2.8, s * 42.0, -s * 1.0))
            # Tiny raised shine dots on each cherry
            with Locations((bx - 2.3 * s, by - 1.5), (bx + 2.3 * s, by - 1.2)):
                Circle(0.65, mode=Mode.SUBTRACT)
        extrude(sk.sketch, amount=-engrave_d, mode=Mode.SUBTRACT)


# ---------------------------------------------------------------------------
# Build123d Assembly (Middle-Ground Layered Vector Diorama)
# ---------------------------------------------------------------------------

def build_camry_3d_pokemon_frame(sprites_dir: str):
    pocket_w, pocket_h = 306.0, 153.6
    outer_w = 318.0
    top_y = 81.8
    bot_y = -82.8      # matches plain frame (6.0 mm rim below plate); total height = 164.6 mm
    outer_h = top_y - bot_y
    outer_cy = 0.5 * (top_y + bot_y)

    base_top_y = -73.3     # 2.9 mm overlap over bottom edge of plate (-76.2 mm) -> zero car body visible!
    open_w = 299.0
    open_top_y = 73.3

    # Crisp Layered Z Heights (Face-Up print, Z = 0 flat on bed, NO supports)
    z_base = 2.8           # Frame + rolling ground + contoured ankle support
    z_bush_back = 3.8      # Back foliage bushes & curved leaves (saved_v1)
    z_bush_front = 4.9     # Front rounded bush mounds & scallop circles (saved_v1)
    z_back_base = 5.0      # Back-row Pokemon main body
    z_back_top = 5.9       # Back-row Pokemon raised 3D inner cushion tier
    z_front_base = 6.2     # Front-row Pokemon main body
    z_front_top = 7.2      # Front-row Pokemon raised 3D inner cushion tier
    engrave_depth = 1.5    # Deeper facial & body line-art for sharper shadow contrast

    hole_x = 88.9
    hole_y = 60.325
    hole_r = 3.5
    tab_w = 13.0           # Slim U-tab (3.0 mm solid wall around Ø7.0 mm M6 hole) clears SEP & 2027 stickers
    tab_r = 0.5 * tab_w    # 6.5 mm semicircular bottom centered on screw hole (Y_bot = 53.825 mm)

    dt_len = 8.0
    dt_neck_hw = 1.8
    dt_head_hw = 2.8
    dt_clear = 0.15
    dt_len_clear = 0.25

    # Hand-tuned area-balanced heights scaled (~0.82x) so standing at Y = -81.0 mm
    # (inside the 9.5 mm bottom rail, zero car body gap!) covers dmv.ca.gov while
    # keeping the tallest ear tip (25.8 mm -> Y = -55.2 mm) clear below "751ACK1" (~-53.2 mm).
    starters_meta = [
        # (pid, name, is_front_layer, target_h_mm)
        (1,   "bulbasaur",  True,  22.6),
        (158, "totodile",   False, 25.8),
        (255, "torchic",    True,  25.8),
        (390, "chimchar",   False, 25.4),
        (498, "tepig",      True,  24.2),
        (656, "froakie",    False, 22.1),
        (728, "popplio",    True,  21.7),
        (816, "sobble",     False, 25.0),
        (906, "sprigatito", True,  23.4),
    ]

    stand_y = -81.0        # 1.8 mm above bot_y (-82.8 mm), fully backed by the bottom rail & plate
    raw_extracted = []
    for pid, name, is_front, th in starters_meta:
        png_path = os.path.join(sprites_dir, f"{pid}_{name}.png")
        outer_p, inners_p, foot_p, d_cut, d_keep, w_mm = _extract_pokemon_tiered(png_path, th)
        raw_extracted.append((name, th, is_front, outer_p, inners_p, foot_p, d_cut, d_keep, w_mm))

    overlap_mm = 1.5       # slightly looser overlap so scaled chain fills the bottom rail harmoniously
    total_chain_w = sum(item[8] for item in raw_extracted) - overlap_mm * (len(raw_extracted) - 1)
    cur_left = -0.5 * total_chain_w
    extracted = []
    for name, th, is_front, outer_p, inners_p, foot_p, d_cut, d_keep, w_mm in raw_extracted:
        xpos = cur_left + 0.5 * w_mm
        cur_left += w_mm - overlap_mm
        extracted.append((name, xpos, is_front, outer_p, inners_p, foot_p, d_cut, d_keep, w_mm))
        print(f"  {name:10s}: width={w_mm:.1f}mm, height={th:.1f}mm, x={xpos:+.1f}, inner_tiers={len(inners_p)}, details={len(d_cut)}")

    with BuildPart() as full_frame:
        # 1. Flat-backed Base Frame (Z = 0 .. z_base)
        with BuildSketch():
            with Locations((0, outer_cy)):
                RectangleRounded(outer_w, outer_h, radius=6.0)
        extrude(amount=z_base)

        with BuildSketch():
            cut_h = open_top_y - base_top_y
            cut_cy = 0.5 * (open_top_y + base_top_y)
            with Locations((0, cut_cy)):
                RectangleRounded(open_w, cut_h, radius=3.0)
        extrude(amount=z_base, mode=Mode.SUBTRACT)

        tab_top_y = open_top_y + 1.0
        neck_h = tab_top_y - hole_y
        neck_cy = 0.5 * (tab_top_y + hole_y)
        with BuildSketch():
            with Locations((-hole_x, neck_cy), (hole_x, neck_cy)):
                Polygon(
                    (-tab_r, -0.5 * neck_h),
                    (tab_r, -0.5 * neck_h),
                    (tab_r, 0.5 * neck_h),
                    (-tab_r, 0.5 * neck_h),
                )
            with Locations((-hole_x, hole_y), (hole_x, hole_y)):
                Circle(tab_r)
        extrude(amount=z_base)

        with BuildSketch():
            with Locations((-hole_x, hole_y), (hole_x, hole_y)):
                Circle(hole_r)
        extrude(amount=z_base, mode=Mode.SUBTRACT)

        # 2. Smooth Rolling Ground + Contoured Ankle Support (Z = 0 .. z_base)
        ground_poly = _rolling_ground_poly(-152.0, 152.0, bot_y + 2.0, base_top_y)
        with BuildSketch():
            Polygon(*ground_poly)
            for _, xpos, _, _, _, foot_p, _, _, _ in extracted:
                if foot_p is not None:
                    Polygon(*[(px + xpos, py + stand_y) for px, py in foot_p])
        extrude(amount=z_base)

        # 3a. Background oak trees removed to keep plate characters ("7" and "1") fully unobstructed (CVC 5201).

        # 3b. Bushes, Curved Leaves & Circle Mounds raised onto the new bottom rail (-82.8 .. -73.3 mm)
        # Keep top of leaves strictly below Y = -55.0 mm to clear plate characters "7" and "1".
        bush_dy = 14.0
        back_bushes = [
            (-144.0, -81.0 + bush_dy, 10.5),
            (-131.5, -83.5 + bush_dy, 9.5),
            (-118.0, -84.0 + bush_dy, 8.8),
            (-104.5, -85.5 + bush_dy, 7.8),
            (-91.5,  -87.0 + bush_dy, 7.0),
        ]
        front_bushes = [
            (-140.0, -86.5 + bush_dy, 8.2),
            (-127.0, -87.0 + bush_dy, 8.8),
            (-114.0, -87.5 + bush_dy, 7.8),
            (-100.5, -88.5 + bush_dy, 6.5),
        ]
        curved_leaves = [
            (-143.0, -76.0 + bush_dy, 7.5, 4.0,  14.0, -2.5),
            (-135.0, -78.0 + bush_dy, 8.0, 3.8, -10.0,  2.5),
            (-123.5, -79.5 + bush_dy, 8.5, 3.8,   8.0, -2.2),
            (-109.5, -81.5 + bush_dy, 8.5, 3.6, -14.0,  2.2),
        ]

        with BuildSketch():
            for bx, by, br in back_bushes:
                with Locations((bx, by), (-bx, by)):
                    Circle(br)
            for bx, by, l, w, ang, bend in curved_leaves:
                Polygon(*_curved_leaf_poly(bx, by, l, w, ang, bend))
                Polygon(*_curved_leaf_poly(-bx, by, l, w, -ang, -bend))
        extrude(amount=z_bush_back)

        with BuildSketch():
            for bx, by, br in front_bushes:
                with Locations((bx, by), (-bx, by)):
                    Circle(br)
        extrude(amount=z_bush_front)

        # Concentric bush scallop arcs + 5-petal blossom/berry in middle mound (0.9 mm deep)
        flower_cx, flower_cy = -127.0, -85.5 + bush_dy
        with BuildSketch(Plane.XY.offset(z_bush_front)):
            for bx, by, br in front_bushes[:3]:
                with Locations((bx, by), (-bx, by)):
                    Circle(br - 1.8)
                    Circle(br - 2.9, mode=Mode.SUBTRACT)
            for fx in (flower_cx, -flower_cx):
                for k in range(5):
                    pa = 2.0 * math.pi * k / 5.0
                    px = fx + 2.4 * math.cos(pa)
                    py = flower_cy + 2.4 * math.sin(pa)
                    with Locations((px, py)):
                        Circle(1.35)
                with Locations((fx, flower_cy)):
                    Circle(1.1)
        extrude(amount=-0.9, mode=Mode.SUBTRACT)

        # 4. Back-Row 3D Tiered Pokemon (Body Z=0..5.0 + Inner Cushion Z=5.0..5.9)
        # Extruded from Z=0 flat on the build plate so zero supports are needed.
        with BuildSketch():
            for _, xpos, is_front, outer_p, _, _, _, _, _ in extracted:
                if not is_front:
                    Polygon(*[(px + xpos, py + stand_y) for px, py in outer_p])
        extrude(amount=z_back_base)

        with BuildSketch(Plane.XY.offset(z_back_base)):
            for _, xpos, is_front, _, inners_p, _, _, _, _ in extracted:
                if not is_front:
                    for ip in inners_p:
                        Polygon(*[(px + xpos, py + stand_y) for px, py in ip])
        extrude(amount=z_back_top - z_back_base)

        # Carve clean back-row details through top tier
        with BuildSketch(Plane.XY.offset(z_back_top)):
            for _, xpos, is_front, _, _, _, d_cut, d_keep, _ in extracted:
                if not is_front:
                    for dp in d_cut:
                        Polygon(*[(px + xpos, py + stand_y) for px, py in dp])
                    for dp in d_keep:
                        Polygon(*[(px + xpos, py + stand_y) for px, py in dp], mode=Mode.SUBTRACT)
        extrude(amount=-(engrave_depth + (z_back_top - z_back_base)), mode=Mode.SUBTRACT)

        # 5. Front-Row 3D Tiered Pokemon (Body Z=0..6.2 + Inner Cushion Z=6.2..7.2)
        with BuildSketch():
            for _, xpos, is_front, outer_p, _, _, _, _, _ in extracted:
                if is_front:
                    Polygon(*[(px + xpos, py + stand_y) for px, py in outer_p])
        extrude(amount=z_front_base)

        with BuildSketch(Plane.XY.offset(z_front_base)):
            for _, xpos, is_front, _, inners_p, _, _, _, _ in extracted:
                if is_front:
                    for ip in inners_p:
                        Polygon(*[(px + xpos, py + stand_y) for px, py in ip])
        extrude(amount=z_front_top - z_front_base)

        # Carve clean front-row details through top tier
        with BuildSketch(Plane.XY.offset(z_front_top)):
            for _, xpos, is_front, _, _, _, d_cut, d_keep, _ in extracted:
                if is_front:
                    for dp in d_cut:
                        Polygon(*[(px + xpos, py + stand_y) for px, py in dp])
                    for dp in d_keep:
                        Polygon(*[(px + xpos, py + stand_y) for px, py in dp], mode=Mode.SUBTRACT)
        extrude(amount=-(engrave_depth + (z_front_top - z_front_base)), mode=Mode.SUBTRACT)

        # 6. Outer edge chamfer
        outer_top_edges = full_frame.edges().filter_by(
            lambda e: abs(e.center().Z - z_base) < 0.02
            and (abs(e.center().X) > pocket_w / 2.0 or e.center().Y > open_top_y + 1.0 or e.center().Y < bot_y + 0.5)
        )
        try:
            chamfer(outer_top_edges, length=0.5)
        except Exception:
            pass

    base_solid = full_frame.part

    # Split at X = 0, EXCEPT keep #5 Tepig 100% intact on the Left half (protruding past X = 0)
    # and carve a matching +0.18 mm clearance pocket out of the Right half to receive Tepig cleanly!
    tepig_info = [item for item in extracted if item[0] == "tepig"][0]
    _, t_xpos, _, t_outer, t_inners, t_foot, t_dcut, t_dkeep, _ = tepig_info

    # Build pure Tepig solid (only the portion protruding X >= 0) + +0.18 mm XY clearance mask
    with BuildPart() as tepig_solid_part:
        with BuildSketch():
            Polygon(*[(px + t_xpos, py + stand_y) for px, py in t_outer])
        extrude(amount=z_front_base)
        with BuildSketch(Plane.XY.offset(z_front_base)):
            for ip in t_inners:
                Polygon(*[(px + t_xpos, py + stand_y) for px, py in ip])
        extrude(amount=z_front_top - z_front_base)
        with BuildSketch(Plane.XY.offset(z_front_top)):
            for dp in t_dcut:
                Polygon(*[(px + t_xpos, py + stand_y) for px, py in dp])
            for dp in t_dkeep:
                Polygon(*[(px + t_xpos, py + stand_y) for px, py in dp], mode=Mode.SUBTRACT)
        extrude(amount=-(engrave_depth + (z_front_top - z_front_base)), mode=Mode.SUBTRACT)

    with BuildPart() as tepig_clearance_cutter:
        with BuildSketch():
            p_tol = Polygon(*[(px + t_xpos, py + stand_y) for px, py in t_outer])
            try:
                offset(p_tol, amount=0.18, kind=Kind.ROUND)
            except Exception:
                pass
        extrude(amount=z_front_top + 2.0)

    with BuildPart() as left_cutter:
        with Locations((-outer_w / 2.0, outer_cy, z_front_top / 2.0)):
            Box(outer_w, outer_h + 10.0, z_front_top + 4.0)
    with BuildPart() as right_cutter:
        with Locations((outer_w / 2.0, outer_cy, z_front_top / 2.0)):
            Box(outer_w, outer_h + 10.0, z_front_top + 4.0)

    tepig_overhang_right = tepig_solid_part.part & right_cutter.part
    left_half = (base_solid & left_cutter.part) + tepig_overhang_right
    right_half = (base_solid & right_cutter.part) - tepig_clearance_cutter.part

    y_top_dt = 0.5 * (open_top_y + top_y)
    y_bot_dt1 = -78.0
    y_bot_dt2 = -75.0

    with BuildPart() as male_dt:
        for ym in (y_top_dt, y_bot_dt1):
            with BuildSketch():
                Polygon(
                    (-0.5, ym - dt_neck_hw),
                    (dt_len, ym - dt_head_hw),
                    (dt_len, ym + dt_head_hw),
                    (-0.5, ym + dt_neck_hw),
                )
            extrude(amount=z_base)

    with BuildPart() as female_dt:
        for ym in (y_top_dt, y_bot_dt1):
            with BuildSketch():
                Polygon(
                    (-0.5, ym - (dt_neck_hw + dt_clear)),
                    (dt_len + dt_len_clear, ym - (dt_head_hw + dt_clear)),
                    (dt_len + dt_len_clear, ym + (dt_head_hw + dt_clear)),
                    (-0.5, ym + (dt_neck_hw + dt_clear)),
                )
            extrude(amount=z_base)

    left_half = left_half + male_dt.part
    right_half = right_half - female_dt.part

    return left_half, right_half


# ---------------------------------------------------------------------------
# High-Detail 3D Shaded Preview Renderer
# ---------------------------------------------------------------------------

def _render_preview(left_tris, right_tris, out_path):
    width, height = 1200, 760
    bg = (244, 246, 249)
    img = np.full((height, width, 3), bg, dtype=np.uint8)

    def draw_panel(tris_colored, vx0, vy0, vw, vh, view_fn, crop_bbox=None):
        zbuf = np.full((vh, vw), -1e18, dtype=np.float64)
        pts_all = [view_fn(p) for tris, _ in tris_colored for tri in tris for p in tri]
        if crop_bbox is None:
            xs = [p[0] for p in pts_all]
            ys = [p[1] for p in pts_all]
            minx_b, maxx_b = min(xs), max(xs)
            miny_b, maxy_b = min(ys), max(ys)
        else:
            minx_b, maxx_b, miny_b, maxy_b = crop_bbox

        cx = 0.5 * (minx_b + maxx_b)
        cy = 0.5 * (miny_b + maxy_b)
        scale = min(0.92 * vw / max(maxx_b - minx_b, 1.0), 0.90 * vh / max(maxy_b - miny_b, 1.0))
        ox, oy = vw * 0.5, vh * 0.5

        light = np.array([0.40, -0.55, 0.73])
        light /= np.linalg.norm(light)

        for tris, base_col in tris_colored:
            for p1, p2, p3 in tris:
                q1, q2, q3 = view_fn(p1), view_fn(p2), view_fn(p3)
                ux, uy, uz = q2[0] - q1[0], q2[1] - q1[1], q2[2] - q1[2]
                vx, vy, vz = q3[0] - q1[0], q3[1] - q1[1], q3[2] - q1[2]
                nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
                nl = math.sqrt(nx * nx + ny * ny + nz * nz)
                if nl < 1e-12:
                    continue
                nx, ny, nz = nx / nl, ny / nl, nz / nl
                if nz < 0:
                    nx, ny, nz = -nx, -ny, -nz
                ndotl = max(0.0, nx * light[0] + ny * light[1] + nz * light[2])
                avg_raw_z = (p1[2] + p2[2] + p3[2]) / 3.0
                height_boost = 0.66 + 0.075 * avg_raw_z
                shade = (0.34 + 0.66 * ndotl) * min(1.22, height_boost)
                col = (
                    min(255, int(base_col[0] * shade)),
                    min(255, int(base_col[1] * shade)),
                    min(255, int(base_col[2] * shade)),
                )

                s1 = (ox + (q1[0] - cx) * scale, oy - (q1[1] - cy) * scale, q1[2])
                s2 = (ox + (q2[0] - cx) * scale, oy - (q2[1] - cy) * scale, q2[2])
                s3 = (ox + (q3[0] - cx) * scale, oy - (q3[1] - cy) * scale, q3[2])

                minx = max(0, int(math.floor(min(s1[0], s2[0], s3[0]))))
                maxx = min(vw - 1, int(math.ceil(max(s1[0], s2[0], s3[0]))))
                miny = max(0, int(math.floor(min(s1[1], s2[1], s3[1]))))
                maxy = min(vh - 1, int(math.ceil(max(s1[1], s2[1], s3[1]))))
                if minx > maxx or miny > maxy:
                    continue

                denom = (s2[1] - s3[1]) * (s1[0] - s3[0]) + (s3[0] - s2[0]) * (s1[1] - s3[1])
                if abs(denom) < 1e-9:
                    continue
                for py in range(miny, maxy + 1):
                    for px in range(minx, maxx + 1):
                        w1 = ((s2[1] - s3[1]) * (px - s3[0]) + (s3[0] - s2[0]) * (py - s3[1])) / denom
                        w2 = ((s3[1] - s1[1]) * (px - s3[0]) + (s1[0] - s3[0]) * (py - s3[1])) / denom
                        w3 = 1.0 - w1 - w2
                        if w1 >= -1e-4 and w2 >= -1e-4 and w3 >= -1e-4:
                            pz = w1 * s1[2] + w2 * s2[2] + w3 * s3[2]
                            if pz > zbuf[py, px]:
                                zbuf[py, px] = pz
                                img[vy0 + py, vx0 + px] = col

    def front_view(p):
        return (p[0], p[1], p[2])

    def oblique_3d(p):
        x, y, z = p[0], p[1], p[2]
        ax = 0.58
        yr = y * math.cos(ax) - z * math.sin(ax)
        zr = y * math.sin(ax) + z * math.cos(ax)
        ay = -0.18
        xr = x * math.cos(ay) + zr * math.sin(ay)
        zr2 = -x * math.sin(ay) + zr * math.cos(ay)
        return (xr, yr, zr2)

    col_grey_l = (150, 156, 164)
    col_grey_r = (142, 148, 156)

    draw_panel([(left_tris, col_grey_l), (right_tris, col_grey_r)], 0, 0, 600, 380, front_view)
    draw_panel(
        [(left_tris, col_grey_l), (right_tris, col_grey_r)],
        600, 0, 600, 380, oblique_3d,
        crop_bbox=(-148.0, 22.0, -78.0, -24.0),
    )
    draw_panel(
        [(left_tris, col_grey_l), (right_tris, col_grey_r)],
        0, 380, 1200, 380, front_view,
        crop_bbox=(-162.0, 162.0, -85.0, 28.0),
    )

    img[380, :] = (208, 215, 222)
    img[:380, 600] = (208, 215, 222)
    Image.fromarray(img).save(out_path)


def _render_single_half(tris, base_col, out_path, is_left: bool):
    """Render an individual Left or Right half PNG (Front View + Zoomed 3D Oblique Scene)."""
    width, height = 1080, 480
    bg = (244, 246, 249)
    img = np.full((height, width, 3), bg, dtype=np.uint8)

    def draw_panel(vx0, vy0, vw, vh, view_fn, crop_bbox=None):
        zbuf = np.full((vh, vw), -1e18, dtype=np.float64)
        pts_all = [view_fn(p) for tri in tris for p in tri]
        if crop_bbox is None:
            xs = [p[0] for p in pts_all]
            ys = [p[1] for p in pts_all]
            minx_b, maxx_b = min(xs), max(xs)
            miny_b, maxy_b = min(ys), max(ys)
        else:
            minx_b, maxx_b, miny_b, maxy_b = crop_bbox

        cx = 0.5 * (minx_b + maxx_b)
        cy = 0.5 * (miny_b + maxy_b)
        scale = min(0.90 * vw / max(maxx_b - minx_b, 1.0), 0.90 * vh / max(maxy_b - miny_b, 1.0))
        ox, oy = vw * 0.5, vh * 0.5

        light = np.array([0.40, -0.55, 0.73])
        light /= np.linalg.norm(light)

        for p1, p2, p3 in tris:
            q1, q2, q3 = view_fn(p1), view_fn(p2), view_fn(p3)
            ux, uy, uz = q2[0] - q1[0], q2[1] - q1[1], q2[2] - q1[2]
            vx, vy, vz = q3[0] - q1[0], q3[1] - q1[1], q3[2] - q1[2]
            nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
            nl = math.sqrt(nx * nx + ny * ny + nz * nz)
            if nl < 1e-12:
                continue
            nx, ny, nz = nx / nl, ny / nl, nz / nl
            if nz < 0:
                nx, ny, nz = -nx, -ny, -nz
            ndotl = max(0.0, nx * light[0] + ny * light[1] + nz * light[2])
            avg_raw_z = (p1[2] + p2[2] + p3[2]) / 3.0
            height_boost = 0.66 + 0.075 * avg_raw_z
            shade = (0.34 + 0.66 * ndotl) * min(1.22, height_boost)
            col = (
                min(255, int(base_col[0] * shade)),
                min(255, int(base_col[1] * shade)),
                min(255, int(base_col[2] * shade)),
            )

            s1 = (ox + (q1[0] - cx) * scale, oy - (q1[1] - cy) * scale, q1[2])
            s2 = (ox + (q2[0] - cx) * scale, oy - (q2[1] - cy) * scale, q2[2])
            s3 = (ox + (q3[0] - cx) * scale, oy - (q3[1] - cy) * scale, q3[2])

            minx = max(0, int(math.floor(min(s1[0], s2[0], s3[0]))))
            maxx = min(vw - 1, int(math.ceil(max(s1[0], s2[0], s3[0]))))
            miny = max(0, int(math.floor(min(s1[1], s2[1], s3[1]))))
            maxy = min(vh - 1, int(math.ceil(max(s1[1], s2[1], s3[1]))))
            if minx > maxx or miny > maxy:
                continue

            denom = (s2[1] - s3[1]) * (s1[0] - s3[0]) + (s3[0] - s2[0]) * (s1[1] - s3[1])
            if abs(denom) < 1e-9:
                continue
            for py in range(miny, maxy + 1):
                for px in range(minx, maxx + 1):
                    w1 = ((s2[1] - s3[1]) * (px - s3[0]) + (s3[0] - s2[0]) * (py - s3[1])) / denom
                    w2 = ((s3[1] - s1[1]) * (px - s3[0]) + (s1[0] - s3[0]) * (py - s3[1])) / denom
                    w3 = 1.0 - w1 - w2
                    if w1 >= -1e-4 and w2 >= -1e-4 and w3 >= -1e-4:
                        pz = w1 * s1[2] + w2 * s2[2] + w3 * s3[2]
                        if pz > zbuf[py, px]:
                            zbuf[py, px] = pz
                            img[vy0 + py, vx0 + px] = col

    def front_view(p):
        return (p[0], p[1], p[2])

    def oblique_3d(p):
        x, y, z = p[0], p[1], p[2]
        ax = 0.56
        yr = y * math.cos(ax) - z * math.sin(ax)
        zr = y * math.sin(ax) + z * math.cos(ax)
        ay = -0.18 if is_left else 0.18
        xr = x * math.cos(ay) + zr * math.sin(ay)
        zr2 = -x * math.sin(ay) + zr * math.cos(ay)
        return (xr, yr, zr2)

    draw_panel(0, 0, 500, height, front_view)
    crop = (-150.0, 22.0, -78.0, -14.0) if is_left else (-12.0, 150.0, -78.0, -14.0)
    draw_panel(500, 0, 580, height, oblique_3d, crop_bbox=crop)
    img[:, 500] = (208, 215, 222)
    Image.fromarray(img).save(out_path)


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    sprites_dir = os.path.join(out_dir, "sprites")
    print("Building clean layered 3D B-Rep Pokemon frame...")
    left_half, right_half = build_camry_3d_pokemon_frame(sprites_dir)

    left_stl = os.path.join(out_dir, "camry_2025_ca_pokemon_frame_left.stl")
    right_stl = os.path.join(out_dir, "camry_2025_ca_pokemon_frame_right.stl")
    preview_png = os.path.join(out_dir, "camry_2025_ca_pokemon_frame_preview.png")
    left_png = os.path.join(out_dir, "camry_2025_ca_pokemon_frame_left.png")
    right_png = os.path.join(out_dir, "camry_2025_ca_pokemon_frame_right.png")

    export_stl(left_half, left_stl, tolerance=0.03, angular_tolerance=0.15)
    export_stl(right_half, right_stl, tolerance=0.03, angular_tolerance=0.15)

    left_tris = _read_binary_stl(left_stl)
    right_tris = _read_binary_stl(right_stl)
    _render_preview(left_tris, right_tris, preview_png)
    _render_single_half(left_tris, (150, 156, 164), left_png, is_left=True)
    _render_single_half(right_tris, (142, 148, 156), right_png, is_left=False)

    for label, tris in (("Left", left_tris), ("Right", right_tris)):
        m = _validate_mesh(tris)
        print(
            f"{label}: Triangles={m['triangles']}, Vertices={m['vertices']}, "
            f"Volume_cm3={m['volume_cm3']:.2f}, "
            f"BBox_mm=({m['bbox_mm'][0]:.1f} x {m['bbox_mm'][1]:.1f} x {m['bbox_mm'][2]:.1f}), "
            f"BoundaryEdges={m['boundary_edges']}, NonManifoldEdges={m['non_manifold_edges']}"
        )


if __name__ == "__main__":
    main()
