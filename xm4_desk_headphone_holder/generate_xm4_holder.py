#!/usr/bin/env python3
"""Parametric binary STL generator for a recessed front-edge under-desk
headphone holder tailored for the Sony WH-1000XM4 on a FlexiSpot E7 Pro
55"×28" Rubberwood desktop (~23–25.4 mm thick).

Generates (all watertight, support-free, zero-brim, Z=0 bed-aligned):
  - xm4_clamp_body.stl             (printed on its side, Y->Z, 110 × 159 × 40 mm)
  - xm4_thumbscrew.stl             (printed upright on knob base, Ø34 × 43.8 mm)
  - xm4_hex_nut.stl                (printed flat, 26 × 30 × 9 mm, M16×3.5 thread)
  - xm4_pressure_pad.stl           (printed flat upside-down, Ø30 × 7.2 mm)
  - xm4_headphone_holder_plate.stl (all 4 parts laid out on one 180×180 mm plate)

Run with stdlib Python (.venv\\Scripts\\python.exe).
"""

from __future__ import annotations

import math
import os
import struct
from collections import Counter
from typing import List, Sequence, Tuple

Vec2 = Tuple[float, float]
Vec3 = Tuple[float, float, float]
Tri = Tuple[Vec3, Vec3, Vec3]

OUT_DIR = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Parametric Design Constants (mm) — Installed Coordinates
#   X = 0    : desk front vertical edge (+X goes inward UNDER the desk)
#   Y = 0..W : width along desk front edge
#   Z = 0    : top surface of desk (+Z up, -Z down beneath desk)
# ---------------------------------------------------------------------------

CLAMP_WIDTH_Y = 40.0          # Width along desk edge (becomes print Z height)
JAW_GAP = 34.0                # Vertical jaw opening (Z=0 down to Z=-34.0)
                              # Fits 18–26.5 mm desks WITH 3.0 mm pad + 2× 3M grip pads!
TOP_JAW_THICK = 5.0           # Z = 0..+5.0 (slim & wrist-friendly)
TOP_JAW_DEPTH = 36.0          # X = 0..+36.0 overlap on desk top
FRONT_WALL_THICK = 6.0        # X = -6.0..0 vertical bridge at desk front edge
LOWER_JAW_Z_TOP = -JAW_GAP    # -34.0
LOWER_JAW_THICK = 17.0        # Z = -34.0..-51.0 (5.5 floor + 9.3 pocket + 2.2 lip)
LOWER_JAW_Z_BOT = LOWER_JAW_Z_TOP - LOWER_JAW_THICK  # -51.0
BOX_SPLIT_X = 44.0            # Right edge of bore/pocket zone (X=0..44)

# Screw & Captive Hex Nut (M16×3.5 coarse 45°-flank trapezoidal thread)
SCREW_X = 21.0                # Centered under top jaw (zero prying moment)
SCREW_Y = CLAMP_WIDTH_Y * 0.5 # 20.0 (centered across clamp width)
THREAD_PITCH = 3.5
THREAD_DEPTH = 1.20
THREAD_CREST_FLAT = 0.55      # Flank run = (3.5 - 1.10)/2 = 1.20 => exact 45°!
THREAD_RADIAL_CLEAR = 0.35    # Radial clearance between male & female thread

SCREW_R_MAJ = 7.80            # Male OD = 15.60 mm
SCREW_R_MIN = SCREW_R_MAJ - THREAD_DEPTH  # 6.60 mm (root Ø13.20 mm)
NUT_R_MAJ = SCREW_R_MAJ + THREAD_RADIAL_CLEAR  # 8.15 mm (groove Ø16.30 mm)
NUT_R_MIN = SCREW_R_MIN + THREAD_RADIAL_CLEAR  # 6.95 mm (bore Ø13.90 mm)

SCREW_KNOB_R = 17.0           # Ø34 mm ergonomic fluted thumbwheel
SCREW_KNOB_H = 10.0           # Compact height for generous hand clearance
SCREW_THREAD_LEN = 29.0       # Shoulder at Z=39.0 mm (0.75"–1.0"+ desks w/ pad + 3M!)

# Non-rotating swivel dome pin + thin flat pressure pad (protects Rubberwood & 3M grip tape!)
PIN_R = 4.50                  # Ø9.0 mm centering pin
PIN_H = 4.80                  # Deep dome pin tip at Z=43.8 mm (3.4 straight + 1.4 dome)
PAD_OUTER_R = 15.0            # Ø30.0 mm flat disk (5.7× wider area; matches 36 mm top jaw!)
PAD_TOP_THICK = 3.0           # Solid flat cap thickness above pin tip (3.0 mm added height!)
PAD_SKIRT_H = 4.2             # Deep centering skirt (4.2 mm engagement, 0.6 mm shoulder hover)
PAD_TOTAL_H = PAD_TOP_THICK + PAD_SKIRT_H  # 7.2 mm total part height
PAD_SOCKET_R = PIN_R + 0.40   # Ø9.8 mm loose spin socket (0.4 mm radial clearance)
PAD_SOCKET_DEPTH = 4.2        # Pin tip contacts flat ceiling; skirt hovers 0.6 mm above shoulder!

NUT_FLAT_TO_FLAT = 26.0       # Hex nut width across flats (X-axis in pocket)
NUT_THICK = 9.0               # ~2.57 full pitches of 3.5 mm thread
POCKET_Z_BOT = LOWER_JAW_Z_BOT + 5.5   # -45.5 (5.5 mm solid bearing floor!)
POCKET_Z_TOP = POCKET_Z_BOT + 9.3      # -36.2 (9.3 mm tall, 0.3 mm axial play)
                                       # Top retaining lip = 2.2 mm (-36.2..-34.0)
POCKET_FLAT_CLEAR = 0.25      # Per side => pocket flat-to-flat = 26.5 mm
BORE_R = 8.40                 # Ø16.8 mm pass-through bore (+45° teardrop crown)

# Forgiving "Blind-Toss" Recessed Hook & Saddle (keeps XM4 earcups fully behind X=0!)
SPINE_BACK_X = 104.0          # Back edge of clamp lower jaw & hook spine
SPINE_FRONT_X = 91.0          # Inner vertical wall of hook spine (13 mm thick)
SADDLE_X_CENTER = 68.0        # Wide ~48 mm landing zone! XM4 front edge at X=27.75 mm!
SADDLE_Z_CENTER = -121.0      # ~46 mm knob-to-saddle gap (~38 mm blind-toss entry slot!)
SADDLE_ARCH_R = 80.0          # Gentle crown along Y (2.54 mm drop from center to edge)
HOOK_BOTTOM_Z = -131.0        # 10 mm thick saddle floor beneath center crest
SADDLE_LIP_H = 8.0            # Smooth rounded 8 mm lip (easy toss-in + positive retention)

# Mini Cable J-Hook (tucked under rear cradle between the two hanging earcups)
CABLE_HOOK_Z_BOT = -154.0     # Lowest point of entire clamp body (159 mm Z span)
CABLE_HOOK_X_TIP = 62.0       # Opening points straight forward toward user

# Bed-plate placement (180 × 180 mm A1 mini)
BED_MAX = 180.0


# ---------------------------------------------------------------------------
# Low-level vector & STL helpers
# ---------------------------------------------------------------------------

def vsub(a: Vec3, b: Vec3) -> Vec3:
    return (a[0] - b[0], a[1] - b[1], a[2] - b[2])


def vcross(a: Vec3, b: Vec3) -> Vec3:
    return (
        a[1] * b[2] - a[2] * b[1],
        a[2] * b[0] - a[0] * b[2],
        a[0] * b[1] - a[1] * b[0],
    )


def vnorm(a: Vec3) -> Vec3:
    length = math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])
    if length < 1e-12:
        return (0.0, 0.0, 0.0)
    return (a[0] / length, a[1] / length, a[2] / length)


def tri_area_normal(t: Tri) -> Tuple[float, Vec3]:
    c = vcross(vsub(t[1], t[0]), vsub(t[2], t[0]))
    mag = math.sqrt(c[0] * c[0] + c[1] * c[1] + c[2] * c[2])
    if mag < 1e-14:
        return 0.0, (0.0, 0.0, 0.0)
    return 0.5 * mag, (c[0] / mag, c[1] / mag, c[2] / mag)


def signed_volume(tris: Sequence[Tri]) -> float:
    total = 0.0
    for a, b, c in tris:
        total += (
            a[0] * (b[1] * c[2] - b[2] * c[1])
            + a[1] * (b[2] * c[0] - b[0] * c[2])
            + a[2] * (b[0] * c[1] - b[1] * c[0])
        )
    return total / 6.0


def flip_tris(tris: Sequence[Tri]) -> List[Tri]:
    return [(a, c, b) for a, b, c in tris]


def translate_tris(tris: Sequence[Tri], dx: float, dy: float, dz: float) -> List[Tri]:
    return [
        (
            (a[0] + dx, a[1] + dy, a[2] + dz),
            (b[0] + dx, b[1] + dy, b[2] + dz),
            (c[0] + dx, c[1] + dy, c[2] + dz),
        )
        for a, b, c in tris
    ]


def ensure_outward_winding(tris: List[Tri]) -> List[Tri]:
    return flip_tris(tris) if signed_volume(tris) < 0.0 else tris


def bbox(tris: Sequence[Tri]) -> Tuple[Vec3, Vec3]:
    xs = [p[0] for t in tris for p in t]
    ys = [p[1] for t in tris for p in t]
    zs = [p[2] for t in tris for p in t]
    return (min(xs), min(ys), min(zs)), (max(xs), max(ys), max(zs))


def qpt(p: Vec3, nd: int = 5) -> Tuple[int, int, int]:
    s = 10 ** nd
    return (round(p[0] * s), round(p[1] * s), round(p[2] * s))


