#!/usr/bin/env python3
"""Supersampled Z-buffered preview comparing the SLIM variant against the
original heavy-duty XM4 under-desk headphone holder.

Run with system python (requires numpy, Pillow).
"""

from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw

DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR)
import generate_xm4_holder as gen  # noqa: E402
import generate_xm4_holder_slim as slim  # noqa: E402
import render_xm4_preview as rp  # noqa: E402


def main() -> None:
    slim_inst = rp.tris_from_list(slim.build_clamp_body_slim_installed())
    orig_inst_list, _ = gen.build_clamp_body_installed()
    orig_inst = rp.tris_from_list(orig_inst_list)
    screw_np = rp.tris_from_list(gen.build_thumbscrew())
    nut_np = rp.tris_from_list(gen.build_hex_nut())
    pad_np = rp.tris_from_list(gen.build_pressure_pad())

    DESK_T = 24.5
    GRIP_T = 0.8
    z_desk_top = -GRIP_T
    z_desk_bot = z_desk_top - DESK_T
    z_bot_grip_bot = z_desk_bot - GRIP_T
    z_pad_top = z_bot_grip_bot
    z_screw_shoulder = z_pad_top - gen.PAD_TOP_THICK
    screw_base_z = z_screw_shoulder - (gen.SCREW_KNOB_H + gen.SCREW_THREAD_LEN)

    screw_inst = rp.translate_np(screw_np, gen.SCREW_X, gen.SCREW_Y, screw_base_z)
    nut_inst = rp.translate_np(nut_np, gen.SCREW_X, gen.SCREW_Y, gen.POCKET_Z_BOT + 0.15)
    pad_flip = pad_np.copy()
    pad_flip[:, :, 1] = -pad_flip[:, :, 1]
    pad_flip[:, :, 2] = -pad_flip[:, :, 2]
    pad_inst = rp.translate_np(pad_flip, gen.SCREW_X, gen.SCREW_Y, z_pad_top)

    grip_top = rp.make_box(0.0, gen.TOP_JAW_DEPTH, 0.0, gen.CLAMP_WIDTH_Y, -GRIP_T, 0.0)
    grip_bot = rp.make_box(
        gen.SCREW_X - 13.5, gen.SCREW_X + 13.5,
        gen.SCREW_Y - 13.5, gen.SCREW_Y + 13.5,
        z_bot_grip_bot, z_desk_bot,
    )
    desk_slab = rp.make_box(0.0, 145.0, -55.0, 95.0, z_desk_bot, z_desk_top)
    desk_side = rp.make_box(0.0, 140.0, -5.0, 45.0, z_desk_bot, z_desk_top)

    COL_SLIM = (46, 118, 128)      # Deep teal-slate for SLIM
    COL_ORIG = (140, 150, 165)     # Ghost grey for original comparison
    COL_SCREW = (218, 128, 48)
    COL_NUT = (196, 154, 62)
    COL_PAD = (96, 168, 160)
    COL_GRIP = (48, 152, 72)
    COL_DESK = (194, 158, 112)

    pw, ph = 860, 620
    f_sm = rp.get_font(15)
    f_bd = rp.get_font(17, bold=True)

    # Panel 1: Side-by-side / Ghosted overlay (SLIM solid vs Original translucent!)
    lines1 = [((0.0, -80.0, 28.0), (0.0, -80.0, -172.0), (205, 45, 45, 210), 2, True)]
    p1, _ = rp.render_scene_ortho(
        [
            (slim_inst, COL_SLIM, 1.0),
            (nut_inst, COL_NUT, 1.0),
            (screw_inst, COL_SCREW, 1.0),
            (pad_inst, COL_PAD, 1.0),
            (grip_top, COL_GRIP, 1.0),
            (grip_bot, COL_GRIP, 1.0),
            (orig_inst, COL_ORIG, 0.25),
            (desk_side, COL_DESK, 0.36),
        ],
        pw, ph,
        eye=(55.0, -450.0, -76.0), target=(55.0, 20.0, -76.0), up=(0.0, 0.0, 1.0),
        ortho_half_h=102.0,
        bg=(248, 249, 252),
        lines_3d=lines1,
    )
    d1 = ImageDraw.Draw(p1)
    d1.text((16, 12), "1. Side Overlay  (Teal = SLIM 99.8 cm³  vs  Grey = Original 169.1 cm³)", fill=(25, 35, 50), font=f_bd)
    d1.text((16, ph - 34), "41% less clamp volume  •  Same 34 mm jaw gap, 0.75\"–1.0\"+ screw & ~52 mm cradle", fill=(70, 80, 95), font=f_sm)

    # Panel 2: 3/4 Isometric Assembled View (showing smooth 40 -> 26 mm Y-taper!)
    p2, _ = rp.render_scene_ortho(
        [
            (slim_inst, COL_SLIM, 1.0),
            (nut_inst, COL_NUT, 1.0),
            (screw_inst, COL_SCREW, 1.0),
            (pad_inst, COL_PAD, 1.0),
            (grip_top, COL_GRIP, 1.0),
            (grip_bot, COL_GRIP, 1.0),
            (desk_slab, COL_DESK, 0.34),
        ],
        pw, ph,
        eye=(-235.0, 300.0, -195.0), target=(48.0, 18.0, -64.0), up=(0.0, 0.0, 1.0),
        ortho_half_h=118.0,
        bg=(248, 249, 252),
    )
    d2 = ImageDraw.Draw(p2)
    d2.text((16, 12), "2. 3/4 Isometric View  (Smooth 40 → 26 mm Width Taper, Flat on Y = 0)", fill=(25, 35, 50), font=f_bd)
    d2.text((16, ph - 34), "Normal XM4 (255 g): ~139× safety factor  •  5 kg yank: ~7.1× safety factor", fill=(70, 80, 95), font=f_sm)

    # Panel 3: Top-Down Print Plate (180 × 180 mm bed)
    clamp_pl = rp.translate_np(rp.load_stl(os.path.join(DIR, "xm4_clamp_body_slim.stl")), 10.0, 13.5, 0.0)
    screw_pl = rp.translate_np(rp.load_stl(os.path.join(DIR, "xm4_thumbscrew.stl")), 152.0, 34.0, 0.0)
    nut_pl = rp.translate_np(rp.load_stl(os.path.join(DIR, "xm4_hex_nut.stl")), 152.0, 86.0, 0.0)
    pad_pl = rp.translate_np(rp.load_stl(os.path.join(DIR, "xm4_pressure_pad.stl")), 152.0, 136.0, 0.0)

    bed_lines = []
    for k in range(0, 181, 20):
        rgba = (160, 170, 185, 160) if k % 60 == 0 else (200, 208, 218, 120)
        bed_lines.append(((k, 0, 0), (k, 180, 0), rgba, 1, False))
        bed_lines.append(((0, k, 0), (180, k, 0), rgba, 1, False))
    for a, b in [((0, 0, 0), (180, 0, 0)), ((180, 0, 0), (180, 180, 0)),
                 ((180, 180, 0), (0, 180, 0)), ((0, 180, 0), (0, 0, 0))]:
        bed_lines.append((a, b, (45, 55, 70, 230), 2, False))

    p3, (proj3, ss3) = rp.render_scene_ortho(
        [
            (clamp_pl, COL_SLIM, 1.0),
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
    d3.text((16, 12), "3. Slim 4-Part Plate  (180 × 180 mm A1 mini bed, ~71–83 g PLA est.)", fill=(25, 35, 50), font=f_bd)

    def p3_xy(x, y, z):
        sx, sy, _ = proj3(np.array([[x, y, z]], dtype=np.float64))
        return (sx[0] / ss3, sy[0] / ss3)

    lb = p3_xy(65.0, 174.5, 0.0)
    d3.text((lb[0] - 85, lb[1] - 12), "Slim Clamp  110×153×40", fill=(30, 80, 90), font=f_sm)
    d3.text((16, ph - 34), "All 4 parts flat on Z = 0  •  Supports OFF  •  Brim OFF", fill=(70, 80, 95), font=f_sm)

    # Panel 4: Rear-3/4 View showing the organic width taper & 26 mm arched saddle!
    p4, _ = rp.render_scene_ortho(
        [
            (slim_inst, COL_SLIM, 1.0),
            (nut_inst, COL_NUT, 1.0),
            (screw_inst, COL_SCREW, 1.0),
            (pad_inst, COL_PAD, 1.0),
        ],
        pw, ph,
        eye=(260.0, 240.0, -55.0), target=(55.0, 20.0, -76.0), up=(0.0, 0.0, 1.0),
        ortho_half_h=102.0,
        bg=(248, 249, 252),
    )
    d4 = ImageDraw.Draw(p4)
    d4.text((16, 12), "4. Rear-Side 3/4 View  (40 → 26 mm Taper + 8.5 mm Spine)", fill=(25, 35, 50), font=f_bd)
    d4.text((16, ph - 34), "Full 40×17 mm around nut pocket  •  Zero overhangs on print bed", fill=(70, 80, 95), font=f_sm)

    gap = 16
    hdr = 64
    canvas = Image.new("RGB", (pw * 2 + gap * 3, ph * 2 + gap * 3 + hdr), (228, 233, 240))
    dc = ImageDraw.Draw(canvas)
    dc.text((gap, 14), "Sony WH-1000XM4 Under-Desk Holder — SLIM Variant Preview", fill=(20, 28, 42), font=rp.get_font(26, bold=True))

    canvas.paste(p1, (gap, hdr + gap))
    canvas.paste(p2, (gap * 2 + pw, hdr + gap))
    canvas.paste(p3, (gap, hdr + gap * 2 + ph))
    canvas.paste(p4, (gap * 2 + pw, hdr + gap * 2 + ph))

    out_path = os.path.join(DIR, "xm4_slim_preview.png")
    canvas.save(out_path)
    print(f"Saved slim preview to: {out_path}")


if __name__ == "__main__":
    main()
