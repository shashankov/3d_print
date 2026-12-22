# Print Instructions — Recessed Under-Desk Headphone Holder (XM4)

## Part / Goal
4-piece, hardware-free C-clamp headphone holder for the front edge of a FlexiSpot E7 Pro 55"×28" Rubberwood desktop (~23–25.4 mm; fits `0.75"–1.0"+` desks cleanly with a compact screw). Designed with a **`34.0 mm` jaw opening** for a wide non-rotating **`Ø 30 mm` swivel pressure pad** plus **top + bottom 3M grip stickers** (up to `1.5 mm` thick each). Holds Sony WH-1000XM4 headphones (~255 g) **recessed beneath the desk** (`~27.8 mm` behind front edge, earcups un-swiveled) with a forgiving `~48 mm` arched cradle, `~45 mm` toss-in entry slot, and tucked cable J-hook.

## Expected Geometry
- **Combined 4-part plate:** `~159.0 × 159.0 × 43.8 mm`, `~188.4 cm³`, `~30,752` tris, watertight, all 4 parts flat on `Z = 0` (`15–20 mm` gaps, `≥ 10 mm` bed margins inside `180 × 180 mm`).
  - **Clamp Body** (on its side): `110.0 × 159.0 × 40.0 mm`, `~169.1 cm³`, `~5,696` tris. `34.0 mm` jaw gap, `5.0 mm` top jaw, `Ø 16.8 mm` teardrop bore, side-open hex pocket (`26.5 × 9.3 mm`, `5.5 mm` solid floor below), `R = 80 mm` arched `~48 mm` saddle, `8 mm` rounded lip, `15 × 15 mm` cable hook (`8.5 mm` entry gap).
  - **Thumbscrew** (upright): `34.0 × 33.5 × 43.8 mm`, `~13.1 cm³`, `~14,400` tris. `Ø 34 × 10 mm` 18-flute knob, `29 mm` M16×3.5 male thread (45° flanks), and deep `Ø 9.0 × 4.8 mm` rounded swivel dome pin.
  - **Captive Hex Nut** (flat): `26.0 × 30.0 × 9.0 mm`, `~3.6 cm³`, `~8,928` tris. M16×3.5 internal thread (`0.35 mm` radial clearance, chamfered ends).
  - **Swivel Pressure Pad** (upside-down): `30.0 × 30.0 × 7.2 mm`, `~2.6 cm³`, `~1,728` tris. `3.0 mm` solid flat desk cap + `4.2 mm` deep centering skirt (`Ø 9.8 mm` socket facing **UP**).

## Settings & Orientation
- **Printer / Nozzle:** Bambu Lab A1 mini (`180 × 180 × 180 mm`), `0.4 mm` nozzle
- **Material:** **PLA** *(color per owner default)*
- **Orientation:** **As exported** — clamp body on its side (`Z = 0`, hex pocket facing **UP**); thumbscrew upright; hex nut flat; pressure pad smooth desk face down (socket facing **UP**).
- **Layer Preset:** `0.20mm Standard @BBL A1M` *(needed for crisp M16×3.5 threads and smooth dome pin; avoid 0.28 mm Draft)*
- **Wall Loops:** **`4`** *(strong jaws, cable hook, pocket floor, solid pressure pad, and thread flanks)*
- **Top / Bottom Shells:** `4` top / `4` bottom
- **Infill:** **`15–20%` Gyroid** *(or Cross Hatch)*
- **Supports:** **OFF** *(100% support-free: 45° teardrop bore, 45° thread flanks, upward-facing socket)*
- **Brim:** **OFF** *(flat `Z = 0` contact areas: `~4,433`, `~701`, `~347`, and `~651 mm²`)*

## Rationale
- **Side-laid clamp body:** Continuous perimeters wrap the C-clamp bend, spine, saddle, and cable hook — zero Z-layer tension under clamping or bump loads.
- **0.20 mm + 4 walls:** Clean `45°` M16×3.5 threads (`0.35 mm` clearance), rigid `5.5 mm` pocket floor, and solid `3.0 mm` pressure pad.
- **Support-free:** Do **not** add supports — they would foul the bore, hex pocket, threads, or pad socket.
- **Do not scale or mirror:** Thread clearances, nut pocket fit, `0.4 mm` swivel-pin gap, and `34.0 mm` jaw gap are tuned as exported.

## Assembly Note
Drop the hex nut into the side-open lower-jaw pocket, thread the thumbscrew up from below, slip the pressure pad over the dome pin (smooth bed face pointing **UP**), and apply thin 3M grip stickers to the top jaw underside and pressure pad top face before snugging under the desk. Mount off to the side so knees stay clear.

## Pre-Print Checks
1. **Layer 1 contact:** Clamp side wall, knob base, nut face, and pad flat face sit cleanly on `Z = 0`.
2. **Bed fit:** All 4 parts fit inside `180 × 180 mm` with clean gaps.
3. **Open features:** Teardrop bore, hex pocket, nut bore, and pad socket stay open and clear.
4. **No supports:** Zero support material or floating-region warnings.
