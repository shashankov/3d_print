#!/usr/bin/env python3
"""Slim variant generator for the Sony WH-1000XM4 recessed under-desk headphone holder.

Reuses the exact same thumbscrew (0.75"–1.0"+), captive hex nut, and Ø30 mm
non-rotating swivel pressure pad from generate_xm4_holder.py.

Only the overbuilt rear hook section is slimmed:
  - Lower jaw screw/nut zone (X=0..44): unchanged 17 mm × 40 mm (full strength!)
  - Rear lower jaw (X=44..104): tapers 17 mm -> 9.5 mm thick
  - Vertical hook spine: 13 mm -> 8.5 mm thick (even wider ~52 mm cradle!)
  - Headband saddle floor: 10 mm -> 7.0 mm thick (arched R=80 mm)
  - Hook width (Y): smoothly tapers 40 mm -> 26 mm past the nut pocket (still flat at Y=0!)
  - Cable J-hook: sleeker 5.0 mm walls (12 × 14 mm slot, 8.5 mm entry gap)

Exports alongside the original (non-destructive):
  - xm4_clamp_body_slim.stl
  - xm4_headphone_holder_slim_plate.stl

Run with stdlib Python (.venv\\Scripts\\python.exe).
"""

from __future__ import annotations

import math
import os
import sys
from typing import List, Tuple

DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, DIR)
import generate_xm4_holder as g  # noqa: E402

SLIM_HOOK_Y = 26.0          # Tapered width for rear jaw/spine/saddle/cable hook
SLIM_JAW_TAIL_THICK = 9.5   # Z = -34.0..-43.5 mm (was 17.0 mm)
SLIM_SPINE_THICK = 8.5      # X = 95.5..104.0 mm (was 13.0 mm)
SLIM_SADDLE_THICK = 7.0     # Z = -121.0..-128.0 mm (was 10.0 mm)

SLIM_SPINE_FRONT_X = g.SPINE_BACK_X - SLIM_SPINE_THICK      # 95.5
SLIM_JAW_TAIL_Z_BOT = g.LOWER_JAW_Z_TOP - SLIM_JAW_TAIL_THICK  # -43.5
SLIM_HOOK_BOT_Z = g.SADDLE_Z_CENTER - SLIM_SADDLE_THICK     # -128.0
SLIM_CABLE_BOT_Z = -148.0                                    # 5 mm floor below -143
SLIM_CABLE_X_TIP = 68.0


def slim_saddle_drop(y_abs: float) -> float:
    """Gentle ergonomic R=80 mm arch centered across SLIM_HOOK_Y (26 mm)."""
    dy = y_abs - (SLIM_HOOK_Y * 0.5)
    dy = max(-SLIM_HOOK_Y * 0.5, min(SLIM_HOOK_Y * 0.5, dy))
    return g.SADDLE_ARCH_R - math.sqrt(g.SADDLE_ARCH_R * g.SADDLE_ARCH_R - dy * dy)