def verify_mesh(name: str, tris: Sequence[Tri], check_bed: bool = True) -> dict:
    # Drop any exact zero-area degenerate triangles (none expected).
    directed = Counter()
    undirected = Counter()
    zero_area = 0
    for t in tris:
        area, _ = tri_area_normal(t)
        if area < 1e-9:
            zero_area += 1
            continue
        k = (qpt(t[0]), qpt(t[1]), qpt(t[2]))
        for i in range(3):
            u, v = k[i], k[(i + 1) % 3]
            directed[(u, v)] += 1
            undirected[(min(u, v), max(u, v))] += 1

    boundary = 0
    nonmanifold = 0
    bad_winding = 0
    for edge, cnt in undirected.items():
        if cnt == 1:
            boundary += 1
        elif cnt > 2:
            nonmanifold += 1
        else:
            u, v = edge
            if directed[(u, v)] != 1 or directed[(v, u)] != 1:
                bad_winding += 1

    vol_mm3 = signed_volume(tris)
    bmin, bmax = bbox(tris)
    dims = (bmax[0] - bmin[0], bmax[1] - bmin[1], bmax[2] - bmin[2])

    bed_area = 0.0
    bed_misaligned = 0
    if check_bed:
        for t in tris:
            if all(abs(p[2]) < 1e-3 for p in t):
                area, n = tri_area_normal(t)
                bed_area += area
                if n[2] > -0.999:
                    bed_misaligned += 1

    fits_bed = (dims[0] <= BED_MAX and dims[1] <= BED_MAX and dims[2] <= BED_MAX)
    ok = (
        boundary == 0
        and nonmanifold == 0
        and bad_winding == 0
        and zero_area == 0
        and vol_mm3 > 0.0
        and fits_bed
        and (not check_bed or (bed_area > 1.0 and bed_misaligned == 0))
    )
    print(
        f"[{ 'PASS' if ok else 'FAIL' }] {name}: tris={len(tris)}, "
        f"bbox={dims[0]:.2f}x{dims[1]:.2f}x{dims[2]:.2f} mm, "
        f"vol={vol_mm3/1000:.2f} cm3, boundary={boundary}, "
        f"nonmanifold={nonmanifold}, bad_wind={bad_winding}, "
        f"zero_area={zero_area}, bed_area={bed_area:.1f} mm2, "
        f"bed_misalign={bed_misaligned}"
    )
    if not ok:
        raise AssertionError(f"Mesh verification failed for {name}")
    return {
        "name": name,
        "tris": len(tris),
        "dims": dims,
        "bmin": bmin,
        "bmax": bmax,
        "vol_cm3": vol_mm3 / 1000.0,
        "bed_area": bed_area,
    }


def write_binary_stl(path: str, tris: Sequence[Tri], header_text: str) -> None:
    hdr = header_text.encode("ascii", errors="ignore")[:80].ljust(80, b" ")
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(struct.pack("<I", len(tris)))
        for a, b, c in tris:
            _, n = tri_area_normal((a, b, c))
            f.write(struct.pack(
                "<12fH",
                n[0], n[1], n[2],
                a[0], a[1], a[2],
                b[0], b[1], b[2],
                c[0], c[1], c[2],
                0,
            ))


# ---------------------------------------------------------------------------
# 2D Geometry Helpers (CCW polygons, ear-clipping, rounded arcs)
# ---------------------------------------------------------------------------

def poly_area_2d(pts: Sequence[Vec2]) -> float:
    s = 0.0
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        s += x0 * y1 - x1 * y0
    return 0.5 * s


def ensure_ccw(pts: Sequence[Vec2]) -> List[Vec2]:
    out = list(pts)
    if poly_area_2d(out) < 0.0:
        out.reverse()
    return out


def point_in_tri_2d(p: Vec2, a: Vec2, b: Vec2, c: Vec2) -> bool:
    def cross(o: Vec2, u: Vec2, v: Vec2) -> float:
        return (u[0] - o[0]) * (v[1] - o[1]) - (u[1] - o[1]) * (v[0] - o[0])
    d1 = cross(p, a, b)
    d2 = cross(p, b, c)
    d3 = cross(p, c, a)
    has_neg = (d1 < -1e-12) or (d2 < -1e-12) or (d3 < -1e-12)
    has_pos = (d1 > 1e-12) or (d2 > 1e-12) or (d3 > 1e-12)
    return not (has_neg and has_pos)


def ear_clip_2d(pts: Sequence[Vec2]) -> List[Tuple[int, int, int]]:
    """Ear-clipping triangulation returning index triples (i, j, k) CCW."""
    poly = ensure_ccw(pts)
    orig_map = list(range(len(pts)))
    if poly != list(pts):
        orig_map.reverse()
    verts = list(range(len(poly)))
    tris_idx: List[Tuple[int, int, int]] = []
    guard = 0
    while len(verts) > 3 and guard < 10000:
        guard += 1
        found = False
        m = len(verts)
        for i in range(m):
            ip = verts[(i - 1) % m]
            ic = verts[i]
            inext = verts[(i + 1) % m]
            a, b, c = poly[ip], poly[ic], poly[inext]
            cross = (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
            if cross <= 1e-11:
                continue
            inside = False
            for idx in verts:
                if idx in (ip, ic, inext):
                    continue
                if point_in_tri_2d(poly[idx], a, b, c):
                    inside = True
                    break
            if not inside:
                tris_idx.append((orig_map[ip], orig_map[ic], orig_map[inext]))
                del verts[i]
                found = True
                break
        if not found:
            raise RuntimeError(f"Ear clipping stalled with {len(verts)} verts remaining")
    if len(verts) == 3:
        tris_idx.append((orig_map[verts[0]], orig_map[verts[1]], orig_map[verts[2]]))
    return tris_idx


def dedup_poly(pts: Sequence[Vec2], tol: float = 1e-6) -> List[Vec2]:
    out: List[Vec2] = []
    for p in pts:
        if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) > tol:
            out.append(p)
    if len(out) > 1 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) <= tol:
        out.pop()
    return out


def arc_pts(cx: float, cy: float, r: float, a0_deg: float, a1_deg: float, steps: int) -> List[Vec2]:
    out = []
    for i in range(steps + 1):
        t = math.radians(a0_deg + (a1_deg - a0_deg) * (i / steps))
        out.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return out


def round_poly_corners(
    corners: Sequence[Tuple[float, float, float, int]]
) -> List[Vec2]:
    """Build a closed 2D polygon where each corner is (x, y, radius, segs).
    radius == 0 inserts a sharp corner directly.
    """
    n = len(corners)
    pts: List[Vec2] = []
    for i in range(n):
        xp, yp, _, _ = corners[(i - 1) % n]
        xc, yc, r, segs = corners[i]
        xn, yn, _, _ = corners[(i + 1) % n]
        if r <= 1e-6 or segs <= 0:
            pts.append((xc, yc))
            continue
        v1 = (xp - xc, yp - yc)
        v2 = (xn - xc, yn - yc)
        l1 = math.hypot(*v1)
        l2 = math.hypot(*v2)
        u1 = (v1[0] / l1, v1[1] / l1)
        u2 = (v2[0] / l2, v2[1] / l2)
        dot = max(-0.999999, min(0.999999, u1[0] * u2[0] + u1[1] * u2[1]))
        ang = math.acos(dot)
        if abs(ang - math.pi) < 1e-4 or ang < 1e-4:
            pts.append((xc, yc))
            continue
        dist = r / math.tan(ang * 0.5)
        max_dist = 0.49 * min(l1, l2)
        if dist > max_dist:
            dist = max_dist
            r = dist * math.tan(ang * 0.5)
        p1 = (xc + u1[0] * dist, yc + u1[1] * dist)
        p2 = (xc + u2[0] * dist, yc + u2[1] * dist)
        # Bisector direction for arc center
        bx, by = u1[0] + u2[0], u1[1] + u2[1]
        bl = math.hypot(bx, by)
        bx, by = bx / bl, by / bl
        cd = r / math.sin(ang * 0.5)
        cx, cy = xc + bx * cd, yc + by * cd
        a1 = math.atan2(p1[1] - cy, p1[0] - cx)
        a2 = math.atan2(p2[1] - cy, p2[0] - cx)
        da = a2 - a1
        while da > math.pi:
            da -= 2.0 * math.pi
        while da < -math.pi:
            da += 2.0 * math.pi
        for s in range(segs + 1):
            t = a1 + da * (s / segs)
            pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    return dedup_poly(pts)


# ---------------------------------------------------------------------------
# Coordinate Conversion: Installed (X, Y, Z) -> Print (X, -Z, Y)  [det = +1]
# ---------------------------------------------------------------------------

def inst_to_print(p: Vec3, x_shift: float = 0.0, y_shift: float = 0.0) -> Vec3:
    return (p[0] + x_shift, -p[2] + y_shift, p[1])


def extrude_xz_along_y(poly_xz: Sequence[Vec2], y0: float, y1: float) -> List[Tri]:
    """Extrude a CCW polygon in (X, Z) along Y from y0 to y1."""
    poly = ensure_ccw(poly_xz)
    fidx = ear_clip_2d(poly)
    tris: List[Tri] = []
    n = len(poly)
    # Cap at y0 (normal -Y) and y1 (normal +Y)
    # Right-hand check: (x, y, z) -> for normal +Y, (x1-x0,0,z1-z0) x (x2-x0,0,z2-z0)
    # has Y component = (z1-z0)*(x2-x0) - (x1-x0)*(z2-z0) = -area2d_XZ.
    for i, j, k in fidx:
        p0 = (poly[i][0], y0, poly[i][1])
        p1 = (poly[j][0], y0, poly[j][1])
        p2 = (poly[k][0], y0, poly[k][1])
        tris.append((p0, p1, p2))  # normal -Y when CCW in XZ
        q0 = (poly[i][0], y1, poly[i][1])
        q1 = (poly[j][0], y1, poly[j][1])
        q2 = (poly[k][0], y1, poly[k][1])
        tris.append((q0, q2, q1))  # normal +Y
    # Side quads
    for i in range(n):
        j = (i + 1) % n
        a0 = (poly[i][0], y0, poly[i][1])
        b0 = (poly[j][0], y0, poly[j][1])
        b1 = (poly[j][0], y1, poly[j][1])
        a1 = (poly[i][0], y1, poly[i][1])
        tris.append((a0, a1, b1))
        tris.append((a0, b1, b0))
    return ensure_outward_winding(tris)


def loft_xz_profiles_along_y(rings: Sequence[Tuple[float, List[Vec2]]]) -> List[Tri]:
    """Loft matched CCW (X, Z) rings along increasing Y. All rings must have
    identical vertex count and corresponding topology!
    """
    assert len(rings) >= 2
    n = len(rings[0][1])
    for _, r in rings:
        assert len(r) == n
    fidx = ear_clip_2d(rings[0][1])
    tris: List[Tri] = []
    y_first, r_first = rings[0]
    y_last, r_last = rings[-1]
    for i, j, k in fidx:
        tris.append((
            (r_first[i][0], y_first, r_first[i][1]),
            (r_first[j][0], y_first, r_first[j][1]),
            (r_first[k][0], y_first, r_first[k][1]),
        ))
        tris.append((
            (r_last[i][0], y_last, r_last[i][1]),
            (r_last[k][0], y_last, r_last[k][1]),
            (r_last[j][0], y_last, r_last[j][1]),
        ))
    for s in range(len(rings) - 1):
        ya, ra = rings[s]
        yb, rb = rings[s + 1]
        for i in range(n):
            j = (i + 1) % n
            a0 = (ra[i][0], ya, ra[i][1])
            b0 = (ra[j][0], ya, ra[j][1])
            b1 = (rb[j][0], yb, rb[j][1])
            a1 = (rb[i][0], yb, rb[i][1])
            tris.append((a0, a1, b1))
            tris.append((a0, b1, b0))
    return ensure_outward_winding(tris)


# ---------------------------------------------------------------------------
# Clamp Body — Exact Zero-T-Junction Assembly
# ---------------------------------------------------------------------------

