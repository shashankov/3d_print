#!/usr/bin/env python3
"""Supersampled Z-buffered multi-view preview renderer for the Sony WH-1000XM4
under-desk headphone holder.

Run with system python (requires numpy, Pillow).
"""

from __future__ import annotations

import math
import os
import struct
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR)
import generate_xm4_holder as gen  # noqa: E402


# ---------------------------------------------------------------------------
# STL reader
# ---------------------------------------------------------------------------

def load_stl(path: str) -> np.ndarray:
    """Returns array of shape (N, 3, 3) float32 vertices."""
    with open(path, "rb") as f:
        f.read(80)
        count = struct.unpack("<I", f.read(4))[0]
        raw = f.read(count * 50)
    dtype = np.dtype([
        ("n", "<3f4"),
        ("v0", "<3f4"),
        ("v1", "<3f4"),
        ("v2", "<3f4"),
        ("attr", "<u2"),
    ])
    arr = np.frombuffer(raw, dtype=dtype)
    tris = np.stack([arr["v0"], arr["v1"], arr["v2"]], axis=1).astype(np.float64)
    return tris


def tris_from_list(tris_list) -> np.ndarray:
    return np.asarray(tris_list, dtype=np.float64)


# ---------------------------------------------------------------------------
# Camera & Fast Vectorized Z-Buffered Triangle Rasterizer
# ---------------------------------------------------------------------------

def make_camera(eye, target, up=(0.0, 0.0, 1.0)):
    eye = np.asarray(eye, dtype=np.float64)
    target = np.asarray(target, dtype=np.float64)
    up = np.asarray(up, dtype=np.float64)
    fwd = target - eye
    fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, up)
    if np.linalg.norm(right) < 1e-9:
        right = np.cross(fwd, np.array([0.0, 1.0, 0.0]))
    right /= np.linalg.norm(right)
    cam_up = np.cross(right, fwd)
    return eye, right, cam_up, fwd