def build_slim_rear_profile_xz(saddle_drop: float) -> List[g.Vec2]:
    sz = g.SADDLE_Z_CENTER - saddle_drop
    lip_z = sz + g.SADDLE_LIP_H  # Smooth 8.0 mm rounded lip
    hb = SLIM_HOOK_BOT_Z - saddle_drop * 0.65

    return g.round_poly_corners([
        # Exact seam on X = 44 (matches bore/pocket block!)
        (g.BOX_SPLIT_X, g.LOWER_JAW_Z_TOP, 0.0, 0),         # (44, -34)
        (g.BOX_SPLIT_X, g.LOWER_JAW_Z_BOT, 0.0, 0),         # (44, -51)

        # Taper smoothly from 17 mm thick at X=44 -> 9.5 mm thick lower jaw tail!
        (56.0, SLIM_JAW_TAIL_Z_BOT, 8.0, 6),                # smooth upward taper ramp
        (SLIM_SPINE_FRONT_X, SLIM_JAW_TAIL_Z_BOT, 9.0, 8),  # (95.5, -43.5) inner heel fillet
        (SLIM_SPINE_FRONT_X, sz, 9.5, 9),                   # (95.5, sz) saddle back fillet

        # Extra-forgiving wide headband cradle (~52 mm!) -> smooth 8 mm lip
        (50.0, sz, 9.0, 9),                                 # front saddle curve
        (41.5, lip_z, 3.5, 7),                              # rounded lip crest top
        (36.8, lip_z - 1.5, 2.8, 6),                        # outer lip nose
        (39.0, hb + 2.5, 6.0, 7),                           # smooth belly underside of lip
        (58.0, hb, 7.0, 6),                                 # under 7 mm saddle floor
        (86.0, hb, 0.0, 0),                                 # root of mini cable J-hook

        # Sleek Mini Cable J-Hook (12 × 15 mm slot, 8.5 mm entry gap, 5 mm walls!)
        (86.0, -143.0, 2.5, 5),                             # rear inner corner
        (74.0, -143.0, 2.5, 5),                             # flat inner floor
        (72.5, -136.5, 2.0, 5),                             # inner upturned lip
        (SLIM_CABLE_X_TIP, -136.5, 2.0, 5),                 # outer tip
        (SLIM_CABLE_X_TIP, SLIM_CABLE_BOT_Z, 4.5, 7),       # outer bottom front
        (99.5, SLIM_CABLE_BOT_Z, 5.0, 7),                   # outer bottom rear
        (99.5, hb, 3.5, 5),                                 # blend back into main spine

        # Slim 8.5 mm vertical spine back up to lower jaw top
        (g.SPINE_BACK_X, hb + 1.5, 6.0, 6),                 # outer heel curve
        (g.SPINE_BACK_X, g.LOWER_JAW_Z_TOP, 4.5, 7),        # rounded rear corner under desk
    ])


def _y_width_taper(x: float, z: float) -> float:
    """Smoothly taper hook width from 40 mm (at X=44 seam) down to 26 mm!
    On the upper jaw tail (Z > -60), smoothly ramp over X = 44..60.
    Everywhere below Z = -60 (spine, cradle, lip, cable hook), use flat 26 mm.
    Zero overhangs when printed flat on Y=0!
    """
    if z <= -60.0:
        return SLIM_HOOK_Y
    if x <= g.BOX_SPLIT_X + 1e-6:
        return g.CLAMP_WIDTH_Y
    if x >= 60.0:
        return SLIM_HOOK_Y
    t = (x - g.BOX_SPLIT_X) / (60.0 - g.BOX_SPLIT_X)
    # Smoothstep for sleek organic side taper
    s = t * t * (3.0 - 2.0 * t)
    return g.CLAMP_WIDTH_Y + (SLIM_HOOK_Y - g.CLAMP_WIDTH_Y) * s


def build_slim_rear_hook() -> List[g.Tri]:
    """Loft slim rear hook with matched vertex counts along Y, then apply the
    exact smooth Y-width taper (40 mm -> 26 mm) keeping Y=0 completely flat!
    """
    n_y = 16
    rings: List[Tuple[float, List[g.Vec2]]] = []
    expected_n = None
    for s in range(n_y + 1):
        frac = s / n_y
        y_nom = g.CLAMP_WIDTH_Y * frac
        # Evaluate crown drop in the 26 mm saddle width domain
        drop = slim_saddle_drop(SLIM_HOOK_Y * frac)
        prof = build_slim_rear_profile_xz(drop)
        if expected_n is None:
            expected_n = len(prof)
        elif len(prof) != expected_n:
            raise RuntimeError(f"Profile count mismatch at s={s}: {len(prof)} != {expected_n}")
        rings.append((y_nom, prof))

    raw_tris = g.loft_xz_profiles_along_y(rings)

    # Apply smooth Y taper keeping Y=0 flat and seam X=44 exact at Y=40!
    def map_pt(p: g.Vec3) -> g.Vec3:
        x, y, z = p
        if y <= 1e-9:
            return (x, 0.0, z)
        w = _y_width_taper(x, z)
        return (x, y * (w / g.CLAMP_WIDTH_Y), z)

    tapered = [(map_pt(a), map_pt(b), map_pt(c)) for a, b, c in raw_tris]
    return g.ensure_outward_winding(tapered)


def build_clamp_body_slim_installed() -> List[g.Tri]:
    tris_a = g.build_lower_jaw_bore_and_pocket()
    tris_b = g.build_front_bridge_and_top_jaw()
    tris_c = build_slim_rear_hook()
    merged = g.merge_at_flat_seams(tris_a, tris_b, tris_c)
    return g.ensure_outward_winding(merged)