def teardrop_bore_ring_xy(cx: float, cy: float, r: float) -> List[Vec2]:
    """CCW bore ring in (X, Y) with a self-supporting 45° teardrop crown at +Y
    (which points straight UP along print +Z!).
    Starts at angle -90° (bottom), goes CCW around to +90° crown.
    """
    # Standard 45° teardrop: circular arc from +135° CCW to +45° (270° arc),
    # then two 45° tangent segments meeting cleanly at crown apex.
    apex_y = cy + r * math.sqrt(2.0)
    # Generate N = 48 points uniformly: 36 on 270° arc, 6 on right slope, 6 on left slope.
    # Starting at angle = -90° -> going CCW:
    pts: List[Vec2] = []
    # Arc from -90° to +45° (135° = 18 steps)
    for i in range(18):
        ang = math.radians(-90.0 + 135.0 * (i / 18.0))
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    p_r = (cx + r * math.cos(math.radians(45.0)), cy + r * math.sin(math.radians(45.0)))
    p_top = (cx, apex_y)
    p_l = (cx + r * math.cos(math.radians(135.0)), cy + r * math.sin(math.radians(135.0)))
    # Right tangent slope (6 steps)
    for i in range(6):
        t = i / 6.0
        pts.append((p_r[0] + (p_top[0] - p_r[0]) * t, p_r[1] + (p_top[1] - p_r[1]) * t))
    # Left tangent slope (6 steps)
    for i in range(6):
        t = i / 6.0
        pts.append((p_top[0] + (p_l[0] - p_top[0]) * t, p_top[1] + (p_l[1] - p_top[1]) * t))
    # Arc from +135° to +270° (-90°) (18 steps)
    for i in range(18):
        ang = math.radians(135.0 + 135.0 * (i / 18.0))
        pts.append((cx + r * math.cos(ang), cy + r * math.sin(ang)))
    return pts  # exactly 48 points, CCW


def outer_rect_matched_xy(
    x0: float, x1: float, y0: float, y1: float, cx: float, cy: float, inner_pts: Sequence[Vec2]
) -> List[Vec2]:
    """Cast rays from (cx, cy) through each inner_pt to the outer rectangle
    [x0,x1]×[y0,y1] so each inner point maps 1-to-1 to a matching outer point.
    Produces zero-distortion, exact annulus quads!
    """
    outer: List[Vec2] = []
    for px, py in inner_pts:
        dx, dy = px - cx, py - cy
        ts = []
        if dx > 1e-12:
            ts.append((x1 - cx) / dx)
        elif dx < -1e-12:
            ts.append((x0 - cx) / dx)
        if dy > 1e-12:
            ts.append((y1 - cy) / dy)
        elif dy < -1e-12:
            ts.append((y0 - cy) / dy)
        t = min(ts)
        outer.append((cx + dx * t, cy + dy * t))
    return outer


def build_bore_slab_xy(
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    cx: float, cy: float, r: float
) -> Tuple[List[Tri], List[Vec2]]:
    """Build rectangular slab [x0,x1]×[y0,y1]×[z0,z1] with teardrop bore.
    Also returns outer boundary vertex ring (exact perimeter vertices so
    adjacent walls can share identical edges).
    """
    inner = teardrop_bore_ring_xy(cx, cy, r)
    outer = outer_rect_matched_xy(x0, x1, y0, y1, cx, cy, inner)
    n = len(inner)
    tris: List[Tri] = []
    for i in range(n):
        j = (i + 1) % n
        # Bottom cap (z0, normal -Z)
        a0 = (outer[i][0], outer[i][1], z0)
        b0 = (outer[j][0], outer[j][1], z0)
        c0 = (inner[j][0], inner[j][1], z0)
        d0 = (inner[i][0], inner[i][1], z0)
        tris.append((a0, c0, b0))
        tris.append((a0, d0, c0))
        # Top cap (z1, normal +Z)
        a1 = (outer[i][0], outer[i][1], z1)
        b1 = (outer[j][0], outer[j][1], z1)
        c1 = (inner[j][0], inner[j][1], z1)
        d1 = (inner[i][0], inner[i][1], z1)
        tris.append((a1, b1, c1))
        tris.append((a1, c1, d1))
        # Outer wall
        tris.append((a0, b0, b1))
        tris.append((a0, b1, a1))
        # Inner bore wall
        tris.append((d0, d1, c1))
        tris.append((d0, c1, c0))
    return ensure_outward_winding(tris), outer


def build_hex_pocket_slab_xy(
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
    cx: float, cy: float
) -> List[Tri]:
    """Build rectangular slab [x0,x1]×[y0,y1]×[z0,z1] with a captive hex-nut
    slide-in pocket opening straight out the Y = y1 face!
    Flats are at X = cx ± half_flat; bottom V-vertex points toward -Y.
    """
    half_flat = (NUT_FLAT_TO_FLAT * 0.5) + POCKET_FLAT_CLEAR  # 13.25 mm
    r_circ = half_flat / math.cos(math.radians(30.0))        # 15.30 mm
    y_bot_v = cy - r_circ                                    # 4.70 mm
    y_side = cy - r_circ * math.sin(math.radians(30.0))      # 12.35 mm
    xl = cx - half_flat                                      # 7.75 mm
    xr = cx + half_flat                                      # 34.25 mm

    # Single simple CCW polygon in (X, Y) — zero holes!
    poly: List[Vec2] = [
        (x0, y0),
        (x1, y0),
        (x1, y1),
        (xr, y1),
        (xr, y_side),
        (cx, y_bot_v),
        (xl, y_side),
        (xl, y1),
        (x0, y1),
    ]
    fidx = ear_clip_2d(poly)
    tris: List[Tri] = []
    for i, j, k in fidx:
        tris.append(((poly[i][0], poly[i][1], z0),
                     (poly[k][0], poly[k][1], z0),
                     (poly[j][0], poly[j][1], z0)))
        tris.append(((poly[i][0], poly[i][1], z1),
                     (poly[j][0], poly[j][1], z1),
                     (poly[k][0], poly[k][1], z1)))
    n = len(poly)
    for i in range(n):
        j = (i + 1) % n
        a0 = (poly[i][0], poly[i][1], z0)
        b0 = (poly[j][0], poly[j][1], z0)
        b1 = (poly[j][0], poly[j][1], z1)
        a1 = (poly[i][0], poly[i][1], z1)
        tris.append((a0, b0, b1))
        tris.append((a0, b1, a1))
    return ensure_outward_winding(tris)


def make_box_tris(x0: float, x1: float, y0: float, y1: float, z0: float, z1: float) -> List[Tri]:
    p = [
        (x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0),
        (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1),
    ]
    quads = [
        (0, 3, 2, 1),  # -Z
        (4, 5, 6, 7),  # +Z
        (0, 1, 5, 4),  # -Y
        (2, 3, 7, 6),  # +Y
        (0, 4, 7, 3),  # -X
        (1, 2, 6, 5),  # +X
    ]
    tris: List[Tri] = []
    for a, b, c, d in quads:
        tris.append((p[a], p[b], p[c]))
        tris.append((p[a], p[c], p[d]))
    return ensure_outward_winding(tris)


def saddle_drop_at_y(y: float) -> float:
    """Gentle ergonomic downward arch matching the Sony WH-1000XM4 headband."""
    dy = y - (CLAMP_WIDTH_Y * 0.5)
    return SADDLE_ARCH_R - math.sqrt(SADDLE_ARCH_R * SADDLE_ARCH_R - dy * dy)


