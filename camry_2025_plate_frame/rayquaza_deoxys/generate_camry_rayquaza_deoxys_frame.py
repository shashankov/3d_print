"""Separate copy of the 2025 Toyota Camry CA license plate frame WITH ORAS Delta Episode
Mega Rayquaza (top-left ┌) and Deoxys Normal Form (top-right ┐) built directly onto
the outer top/side corners.

Strict legality & fit constraints:
  - Leaves the entire plate opening (|X| <= 149.5 mm, Y <= 73.3 mm) 100% unobstructed:
    ZERO intrusion onto SEP, CA 2027, California, or 751ACK1 (CVC 5201).
  - Leaves top-center (|X| <= 52 mm) clear for the 2025 Camry rearview backup camera.
  - Stays Y <= +96.0 mm (~5-6 mm clear under the ~20 mm Camry trunk lid overhang lip).
  - Fits Bambu Lab A1 mini (180 x 180 x 180 mm) per half:
      * Left half (with 8 mm male dovetail): X = [-170.5, +8.0] (178.5 mm), Y = [-82.9, +96.0] (178.9 mm)
      * Right half: X = [0.0, +178.0] (178.0 mm), Y = [-82.8, +96.0] (178.8 mm)
  - 100% support-free, flat at Z = 0.
  - Also outputs combined Left+3-hooks plate STL and preview-only assembly STL.
"""

from __future__ import annotations

import math
import os
import sys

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

HERE = os.path.dirname(os.path.abspath(__file__))
PARENT = os.path.dirname(HERE)
if PARENT not in sys.path:
    sys.path.insert(0, PARENT)

import generate_camry_pokemon_plate_frame as base
import make_combined_plate as combiner