def estimate_pla_grams(tris: List[g.Tri]) -> Tuple[float, float, float]:
    """Return (est_lo_g, est_hi_g, solid_g) for 4 walls, 4 shells, 15-20% infill."""
    vol_cm3 = g.signed_volume(tris) / 1000.0
    area = 0.0
    horiz = 0.0
    for t in tris:
        ar, n = g.tri_area_normal(t)
        area += ar
        if abs(n[2]) > 0.7:
            horiz += ar
    sa_cm2 = area / 100.0
    ha_cm2 = horiz / 100.0
    va_cm2 = sa_cm2 - ha_cm2
    skin_v = min(vol_cm3, va_cm2 * 0.168 + ha_cm2 * 0.080)
    skin_lo = min(vol_cm3, skin_v * 0.80)
    skin_hi = min(vol_cm3, skin_v * 0.92)
    rho = 1.24
    lo = (skin_lo + (vol_cm3 - skin_lo) * 0.15) * rho
    hi = (skin_hi + (vol_cm3 - skin_hi) * 0.20) * rho
    return lo, hi, vol_cm3 * rho


def run_slim_stress_check() -> None:
    print("\n--- Slim Variant Stress & Safety Factors (XM4 = 255 g = 2.50 N) ---")
    # Spine bending: 26 mm wide (b) x 8.5 mm thick (h)
    b, h = SLIM_HOOK_Y, SLIM_SPINE_THICK
    s_spine = b * h * h / 6.0  # mm^3
    arm_spine = (SLIM_SPINE_FRONT_X + 0.5 * SLIM_SPINE_THICK) - g.SADDLE_X_CENTER
    # Saddle floor bending (cantilever at back corner): 26 mm wide x 7.0 mm thick
    s_saddle = b * SLIM_SADDLE_THICK ** 2 / 6.0
    arm_saddle = SLIM_SPINE_FRONT_X - g.SADDLE_X_CENTER
    # Rear jaw tail bending (at X=56, 26 mm wide x 9.5 mm thick):
    s_jaw = b * SLIM_JAW_TAIL_THICK ** 2 / 6.0
    arm_jaw = g.SADDLE_X_CENTER - 56.0
    # PLA XY tensile/bending yield ~45 MPa (conservative!)
    pla_yield = 45.0

    for label, force_n in [
        ("XM4 headphones (255 g / 0.56 lb)", 2.5),
        ("Firm bump / tug (2 kg / 4.4 lb)", 19.6),
        ("Heavy yank (5 kg / 11 lb)", 49.1),
        ("Overload test (10 kg / 22 lb)", 98.1),
    ]:
        sig_spine = (force_n * arm_spine) / s_spine
        sig_saddle = (force_n * arm_saddle) / s_saddle
        sig_max = max(sig_spine, sig_saddle)
        sf = pla_yield / sig_max
        print(
            f"  {label:34s}: spine={sig_spine:5.2f} MPa, saddle={sig_saddle:5.2f} MPa "
            f"=> worst SF = {sf:5.1f}x"
        )
    # Deflection estimate under 2.5 N XM4 (E_PLA ~ 3000 MPa)
    e_pla = 3000.0
    i_spine = b * h ** 3 / 12.0
    defl_mm = (2.5 * arm_spine * (77.5 ** 2)) / (2.0 * e_pla * i_spine)
    print(f"  Est. tip deflection under 255 g XM4: ~{defl_mm:.3f} mm (invisible)")
    print(f"  Rear jaw tail (9.5×26 mm) S={s_jaw:.0f} mm3; Spine S={s_spine:.0f} mm3; Saddle S={s_saddle:.0f} mm3")