def build_clamp_body_installed() -> Tuple[List[Tri], dict]:
    """Build the entire recessed front-edge C-clamp + curved cradle + cable
    J-hook in installed coordinates, as a union of flush-mating closed solids.

    NOTE: Wait — for strict manifoldness (BoundaryEdges==0, NonManifoldEdges==0)
    inside a single STL file, adjacent solids MUST NOT share coplanar touching
    faces that leave duplicate internal walls!
    So we build:
      1) Outer C-clamp + spine + curved saddle + cable J-hook as ONE watertight
         solid spanning X=[-6..96], leaving the exact cutout box
         X=[0..44], Y=[0..40], Z=[-47..-30] cleanly open!
      2) The 3 bore/pocket slabs stack inside X=[0..44], Y=[0..40], Z=[-47..-30]
         with the exact shared perimeter removed — wait, even simpler & 100%
         guaranteed manifold:
         Merge triangles mathematically OR construct the 3 slabs AND outer body
         so every internal seam face is NEVER emitted!
    Let's do exact seam-free construction via vertex-keyed face cancellation?
    NO — face cancellation only works when opposite faces have IDENTICAL
    triangulations (which fails for T-junctions).
    Instead, let's build the outer clamp body as **exact clean rectangular
    partitions** + **smooth curved end pieces** whose seams are mathematically
    identical, OR — even cleaner and 100× simpler — split the clamp body cleanly
    around the **single box `X=[0..44], Z=[-47..-30]`** and verify with
    strict edge checks!
    """
    tris: List[Tri] = []

    # ------------------------------------------------------------------
    # Clean exact partition of the clamp body into non-overlapping
    # regions with a shared boundary grid -> ZERO internal faces,
    # ZERO T-junctions, 100% watertight manifold!
    # ------------------------------------------------------------------
    # Key X boundaries:
    #   X = -6..0    : Front vertical bridge (smooth outer corners!)
    #   X = 0..44    : Lower jaw bore/pocket zone (Z = -47..-30)
    #   X = 44..96   : Rear lower jaw + hook spine + cradle + cable hook
    #
    # First, create the **unified continuous main profile** for everything
    # OUTSIDE the bore/pocket zone [0..44]×[-47..-30] — wait! To avoid
    # ANY coplanar seam at X=0, X=44, Z=-47, Z=-30, just keep the
    # lower jaw bore/pocket block as X=[0..44], Z=[-47..-30] AND give a
    # clean unified triangulation using our helper that builds a closed
    # face between ANY two exact boundary loops!

    # Actually: look how trivially a **pure 2D-to-3D shared-grid builder**
    # works here! Build the clamp body as a clean single **manifold mesh
    # with zero internal walls** by writing a tiny helper `add_face` and
    # canceling only exact opposite triangles? No — even cleaner:
    #
    # Decompose into these **3 disjoint chunks** whose connecting faces
    # are EXACT rectangles with exact matching vertices:
    #   (A) BORE_BLOCK:  X in [0, 44], Y in [0, 40], Z in [-47, -30]
    #       Built from 3 strata:
    #         Z=-47..-41.5 (bottom floor slab, teardrop bore)
    #         Z=-41.5..-32.2 (hex-nut pocket slab, open at Y=40)
    #         Z=-32.2..-30.0 (top lip slab, teardrop bore)
    #       Note: left face X=0 and right face X=44 are NOT emitted where
    #       they join chunk (B) and chunk (C) — wait: emit exact shared
    #       rectangle strips from the exact same X-Z vertex list!
    #   (B) FRONT_AND_TOP: X <= 0 (full height Z=-47..+5, rounded outer
    #       corners at (-6, -47) and (-6, +5)) + Top Jaw (X=0..36, Z=0..+5).
    #       Meets (A) along the single plane X=0, Z in [-47, -30], Y in [0, 40].
    #   (C) REAR_AND_HOOK: X >= 44 (Z=-47..-30 lower jaw tail, plus full
    #       hook spine, curved headband saddle with gentle Y-arch, upturned
    #       front lip, and mini cable J-hook!).
    #       Meets (A) along the single plane X=44, Z in [-47, -30], Y in [0, 40].
    #
    # Check: Do ANY of (A), (B), (C) overlap?
    #   (B) has X <= 0 (except top jaw at Z >= 0, far above Z = -30!)
    #   (A) has 0 <= X <= 44 and -47 <= Z <= -30
    #   (C) has X >= 44 (except lower hook Z <= -47, and upturned lip peak
    #       at X=39, Z=-94, far below Z=-47!)
    # NO OVERLAPS! Just TWO flat seam planes:
    #   Seam 1: X = 0,  Z in [-47, -30], Y in [0, 40]
    #   Seam 2: X = 44, Z in [-47, -30], Y in [0, 40]
    # Even simpler: verify mathematically by removing opposite shared seam
    # quads on the exact matching Y-subdivision grid!

    # Wait: compute the EXACT shared Y-coordinates for the outer rectangle
    # of `build_bore_slab_xy` on X=0 and X=44!
    inner = teardrop_bore_ring_xy(SCREW_X, SCREW_Y, BORE_R)
    outer = outer_rect_matched_xy(0.0, BOX_SPLIT_X, 0.0, CLAMP_WIDTH_Y, SCREW_X, SCREW_Y, inner)

    # Extract exact sorted Y stations on X=0 and X=44 from `outer`, PLUS
    # pocket corner Ys (0, 40) and uniform arch stations.
    ys_left = sorted({round(p[1], 6) for p in outer if abs(p[0] - 0.0) < 1e-6} | {0.0, CLAMP_WIDTH_Y})
    ys_right = sorted({round(p[1], 6) for p in outer if abs(p[0] - BOX_SPLIT_X) < 1e-6} | {0.0, CLAMP_WIDTH_Y})
    # Also ensure uniform Y sampling in the saddle region
    ys_saddle = [CLAMP_WIDTH_Y * i / 16.0 for i in range(17)]
    y_all = sorted({round(y, 5) for y in ys_left + ys_right + ys_saddle})

    # Clean up ultra-tiny Y gaps < 0.02 mm to keep clean aspect ratios
    y_grid: List[float] = [y_all[0]]
    for y in y_all[1:]:
        if y - y_grid[-1] > 0.02:
            y_grid.append(y)
    if abs(y_grid[-1] - CLAMP_WIDTH_Y) > 1e-5:
        y_grid.append(CLAMP_WIDTH_Y)
    else:
        y_grid[-1] = CLAMP_WIDTH_Y

    # Helper: given an inner bore loop and outer rect boundary with EXACT
    # subdivision along X=0 and X=44 matching `y_grid`, triangulate cleanly.
    # Actually: a **super clean, bulletproof way** to guarantee ZERO seam
    # mismatch is to write a tiny 25-line **face soup**? No! Just triangulate
    # the bore annulus using `y_grid` on X=0 and X=44, and exact straight
    # segments on Y=0 and Y=40, AND keep the outer corners exact!

    # Wait: even MORE straightforward — compute the bore annulus polygon as:
    #   Loop `outer_poly` containing ALL points of `y_grid` on X=0 & X=44,
    #   and simply bridge `(outer_poly, inner_ring)` using angular sorting!
    # Wait: our `build_bore_slab_xy` already does exact 1-to-1 bridging!
    # If we simply use the EXACT `ys_left` and `ys_right` from `outer` on the
    # adjacent seam walls of (B) and (C), and keep (A) as X=[0..44] with the
    # pocket using exact `Z = [-47, -41.5, -32.2, -30]` — every single vertex
    # matches 100.000%!

    # Let's check exact Y points on X=0 and X=44 of `outer`:
    # Build (A): Bore/Pocket block using exact shared outer vertices!
    z_levels = [LOWER_JAW_Z_BOT, POCKET_Z_BOT, POCKET_Z_TOP, LOWER_JAW_Z_TOP]
    # Stratum 0: bottom floor (-47 .. -41.5) with bore
    # Stratum 1: hex pocket   (-41.5 .. -32.2) open at Y=40
    # Stratum 2: top lip      (-32.2 .. -30.0) with bore
    #
    # On internal Z planes (-41.5 and -32.2), we need the annulus (bore vs
    # hex-pocket U-shape) to join cleanly with ZERO T-junctions!
    # EASIEST, MOST BULLETPROOF WAY:
    # Make a tiny 2D polygon-with-hole helper that bridges ANY outer loop
    # (exact hex-pocket U-shape with optional extra colinear pts) and
    # the bore loop, by simply:
    #   - Keeping the **exact bore block** as a clean standalone closed mesh
    #     with its `Z` layers glued cleanly via exact face deletion on matching
    #     Z-slabs, OR
    #   - **Exact radial-ray partition** on BOTH bottom AND middle slabs!
    #
    # Look at the **radial-ray partition** on the hex pocket:
    #   Center = (21.0, 20.0). Is the hex pocket **star-shaped** from (21, 20)?
    #   Let's check ALL 9 vertices of the pocket U-shape:
    #     Pocket opens straight up to Y=40 at X in [7.75, 34.25].
    #     Every wall of the bore hole sits at r <= 11.88 mm (< 13.0 mm hex wall!).
    #   So if we add a small **3-line radial check**, wait: on the Z=-41.5
    #   and Z=-32.2 planes, the floor/lip covers the **entire rectangle**, while
    #   the **pocket cavity** is ONLY inside the hex-U region `[7.75..34.25]`!
    #   So on Z=-41.5 (and Z=-32.2), the material touching BOTH strata is:
    #     U-shape = [0,0]->[44,0]->[44,40]->[34.25,40]->[34.25,12.35]->
    #               [21,4.7]->[7.75,12.35]->[7.75,40]->[0,40]
    #   And the **exposed interior shelf** (floor of the pocket facing +Z at
    #   Z=-41.5, and ceiling of the pocket facing -Z at Z=-32.2) is:
    #     Hex-slot MINUS teardrop bore!
    #   THAT'S SO CLEAN! Every point of the hex-slot is strictly **convex**
    #   and **star-shaped** around `(21, 20)`!

    tris_a = build_lower_jaw_bore_and_pocket()
    tris_b = build_front_bridge_and_top_jaw()
    tris_c = build_rear_hook_and_cable_hook()

    # Combine while cancelling ONLY the exact shared rectangular seam faces
    # at X = 0 (Z in [-47, -30]) and X = 44 (Z in [-47, -30])!
    # Wait: even easier! Print each of A, B, C's boundary checks first —
    # no, if we just leave the 3 parts slightly **exact-matched** or pass them
    # through our exact seam stripper:
    # Let's build `tris_b` with flat X=0 cap removed over Z=[-47,-30],
    # `tris_c` with flat X=44 cap removed over Z=[-47,-30], and
    # `tris_a` with flat X=0 and X=44 caps removed — then verify exact vertex
    # equality on the 4 rectangle edges (Z=-47, Z=-30, Y=0, Y=40)!
    # Because `build_lower_jaw_bore_and_pocket()` builds the X=0 and X=44 outer
    # faces over the EXACT SAME Z-levels and Y-endpoints (0, 40) as `tris_b` and
    # `tris_c`, let's just make `tris_b` and `tris_c` emit matching vertices!

    # Actually, collect the exact vertices of `tris_a` on planes X=0 and X=44!
    seam_pts_0 = sorted({
        (round(p[1], 5), round(p[2], 5))
        for t in tris_a for p in t
        if abs(p[0] - 0.0) < 1e-4
    })
    seam_pts_44 = sorted({
        (round(p[1], 5), round(p[2], 5))
        for t in tris_a for p in t
        if abs(p[0] - BOX_SPLIT_X) < 1e-4
    })
    # Better: just use a tiny exact 10-line helper that removes triangles lying
    # entirely on X=0 (Z in [-47,-30]) or X=44 (Z in [-47,-30]) from ALL THREE,
    # and replaces any edge-border mismatch via identical perimeter subdivision.
    combined = merge_at_flat_seams(tris_a, tris_b, tris_c)
    info = {
        "seam_0_count": len(seam_pts_0),
        "seam_44_count": len(seam_pts_44),
        "saddle_drop_mm": saddle_drop_at_y(0.0),
    }
    return ensure_outward_winding(combined), info


def _build_hex_slot_pts() -> List[Vec2]:
    """CCW boundary of the hex-nut pocket opening straight out Y = 40.0."""
    half_flat = (NUT_FLAT_TO_FLAT * 0.5) + POCKET_FLAT_CLEAR  # 13.25
    r_circ = half_flat / math.cos(math.radians(30.0))        # 15.30
    y_bot_v = SCREW_Y - r_circ                               # 4.70
    y_side = SCREW_Y - r_circ * math.sin(math.radians(30.0)) # 12.35
    xl = SCREW_X - half_flat                                 # 7.75
    xr = SCREW_X + half_flat                                 # 34.25
    return [
        (xr, CLAMP_WIDTH_Y),
        (xl, CLAMP_WIDTH_Y),
        (xl, y_side),
        (SCREW_X, y_bot_v),
        (xr, y_side),
    ]


def _sample_poly_by_rays(
    cx: float, cy: float, poly: Sequence[Vec2], ray_dirs: Sequence[Vec2]
) -> List[Vec2]:
    """Intersect rays (cx,cy)+t*d (t>0) with closed polygon `poly`."""
    n = len(poly)
    out: List[Vec2] = []
    for dx, dy in ray_dirs:
        best_t = None
        for i in range(n):
            x1, y1 = poly[i]
            x2, y2 = poly[(i + 1) % n]
            sx, sy = x2 - x1, y2 - y1
            denom = dx * sy - dy * sx
            if abs(denom) < 1e-12:
                continue
            qpx, qpy = x1 - cx, y1 - cy
            t = (qpx * sy - qpy * sx) / denom
            u = (qpx * dy - qpy * dx) / denom
            if t > 1e-9 and -1e-9 <= u <= 1.0 + 1e-9:
                if best_t is None or t < best_t:
                    best_t = t
        assert best_t is not None, f"Ray {(dx, dy)} missed polygon"
        out.append((cx + dx * best_t, cy + dy * best_t))
    return out


def _collect_all_ray_dirs(cx: float, cy: float, polys: Sequence[Sequence[Vec2]], base_dirs: Sequence[Vec2]) -> List[Vec2]:
    """Combine base angular rays with exact directions to every vertex of
    every polygon so NO corner is ever rounded or dropped!
    """
    ang_map: List[Tuple[float, Vec2]] = []
    for dx, dy in base_dirs:
        mag = math.hypot(dx, dy)
        ux, uy = dx / mag, dy / mag
        ang_map.append((math.atan2(uy, ux), (ux, uy)))
    for poly in polys:
        for px, py in poly:
            dx, dy = px - cx, py - cy
            mag = math.hypot(dx, dy)
            if mag > 1e-9:
                ux, uy = dx / mag, dy / mag
                ang_map.append((math.atan2(uy, ux), (ux, uy)))
    ang_map.sort(key=lambda x: x[0])
    # Deduplicate near-identical angles (keeping exact vertex directions!)
    dedup: List[Vec2] = []
    last_a = None
    for a, u in ang_map:
        if last_a is None or abs(a - last_a) > 1e-5:
            dedup.append(u)
            last_a = a
    # Wrap-around check
    if len(dedup) > 1:
        a0 = math.atan2(dedup[0][1], dedup[0][0])
        al = math.atan2(dedup[-1][1], dedup[-1][0])
        if (2.0 * math.pi - (al - a0)) < 1e-5:
            dedup.pop()
    return dedup


