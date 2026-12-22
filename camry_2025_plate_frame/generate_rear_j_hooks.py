"""Generate UNIVERSAL glue-on rear J-hooks for the 2-piece Camry 2025 Pokemon license plate
frame, plus a combined assembly STL showing the exact same hook mounted on ALL 4 sides
(bottom, left, right, and top) for visual inspection in stl_viewer.html, and a multi-view
Z-buffered preview PNG (including true-scale side cross-section).

Sized to the narrowest frame rim (top = 5.6 mm outside plate edge) with a 5.3 mm glue pad
so the same single J-hook fits cleanly anywhere on the top, bottom, left, or right rim
without sticking past the outer edge.

Printable hook STL orientation: lying FLAT on its trunk-lid back face (12.0 x 22.0 x 3.3 mm,
Z = 0 flat on bed, glue pad step facing UP) — ZERO overhangs, ZERO supports, ZERO brim needed.

DO NOT print the *_assembly.stl — it is for previewing only (318 mm wide, hooks on back).
"""

from __future__ import annotations

import math
import os
import struct
from collections import Counter

import numpy as np
from PIL import Image, ImageDraw

from build123d import (
    BuildPart,
    BuildSketch,
    Plane,
    Polygon,
    export_stl,
    extrude,
    import_stl,
)


# Frame & plate constants (matching generate_camry_pokemon_plate_frame.py)
OUTER_HW = 159.0       # outer left/right edge (X = +-159.0 mm)
PLATE_HW = 152.4       # standard 12" (304.8 mm) CA plate left/right edge
TOP_Y = 81.8           # outer top edge (narrowest rim: 5.6 mm outside plate!)
BOT_Y = -82.8          # outer bottom edge (6.6 mm outside plate)
BASE_TOP_Y = -73.3     # bottom rail top edge (2.9 mm overlap over plate bottom)
PLATE_TOP_Y = 76.2     # standard 6" (152.4 mm) CA plate top edge
PLATE_BOT_Y = -76.2    # standard 6" (152.4 mm) CA plate bottom edge
Z_BASE = 2.8           # frame rim thickness

# UNIVERSAL J-hook dimensions (mm) — fits ANY side (top, bottom, left, or right!)
HOOK_WIDTH = 22.0      # width along frame edge
PAD_H = 5.3            # glue pad height (fits narrowest 5.6 mm top rim with 0.3 mm plate clearance!)
OVERLAP_H = 6.7        # rear lip extends 6.7 mm behind the plate edge (total height = 12.0 mm)
SLOT_DEPTH = 1.35      # snug Z gap for ~1.0-1.2 mm stamped CA aluminum plate
LIP_THICK = 1.0        # slim rear lip (5 solid layers @ 0.20 mm — light locating clip, 1.15 mm behind plate!)
CHAMFER_TIP = 0.5      # 45-deg lead-in chamfer on plate entry side (keeps 0.5 mm flat top edge)
CHAMFER_OUT = 0.4      # subtle outer rear corner chamfer

# Plate seat offset from theoretical plate edge (0.3 mm clearance on all sides)
SEAT_GAP = 0.3
SEAT_Y_BOT = PLATE_BOT_Y - SEAT_GAP    # -76.5 mm (glue pad spans -81.8 .. -76.5)

# Example placements showing universal fit across ALL 4 sides (bottom, left, right, top)
# Each entry: (edge, pos_along_edge)
DEMO_PLACEMENTS = [
    ("bottom", -118.0),
    ("bottom",    0.0),   # bridges bottom dovetail seam
    ("bottom",  118.0),
    ("left",      0.0),
    ("right",     0.0),
    ("top",       0.0),   # bridges top dovetail seam (fits 5.6 mm top rim flush!)
]