def render_scene_ortho(
    meshes, width: int, height: int, eye, target, up,
    ortho_half_h: float, center_offset=(0.0, 0.0), bg=(244, 246, 249), ss: int = 2,
    lines_3d=None,
):
    """Render list of (tris, rgb, alpha) using an exact Z-buffer (depth test
    with back-to-front translucent overlay pass after opaque pass).
    """
    W, H = width * ss, height * ss
    img = np.empty((H, W, 3), dtype=np.float64)
    img[:, :, 0] = bg[0]
    img[:, :, 1] = bg[1]
    img[:, :, 2] = bg[2]
    zbuf = np.full((H, W), np.inf, dtype=np.float64)

    eye_p, right, cam_up, fwd = make_camera(eye, target, up)
    aspect = W / H
    half_h = ortho_half_h
    half_w = half_h * aspect
    ox, oy = center_offset

    # Two directional lights + ambient
    l1 = np.array([0.45, -0.55, 0.70])
    l1 /= np.linalg.norm(l1)
    l2 = np.array([-0.6, 0.3, -0.4])
    l2 /= np.linalg.norm(l2)

    # Transform light directions relative to world? Keep world-space plus gentle headlamp!
    headlamp = -fwd

    def project(pts):
        rel = pts - eye_p
        cx = rel @ right - ox
        cy = rel @ cam_up - oy
        cz = rel @ fwd
        sx = (cx / half_w * 0.5 + 0.5) * W
        sy = (0.5 - cy / half_h * 0.5) * H
        return sx, sy, cz

    def draw_mesh_pass(tris, base_rgb, alpha, write_z):
        v0, v1, v2 = tris[:, 0, :], tris[:, 1, :], tris[:, 2, :]
        n = np.cross(v1 - v0, v2 - v0)
        nlen = np.linalg.norm(n, axis=1, keepdims=True)
        valid = (nlen[:, 0] > 1e-10)
        v0, v1, v2, n, nlen = v0[valid], v1[valid], v2[valid], n[valid], nlen[valid]
        n = n / nlen

        # Shading (two-sided gently for thin/cutout visibility)
        dot_h = np.abs(n @ headlamp)
        dot1 = np.clip(n @ l1, 0.0, 1.0)
        dot2 = np.clip(n @ l2, 0.0, 1.0)
        shade = 0.28 + 0.42 * dot_h + 0.26 * dot1 + 0.14 * dot2
        shade = np.clip(shade, 0.20, 1.12)
        col = np.clip(np.asarray(base_rgb)[None, :] * shade[:, None], 0.0, 255.0)

        sx0, sy0, cz0 = project(v0)
        sx1, sy1, cz1 = project(v1)
        sx2, sy2, cz2 = project(v2)

        # Backface cull opaque triangles? Keep both sides to be safe for translucent box!
        for i in range(len(v0)):
            x0, y0, z0 = sx0[i], sy0[i], cz0[i]
            x1, y1, z1 = sx1[i], sy1[i], cz1[i]
            x2, y2, z2 = sx2[i], sy2[i], cz2[i]

            minx = max(0, int(math.floor(min(x0, x1, x2))))
            maxx = min(W - 1, int(math.ceil(max(x0, x1, x2))))
            miny = max(0, int(math.floor(min(y0, y1, y2))))
            maxy = min(H - 1, int(math.ceil(max(y0, y1, y2))))
            if minx > maxx or miny > maxy:
                continue

            area = (x1 - x0) * (y2 - y0) - (x2 - x0) * (y1 - y0)
            if abs(area) < 1e-6:
                continue
            inv_a = 1.0 / area

            px = np.arange(minx, maxx + 1, dtype=np.float64)[None, :] + 0.5
            py = np.arange(miny, maxy + 1, dtype=np.float64)[:, None] + 0.5

            w0 = ((x1 - px) * (y2 - py) - (x2 - px) * (y1 - py)) * inv_a
            w1 = ((x2 - px) * (y0 - py) - (x0 - px) * (y2 - py)) * inv_a
            w2 = 1.0 - w0 - w1

            mask = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
            if not np.any(mask):
                continue

            z = w0 * z0 + w1 * z1 + w2 * z2
            sub_z = zbuf[miny:maxy + 1, minx:maxx + 1]
            hit = mask & (z < sub_z)
            if not np.any(hit):
                continue

            sub_img = img[miny:maxy + 1, minx:maxx + 1]
            c = col[i]
            if alpha >= 0.999:
                sub_img[hit] = c
                if write_z:
                    sub_z[hit] = z[hit]
            else:
                sub_img[hit] = sub_img[hit] * (1.0 - alpha) + c * alpha
                # Translucent pass respects opaque zbuf without occluding itself

    # Opaque first
    for tris, rgb, alpha in meshes:
        if alpha >= 0.999:
            draw_mesh_pass(tris, rgb, alpha, True)
    # Translucent second
    for tris, rgb, alpha in meshes:
        if alpha < 0.999:
            draw_mesh_pass(tris, rgb, alpha, False)

    pil = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8), mode="RGB")

    # Optional crisp 3D guide lines (drawn on supersampled canvas!)
    if lines_3d:
        dr = ImageDraw.Draw(pil, "RGBA")
        for p0, p1, rgba, lw, dashed in lines_3d:
            pts = np.asarray([p0, p1], dtype=np.float64)
            sx, sy, _ = project(pts)
            a = (sx[0], sy[0])
            b = (sx[1], sy[1])
            if not dashed:
                dr.line([a, b], fill=rgba, width=max(1, lw * ss))
            else:
                dist = math.hypot(b[0] - a[0], b[1] - a[1])
                step = 10 * ss
                n_seg = max(1, int(dist / step))
                for k in range(0, n_seg, 2):
                    t0 = k / n_seg
                    t1 = min(1.0, (k + 1) / n_seg)
                    dr.line([
                        (a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0),
                        (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1),
                    ], fill=rgba, width=max(1, lw * ss))

    return pil.resize((width, height), Image.Resampling.LANCZOS), (project, ss)


# ---------------------------------------------------------------------------
# Font helper
# ---------------------------------------------------------------------------