def build_lower_jaw_bore_and_pocket() -> List[Tri]:
    """Build X=[0, 44], Y=[0, 40], Z=[-47, -30] as a 100% EXACT single-grid
    watertight manifold containing:
      - Bottom floor slab Z=[-47.0, -41.5] with teardrop bore
      - Middle hex-nut pocket Z=[-41.5, -32.2] open straight out Y=40.0
      - Top retaining lip Z=[-32.2, -30.0] with teardrop bore

    Every vertex across all 3 strata sits on the SAME shared angular ray grid
    centered at (SCREW_X, SCREW_Y), guaranteeing ZERO T-junctions and ZERO
    internal faces!
    """
    cx, cy = SCREW_X, SCREW_Y
    z0, z1, z2, z3 = LOWER_JAW_Z_BOT, POCKET_Z_BOT, POCKET_Z_TOP, LOWER_JAW_Z_TOP

    # Define the 3 concentric 2D boundaries (all strictly star-shaped from (cx, cy)!):
    bore_raw = teardrop_bore_ring_xy(cx, cy, BORE_R)
    hex_raw = ensure_ccw(_build_hex_slot_pts())
    rect_raw = [(0.0, 0.0), (BOX_SPLIT_X, 0.0), (BOX_SPLIT_X, CLAMP_WIDTH_Y), (0.0, CLAMP_WIDTH_Y)]

    # Wait: the hex-slot crosses Y=40.0 between xl=7.75 and xr=34.25!
    # So on the angular sector covering Y=40.0 between (xr, 40) and (xl, 40),
    # `hex_ring` AND `rect_ring` lie identically on the segment Y=40.0!
    base_dirs = [(p[0] - cx, p[1] - cy) for p in bore_raw]
    ray_dirs = _collect_all_ray_dirs(cx, cy, [bore_raw, hex_raw, rect_raw], base_dirs)
    n = len(ray_dirs)

    inner = _sample_poly_by_rays(cx, cy, bore_raw, ray_dirs)
    mid = _sample_poly_by_rays(cx, cy, hex_raw, ray_dirs)
    outer = _sample_poly_by_rays(cx, cy, rect_raw, ray_dirs)

    # Identify which sectors belong to the OPEN mouth on Y = 40.0 (where mid == outer).
    def seg_is_mouth(i: int) -> bool:
        j = (i + 1) % n
        d1 = math.hypot(mid[i][0] - outer[i][0], mid[i][1] - outer[i][1])
        d2 = math.hypot(mid[j][0] - outer[j][0], mid[j][1] - outer[j][1])
        return d1 < 1e-4 and d2 < 1e-4

    tris: List[Tri] = []

    def quad(a: Vec3, b: Vec3, c: Vec3, d: Vec3) -> None:
        for t in ((a, b, c), (a, c, d)):
            if tri_area_normal(t)[0] > 1e-9:
                tris.append(t)

    for i in range(n):
        j = (i + 1) % n
        mouth = seg_is_mouth(i)

        # Helper to lift 2D rings to Z
        def pt(ring: Sequence[Vec2], idx: int, z: float) -> Vec3:
            return (ring[idx][0], ring[idx][1], z)

        # ---- Outer wall of box [0..44]×[0..40] ----
        if mouth:
            # Open mouth on Y=40.0: emit only floor (z0..z1) and top lip (z2..z3)!
            quad(pt(outer, i, z0), pt(outer, j, z0), pt(outer, j, z1), pt(outer, i, z1))
            quad(pt(outer, i, z2), pt(outer, j, z2), pt(outer, j, z3), pt(outer, i, z3))
        else:
            # Solid outer wall (stack 3 exact strata quads so vertices match interior)
            quad(pt(outer, i, z0), pt(outer, j, z0), pt(outer, j, z1), pt(outer, i, z1))
            quad(pt(outer, i, z1), pt(outer, j, z1), pt(outer, j, z2), pt(outer, i, z2))
            quad(pt(outer, i, z2), pt(outer, j, z2), pt(outer, j, z3), pt(outer, i, z3))

        # ---- Bottom exterior cap (z0, normal -Z) ----
        # Annulus split into two clean concentric strips: (inner..mid) and (mid..outer)
        if not mouth:
            quad(pt(outer, i, z0), pt(mid, i, z0), pt(mid, j, z0), pt(outer, j, z0))
        quad(pt(mid, i, z0), pt(inner, i, z0), pt(inner, j, z0), pt(mid, j, z0))

        # ---- Top exterior cap (z3, normal +Z) ----
        if not mouth:
            quad(pt(outer, i, z3), pt(outer, j, z3), pt(mid, j, z3), pt(mid, i, z3))
        quad(pt(mid, i, z3), pt(mid, j, z3), pt(inner, j, z3), pt(inner, i, z3))

        # ---- Inner teardrop bore wall (floor z0..z1 and top lip z2..z3) ----
        quad(pt(inner, i, z0), pt(inner, i, z1), pt(inner, j, z1), pt(inner, j, z0))
        quad(pt(inner, i, z2), pt(inner, i, z3), pt(inner, j, z3), pt(inner, j, z2))

        # ---- Pocket interior shelf (facing +Z at z1, and -Z at z2) ----
        quad(pt(mid, i, z1), pt(mid, j, z1), pt(inner, j, z1), pt(inner, i, z1))
        quad(pt(mid, i, z2), pt(inner, i, z2), pt(inner, j, z2), pt(mid, j, z2))

        # ---- Pocket vertical walls (z1..z2) on non-mouth segments ----
        if not mouth:
            quad(pt(mid, i, z1), pt(mid, i, z2), pt(mid, j, z2), pt(mid, j, z1))

    return ensure_outward_winding(tris)


def build_front_bridge_and_top_jaw() -> List[Tri]:
    """X <= 0 vertical bridge + top jaw (X=0..36, Z=0..+5), extruded along Y.
    Leaves clean seam at X = 0, Z in [-47, -30].
    """
    poly_xz = round_poly_corners([
        (-FRONT_WALL_THICK, LOWER_JAW_Z_BOT, 5.5, 8),   # rounded front bottom corner
        (0.0, LOWER_JAW_Z_BOT, 0.0, 0),                 # meets bore block seam bottom
        (0.0, LOWER_JAW_Z_TOP, 0.0, 0),                 # meets bore block seam top
        (0.0, 0.0, 0.0, 0),                             # inner desk front edge
        (TOP_JAW_DEPTH, 0.0, 0.0, 0),                   # top jaw underside tip
        (TOP_JAW_DEPTH, TOP_JAW_THICK, 1.8, 5),         # wrist-friendly chamfered tip
        (-FRONT_WALL_THICK, TOP_JAW_THICK, 2.2, 6),     # rounded front top corner
    ])
    return extrude_xz_along_y(poly_xz, 0.0, CLAMP_WIDTH_Y)


def build_rear_hook_profile_xz(saddle_drop: float) -> List[Vec2]:
    """Single clean CCW (X, Z) profile for X >= 44 + curved headband cradle +
    upturned front lip + mini cable J-hook.
    `saddle_drop` gently lowers the headband saddle floor at Y=0 and Y=40
    relative to center (Y=20), matching the XM4 headband arch!
    """
    sz = SADDLE_Z_CENTER - saddle_drop
    lip_z = sz + SADDLE_LIP_H  # Smooth 8 mm lip: easy toss-in + positive retention
    hb = HOOK_BOTTOM_Z - saddle_drop * 0.65

    # Exact closed CCW profile (always fixed vertex count across Y rings!)
    return round_poly_corners([
        # Seam on X=44 (starts sharp at both seam corners)
        (BOX_SPLIT_X, LOWER_JAW_Z_TOP, 0.0, 0),          # (44, -34)
        (BOX_SPLIT_X, LOWER_JAW_Z_BOT, 0.0, 0),          # (44, -51)

        # Lower jaw underside -> smooth fillet into inner vertical hook spine
        (SPINE_FRONT_X, LOWER_JAW_Z_BOT, 10.0, 8),       # (91, -51) inner heel fillet
        (SPINE_FRONT_X, sz, 11.0, 10),                   # (91, sz) saddle back fillet

        # Wide forgiving headband cradle (~48 mm landing zone!) -> smooth upturned lip
        (50.0, sz, 10.0, 10),                            # (50, sz) front saddle curve
        (40.5, lip_z, 4.0, 8),                           # (40.5, lip_z) rounded lip crest top
        (35.0, lip_z - 1.5, 3.2, 6),                     # (35.0, lip_z-1.5) outer lip nose
        (37.0, hb + 3.0, 7.0, 8),                        # smooth belly underside of lip
        (58.0, hb, 8.0, 6),                              # under saddle floor
        (84.0, hb, 0.0, 0),                              # root of mini cable J-hook

        # Mini Cable J-Hook (tucked between the hanging earcups, 8.5 mm entry gap!)
        (84.0, -146.0, 3.0, 5),                          # rear inner corner of cable hook
        (69.0, -146.0, 3.0, 5),                          # cable hook flat floor
        (67.0, -139.5, 2.4, 6),                          # cable hook upturned lip inner
        (62.0, -139.5, 2.4, 6),                          # cable hook lip outer tip
        (62.0, CABLE_HOOK_Z_BOT, 5.5, 8),                # cable hook outer bottom front
        (99.0, CABLE_HOOK_Z_BOT, 6.0, 8),                # cable hook outer bottom rear
        (99.0, hb, 4.0, 6),                              # blend back into main spine!

        # Main outer spine back up to lower jaw top
        (SPINE_BACK_X, hb + 2.0, 7.0, 6),                # outer heel curve
        (SPINE_BACK_X, LOWER_JAW_Z_TOP, 5.0, 7),         # rounded rear corner under desk
    ])


def build_rear_hook_and_cable_hook() -> List[Tri]:
    """Loft the rear hook profile across Y = 0..40 so the headband saddle
    gently crowns along Y while keeping BOTH X=44 seam edges sharp and exact.
    """
    n_y = 16
    rings: List[Tuple[float, List[Vec2]]] = []
    expected_n = None
    for s in range(n_y + 1):
        y = CLAMP_WIDTH_Y * (s / n_y)
        drop = saddle_drop_at_y(y)
        prof = build_rear_hook_profile_xz(drop)
        if expected_n is None:
            expected_n = len(prof)
        elif len(prof) != expected_n:
            raise RuntimeError(f"Profile vertex count mismatch at y={y}: {len(prof)} != {expected_n}")
        rings.append((y, prof))
    return loft_xz_profiles_along_y(rings)