def _extract_corner_relief(
    img_path: str,
    box_x0: float,
    box_x1: float,
    box_y0: float,
    box_y1: float,
    rotate_deg: float = 0.0,
    min_island_mm2: float = 12.0,
    min_detail_mm2: float = 0.45,
    keep_open_holes: bool = False,
):
    """Extract outer silhouette(s) + inner line-art from a white-background flat vector image
    fitted directly into [box_x0..box_x1, box_y0..box_y1] in frame mm coordinates.
    """
    im = Image.open(img_path).convert("RGBA")
    if abs(rotate_deg) > 0.1:
        # Rotate on solid white background so corners stay white
        bg_rot = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg_rot.alpha_composite(im)
        im = bg_rot.rotate(rotate_deg, resample=Image.Resampling.BICUBIC, expand=True, fillcolor=(255, 255, 255, 255))

    arr = np.array(im)
    fg_mask = ~((arr[:, :, 0] > 238) & (arr[:, :, 1] > 238) & (arr[:, :, 2] > 238))
    ys, xs = np.where(fg_mask)
    crop = im.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1))

    # Resize to target box at 4.0 px/mm
    px_per_mm = 4.0
    bw_mm = box_x1 - box_x0
    bh_mm = box_y1 - box_y0
    nw = max(40, int(round(bw_mm * px_per_mm)))
    nh = max(40, int(round(bh_mm * px_per_mm)))
    pad = 12
    crop_r = crop.resize((nw, nh), Image.Resampling.LANCZOS)
    canvas = np.full((nh + 2 * pad, nw + 2 * pad, 4), 255, dtype=np.uint8)
    canvas[pad:pad + nh, pad:pad + nw] = np.array(crop_r)

    op = ~((canvas[:, :, 0] > 232) & (canvas[:, :, 1] > 232) & (canvas[:, :, 2] > 232))
    # Gently thicken ultra-thin tips; optionally keep crisp open silhouettes (e.g. Rayquaza horns/jaws/tendrils)
    op_dil = np.array(Image.fromarray((op * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))) > 128
    op_clean = op_dil if keep_open_holes else base._fill_holes(op_dil)

    # Outer contour(s)
    op_blur = np.array(
        Image.fromarray((op_clean * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=0.85))
    ) / 255.0
    outer_loops_px = base._marching_squares_loops(op_blur, 0.501)

    # Clean bold interior line-art (dark ink lines relative to local luminance)
    rgb = canvas[:, :, :3].astype(np.float32)
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    lum_filled = np.where(op, lum, 220.0)
    lum_blur = np.array(
        Image.fromarray(np.clip(lum_filled, 0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=5.0))
    ).astype(np.float32)
    op_eroded = np.array(
        Image.fromarray((op * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(3))
    ) > 128
    raw_lines = op_eroded & ((lum < lum_blur - 20.0) | (lum < 70.0))
    lines_dil = np.array(
        Image.fromarray((raw_lines * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3))
    ) > 128
    lines_dil &= op_eroded
    lines_blur = np.array(
        Image.fromarray((lines_dil * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(radius=0.7))
    ) / 255.0
    detail_loops_px = base._marching_squares_loops(lines_blur, 0.501)

    def to_mm(loop_px, dp_tol, min_area):
        pts = [(box_x0 + (p[0] - pad) / px_per_mm, box_y1 - (p[1] - pad) / px_per_mm) for p in loop_px]
        simp = base._douglas_peucker(pts + [pts[0]], dp_tol)[:-1]
        if len(simp) < 3 or abs(base._poly_signed_area(simp)) < min_area:
            return None
        if base._poly_signed_area(simp) < 0:
            simp = list(reversed(simp))
        return simp

    outer_polys = []
    outer_holes = []
    for lp in outer_loops_px:
        area_px = base._poly_signed_area(lp)
        if area_px >= 0:
            pm = to_mm(lp, 0.20, min_island_mm2)
            if pm is not None:
                outer_polys.append(pm)
        elif keep_open_holes:
            pm = to_mm(lp, 0.20, 2.0)
            if pm is not None:
                outer_holes.append(pm)

    details_cut = []
    details_keep = []
    for lp in detail_loops_px:
        area_px = base._poly_signed_area(lp)
        pm = to_mm(lp, 0.14, min_detail_mm2)
        if pm is not None:
            if area_px >= 0:
                details_cut.append(pm)
            else:
                details_keep.append(pm)

    return outer_polys, outer_holes, details_cut, details_keep


def _build_clipped_legendary_solid(
    img_path: str,
    box_x0: float,
    box_x1: float,
    box_y0: float,
    box_y1: float,
    rotate_deg: float,
    z_height: float,
    engrave_d: float,
    open_hw: float,
    open_top_y: float,
    bed_min_x: float,
    bed_max_x: float,
    bed_max_y: float,
    cam_clear_hw: float,
    keep_open_holes: bool = False,
):
    """Build 3D relief solid strictly outside the plate opening (CVC 5201 legal!),
    outside the center backup camera zone, and inside A1 mini bed / trunk overhang limits.
    """
    outers, outer_holes, d_cut, d_keep = _extract_corner_relief(
        img_path, box_x0, box_x1, box_y0, box_y1,
        rotate_deg=rotate_deg, keep_open_holes=keep_open_holes,
    )
    print(f"  {os.path.basename(img_path)}: {len(outers)} outer loop(s), {len(outer_holes)} hole(s), {len(d_cut)} detail cuts")

    with BuildPart() as lp:
        with BuildSketch():
            for poly in outers:
                Polygon(*poly)
            for hp in outer_holes:
                Polygon(*hp, mode=Mode.SUBTRACT)
        extrude(amount=z_height)
        if d_cut:
            with BuildSketch(Plane.XY.offset(z_height)):
                for dp in d_cut:
                    Polygon(*dp)
                for dp in d_keep:
                    Polygon(*dp, mode=Mode.SUBTRACT)
            extrude(amount=-engrave_d, mode=Mode.SUBTRACT)

    solid = lp.part

    # 1. Subtract plate opening (strict NO-GO zone: |X| < open_hw AND Y < open_top_y)
    with BuildPart() as opening_cutter:
        with Locations((0.0, 0.5 * (open_top_y + (-100.0)), z_height * 0.5)):
            Box(2.0 * open_hw, open_top_y - (-100.0), z_height + 4.0)
    solid = solid - opening_cutter.part

    # 2. Subtract center backup camera exclusion zone (|X| < cam_clear_hw AND Y > 81.8)
    with BuildPart() as cam_cutter:
        with Locations((0.0, 81.8 + 20.0, z_height * 0.5)):
            Box(2.0 * cam_clear_hw, 40.0, z_height + 4.0)
    solid = solid - cam_cutter.part

    # 3. Intersect with safe bed / trunk overhang bounding box
    bw = bed_max_x - bed_min_x
    bh = bed_max_y - (-90.0)
    with BuildPart() as safe_box:
        with Locations((0.5 * (bed_min_x + bed_max_x), 0.5 * (bed_max_y + (-90.0)), z_height * 0.5)):
            Box(bw, bh, z_height + 4.0)
    solid = solid & safe_box.part

    # Keep only solid pieces >= 15 mm^3 (drops tiny disconnected clipped tips!)
    pieces = [s for s in solid.solids() if s.volume >= 15.0]
    if not pieces:
        raise RuntimeError(f"No solid remaining for {img_path}!")
    res = pieces[0]
    for s in pieces[1:]:
        res = res + s
    print(f"    kept {len(pieces)} connected piece(s) >= 15 mm^3, vol={res.volume/1000:.2f} cm^3")
    return res


def build_rayquaza_deoxys_frame(base_sprites_dir: str, leg_sprites_dir: str):
    # First build the EXACT same clean v2 Left & Right frame halves!
    left_half, right_half = base.build_camry_3d_pokemon_frame(base_sprites_dir)

    open_hw = 149.5
    open_top_y = 73.3
    z_leg = 4.6        # bold 1.8 mm proud of the 2.8 mm outer frame rim (zero overhangs!)
    engrave_leg = 1.6  # deeper crisp carved armor/scale/DNA line-art

    # Left: Mega Rayquaza (with golden tendrils) wrapping top-left corner + left rim
    # Tilted slightly +11 deg with open cutouts kept so horns/jaws/tendrils pop crisply!
    ray_solid = _build_clipped_legendary_solid(
        img_path=os.path.join(leg_sprites_dir, "mega_rayquaza_l_corner.png"),
        box_x0=-170.5, box_x1=-52.5,
        box_y0=24.0,   box_y1=96.0,
        rotate_deg=11.0,
        z_height=z_leg,
        engrave_d=engrave_leg,
        open_hw=open_hw,
        open_top_y=open_top_y,
        bed_min_x=-170.5, bed_max_x=-52.0,
        bed_max_y=96.0,
        cam_clear_hw=52.0,
        keep_open_holes=True,
    )

    # Right: Deoxys (Normal Form, Delta Episode) wrapping top-right corner + right rim
    deo_solid = _build_clipped_legendary_solid(
        img_path=os.path.join(leg_sprites_dir, "deoxys_l_corner.jpg"),
        box_x0=56.0,  box_x1=178.0,
        box_y0=16.0,  box_y1=96.0,
        rotate_deg=0.0,
        z_height=z_leg,
        engrave_d=engrave_leg,
        open_hw=open_hw,
        open_top_y=open_top_y,
        bed_min_x=52.0, bed_max_x=178.0,
        bed_max_y=96.0,
        cam_clear_hw=52.0,
        keep_open_holes=False,
    )

    # Fuse onto Left/Right halves and drop any disconnected scraps (keep single solid body each!)
    left_fused = left_half + ray_solid
    right_fused = right_half + deo_solid

    left_solids = sorted(left_fused.solids(), key=lambda s: s.volume, reverse=True)
    right_solids = sorted(right_fused.solids(), key=lambda s: s.volume, reverse=True)
    print(f"Left solids after union: {len(left_solids)} (dropped {len(left_solids)-1} floating scraps)")
    print(f"Right solids after union: {len(right_solids)} (dropped {len(right_solids)-1} floating scraps)")

    return left_solids[0], right_solids[0]


def _render_variant_preview(left_tris, right_tris, out_path):
    from PIL import ImageDraw
    width, height = 1320, 860
    bg = (244, 246, 249)
    img = np.full((height, width, 3), bg, dtype=np.uint8)

    def draw_panel(tris_colored, vx0, vy0, vw, vh, view_fn, crop_bbox=None, draw_overlays=False):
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
        scale = min(0.92 * vw / max(maxx_b - minx_b, 1.0), 0.88 * vh / max(maxy_b - miny_b, 1.0))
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
                avg_z = (p1[2] + p2[2] + p3[2]) / 3.0
                shade = (0.34 + 0.66 * ndotl) * min(1.22, 0.66 + 0.075 * avg_z)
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
                den = (s2[1] - s3[1]) * (s1[0] - s3[0]) + (s3[0] - s2[0]) * (s1[1] - s3[1])
                if abs(den) < 1e-9:
                    continue
                for py in range(miny, maxy + 1):
                    for px in range(minx, maxx + 1):
                        w1 = ((s2[1] - s3[1]) * (px - s3[0]) + (s3[0] - s2[0]) * (py - s3[1])) / den
                        w2 = ((s3[1] - s1[1]) * (px - s3[0]) + (s1[0] - s3[0]) * (py - s3[1])) / den
                        w3 = 1.0 - w1 - w2
                        if w1 >= -1e-4 and w2 >= -1e-4 and w3 >= -1e-4:
                            pz = w1 * s1[2] + w2 * s2[2] + w3 * s3[2]
                            if pz > zbuf[py, px]:
                                zbuf[py, px] = pz
                                img[vy0 + py, vx0 + px] = col

        if draw_overlays:
            pil = Image.fromarray(img[vy0:vy0 + vh, vx0:vx0 + vw])
            d = ImageDraw.Draw(pil)
            def to_s(x, y): return (ox + (x - cx) * scale, oy - (y - cy) * scale)
            # SEP sticker (left), CA 2027 sticker (right), backup camera zone (top center)
            d.rectangle([to_s(-145, 70), to_s(-98, 42)], outline=(0, 90, 220), width=2)
            d.text(to_s(-134, 61), "SEP", fill=(0, 90, 220))
            d.rectangle([to_s(98, 70), to_s(145, 42)], outline=(0, 165, 145), width=2)
            d.text(to_s(107, 61), "2027", fill=(0, 145, 130))
            d.rectangle([to_s(-45, 99), to_s(45, 82)], outline=(210, 45, 45), width=2)
            d.text(to_s(-22, 95), "CAM", fill=(210, 45, 45))
            d.line([to_s(-176, 96.0), to_s(176, 96.0)], fill=(225, 120, 0), width=2)
            img[vy0:vy0 + vh, vx0:vx0 + vw] = np.array(pil)

    def front_view(p): return (p[0], p[1], p[2])
    def rear_view(p): return (-p[0], p[1], -p[2])

    col_l = (146, 154, 162)
    col_r = (138, 146, 154)

    # Top full width: front view with sticker & camera clearance overlays
    draw_panel([(left_tris, col_l), (right_tris, col_r)], 0, 0, width, 470, front_view, draw_overlays=True)
    # Bottom-left: Mega Rayquaza zoomed close-up
    draw_panel([(left_tris, col_l)], 0, 470, 660, 390, front_view, crop_bbox=(-174.0, -48.0, 20.0, 99.0))
    # Bottom-right: Deoxys zoomed close-up
    draw_panel([(right_tris, col_r)], 660, 470, 660, 390, front_view, crop_bbox=(48.0, 181.0, 14.0, 99.0))

    img[470, :] = (204, 210, 218)
    img[470:, 660] = (204, 210, 218)
    pil = Image.fromarray(img)
    d = ImageDraw.Draw(pil)
    d.text((14, 10), "FULL FRONT VIEW — DELTA EPISODE EDITION (SEP / 2027 / CAM / Trunk lip overlays)", fill=(35, 42, 52))
    d.text((14, 480), "CLOSE-UP: MEGA RAYQUAZA (TOP-LEFT CORNER)", fill=(35, 42, 52))
    d.text((674, 480), "CLOSE-UP: DEOXYS (TOP-RIGHT CORNER)", fill=(35, 42, 52))
    pil.save(out_path)


def main():
    base_sprites_dir = os.path.join(PARENT, "sprites")
    leg_sprites_dir = os.path.join(HERE, "sprites")
    print("Building Delta Episode Rayquaza + Deoxys Camry frame...")
    left_half, right_half = build_rayquaza_deoxys_frame(base_sprites_dir, leg_sprites_dir)

    left_stl = os.path.join(HERE, "camry_2025_rayquaza_deoxys_left.stl")
    right_stl = os.path.join(HERE, "camry_2025_rayquaza_deoxys_right.stl")
    left_plate_stl = os.path.join(HERE, "camry_2025_rayquaza_deoxys_left_with_6hooks_plate.stl")
    asm_stl = os.path.join(HERE, "camry_2025_rayquaza_deoxys_assembly_preview.stl")
    preview_png = os.path.join(HERE, "camry_2025_rayquaza_deoxys_preview.png")

    export_stl(left_half, left_stl, tolerance=0.03, angular_tolerance=0.15)
    export_stl(right_half, right_stl, tolerance=0.03, angular_tolerance=0.15)

    # Create combined Left + 6 universal J-hooks print plate STL (3x2 grid in window)
    hook_stl = os.path.join(PARENT, "camry_2025_rear_j_hook.stl")
    combiner.combine_left_and_hooks(left_stl, hook_stl, left_plate_stl)

    # Create preview-only assembly STL (Left + Right + 3 mounted bottom hooks)
    import generate_rear_j_hooks as hooks
    ln, lv = combiner._read_stl(left_stl)
    rn, rv = combiner._read_stl(right_stl)
    tmp = os.path.join(HERE, "_tmp_h.stl")
    hn_list, hv_list = [], []
    for xc in (-118.0, 0.0, 118.0):
        export_stl(hooks.build_j_hook_mounted("bottom", xc), tmp, tolerance=0.02, angular_tolerance=0.1)
        hn, hv = combiner._read_stl(tmp)
        hn_list.append(hn)
        hv_list.append(hv)
    os.remove(tmp)
    combiner._write_stl(
        asm_stl,
        np.vstack([ln, rn] + hn_list),
        np.vstack([lv, rv] + hv_list),
        "Delta Episode frame + 3 rear hooks (PREVIEW ONLY)",
    )

    left_tris = base._read_binary_stl(left_stl)
    right_tris = base._read_binary_stl(right_stl)
    _render_variant_preview(left_tris, right_tris, preview_png)

    for label, tris in (("Left (Rayquaza)", left_tris), ("Right (Deoxys)", right_tris)):
        m = base._validate_mesh(tris)
        print(
            f"{label}: Triangles={m['triangles']}, Vertices={m['vertices']}, "
            f"Volume_cm3={m['volume_cm3']:.2f}, "
            f"BBox_mm=({m['bbox_mm'][0]:.1f} x {m['bbox_mm'][1]:.1f} x {m['bbox_mm'][2]:.1f}), "
            f"BoundaryEdges={m['boundary_edges']}, NonManifoldEdges={m['non_manifold_edges']}"
        )


if __name__ == "__main__":
    main()