def main() -> None:
    print("=== Generating SLIM Sony WH-1000XM4 Under-Desk Holder Variant ===")

    slim_inst = build_clamp_body_slim_installed()
    bmin_i, bmax_i = g.bbox(slim_inst)
    print(
        f"Installed slim clamp X=[{bmin_i[0]:.1f},{bmax_i[0]:.1f}], "
        f"Y=[{bmin_i[1]:.1f},{bmax_i[1]:.1f}], Z=[{bmin_i[2]:.1f},{bmax_i[2]:.1f}]"
    )

    slim_rot = [(g.inst_to_print(a), g.inst_to_print(b), g.inst_to_print(c)) for a, b, c in slim_inst]
    cmin, _ = g.bbox(slim_rot)
    slim_print = g.translate_tris(slim_rot, -cmin[0], -cmin[1], -cmin[2])

    # Reuse exact same thumbscrew, hex nut, and Ø30 mm swivel pad!
    screw_raw = g.build_thumbscrew()
    smin, smax = g.bbox(screw_raw)
    screw_print = g.translate_tris(screw_raw, -(smin[0] + smax[0]) * 0.5, -(smin[1] + smax[1]) * 0.5, -smin[2])

    nut_raw = g.build_hex_nut()
    nmin, nmax = g.bbox(nut_raw)
    nut_print = g.translate_tris(nut_raw, -(nmin[0] + nmax[0]) * 0.5, -(nmin[1] + nmax[1]) * 0.5, -nmin[2])

    pad_raw = g.build_pressure_pad()
    pmin, pmax = g.bbox(pad_raw)
    pad_print = g.translate_tris(pad_raw, -(pmin[0] + pmax[0]) * 0.5, -(pmin[1] + pmax[1]) * 0.5, -pmin[2])

    # Combined 4-part slim plate inside 180 × 180 mm bed
    clamp_plate = g.translate_tris(slim_print, 10.0, 13.5, 0.0)
    screw_plate = g.translate_tris(screw_print, 152.0, 34.0, 0.0)
    nut_plate = g.translate_tris(nut_print, 152.0, 86.0, 0.0)
    pad_plate = g.translate_tris(pad_print, 152.0, 136.0, 0.0)
    combined_plate = clamp_plate + screw_plate + nut_plate + pad_plate

    print("\n--- Mesh Verification ---")
    g.verify_mesh("xm4_clamp_body_slim.stl", slim_print, check_bed=True)
    g.verify_mesh("xm4_headphone_holder_slim_plate.stl", combined_plate, check_bed=True)

    # Check exact savings vs original
    orig_inst, _ = g.build_clamp_body_installed()
    orig_rot = [(g.inst_to_print(a), g.inst_to_print(b), g.inst_to_print(c)) for a, b, c in orig_inst]
    omin, _ = g.bbox(orig_rot)
    orig_print = g.translate_tris(orig_rot, -omin[0], -omin[1], -omin[2])

    o_lo, o_hi, o_sol = estimate_pla_grams(orig_print)
    s_lo, s_hi, s_sol = estimate_pla_grams(slim_print)
    t_lo, t_hi, t_sol = estimate_pla_grams(combined_plate)
    o_vol = g.signed_volume(orig_print) / 1000.0
    s_vol = g.signed_volume(slim_print) / 1000.0

    print("\n--- Material Comparison (4 walls, 4 shells, 15-20% Gyroid) ---")
    print(f"  Original clamp body : {o_vol:6.1f} cm3 | ~{o_lo:4.1f}-{o_hi:4.1f} g | solid {o_sol:5.1f} g")
    print(f"  SLIM clamp body     : {s_vol:6.1f} cm3 | ~{s_lo:4.1f}-{s_hi:4.1f} g | solid {s_sol:5.1f} g")
    print(f"  Savings on clamp    : {o_vol-s_vol:6.1f} cm3 ({(1 - s_vol/o_vol)*100:.1f}% smaller!)")
    print(f"  SLIM 4-part plate   : {g.signed_volume(combined_plate)/1000.0:6.1f} cm3 | ~{t_lo:4.1f}-{t_hi:4.1f} g | solid {t_sol:5.1f} g")

    # Export STLs
    g.write_binary_stl(os.path.join(DIR, "xm4_clamp_body_slim.stl"), slim_print, "XM4 Slim Recessed Desk Clamp Body")
    g.write_binary_stl(os.path.join(DIR, "xm4_headphone_holder_slim_plate.stl"), combined_plate, "XM4 Slim Holder 4-Part Plate")

    run_slim_stress_check()
    print("\nExported slim STLs to:", DIR)


if __name__ == "__main__":
    main()