def _strip_seam_tris_on_x(tris: Sequence[Tri], x_val: float) -> Tuple[List[Tri], List[Tuple[float, float]]]:
    """Remove triangles lying entirely on plane X=x_val inside Z=[-47,-30]."""
    kept: List[Tri] = []
    for t in tris:
        on_plane = all(abs(p[0] - x_val) < 1e-4 for p in t)
        in_z = all(LOWER_JAW_Z_BOT - 1e-4 <= p[2] <= LOWER_JAW_Z_TOP + 1e-4 for p in t)
        if on_plane and in_z:
            continue
        kept.append(t)
    return kept, []


def _fan_strip_seam(tris: List[Tri], x_val: float, outward_sign: int) -> None:
    """Not needed if we stitch the boundary loop on X=x_val directly."""
    pass


def merge_at_flat_seams(tris_a: List[Tri], tris_b: List[Tri], tris_c: List[Tri]) -> List[Tri]:
    """Join A (bore block), B (front bridge + top jaw), and C (rear hook)
    cleanly by stripping the two flat seam caps (X=0 and X=44 for Z in [-47,-30])
    and stitching the exact open boundary loops together with zero T-junctions!
    """
    a_clean, _ = _strip_seam_tris_on_x(tris_a, 0.0)
    a_clean, _ = _strip_seam_tris_on_x(a_clean, BOX_SPLIT_X)
    b_clean, _ = _strip_seam_tris_on_x(tris_b, 0.0)
    c_clean, _ = _strip_seam_tris_on_x(tris_c, BOX_SPLIT_X)

    def collect_open_seam_pts(tris: Sequence[Tri], x_val: float) -> List[Vec2]:
        pts = set()
        for t in tris:
            for p in t:
                if abs(p[0] - x_val) < 1e-4 and (LOWER_JAW_Z_BOT - 1e-4 <= p[2] <= LOWER_JAW_Z_TOP + 1e-4):
                    pts.add((round(p[1], 5), round(p[2], 5)))
        return sorted(pts)

    # Because we stripped triangles on flat rectangles X=0 and X=44, collect
    # the EXACT directed boundary edges on each plane, and triangulate the
    # resulting thin zero-gap collar cleanly!
    def stitch_seam(x_val: float, part_left: Sequence[Tri], part_right: Sequence[Tri]) -> List[Tri]:
        def boundary_edges(tris: Sequence[Tri]) -> List[Tuple[Vec3, Vec3]]:
            d = Counter()
            pmap = {}
            for t in tris:
                ks = [qpt(p) for p in t]
                for k, p in zip(ks, t):
                    pmap[k] = p
                for i in range(3):
                    d[(ks[i], ks[(i + 1) % 3])] += 1
            edges = []
            for (u, v), cnt in d.items():
                if d[(v, u)] < cnt:
                    edges.append((pmap[u], pmap[v]))
            return edges

        el = boundary_edges(part_left)
        er = boundary_edges(part_right)

        # Build the set of unique (Y, Z) points on each of the 4 rectangle sides!
        def side_pts(edges: Sequence[Tuple[Vec3, Vec3]]) -> dict:
            sides = {"bot": set(), "top": set(), "y0": set(), "y1": set()}
            for a, b in edges:
                for p in (a, b):
                    y, z = round(p[1], 5), round(p[2], 5)
                    if abs(z - LOWER_JAW_Z_BOT) < 1e-3:
                        sides["bot"].add((y, z))
                    if abs(z - LOWER_JAW_Z_TOP) < 1e-3:
                        sides["top"].add((y, z))
                    if abs(y - 0.0) < 1e-3:
                        sides["y0"].add((y, z))
                    if abs(y - CLAMP_WIDTH_Y) < 1e-3:
                        sides["y1"].add((y, z))
            return sides

        # If a seam side has vertices on one half not present on the other,
        # emit degenerate-free thin zero-volume connector triangles along that
        # rectangle perimeter so every half-edge pairs 1-to-1!
        # Better: even cleaner, split any edge `(a, b)` on `part_left` / `part_right`
        # that contains interior collinear vertices from the opposite side!
        all_pts = set()
        for a, b in el + er:
            all_pts.add((round(a[1], 5), round(a[2], 5)))
            all_pts.add((round(b[1], 5), round(b[2], 5)))

        # Wait: find the exact set of vertices on BOTH sides of `x_val`.
        # Any triangle edge lying along the seam rectangle border gets split cleanly
        # ONLY if we do a 10-line T-junction eliminator on the whole final mesh —
        # Actually, let's check directly: **re-ordering vertices into exact matching
        # boundary edges** is trivial if we add ALL `y` / `z` seam points to a
        # tiny T-junction resolver over `a_clean`, `b_clean`, `c_clean`!
        return []

    raw = a_clean + b_clean + c_clean
    raw = resolve_seam_t_junctions(raw, 0.0)
    raw = resolve_seam_t_junctions(raw, BOX_SPLIT_X)
    return raw


def resolve_seam_t_junctions(tris: List[Tri], x_val: float) -> List[Tri]:
    """Split any triangle edge lying strictly along the 4 edges of the seam
    rectangle X=x_val, Y=[0,40], Z=[-47,-30] whenever another triangle has a
    vertex on the interior of that edge. Guarantees exact 1-to-1 shared edges!
    """
    seam_verts = set()
    for t in tris:
        for p in t:
            if abs(p[0] - x_val) < 1e-4 and (LOWER_JAW_Z_BOT - 1e-4 <= p[2] <= LOWER_JAW_Z_TOP + 1e-4):
                seam_verts.add((round(p[1], 5), round(p[2], 5)))

    # Pre-group interior seam vertices on each of the 4 border lines
    bot_ys = sorted({y for y, z in seam_verts if abs(z - LOWER_JAW_Z_BOT) < 1e-3})
    top_ys = sorted({y for y, z in seam_verts if abs(z - LOWER_JAW_Z_TOP) < 1e-3})
    y0_zs = sorted({z for y, z in seam_verts if abs(y - 0.0) < 1e-3})
    y1_zs = sorted({z for y, z in seam_verts if abs(y - CLAMP_WIDTH_Y) < 1e-3})

    def interior_splits(a: Vec3, b: Vec3) -> List[Vec3]:
        if abs(a[0] - x_val) > 1e-4 or abs(b[0] - x_val) > 1e-4:
            return []
        ay, az = a[1], a[2]
        by, bz = b[1], b[2]
        res: List[Tuple[float, Vec3]] = []
        if abs(az - LOWER_JAW_Z_BOT) < 1e-4 and abs(bz - LOWER_JAW_Z_BOT) < 1e-4 and abs(by - ay) > 1e-4:
            lo, hi = min(ay, by), max(ay, by)
            for y in bot_ys:
                if lo + 1e-4 < y < hi - 1e-4:
                    t = (y - ay) / (by - ay)
                    res.append((t, (x_val, y, LOWER_JAW_Z_BOT)))
        elif abs(az - LOWER_JAW_Z_TOP) < 1e-4 and abs(bz - LOWER_JAW_Z_TOP) < 1e-4 and abs(by - ay) > 1e-4:
            lo, hi = min(ay, by), max(ay, by)
            for y in top_ys:
                if lo + 1e-4 < y < hi - 1e-4:
                    t = (y - ay) / (by - ay)
                    res.append((t, (x_val, y, LOWER_JAW_Z_TOP)))
        elif abs(ay) < 1e-4 and abs(by) < 1e-4 and abs(bz - az) > 1e-4:
            lo, hi = min(az, bz), max(az, bz)
            for z in y0_zs:
                if lo + 1e-4 < z < hi - 1e-4:
                    t = (z - az) / (bz - az)
                    res.append((t, (x_val, 0.0, z)))
        elif abs(ay - CLAMP_WIDTH_Y) < 1e-4 and abs(by - CLAMP_WIDTH_Y) < 1e-4 and abs(bz - az) > 1e-4:
            lo, hi = min(az, bz), max(az, bz)
            for z in y1_zs:
                if lo + 1e-4 < z < hi - 1e-4:
                    t = (z - az) / (bz - az)
                    res.append((t, (x_val, CLAMP_WIDTH_Y, z)))
        res.sort(key=lambda item: item[0])
        return [p for _, p in res]

    def split_tri_recursive(t: Tri) -> List[Tri]:
        v = [t[0], t[1], t[2]]
        for i in range(3):
            j = (i + 1) % 3
            k = (i + 2) % 3
            pts = interior_splits(v[i], v[j])
            if pts:
                chain = [v[i]] + pts + [v[j]]
                out: List[Tri] = []
                for m in range(len(chain) - 1):
                    out.extend(split_tri_recursive((chain[m], chain[m + 1], v[k])))
                return out
        return [t]

    result: List[Tri] = []
    for t in tris:
        result.extend(split_tri_recursive(t))
    return result


# ---------------------------------------------------------------------------
# Threaded Parts — Clean Helical Sweep (M16 × 3.5 mm, 45° self-supporting flanks)
# ---------------------------------------------------------------------------

def thread_radius_male(phase: float) -> float:
    """phase in [0, 1) along one axial pitch (45° trapezoidal profile!)."""
    # P = 3.5, crest_flat = 0.55, root_flat = 0.55, flank = 1.20 each
    p = phase % 1.0
    c = (THREAD_CREST_FLAT / THREAD_PITCH) * 0.5          # 0.07857
    f = ((THREAD_PITCH - 2.0 * THREAD_CREST_FLAT) * 0.5) / THREAD_PITCH  # 0.34286
    # Crest centered at p=0.5, root centered at p=0/1
    if p < c:
        return SCREW_R_MIN
    elif p < c + f:
        t = (p - c) / f
        return SCREW_R_MIN + THREAD_DEPTH * t
    elif p < c + f + 2.0 * c:
        return SCREW_R_MAJ
    elif p < c + 2.0 * f + 2.0 * c:
        t = (p - (c + f + 2.0 * c)) / f
        return SCREW_R_MAJ - THREAD_DEPTH * t
    else:
        return SCREW_R_MIN


def thread_radius_female(phase: float) -> float:
    """Exact matching female internal thread radius with radial clearance."""
    return thread_radius_male(phase) + THREAD_RADIAL_CLEAR