def _j_hook_local_profile():
    """Return 2D CCW profile in (u, z) where:
      - u = 0 is the outer heel of the glue pad
      - u = PAD_H is the plate seat ledge
      - u = PAD_H + OVERLAP_H is the inner lip tip reaching behind the plate
      - z = 0 is the back face of the frame rim (glue face); z <= 0 extends behind the plate
    """
    z_slot = -SLOT_DEPTH
    z_back = -(SLOT_DEPTH + LIP_THICK)
    u_tip = PAD_H + OVERLAP_H
    return [
        (0.0, 0.0),                       # heel corner on frame back
        (PAD_H, 0.0),                     # plate seat ledge (glue pad top)
        (PAD_H, z_slot),                  # back of plate slot
        (u_tip - CHAMFER_TIP, z_slot),    # inner lip wall
        (u_tip, z_slot - CHAMFER_TIP),    # lead-in chamfer for plate entry
        (u_tip, z_back),                  # inner-tip rear corner
        (CHAMFER_OUT, z_back),            # outer heel chamfer
        (0.0, z_back + CHAMFER_OUT),
    ]


def build_j_hook_mounted(edge: str, pos: float):
    """Build universal J-hook mounted on any frame edge ('bottom', 'top', 'left', 'right')."""
    prof = _j_hook_local_profile()
    hw = 0.5 * HOOK_WIDTH
    if edge == "bottom":
        # u points +Y starting at PLATE_BOT_Y - SEAT_GAP - PAD_H (-81.8 mm)
        plane = Plane(
            origin=(pos - hw, PLATE_BOT_Y - SEAT_GAP - PAD_H, 0.0),
            x_dir=(0, 1, 0),
            z_dir=(1, 0, 0),
        )
    elif edge == "top":
        # u points -Y starting at PLATE_TOP_Y + SEAT_GAP + PAD_H (+81.8 mm — flush with outer top!)
        plane = Plane(
            origin=(pos + hw, PLATE_TOP_Y + SEAT_GAP + PAD_H, 0.0),
            x_dir=(0, -1, 0),
            z_dir=(-1, 0, 0),
        )
    elif edge == "left":
        # u points +X starting at -PLATE_HW - SEAT_GAP - PAD_H (-158.0 mm, 1.0 mm inside -159.0)
        plane = Plane(
            origin=(-PLATE_HW - SEAT_GAP - PAD_H, pos + hw, 0.0),
            x_dir=(1, 0, 0),
            z_dir=(0, -1, 0),
        )
    elif edge == "right":
        # u points -X starting at +PLATE_HW + SEAT_GAP + PAD_H (+158.0 mm, 1.0 mm inside +159.0)
        plane = Plane(
            origin=(PLATE_HW + SEAT_GAP + PAD_H, pos - hw, 0.0),
            x_dir=(-1, 0, 0),
            z_dir=(0, 1, 0),
        )
    else:
        raise ValueError(f"Unknown edge: {edge}")

    with BuildPart() as p:
        with BuildSketch(plane):
            Polygon(*prof)
        extrude(amount=HOOK_WIDTH)
    return p.part


def build_j_hook_printable():
    """Build single universal J-hook lying FLAT on its trunk-lid back face (22.0 x 12.0 x 3.3 mm,
    Z = 0 flat on bed, glue pad step facing UP): ZERO overhangs, ZERO supports, ZERO brim needed!
    """
    prof = _j_hook_local_profile()
    z_back = -(SLOT_DEPTH + LIP_THICK)  # -3.3 mm = flat outer back face -> maps to Z = 0
    us = [p[0] for p in prof]
    cu = 0.5 * (min(us) + max(us))
    # Note: Plane(x_dir=(1,0,0), z_dir=(0,1,0)) has local y = (0,0,-1), so negate to put back face at Z=0 -> +3.30!
    pts_xz = [(p[0] - cu, -(p[1] - z_back)) for p in prof]
    plane = Plane(origin=(0.0, -0.5 * HOOK_WIDTH, 0.0), x_dir=(1, 0, 0), z_dir=(0, 1, 0))
    with BuildPart() as p:
        with BuildSketch(plane):
            Polygon(*pts_xz)
        extrude(amount=HOOK_WIDTH)
    return p.part


# ---------------------------------------------------------------------------
# STL helpers
# ---------------------------------------------------------------------------

