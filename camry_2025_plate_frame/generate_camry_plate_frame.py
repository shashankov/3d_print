"""Parametric 2-piece California license plate frame for 2025 Toyota Camry LE (Hybrid).

Built with Build123d (true B-Rep solid modeling) for crisp rounded corners,
smooth front edge chamfers, and guaranteed watertight/manifold STL export.

Designed to fit on a Bambu Lab A1 mini (180 x 180 x 180 mm) by splitting into
interlocking Left and Right halves with dovetail joints at top and bottom center.
Complies with California CVC 5201 by keeping the "California" header, corner
registration stickers, and plate characters completely unobstructed.

Print orientation: Face-down (Z = 0 on build plate), zero supports needed.
"""

from __future__ import annotations

import math
import os
import struct
import zlib
from collections import Counter

from build123d import (
    Align,
    Axis,
    Box,
    BuildPart,
    BuildSketch,
    Circle,
    Locations,
    Mode,
    Polygon,
    Rectangle,
    RectangleRounded,
    chamfer,
    export_stl,
    extrude,
    fillet,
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
            p1 = (data[3], data[4], data[5])
            p2 = (data[6], data[7], data[8])
            p3 = (data[9], data[10], data[11])
            tris.append((p1, p2, p3))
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
# Build123d Parametric Frame
# ---------------------------------------------------------------------------

def build_camry_plate_frame():
    """Build full frame, then split at X=0 into interlocking Left & Right halves."""
    # Standard US/CA plate: 304.8 x 152.4 mm (12" x 6")
    pocket_w, pocket_h = 306.0, 153.6   # 0.6 mm clearance per side
    outer_w, outer_h = 318.0, 165.6     # 6.0 mm outer rim
    open_w, open_h = 299.0, 146.6       # 2.9 mm overlap over plate edges (CVC 5201 safe)

    z_bezel = 2.2
    z_total = 4.2  # 2.0 mm rear pocket depth for ~1.1 mm stamped plate

    # Top mounting holes (2025 Camry rear M6 x 1.0, 7.00" = 177.8 mm spacing)
    hole_x = 88.9
    hole_y = 60.325
    hole_r = 3.5       # 7.0 mm diameter for M6 bolts
    tab_w = 22.0
    tab_y_bot = 49.325  # 11.0 mm below hole center

    # Dovetail dimensions (at X = 0 on top & bottom rails)
    dt_len = 8.0
    dt_neck_hw = 1.8
    dt_head_hw = 2.8
    dt_clear = 0.15
    dt_len_clear = 0.25

    y_rail_mid = 0.5 * (open_h / 2.0 + outer_h / 2.0)  # 78.05 mm

    with BuildPart() as full_frame:
        # 1. Outer body (full thickness z_total)
        with BuildSketch():
            RectangleRounded(outer_w, outer_h, radius=6.0)
        extrude(amount=z_total)

        # 2. Cut front viewing window through full depth
        with BuildSketch():
            RectangleRounded(open_w, open_h, radius=3.0)
        extrude(amount=z_total, mode=Mode.SUBTRACT)

        # 3. Cut rear plate pocket from Z = z_bezel to Z = z_total
        with BuildSketch(full_frame.faces().sort_by(Axis.Z)[-1]):
            RectangleRounded(pocket_w, pocket_h, radius=4.0)
        extrude(amount=-(z_total - z_bezel), mode=Mode.SUBTRACT)

        # 4. Add top 2 mounting tabs (flush with front bezel Z = 0 .. z_bezel)
        tab_top_y = open_h / 2.0 + 1.0  # slight overlap into bezel for clean union
        tab_h = tab_top_y - tab_y_bot
        tab_cy = 0.5 * (tab_top_y + tab_y_bot)
        with BuildSketch():
            with Locations((-hole_x, tab_cy), (hole_x, tab_cy)):
                RectangleRounded(tab_w, tab_h, radius=4.0)
        extrude(amount=z_bezel)

        # 5. Cut M6 mounting holes through the tabs
        with BuildSketch():
            with Locations((-hole_x, hole_y), (hole_x, hole_y)):
                Circle(hole_r)
        extrude(amount=z_bezel, mode=Mode.SUBTRACT)

        # 6. Subtle 0.6 mm 45-deg chamfer on outer perimeter at Z = 0 (print bed edge)
        outer_bottom_edges = full_frame.edges().filter_by(
            lambda e: abs(e.center().Z) < 0.01
            and (abs(e.center().X) > pocket_w / 2.0 or abs(e.center().Y) > pocket_h / 2.0)
        )
        chamfer(outer_bottom_edges, length=0.6)

    base_solid = full_frame.part

    # Split at X = 0 into Left (X <= 0) and Right (X >= 0) halves
    with BuildPart() as left_cutter:
        with Locations((-outer_w / 2.0, 0, z_total / 2.0)):
            Box(outer_w, outer_h + 10.0, z_total + 2.0)

    with BuildPart() as right_cutter:
        with Locations((outer_w / 2.0, 0, z_total / 2.0)):
            Box(outer_w, outer_h + 10.0, z_total + 2.0)

    left_half = base_solid & left_cutter.part
    right_half = base_solid & right_cutter.part

    # Build male dovetail tongues (protruding X = 0 .. dt_len at Z = 0 .. z_bezel)
    with BuildPart() as male_dt:
        for rsign in (1.0, -1.0):
            ym = y_rail_mid * rsign
            with BuildSketch():
                Polygon(
                    (-0.5, ym - dt_neck_hw),
                    (dt_len, ym - dt_head_hw),
                    (dt_len, ym + dt_head_hw),
                    (-0.5, ym + dt_neck_hw),
                )
            extrude(amount=z_bezel)

    # Build female dovetail sockets (with 0.15 mm clearance) at Z = 0 .. z_bezel
    with BuildPart() as female_dt:
        for rsign in (1.0, -1.0):
            ym = y_rail_mid * rsign
            with BuildSketch():
                Polygon(
                    (-0.5, ym - (dt_neck_hw + dt_clear)),
                    (dt_len + dt_len_clear, ym - (dt_head_hw + dt_clear)),
                    (dt_len + dt_len_clear, ym + (dt_head_hw + dt_clear)),
                    (-0.5, ym + (dt_neck_hw + dt_clear)),
                )
            extrude(amount=z_bezel)

    left_half = left_half + male_dt.part
    right_half = right_half - female_dt.part

    return left_half, right_half


# ---------------------------------------------------------------------------
# Pure-Python Z-Buffered Preview Renderer
# ---------------------------------------------------------------------------

def _render_views_png(left_tris, right_tris, out_path):
    width, height = 1000, 620
    bg = (244, 246, 249)
    rgb = bytearray(bg * (width * height))

    def draw_panel(tris_colored, vx0, vy0, vw, vh, view_fn):
        zbuf = [-1e18] * (vw * vh)
        pts_all = [view_fn(p) for tris, _ in tris_colored for tri in tris for p in tri]
        xs = [p[0] for p in pts_all]
        ys = [p[1] for p in pts_all]
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        span = max(max(xs) - min(xs), max(ys) - min(ys), 1.0)
        scale = 0.84 * min(vw, vh) / span
        ox, oy = vw * 0.5, vh * 0.5

        light = (0.35, -0.45, 0.82)
        ln = math.sqrt(sum(c * c for c in light))
        lx, ly, lz = light[0] / ln, light[1] / ln, light[2] / ln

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
                ndotl = max(0.0, nx * lx + ny * ly + nz * lz)
                shade = 0.42 + 0.58 * ndotl
                cr = min(255, int(base_col[0] * shade))
                cg = min(255, int(base_col[1] * shade))
                cb = min(255, int(base_col[2] * shade))

                s1 = (ox + (q1[0] - cx) * scale, oy - (q1[1] - cy) * scale, q1[2])
                s2 = (ox + (q2[0] - cx) * scale, oy - (q2[1] - cy) * scale, q2[2])
                s3 = (ox + (q3[0] - cx) * scale, oy - (q3[1] - cy) * scale, q3[2])

                minx = max(0, int(math.floor(min(s1[0], s2[0], s3[0]))))
                maxx = min(vw - 1, int(math.ceil(max(s1[0], s2[0], s3[0]))))
                miny = max(0, int(math.floor(min(s1[1], s2[1], s3[1]))))
                maxy = min(vh - 1, int(math.ceil(max(s1[1], s2[1], s3[1]))))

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
                            idx = py * vw + px
                            if pz > zbuf[idx]:
                                zbuf[idx] = pz
                                g_idx = ((vy0 + py) * width + (vx0 + px)) * 3
                                rgb[g_idx] = cr
                                rgb[g_idx + 1] = cg
                                rgb[g_idx + 2] = cb

    def front_view(p):
        return (p[0], p[1], -p[2])

    def back_view(p):
        return (-p[0], p[1], p[2])

    def iso_front(p):
        x, y, z = p[0], p[1], -p[2]
        yr = y * math.cos(0.45) - z * math.sin(0.45)
        zr = y * math.sin(0.45) + z * math.cos(0.45)
        xr = x * math.cos(0.25) + zr * math.sin(0.25)
        zr2 = -x * math.sin(0.25) + zr * math.cos(0.25)
        return (xr, yr, zr2)

    left_exploded = [[(p[0] - 12.0, p[1], p[2]) for p in tri] for tri in left_tris]
    right_exploded = [[(p[0] + 12.0, p[1], p[2]) for p in tri] for tri in right_tris]

    col_left = (72, 162, 212)
    col_right = (92, 186, 152)

    draw_panel([(left_tris, col_left), (right_tris, col_right)], 0, 0, 500, 310, front_view)
    draw_panel([(left_exploded, col_left), (right_exploded, col_right)], 500, 0, 500, 310, front_view)
    draw_panel([(left_tris, col_left), (right_tris, col_right)], 0, 310, 500, 310, back_view)
    draw_panel([(left_tris, col_left), (right_tris, col_right)], 500, 310, 500, 310, iso_front)

    for x in range(width):
        idx = (310 * width + x) * 3
        rgb[idx:idx + 3] = b"\xd0\xd7\xde"
    for y in range(height):
        idx = (y * width + 500) * 3
        rgb[idx:idx + 3] = b"\xd0\xd7\xde"

    def png_chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    raw = bytearray()
    stride = width * 3
    for y in range(height):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    idat = zlib.compress(bytes(raw), 6)
    with open(out_path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n")
        f.write(png_chunk(b"IHDR", ihdr))
        f.write(png_chunk(b"IDAT", idat))
        f.write(png_chunk(b"IEND", b""))


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    left_half, right_half = build_camry_plate_frame()

    left_stl = os.path.join(out_dir, "camry_2025_ca_plate_frame_left.stl")
    right_stl = os.path.join(out_dir, "camry_2025_ca_plate_frame_right.stl")
    preview_png = os.path.join(out_dir, "camry_2025_ca_plate_frame_preview.png")

    export_stl(left_half, left_stl, tolerance=0.02, angular_tolerance=0.1)
    export_stl(right_half, right_stl, tolerance=0.02, angular_tolerance=0.1)

    left_tris = _read_binary_stl(left_stl)
    right_tris = _read_binary_stl(right_stl)
    _render_views_png(left_tris, right_tris, preview_png)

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