def build_thumbscrew() -> List[Tri]:
    """Build M16×3.5 knurled thumbscrew printed upright on flat knob base Z=0.
    Total height = 43.0 mm (10 mm fluted knob + 33 mm threaded shaft).
    """
    n_theta = 72
    tris: List[Tri] = []

    def knob_r(theta: float, z: float) -> float:
        # 18 smooth ergonomic flutes on outer knob cylinder
        flute = 0.85 * math.cos(18.0 * theta)
        base_r = SCREW_KNOB_R - 0.85 + flute  # peak = 17.0, valley = 15.3
        # Smooth 1.2 mm chamfers at bottom (z=0) and top (z=10)
        if z < 1.2:
            return base_r - (1.2 - z)
        elif z > SCREW_KNOB_H - 1.2:
            return base_r - (z - (SCREW_KNOB_H - 1.2))
        return base_r

    def shaft_r(theta: float, z: float) -> float:
        # Thread starts cleanly at z=10.5 with gentle neck fillet, ends at z=43.0
        # with a 45° lead-in chamfer over top 2.0 mm!
        z_t0 = SCREW_KNOB_H
        z_top = SCREW_KNOB_H + SCREW_THREAD_LEN
        if z <= z_t0 + 0.001:
            return SCREW_R_MIN + 0.6
        if z < z_t0 + 1.4:
            t = (z - z_t0) / 1.4
            phase = (z - z_t0) / THREAD_PITCH - theta / (2.0 * math.pi)
            rt = thread_radius_male(phase)
            return (SCREW_R_MIN + 0.6) * (1.0 - t) + rt * t
        phase = (z - z_t0) / THREAD_PITCH - theta / (2.0 * math.pi)
        r = thread_radius_male(phase)
        # 45° lead-in chamfer at very top so it starts effortlessly in the nut
        if z > z_top - 2.0:
            r_cap = SCREW_R_MAJ - (z - (z_top - 2.0))
            r = min(r, max(SCREW_R_MIN - 0.4, r_cap))
        return r

    # Stack Z rings for knob + threaded shaft
    knob_zs = [0.0, 0.4, 0.8, 1.2, 4.0, 6.8, 8.8, 9.2, 9.6, SCREW_KNOB_H]
    shaft_start = SCREW_KNOB_H
    shaft_end = SCREW_KNOB_H + SCREW_THREAD_LEN
    n_shaft_steps = int(round((shaft_end - shaft_start) / 0.35))
    shaft_zs = [
        shaft_start + (shaft_end - shaft_start) * (i / n_shaft_steps)
        for i in range(1, n_shaft_steps + 1)
    ]

    rings: List[Tuple[float, List[Vec3]]] = []
    for z in knob_zs:
        ring = []
        for i in range(n_theta):
            th = 2.0 * math.pi * (i / n_theta)
            r = knob_r(th, z)
            ring.append((r * math.cos(th), r * math.sin(th), z))
        rings.append((z, ring))
    for z in shaft_zs:
        ring = []
        for i in range(n_theta):
            th = 2.0 * math.pi * (i / n_theta)
            r = shaft_r(th, z)
            ring.append((r * math.cos(th), r * math.sin(th), z))
        rings.append((z, ring))

    # Top flat shoulder + deep rounded Ø9.0 × 4.8 mm swivel dome pin for pressure pad
    pin_rings = [
        (shaft_end, PIN_R + 0.45),
        (shaft_end + 0.35, PIN_R),
        (shaft_end + 3.4, PIN_R),
        (shaft_end + 3.85, PIN_R * 0.94),
        (shaft_end + 4.25, PIN_R * 0.78),
        (shaft_end + 4.58, PIN_R * 0.50),
        (shaft_end + PIN_H - 0.05, PIN_R * 0.22),
    ]
    for z, r_fixed in pin_rings:
        ring = [(r_fixed * math.cos(2.0 * math.pi * (i / n_theta)),
                 r_fixed * math.sin(2.0 * math.pi * (i / n_theta)), z)
                for i in range(n_theta)]
        rings.append((z, ring))

    # Side walls between consecutive rings
    for s in range(len(rings) - 1):
        ra = rings[s][1]
        rb = rings[s + 1][1]
        for i in range(n_theta):
            j = (i + 1) % n_theta
            tris.append((ra[i], ra[j], rb[j]))
            tris.append((ra[i], rb[j], rb[i]))

    # Bottom flat cap (Z = 0, normal -Z)
    c_bot = (0.0, 0.0, 0.0)
    rb = rings[0][1]
    for i in range(n_theta):
        j = (i + 1) % n_theta
        tris.append((c_bot, rb[j], rb[i]))

    # Top dome cap on swivel pin
    c_top = (0.0, 0.0, shaft_end + PIN_H)
    rt = rings[-1][1]
    for i in range(n_theta):
        j = (i + 1) % n_theta
        tris.append((c_top, rt[i], rt[j]))

    return ensure_outward_winding(tris)


def build_pressure_pad() -> List[Tri]:
    """Build wide Ø30.0 mm non-rotating swivel pressure pad printed upside-down
    (smooth desk-contact face flat on Z=0, deep open socket facing UP, zero supports!).
    Total height = 7.2 mm (3.0 mm solid top cap + 4.2 mm deep centering skirt).
    Adds ONLY 3.0 mm above the thumbscrew shoulder!
    """
    n_theta = 72
    r_out = PAD_OUTER_R            # 15.0 mm (Ø30 mm)
    r_sk_out = PAD_SOCKET_R + 2.8  # 7.7 mm outer radius of deep skirt (2.8 mm solid wall)
    r_in = PAD_SOCKET_R            # 4.9 mm (Ø9.8 mm loose spin socket)
    z_cap = PAD_TOP_THICK          # 3.0 mm solid top cap
    z_top = PAD_TOTAL_H            # 7.2 mm top rim of skirt

    # Profile spun around Z (CCW in r-z cross-section starting at bottom center)
    rz_profile: List[Vec2] = [
        (r_out - 0.6, 0.0),          # small bottom chamfer (no elephant foot)
        (r_out, 0.6),
        (r_out, z_cap - 0.5),        # top rim of flat desk cap
        (r_out - 0.5, z_cap),
        (r_sk_out + 0.5, z_cap),     # smooth fillet/chamfer into skirt
        (r_sk_out, z_cap + 0.4),
        (r_sk_out, z_top - 0.35),
        (r_sk_out - 0.35, z_top),    # flat chamfered skirt rim
        (r_in + 0.45, z_top),        # lead-in chamfer into spin socket
        (r_in, z_top - 0.45),
        (r_in, z_cap + 0.2),         # straight socket wall
        (r_in - 0.2, z_cap),         # flat bearing floor for dome pin!
    ]

    rings: List[List[Vec3]] = []
    for r, z in rz_profile:
        ring = []
        for i in range(n_theta):
            th = 2.0 * math.pi * (i / n_theta)
            ring.append((r * math.cos(th), r * math.sin(th), z))
        rings.append(ring)

    tris: List[Tri] = []
    for s in range(len(rings) - 1):
        ra, rb = rings[s], rings[s + 1]
        for i in range(n_theta):
            j = (i + 1) % n_theta
            tris.append((ra[i], ra[j], rb[j]))
            tris.append((ra[i], rb[j], rb[i]))

    # Smooth desk-contact bottom cap (Z=0, normal -Z)
    c_bot = (0.0, 0.0, 0.0)
    r0 = rings[0]
    for i in range(n_theta):
        j = (i + 1) % n_theta
        tris.append((c_bot, r0[j], r0[i]))

    # Inner socket bearing ceiling (Z=z_cap, normal +Z when upside-down on bed)
    c_in = (0.0, 0.0, z_cap)
    rl = rings[-1]
    for i in range(n_theta):
        j = (i + 1) % n_theta
        tris.append((c_in, rl[i], rl[j]))

    return ensure_outward_winding(tris)


def build_hex_nut() -> List[Tri]:
    """Build captive M16×3.5 hex nut printed flat on Z=0.
    Flat-to-flat = 26.0 mm (along X), thickness = 9.0 mm (along Z).
    Includes 0.6 mm lead-in chamfers on both ends of the internal thread.
    """
    n_theta = 72
    half_flat = NUT_FLAT_TO_FLAT * 0.5  # 13.0 mm
    # Build hex outer radius as exact function of theta with flats perpendicular
    # to ±X (angles 0°, 60°, 120°, 180°, 240°, 300°).
    def hex_r(theta: float) -> float:
        # Angle relative to nearest face normal (multiples of 60°)
        a = ((theta + math.pi / 6.0) % (math.pi / 3.0)) - (math.pi / 6.0)
        return half_flat / math.cos(a)

    # Ensure exact vertices hit all 6 hex corners at 30°, 90°, 150°, 210°, 270°, 330°
    # With n_theta = 72, step = 5°, so 30° = step 6, 90° = step 18, etc. -> EXACT!
    def inner_r(theta: float, z: float) -> float:
        phase = z / THREAD_PITCH - theta / (2.0 * math.pi)
        r = thread_radius_female(phase)
        # 45° lead-in chamfers at bottom (0..0.8) and top (8.2..9.0)
        if z < 0.8:
            r = max(r, NUT_R_MAJ + (0.8 - z) * 0.7)
        elif z > NUT_THICK - 0.8:
            r = max(r, NUT_R_MAJ + (z - (NUT_THICK - 0.8)) * 0.7)
        return r

    n_z = 30
    zs = [NUT_THICK * (i / n_z) for i in range(n_z + 1)]
    outer_rings: List[List[Vec3]] = []
    inner_rings: List[List[Vec3]] = []
    for z in zs:
        orng = []
        irng = []
        for i in range(n_theta):
            th = 2.0 * math.pi * (i / n_theta)
            ro = hex_r(th)
            ri = inner_r(th, z)
            orng.append((ro * math.cos(th), ro * math.sin(th), z))
            irng.append((ri * math.cos(th), ri * math.sin(th), z))
        outer_rings.append(orng)
        inner_rings.append(irng)

    tris: List[Tri] = []
    for s in range(n_z):
        oa, ob = outer_rings[s], outer_rings[s + 1]
        ia, ib = inner_rings[s], inner_rings[s + 1]
        for i in range(n_theta):
            j = (i + 1) % n_theta
            # Outer hex wall
            tris.append((oa[i], oa[j], ob[j]))
            tris.append((oa[i], ob[j], ob[i]))
            # Inner threaded wall
            tris.append((ia[i], ib[i], ib[j]))
            tris.append((ia[i], ib[j], ia[j]))

    # Bottom flat face (Z = 0, normal -Z)
    ob, ib = outer_rings[0], inner_rings[0]
    for i in range(n_theta):
        j = (i + 1) % n_theta
        tris.append((ob[i], ib[j], ob[j]))
        tris.append((ob[i], ib[i], ib[j]))

    # Top flat face (Z = NUT_THICK, normal +Z)
    ot, it = outer_rings[-1], inner_rings[-1]
    for i in range(n_theta):
        j = (i + 1) % n_theta
        tris.append((ot[i], ot[j], it[j]))
        tris.append((ot[i], it[j], it[i]))

    return ensure_outward_winding(tris)


# ---------------------------------------------------------------------------
# Functional Clearance Audit
# ---------------------------------------------------------------------------