def _read_binary_stl(path):
    with open(path, "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        data = np.frombuffer(f.read(n * 50), dtype=[("n", "3f4"), ("v", "9f4"), ("a", "u2")])
    return data["n"].copy(), data["v"].reshape(-1, 3, 3).copy()


def _write_binary_stl(path, normals, verts, header_text="Combined assembly"):
    hdr = header_text.encode("ascii")[:80].ljust(80, b"\x00")
    n = len(verts)
    out = np.empty(n, dtype=[("n", "3f4"), ("v", "9f4"), ("a", "u2")])
    out["n"] = normals
    out["v"] = verts.reshape(n, 9)
    out["a"] = 0
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(struct.pack("<I", n))
        f.write(out.tobytes())


def _validate_stl(path, label):
    normals, v = _read_binary_stl(path)
    vert_map = {}
    edge_counts = Counter()

    def vid(p):
        key = (round(float(p[0]), 4), round(float(p[1]), 4), round(float(p[2]), 4))
        if key not in vert_map:
            vert_map[key] = len(vert_map)
        return vert_map[key]

    for tri in v:
        a, b, c = vid(tri[0]), vid(tri[1]), vid(tri[2])
        for e0, e1 in ((a, b), (b, c), (c, a)):
            edge_counts[(min(e0, e1), max(e0, e1))] += 1

    boundary = sum(1 for c in edge_counts.values() if c == 1)
    non_manifold = sum(1 for c in edge_counts.values() if c > 2)
    e1 = v[:, 1] - v[:, 0]
    e2 = v[:, 2] - v[:, 0]
    cross = np.cross(e1, e2)
    lens = np.linalg.norm(cross, axis=1)
    valid = lens > 1e-10
    wn = np.zeros_like(cross)
    wn[valid] = cross[valid] / lens[valid, None]
    bad_norm = int(((normals[valid] * wn[valid]).sum(axis=1) < 0.99).sum())
    vol_cm3 = float((np.einsum("ij,ij->i", v[:, 0], np.cross(v[:, 1], v[:, 2])) / 6.0).sum() / 1000.0)
    mn = v.reshape(-1, 3).min(axis=0)
    mx = v.reshape(-1, 3).max(axis=0)
    print(
        f"{label}: tris={len(v)}, vol={vol_cm3:.2f} cm^3, "
        f"bbox=({mx[0]-mn[0]:.1f} x {mx[1]-mn[1]:.1f} x {mx[2]-mn[2]:.1f}) mm, "
        f"Z=[{mn[2]:.2f}, {mx[2]:.2f}], boundary={boundary}, non_manifold={non_manifold}, bad_norm={bad_norm}"
    )
    return normals, v


# ---------------------------------------------------------------------------
# Multi-view Z-buffered Preview PNG (Rear, Front, Oblique Rear Close-up, Side Section)
# ---------------------------------------------------------------------------

def _rasterize_panel(img, meshes, vx0, vy0, vw, vh, view_fn, crop_bbox=None, light_dir=(0.38, -0.45, 0.81), depth_boost=False):
    zbuf = np.full((vh, vw), -1e18, dtype=np.float64)
    if crop_bbox is None:
        all_q = []
        for verts, _ in meshes:
            pts = verts.reshape(-1, 3)
            all_q.append(view_fn(pts))
        cat = np.vstack(all_q)
        minx_b, maxx_b = float(cat[:, 0].min()), float(cat[:, 0].max())
        miny_b, maxy_b = float(cat[:, 1].min()), float(cat[:, 1].max())
    else:
        minx_b, maxx_b, miny_b, maxy_b = crop_bbox

    cx = 0.5 * (minx_b + maxx_b)
    cy = 0.5 * (miny_b + maxy_b)
    scale = min(0.90 * vw / max(maxx_b - minx_b, 1.0), 0.86 * vh / max(maxy_b - miny_b, 1.0))
    ox, oy = vw * 0.5, vh * 0.5

    light = np.array(light_dir, dtype=np.float64)
    light /= np.linalg.norm(light)

    for verts, base_col in meshes:
        raw_z = verts[:, :, 2].mean(axis=1)
        pts = view_fn(verts.reshape(-1, 3)).reshape(-1, 3, 3)
        q1, q2, q3 = pts[:, 0], pts[:, 1], pts[:, 2]
        n = np.cross(q2 - q1, q3 - q1)
        nl = np.linalg.norm(n, axis=1)
        keep = nl > 1e-12
        q1, q2, q3, n, nl, rz = q1[keep], q2[keep], q3[keep], n[keep], nl[keep], raw_z[keep]
        n = n / nl[:, None]
        # Flip normals to face camera (+Z)
        flip = n[:, 2] < 0
        n[flip] = -n[flip]
        ndotl = np.clip((n * light).sum(axis=1), 0.0, 1.0)
        shade = 0.36 + 0.64 * ndotl
        if depth_boost:
            shade *= np.minimum(1.22, 0.66 + 0.075 * rz)

        sx1 = ox + (q1[:, 0] - cx) * scale
        sy1 = oy - (q1[:, 1] - cy) * scale
        sx2 = ox + (q2[:, 0] - cx) * scale
        sy2 = oy - (q2[:, 1] - cy) * scale
        sx3 = ox + (q3[:, 0] - cx) * scale
        sy3 = oy - (q3[:, 1] - cy) * scale

        for i in range(len(q1)):
            den = (sy2[i] - sy3[i]) * (sx1[i] - sx3[i]) + (sx3[i] - sx2[i]) * (sy1[i] - sy3[i])
            if abs(den) < 1e-9:
                continue
            minx = max(0, int(math.floor(min(sx1[i], sx2[i], sx3[i]))))
            maxx = min(vw - 1, int(math.ceil(max(sx1[i], sx2[i], sx3[i]))))
            miny = max(0, int(math.floor(min(sy1[i], sy2[i], sy3[i]))))
            maxy = min(vh - 1, int(math.ceil(max(sy1[i], sy2[i], sy3[i]))))
            if minx > maxx or miny > maxy:
                continue
            col = (
                min(255, int(base_col[0] * shade[i])),
                min(255, int(base_col[1] * shade[i])),
                min(255, int(base_col[2] * shade[i])),
            )
            pxs = np.arange(minx, maxx + 1, dtype=np.float64)[None, :]
            pys = np.arange(miny, maxy + 1, dtype=np.float64)[:, None]
            w1 = ((sy2[i] - sy3[i]) * (pxs - sx3[i]) + (sx3[i] - sx2[i]) * (pys - sy3[i])) / den
            w2 = ((sy3[i] - sy1[i]) * (pxs - sx3[i]) + (sx1[i] - sx3[i]) * (pys - sy3[i])) / den
            w3 = 1.0 - w1 - w2
            hit = (w1 >= -1e-4) & (w2 >= -1e-4) & (w3 >= -1e-4)
            if not hit.any():
                continue
            pz = w1 * q1[i, 2] + w2 * q2[i, 2] + w3 * q3[i, 2]
            sub_z = zbuf[miny:maxy + 1, minx:maxx + 1]
            upd = hit & (pz > sub_z)
            if upd.any():
                sub_z[upd] = pz[upd]
                sub_img = img[vy0 + miny:vy0 + maxy + 1, vx0 + minx:vx0 + maxx + 1]
                sub_img[upd] = col


def _draw_side_section(img, vx0, vy0, vw, vh):
    """Draw exact true-scale side cross-section of universal J-hook on the NARROWEST (top) rim."""
    pil = Image.fromarray(img[vy0:vy0 + vh, vx0:vx0 + vw])
    d = ImageDraw.Draw(pil)

    # Show top rim cross-section (tightest fit: 5.6 mm rim outside plate edge)
    # Horizontal = Z (mm, trunk on left, front on right); Vertical = u (0 at heel, +up toward plate)
    z_min, z_max = -5.5, 4.5
    u_min, u_max = -2.0, 18.0
    scale = min(0.84 * vw / (z_max - z_min), 0.78 * vh / (u_max - u_min))
    zc = 0.5 * (z_min + z_max)
    uc = 0.5 * (u_min + u_max)
    ox, oy = vw * 0.5, vh * 0.53

    def pt(u, z):
        return (ox + (z - zc) * scale, oy - (u - uc) * scale)

    # Trunk lid background reference line at Z = -(SLOT_DEPTH + LIP_THICK)
    z_back = -(SLOT_DEPTH + LIP_THICK)
    tx0, ty0 = pt(u_min + 0.5, z_back)
    tx1, ty1 = pt(u_max - 0.5, z_back)
    d.line([(tx0, ty0), (tx1, ty1)], fill=(90, 96, 104), width=3)
    d.text((tx0 - 96, ty1 + 4), "Trunk lid", fill=(70, 76, 84))

    # Top rim cross-section (5.6 mm outside plate + 2.9 mm overlap = 8.5 mm total height)
    r_tl = pt(8.5, 0.0)
    r_br = pt(0.0, Z_BASE)
    d.rectangle([r_tl[0], r_tl[1], r_br[0], r_br[1]], fill=(148, 155, 165), outline=(70, 76, 84), width=2)
    d.text((r_tl[0] + 6, r_tl[1] + 18), "Top rim\n(5.6 mm\noutside\nplate;\nsides/bot\n= 6.6 mm)", fill=(35, 40, 48))

    # Mock CA license plate (u = 5.6 .. 17.5, Z = -1.2 .. 0.0)
    p_tl = pt(17.5, -1.2)
    p_br = pt(5.6, 0.0)
    d.rectangle([p_tl[0], p_tl[1], p_br[0], p_br[1]], fill=(118, 178, 224), outline=(42, 92, 140), width=2)
    d.text((p_tl[0] + 24, p_tl[1] + 10), "<- Plate (1.2 mm)", fill=(20, 52, 92))

    # Universal glue-on rear J-hook (orange)
    prof = _j_hook_local_profile()
    d.polygon([pt(u, z) for u, z in prof], fill=(235, 148, 66), outline=(145, 74, 18))

    # Glue seam highlight (u = 0 .. 5.3, Z = 0.0)
    g0 = pt(0.0, 0.0)
    g1 = pt(PAD_H, 0.0)
    d.line([g0, g1], fill=(210, 40, 40), width=4)
    d.text((g0[0] + 64, 0.5 * (g0[1] + g1[1]) + 18), "<- Glue pad (5.3 mm)", fill=(185, 32, 32))

    # Dimension callouts
    h_bot = pt(0.0, z_back)
    h_top = pt(PAD_H + OVERLAP_H, z_back)
    d.text((h_top[0] - 102, 0.5 * (h_top[1] + h_bot[1]) - 18), f"Rear lip\n{LIP_THICK:.1f} mm\n(6.7 mm\noverlap)", fill=(140, 70, 15))
    tip_pt = pt(PAD_H + OVERLAP_H, -SLOT_DEPTH)
    d.line([(tip_pt[0] - 2, tip_pt[1]), (tip_pt[0] + 58, tip_pt[1] - 18)], fill=(30, 80, 130), width=2)
    d.text((tip_pt[0] + 62, tip_pt[1] - 26), f"{SLOT_DEPTH:.2f} mm slot\n+ {CHAMFER_TIP:.1f} mm chamfer", fill=(30, 80, 130))
    d.text((14, 10), "UNIVERSAL HOOK ON NARROWEST RIM (TOP, true scale)", fill=(35, 42, 52))

    img[vy0:vy0 + vh, vx0:vx0 + vw] = np.array(pil)


def main():
    out_dir = os.path.dirname(os.path.abspath(__file__))
    left_stl = os.path.join(out_dir, "camry_2025_ca_pokemon_frame_left.stl")
    right_stl = os.path.join(out_dir, "camry_2025_ca_pokemon_frame_right.stl")
    hook_stl = os.path.join(out_dir, "camry_2025_rear_j_hook.stl")
    asm_stl = os.path.join(out_dir, "camry_2025_ca_pokemon_frame_with_hooks_assembly.stl")
    preview_png = os.path.join(out_dir, "camry_2025_rear_j_hooks_preview.png")

    # 1. Export standalone printable J-hook (lying on its side, Z = 0 flat on bed)
    hook_print = build_j_hook_printable()
    export_stl(hook_print, hook_stl, tolerance=0.02, angular_tolerance=0.1)

    # 2. Export demo mounted universal J-hooks on ALL 4 sides, read STL & concatenate with L+R
    hook_norms_list, hook_verts_list = [], []
    tmp_hook = os.path.join(out_dir, "_tmp_hook_mounted.stl")
    for edge, pos in DEMO_PLACEMENTS:
        hm = build_j_hook_mounted(edge, pos)
        export_stl(hm, tmp_hook, tolerance=0.02, angular_tolerance=0.1)
        hn, hv = _read_binary_stl(tmp_hook)
        hook_norms_list.append(hn)
        hook_verts_list.append(hv)
    os.remove(tmp_hook)

    ln, lv = _read_binary_stl(left_stl)
    rn, rv = _read_binary_stl(right_stl)

    all_n = np.vstack([ln, rn] + hook_norms_list)
    all_v = np.vstack([lv, rv] + hook_verts_list)
    _write_binary_stl(asm_stl, all_n, all_v, "Camry 2025 Pokemon frame + 6 universal J-hooks (PREVIEW)")

    _validate_stl(hook_stl, "Universal J-hook (x1)")
    _validate_stl(asm_stl, "Assembly preview (L+R+6 universal hooks)")

    # 3. Render multi-view PNG
    W, H = 1280, 820
    img = np.full((H, W, 3), (244, 246, 249), dtype=np.uint8)

    col_left = (150, 156, 164)
    col_right = (138, 144, 152)
    col_hook = (232, 138, 54)

    meshes = [(lv, col_left), (rv, col_right)] + [(hv, col_hook) for hv in hook_verts_list]

    def rear_view(p):
        # Looking at the back (-Z facing camera): flip X & Z so left/right match looking from behind
        return np.column_stack([-p[:, 0], p[:, 1], -p[:, 2]])

    def front_view(p):
        return p

    def rear_oblique_center(p):
        x, y, z = -p[:, 0], p[:, 1], -p[:, 2]
        # Tilt downward from above (-0.68) to look straight INTO the 1.5 mm plate slot!
        ax = -0.68
        yr = y * math.cos(ax) - z * math.sin(ax)
        zr = y * math.sin(ax) + z * math.cos(ax)
        ay = 0.42
        xr = x * math.cos(ay) + zr * math.sin(ay)
        zr2 = -x * math.sin(ay) + zr * math.cos(ay)
        return np.column_stack([xr, yr, zr2])

    # Top-left: full rear view
    _rasterize_panel(img, meshes, 0, 0, 640, 410, rear_view)
    # Top-right: full front view (shows hooks are 100% hidden behind bottom rail)
    _rasterize_panel(img, meshes, 640, 0, 640, 410, front_view, depth_boost=True)
    # Bottom-left: zoomed rear oblique view looking DOWN into center J-hook's 1.5 mm slot
    focus_pts = rear_oblique_center(np.array([
        [-22.0, -84.0, -3.5], [22.0, -84.0, -3.5],
        [-22.0, -66.0,  3.5], [22.0, -66.0,  3.5],
    ]))
    _rasterize_panel(
        img, meshes, 0, 410, 640, 410, rear_oblique_center,
        crop_bbox=(
            float(focus_pts[:, 0].min()) - 4.0,
            float(focus_pts[:, 0].max()) + 4.0,
            float(focus_pts[:, 1].min()) - 3.0,
            float(focus_pts[:, 1].max()) + 3.0,
        ),
    )
    # Bottom-right: true-scale side cross-section with mock plate
    _draw_side_section(img, 640, 410, 640, 410)

    # Panel dividers + labels
    img[410, :] = (204, 210, 218)
    img[:, 640] = (204, 210, 218)
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    d.text((14, 10), "REAR VIEW (same universal hook shown on all 4 sides)", fill=(35, 42, 52))
    d.text((654, 10), "FRONT VIEW (hooks hidden behind perimeter rim)", fill=(35, 42, 52))
    d.text((14, 420), "REAR 3D CLOSE-UP: CENTER J-HOOK & DOVETAIL SEAM", fill=(35, 42, 52))
    pil.save(preview_png)
    print(f"Saved preview PNG: {preview_png}")


if __name__ == "__main__":
    main()