def get_font(size: int, bold: bool = False):
    candidates = [
        "C:/Windows/Fonts/segoeui.ttf" if not bold else "C:/Windows/Fonts/segoeuib.ttf",
        "C:/Windows/Fonts/arial.ttf" if not bold else "C:/Windows/Fonts/arialbd.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Assembled Mockup Helpers (Desk Slab, Ghosted XM4 Headphones)
# ---------------------------------------------------------------------------

def make_box(x0, x1, y0, y1, z0, z1):
    return tris_from_list(gen.make_box_tris(x0, x1, y0, y1, z0, z1))


def make_disk_y(cx, cz, r, y0, y1, segs=48):
    tris = []
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p0 = (cx + r * math.cos(a0), y0, cz + r * math.sin(a0))
        p1 = (cx + r * math.cos(a1), y0, cz + r * math.sin(a1))
        q0 = (cx + r * math.cos(a0), y1, cz + r * math.sin(a0))
        q1 = (cx + r * math.cos(a1), y1, cz + r * math.sin(a1))
        tris.append(((cx, y0, cz), p1, p0))
        tris.append(((cx, y1, cz), q0, q1))
        tris.append((p0, p1, q1))
        tris.append((p0, q1, q0))
    return tris_from_list(tris)


def make_oval_cup_y(cx, cz, rx, rz, y0, y1, segs=48):
    tris = []
    for i in range(segs):
        a0 = 2.0 * math.pi * i / segs
        a1 = 2.0 * math.pi * (i + 1) / segs
        p0 = (cx + rx * math.cos(a0), y0, cz + rz * math.sin(a0))
        p1 = (cx + rx * math.cos(a1), y0, cz + rz * math.sin(a1))
        q0 = (cx + rx * math.cos(a0), y1, cz + rz * math.sin(a0))
        q1 = (cx + rx * math.cos(a1), y1, cz + rz * math.sin(a1))
        tris.append(((cx, y0, cz), p1, p0))
        tris.append(((cx, y1, cz), q0, q1))
        tris.append((p0, p1, q1))
        tris.append((p0, q1, q0))
    return tris_from_list(tris)


def translate_np(tris: np.ndarray, dx, dy, dz) -> np.ndarray:
    return tris + np.array([dx, dy, dz], dtype=np.float64)[None, None, :]


# ---------------------------------------------------------------------------
# Main Render Pipeline
# ---------------------------------------------------------------------------

def main():
    clamp_inst, _ = gen.build_clamp_body_installed()
    clamp_inst_np = tris_from_list(clamp_inst)
    screw_np = tris_from_list(gen.build_thumbscrew())
    nut_np = tris_from_list(gen.build_hex_nut())
    pad_np = tris_from_list(gen.build_pressure_pad())

    # Assemble for a 24.5 mm Rubberwood top + TWO 0.8 mm 3M grip stickers + 3.0 mm swivel pad!
    DESK_T = 24.5
    GRIP_T = 0.8
    # Top 3M grip sticker sits Z = 0..+0.8 -> desk sits Z = -24.5-0.8 .. -0.8 (shifted down by GRIP_T!)
    # Top jaw underside is at Z = 0 (touches top 3M sticker at Z = -0.8..0)
    z_desk_top = -GRIP_T
    z_desk_bot = z_desk_top - DESK_T
    z_bot_grip_bot = z_desk_bot - GRIP_T         # -26.1
    z_pad_top = z_bot_grip_bot                   # -26.1 (touches bottom 3M sticker!)
    z_screw_shoulder = z_pad_top - gen.PAD_TOP_THICK  # -29.1
    screw_base_z = z_screw_shoulder - (gen.SCREW_KNOB_H + gen.SCREW_THREAD_LEN)

    screw_inst = translate_np(screw_np, gen.SCREW_X, gen.SCREW_Y, screw_base_z)
    nut_inst = translate_np(nut_np, gen.SCREW_X, gen.SCREW_Y, gen.POCKET_Z_BOT + 0.15)
    # Flip pressure pad upside-down (rotate 180° around X: y->-y, z->-z) so flat Z=0 face hits z_pad_top!
    pad_flipped = pad_np.copy()
    pad_flipped[:, :, 1] = -pad_flipped[:, :, 1]
    pad_flipped[:, :, 2] = -pad_flipped[:, :, 2]
    pad_inst = translate_np(pad_flipped, gen.SCREW_X, gen.SCREW_Y, z_pad_top)

    # Thin 3M grip stickers (0.8 mm each)
    grip_top_slab = make_box(0.0, gen.TOP_JAW_DEPTH, 0.0, gen.CLAMP_WIDTH_Y, -GRIP_T, 0.0)
    grip_bot_disk = make_box(
        gen.SCREW_X - 13.5, gen.SCREW_X + 13.5,
        gen.SCREW_Y - 13.5, gen.SCREW_Y + 13.5,
        z_bot_grip_bot, z_desk_bot,
    )

    # Rubberwood desktop slab overlay (X = 0..145 mm)
    desk_slab = make_box(0.0, 145.0, -55.0, 95.0, z_desk_bot, z_desk_top)
    desk_slab_side = make_box(0.0, 140.0, -5.0, 45.0, z_desk_bot, z_desk_top)

    # Ghosted Sony WH-1000XM4 silhouette (centered at X = SADDLE_X_CENTER = 68 mm!)
    xm4_band = make_box(
        gen.SADDLE_X_CENTER - 12.0, gen.SADDLE_X_CENTER + 12.0,
        -25.0, 65.0,
        gen.SADDLE_Z_CENTER, gen.SADDLE_Z_CENTER + 18.0,
    )
    xm4_cup_l = make_oval_cup_y(
        gen.SADDLE_X_CENTER, gen.SADDLE_Z_CENTER - 108.0,
        80.5 * 0.5, 102.5 * 0.5,
        -70.0, -32.0,
    )
    xm4_cup_r = make_oval_cup_y(
        gen.SADDLE_X_CENTER, gen.SADDLE_Z_CENTER - 108.0,
        80.5 * 0.5, 102.5 * 0.5,
        72.0, 110.0,
    )

    # Colors
    COL_CLAMP = (58, 70, 86)       # Matte slate PLA
    COL_SCREW = (218, 128, 48)     # Accent amber-orange PLA
    COL_NUT = (196, 154, 62)       # Warm brass/gold accent
    COL_PAD = (96, 168, 160)       # Teal swivel pressure pad
    COL_GRIP = (48, 152, 72)       # 3M grip stickers (green highlight)
    COL_DESK = (194, 158, 112)     # Natural Rubberwood
    COL_XM4 = (70, 130, 195)       # Ghosted Sony XM4 blue

    pw, ph = 860, 660

    # ---- Panel 1: Exact Side Installation View (looking from -Y toward +Y) ----
    side_lines = [
        # Dashed X = 0 front edge reference line
        ((0.0, -80.0, 32.0), (0.0, -80.0, -295.0), (205, 45, 45, 220), 2, True),
        # Highlight cable gap (8.5 mm)
        ((gen.CABLE_HOOK_X_TIP, -80.0, -131.0), (gen.CABLE_HOOK_X_TIP, -80.0, -139.5), (40, 140, 75, 220), 2, False),
    ]
    p1, (proj1, ss1) = render_scene_ortho(
        [
            (clamp_inst_np, COL_CLAMP, 1.0),
            (nut_inst, COL_NUT, 1.0),
            (screw_inst, COL_SCREW, 1.0),
            (pad_inst, COL_PAD, 1.0),
            (grip_top_slab, COL_GRIP, 1.0),
            (grip_bot_disk, COL_GRIP, 1.0),
            (xm4_band, COL_XM4, 0.30),
            (xm4_cup_l, COL_XM4, 0.24),
            (xm4_cup_r, COL_XM4, 0.20),
            (desk_slab_side, COL_DESK, 0.38),
        ],
        pw, ph,
        eye=(60.0, -520.0, -134.0), target=(60.0, 20.0, -134.0), up=(0.0, 0.0, 1.0),
        ortho_half_h=178.0,
        bg=(248, 249, 252),
        lines_3d=side_lines,
    )
    d1 = ImageDraw.Draw(p1)
    f_sm = get_font(15)
    f_bd = get_font(17, bold=True)
    d1.text((16, 12), "1. Side View  (24.5 mm Desk + 2×0.8 mm 3M Pads + Swivel Pad)", fill=(25, 35, 50), font=f_bd)

    def p1_xy(x, y, z):
        sx, sy, _ = proj1(np.array([[x, y, z]], dtype=np.float64))
        return (sx[0] / ss1, sy[0] / ss1)

    # Front edge label
    fx, fy = p1_xy(0.0, -80.0, 24.0)
    d1.text((fx - 135, fy - 4), "Desk front edge\n(X = 0)", fill=(190, 35, 35), font=f_sm)
    # Recess callout between X=0 and X=27.75 (front of XM4 earcup)
    r0 = p1_xy(0.0, -80.0, -230.0)
    r1 = p1_xy(27.75, -80.0, -230.0)
    d1.line([r0, r1], fill=(25, 95, 165), width=2)
    d1.line([(r0[0], r0[1] - 6), (r0[0], r0[1] + 6)], fill=(25, 95, 165), width=2)
    d1.line([(r1[0], r1[1] - 6), (r1[0], r1[1] + 6)], fill=(25, 95, 165), width=2)
    d1.text((r0[0] - 118, r0[1] - 24), "27.8 mm\nrecessed", fill=(25, 95, 165), font=f_sm)
    # XM4 earcup label
    ex, ey = p1_xy(68.0, -80.0, -232.0)
    d1.text((ex - 42, ey - 10), "Sony XM4\nearcup\n(80.5×102.5)", fill=(25, 70, 120), font=f_sm)
    # Blind-toss vertical entry slot (knob bottom to lip peak!)
    toss_mm = screw_base_z - (gen.SADDLE_Z_CENTER + gen.SADDLE_LIP_H)
    gx0 = p1_xy(21.0, -80.0, screw_base_z)
    gx1 = p1_xy(21.0, -80.0, gen.SADDLE_Z_CENTER + gen.SADDLE_LIP_H)
    d1.line([gx0, gx1], fill=(175, 95, 20), width=2)
    d1.line([(gx0[0] - 5, gx0[1]), (gx0[0] + 5, gx0[1])], fill=(175, 95, 20), width=2)
    d1.line([(gx1[0] - 5, gx1[1]), (gx1[0] + 5, gx1[1])], fill=(175, 95, 20), width=2)
    d1.text((gx0[0] - 178, (gx0[1] + gx1[1]) * 0.5 - 18), f"{toss_mm:.1f} mm\ntoss-in slot", fill=(165, 85, 15), font=f_sm)
    # Cable hook callout
    cx, cy = p1_xy(101.0, -80.0, -145.0)
    d1.text((cx + 12, cy - 12), "Cable J-hook\n(8.5 mm entry)", fill=(45, 115, 65), font=f_sm)
    # Wide landing zone label
    lx, ly = p1_xy(68.0, -80.0, -96.0)
    d1.text((lx - 42, ly - 10), "~48 mm\nwide cradle", fill=(45, 60, 80), font=f_sm)

    # ---- Panel 2: 3/4 Isometric Assembled View ----
    p2, _ = render_scene_ortho(
        [
            (clamp_inst_np, COL_CLAMP, 1.0),
            (nut_inst, COL_NUT, 1.0),
            (screw_inst, COL_SCREW, 1.0),
            (pad_inst, COL_PAD, 1.0),
            (grip_top_slab, COL_GRIP, 1.0),
            (grip_bot_disk, COL_GRIP, 1.0),
            (desk_slab, COL_DESK, 0.34),
        ],
        pw, ph,
        eye=(-240.0, 305.0, -210.0), target=(48.0, 20.0, -64.0), up=(0.0, 0.0, 1.0),
        ortho_half_h=120.0,
        bg=(248, 249, 252),
    )
    d2 = ImageDraw.Draw(p2)
    d2.text((16, 12), "2. 3/4 Isometric View  (Teal Swivel Pad + Green 3M Grip Strips)", fill=(25, 35, 50), font=f_bd)
    d2.text((16, ph - 34), "Arched ~48 mm cradle  •  34 mm jaw gap  •  3.0 mm pad stays still on wood", fill=(70, 80, 95), font=f_sm)

    # ---- Panel 3: Top-Down Print Plate (180 × 180 mm A1 mini bed) ----
    clamp_print = load_stl(os.path.join(DIR, "xm4_clamp_body.stl"))
    screw_print = load_stl(os.path.join(DIR, "xm4_thumbscrew.stl"))
    nut_print = load_stl(os.path.join(DIR, "xm4_hex_nut.stl"))
    pad_print = load_stl(os.path.join(DIR, "xm4_pressure_pad.stl"))

    # Match exact 4-part plate positions from generate_xm4_holder.py
    clamp_pl = translate_np(clamp_print, 10.0, 10.5, 0.0)
    screw_pl = translate_np(screw_print, 152.0, 34.0, 0.0)
    nut_pl = translate_np(nut_print, 152.0, 86.0, 0.0)
    pad_pl = translate_np(pad_print, 152.0, 136.0, 0.0)

    bed_lines = []
    for k in range(0, 181, 20):
        rgba = (160, 170, 185, 160) if k % 60 == 0 else (200, 208, 218, 120)
        bed_lines.append(((k, 0, 0), (k, 180, 0), rgba, 1, False))
        bed_lines.append(((0, k, 0), (180, k, 0), rgba, 1, False))
    for a, b in [((0, 0, 0), (180, 0, 0)), ((180, 0, 0), (180, 180, 0)),
                 ((180, 180, 0), (0, 180, 0)), ((0, 180, 0), (0, 0, 0))]:
        bed_lines.append((a, b, (45, 55, 70, 230), 2, False))

    p3, (proj3, ss3) = render_scene_ortho(
        [
            (clamp_pl, COL_CLAMP, 1.0),
            (screw_pl, COL_SCREW, 1.0),
            (nut_pl, COL_NUT, 1.0),
            (pad_pl, COL_PAD, 1.0),
        ],
        pw, ph,
        eye=(90.0, 90.0, 420.0), target=(90.0, 90.0, 0.0), up=(0.0, 1.0, 0.0),
        ortho_half_h=108.0,
        bg=(250, 251, 253),
        lines_3d=bed_lines,
    )
    d3 = ImageDraw.Draw(p3)
    d3.text((16, 12), "3. Combined 4-Part Plate  (180 × 180 mm A1 mini bed, Z = 0)", fill=(25, 35, 50), font=f_bd)

    def p3_xy(x, y, z):
        sx, sy, _ = proj3(np.array([[x, y, z]], dtype=np.float64))
        return (sx[0] / ss3, sy[0] / ss3)

    lb = p3_xy(65.0, 174.5, 0.0)
    d3.text((lb[0] - 80, lb[1] - 12), "Clamp Body  110×159×40", fill=(35, 45, 60), font=f_sm)
    ls = p3_xy(152.0, 64.5, 0.0)
    d3.text((ls[0] - 42, ls[1] - 4), "Thumbscrew\nØ34×43.8", fill=(165, 85, 15), font=f_sm)
    ln = p3_xy(152.0, 114.5, 0.0)
    d3.text((ln[0] - 34, ln[1] - 4), "Hex Nut\n26×30×9", fill=(140, 100, 25), font=f_sm)
    lp = p3_xy(152.0, 162.5, 0.0)
    d3.text((lp[0] - 44, lp[1] - 4), "Swivel Pad\nØ30×7.2", fill=(45, 118, 112), font=f_sm)
    d3.text((16, ph - 34), "All 4 parts flat on Z = 0  •  Supports OFF  •  Brim OFF  •  Single plate job", fill=(70, 80, 95), font=f_sm)

    # ---- Panel 4: Thread, Dome Pin & Swivel Pad Close-Up ----
    screw_cu = translate_np(screw_np, -28.0, 0.0, 0.0)
    nut_cu = translate_np(nut_np, 24.0, 0.0, 6.0)
    pad_cu = translate_np(pad_np, -28.0, 0.0, 51.0)  # hover pad above taller dome pin!
    p4, _ = render_scene_ortho(
        [
            (screw_cu, COL_SCREW, 1.0),
            (pad_cu, COL_PAD, 1.0),
            (nut_cu, COL_NUT, 1.0),
        ],
        pw, ph,
        eye=(-56.0, -98.0, 74.0), target=(0.0, 0.0, 26.0), up=(0.0, 0.0, 1.0),
        ortho_half_h=41.0,
        bg=(248, 249, 252),
    )
    d4 = ImageDraw.Draw(p4)
    d4.text((16, 12), "4. M16×3.5 Thread + Deep Dome Pin & Ø30 mm Pad Close-Up", fill=(25, 35, 50), font=f_bd)
    d4.text((16, ph - 34), "4.2 mm deep socket (Ø9.8) on Ø9×4.8 dome pin  •  3.0 mm solid flat pad (+3.0 mm)", fill=(70, 80, 95), font=f_sm)

    # ---- Assemble 2×2 Sheet ----
    gap = 16
    hdr = 64
    canvas = Image.new("RGB", (pw * 2 + gap * 3, ph * 2 + gap * 3 + hdr), (228, 233, 240))
    dc = ImageDraw.Draw(canvas)
    dc.text((gap, 14), "Sony WH-1000XM4 Under-Desk Recessed C-Clamp Holder — Preview Render", fill=(20, 28, 42), font=get_font(26, bold=True))

    canvas.paste(p1, (gap, hdr + gap))
    canvas.paste(p2, (gap * 2 + pw, hdr + gap))
    canvas.paste(p3, (gap, hdr + gap * 2 + ph))
    canvas.paste(p4, (gap * 2 + pw, hdr + gap * 2 + ph))

    out_path = os.path.join(DIR, "xm4_holder_preview.png")
    canvas.save(out_path)
    print(f"Saved preview render to: {out_path}")


if __name__ == "__main__":
    main()