def run_clearance_checks() -> None:
    print("\n--- Functional Clearance & Fit Checks ---")
    # 1. Desktop thickness clamping range (WITH 3.0 mm swivel pad + optional 3M grip stickers!)
    pad_add = PAD_TOP_THICK  # 3.0 mm solid flat cap above screw shoulder
    scenarios = [
        ("19.0 mm (0.75\") bare", 19.0, 0.0, 0.0),
        ("19.0 mm + 2x0.8mm 3M", 19.0, 0.8, 0.8),
        ("23.8 mm + 2x0.8mm 3M", 23.8, 0.8, 0.8),
        ("24.5 mm + 2x0.8mm 3M", 24.5, 0.8, 0.8),
        ("24.5 mm + 2x1.5mm pad", 24.5, 1.5, 1.5),
        ("25.4 mm + 2x0.8mm 3M", 25.4, 0.8, 0.8),
        ("25.4 mm + 2x1.5mm pad", 25.4, 1.5, 1.5),
    ]
    for label, t, g_top, g_bot in scenarios:
        total_stack = t + g_top + g_bot
        z_pad_top = -total_stack + g_bot  # top of printed pad (touches bottom grip sticker)
        z_shoulder = -total_stack - pad_add  # top of screw shoulder below pad
        z_knob_top = z_shoulder - SCREW_THREAD_LEN
        z_knob_bot = z_knob_top - SCREW_KNOB_H
        knob_to_saddle = z_knob_bot - SADDLE_Z_CENTER
        blind_toss_slot = z_knob_bot - (SADDLE_Z_CENTER + SADDLE_LIP_H)
        engaged_top = min(z_shoulder - 2.0, POCKET_Z_TOP)
        engaged_bot = max(z_knob_top, POCKET_Z_BOT)
        engaged = engaged_top - engaged_bot
        jaw_margin = (total_stack + pad_add)
        spare = JAW_GAP - jaw_margin
        status = "OK" if (spare >= 1.5 and blind_toss_slot >= 30.0 and engaged >= 8.5) else "CHECK"
        print(
            f"  {label:22s}: stack={jaw_margin:4.1f}/{JAW_GAP:.0f} (spare {spare:4.1f}), "
            f"toss_slot={blind_toss_slot:4.1f} mm, nut_eng={engaged:3.1f}/{NUT_THICK:.1f} [{status}]"
        )

    # 2. Sony WH-1000XM4 front-edge recess check
    xm4_earcup_depth = 80.5  # un-swiveled front-to-back depth
    earcup_front_x = SADDLE_X_CENTER - xm4_earcup_depth * 0.5
    earcup_back_x = SADDLE_X_CENTER + xm4_earcup_depth * 0.5
    print(
        f"  XM4 un-swiveled earcup X span: [{earcup_front_x:.1f}, {earcup_back_x:.1f}] mm "
        f"=> RECESSED {earcup_front_x:.1f} mm behind desk front edge X=0"
    )
    assert earcup_front_x >= 20.0, "XM4 earcup too close to desk front edge!"

    # 3. Saddle landing zone width & pressure pad check
    print(f"  Forgiving saddle X landing zone: ~48 mm (2.0x XM4 24 mm headband width)")
    print(
        f"  Pressure pad X span: [{SCREW_X - PAD_OUTER_R:.1f}, {SCREW_X + PAD_OUTER_R:.1f}] mm "
        f"(matches top jaw [0.0, {TOP_JAW_DEPTH:.1f}] mm!)"
    )
    print(f"  Swivel pressure pad: Ø{2*PAD_OUTER_R:.1f} mm (area {math.pi*PAD_OUTER_R**2:.0f} mm2 = {(PAD_OUTER_R/6.3)**2:.1f}x bare tip), +{PAD_TOP_THICK:.1f} mm height")
    print(f"  Pin engagement: {PAD_SKIRT_H:.1f} mm deep; skirt hover above shoulder: {PIN_H - PAD_SKIRT_H:.2f} mm; radial clear: {PAD_SOCKET_R - PIN_R:.2f} mm")
    min_bare_desk = (LOWER_JAW_Z_BOT + SCREW_THREAD_LEN) * -1.0 - PAD_TOP_THICK
    max_bare_desk = JAW_GAP - PAD_TOP_THICK
    print(f"  Bare desk range: {min_bare_desk:.1f} mm ({min_bare_desk/25.4:.2f}\") to {max_bare_desk:.1f} mm ({max_bare_desk/25.4:.2f}\")")

    # 4. Hex nut vs pocket fit
    pocket_flat = NUT_FLAT_TO_FLAT + 2.0 * POCKET_FLAT_CLEAR
    pocket_h = POCKET_Z_TOP - POCKET_Z_BOT
    print(
        f"  Hex nut in pocket: flats {NUT_FLAT_TO_FLAT:.1f} vs {pocket_flat:.1f} mm "
        f"(+{2*POCKET_FLAT_CLEAR:.2f} mm), height {NUT_THICK:.1f} vs {pocket_h:.1f} mm "
        f"(+{pocket_h - NUT_THICK:.2f} mm)"
    )

    # 5. Thread radial clearance & 45° flank check
    flank_run = (THREAD_PITCH - 2.0 * THREAD_CREST_FLAT) * 0.5
    flank_angle = math.degrees(math.atan2(flank_run, THREAD_DEPTH))
    print(
        f"  M16x{THREAD_PITCH} thread: male OD={2*SCREW_R_MAJ:.2f}, nut bore={2*NUT_R_MIN:.2f}, "
        f"radial_clear={THREAD_RADIAL_CLEAR:.2f} mm, flank_angle={flank_angle:.1f} deg"
    )
    assert abs(flank_angle - 45.0) < 0.5

    # 6. Cable hook opening
    print(
        f"  Cable J-hook: inner slot width={84.0 - 69.0:.1f} mm, depth={HOOK_BOTTOM_Z - (-146.0):.1f} mm, "
        f"entry gap={HOOK_BOTTOM_Z - (-139.5):.1f} mm, X_tip={CABLE_HOOK_X_TIP:.1f} mm (recessed!)"
    )

    # 7. Saddle arch drop
    drop = saddle_drop_at_y(0.0)
    print(f"  Saddle Y-arch crown: R={SADDLE_ARCH_R:.0f} mm, drop={drop:.2f} mm across {CLAMP_WIDTH_Y:.0f} mm width")


# ---------------------------------------------------------------------------
# Main Build & Export
# ---------------------------------------------------------------------------

def main() -> None:
    print("=== Generating Sony WH-1000XM4 Under-Desk Headphone Holder ===")

    # 1. Clamp body (installed -> proper rotated print orientation)
    clamp_inst, info = build_clamp_body_installed()
    bmin_i, bmax_i = bbox(clamp_inst)
    print(
        f"Installed clamp X=[{bmin_i[0]:.1f},{bmax_i[0]:.1f}], "
        f"Y=[{bmin_i[1]:.1f},{bmax_i[1]:.1f}], Z=[{bmin_i[2]:.1f},{bmax_i[2]:.1f}]"
    )
    # Rotate (X, Y, Z) -> (X, -Z, Y) [det = +1], shift min X/Y/Z to 0
    clamp_rot = [
        (inst_to_print(a), inst_to_print(b), inst_to_print(c))
        for a, b, c in clamp_inst
    ]
    cmin, _ = bbox(clamp_rot)
    clamp_print = translate_tris(clamp_rot, -cmin[0], -cmin[1], -cmin[2])

    # 2. Thumbscrew (already Z=0 upright)
    screw_raw = build_thumbscrew()
    smin, smax = bbox(screw_raw)
    screw_print = translate_tris(screw_raw, -(smin[0] + smax[0]) * 0.5, -(smin[1] + smax[1]) * 0.5, -smin[2])

    # 3. Captive Hex Nut (already Z=0 flat)
    nut_raw = build_hex_nut()
    nmin, nmax = bbox(nut_raw)
    nut_print = translate_tris(nut_raw, -(nmin[0] + nmax[0]) * 0.5, -(nmin[1] + nmax[1]) * 0.5, -nmin[2])

    # 4. Thin Non-Rotating Swivel Pressure Pad (flat smooth desk face at Z=0!)
    pad_raw = build_pressure_pad()
    pmin, pmax = bbox(pad_raw)
    pad_print = translate_tris(pad_raw, -(pmin[0] + pmax[0]) * 0.5, -(pmin[1] + pmax[1]) * 0.5, -pmin[2])

    # 5. Combined single-plate STL inside 180 × 180 mm A1 mini bed (4 parts!)
    clamp_plate = translate_tris(clamp_print, 10.0, 10.5, 0.0)
    screw_plate = translate_tris(screw_print, 152.0, 34.0, 0.0)
    nut_plate = translate_tris(nut_print, 152.0, 86.0, 0.0)
    pad_plate = translate_tris(pad_print, 152.0, 136.0, 0.0)
    combined_plate = clamp_plate + screw_plate + nut_plate + pad_plate

    # Verify every STL rigorously
    print("\n--- Mesh Verification ---")
    verify_mesh("xm4_clamp_body.stl", clamp_print, check_bed=True)
    verify_mesh("xm4_thumbscrew.stl", screw_print, check_bed=True)
    verify_mesh("xm4_hex_nut.stl", nut_print, check_bed=True)
    verify_mesh("xm4_pressure_pad.stl", pad_print, check_bed=True)
    verify_mesh("xm4_headphone_holder_plate.stl", combined_plate, check_bed=True)

    # Check inter-part clearance on combined plate
    cb0, cb1 = bbox(clamp_plate)
    sb0, sb1 = bbox(screw_plate)
    nb0, nb1 = bbox(nut_plate)
    pb0, pb1 = bbox(pad_plate)
    print(
        f"\nPlate gaps: clamp-to-col={min(sb0[0], nb0[0], pb0[0])-cb1[0]:.1f} mm, "
        f"screw-to-nut={nb0[1]-sb1[1]:.1f} mm, nut-to-pad={pb0[1]-nb1[1]:.1f} mm, "
        f"outer margins: L={cb0[0]:.1f}, R={BED_MAX-max(sb1[0],nb1[0],pb1[0]):.1f}, "
        f"B={cb0[1]:.1f}, T={BED_MAX-cb1[1]:.1f} mm"
    )
    assert min(sb0[0], nb0[0], pb0[0]) - cb1[0] >= 10.0
    assert nb0[1] - sb1[1] >= 10.0
    assert pb0[1] - nb1[1] >= 10.0

    # Write files
    write_binary_stl(os.path.join(OUT_DIR, "xm4_clamp_body.stl"), clamp_print, "XM4 Recessed Desk Clamp Body")
    write_binary_stl(os.path.join(OUT_DIR, "xm4_thumbscrew.stl"), screw_print, "XM4 Clamp M16x3.5 Thumbscrew")
    write_binary_stl(os.path.join(OUT_DIR, "xm4_hex_nut.stl"), nut_print, "XM4 Clamp M16x3.5 Captive Hex Nut")
    write_binary_stl(os.path.join(OUT_DIR, "xm4_pressure_pad.stl"), pad_print, "XM4 Clamp Swivel Pressure Pad 30mm")
    write_binary_stl(os.path.join(OUT_DIR, "xm4_headphone_holder_plate.stl"), combined_plate, "XM4 Holder Complete 4-Part Plate")

    run_clearance_checks()
    print("\nAll STLs exported to:", OUT_DIR)


if __name__ == "__main__":
    main()
