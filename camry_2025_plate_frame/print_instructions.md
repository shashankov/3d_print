# Print Instructions — 2025 Camry CA Plate Frame (Pokemon Clean v2 + 6 J-Hooks)

## Part / Goal
Two-piece interlocking CA license plate frame for a 2025 Toyota Camry LE (Hybrid) with 3D tiered starter Pokémon on the bottom rail, slim U-tabs clearing `SEP` / `CA 2027`, and **6 universal rear J-hooks** (3 to mount + 3 backups) packed in a `3 × 2` grid inside the Left half's window (2 print jobs total). Mounts outdoors with the two top M6 bolts (`7.00"` spacing); hooks glue to the flat back of the bottom rail (left, center across dovetail seam, right) to hold the bottom plate edge.

## Expected Geometry
- **Combined Left plate (Left half + 6 hooks in window):** `~167.0 × 164.7 × 7.2 mm` (hooks lie flat at `12.0 × 22.0 × 2.35 mm`), `~25.4 cm³`, `~12,296` tris, watertight, flat at `Z = 0`.
  - Features: 1 slim U-tab (`13.0 mm` wide, `Ø 7.0 mm` hole), 2 male dovetails, 5 Pokémon (`Z = 0..7.2 mm`), 6 slim hooks (`1.35 mm` plate slot + `0.5 mm` chamfer, `1.0 mm` rear lip).
- **Right half:** `~159.0 × 164.6 × 7.2 mm`, `~20.9 cm³`, `~11,308` tris, watertight, flat at `Z = 0`.
  - Features: 1 slim U-tab (`13.0 mm` wide, `Ø 7.0 mm` hole), 2 female dovetails, 4 Pokémon (`Z = 0..7.2 mm`), overlap pocket.

## Settings & Orientation
- **Printer / Nozzle:** Bambu Lab A1 mini (`180 × 180 × 180 mm`), `0.4 mm` nozzle
- **Material:** **PLA** *(lighter color preferred for sun exposure on a dark trunk; exact color per owner default)*
- **Orientation:** **As exported — flat back down (`Z = 0`)**, Pokémon relief facing **UP**
- **Layer Preset:** `0.20mm Standard @BBL A1M` *(or `0.24mm Draft` for speed; `0.20 mm` gives crisper steps)*
- **Wall Generator:** **Arachne** *(preserves thin engraved line-art)*
- **Wall Loops:** **`4`** *(makes the `3.0 mm` U-tab walls solid)*
- **Top / Bottom Shells:** `4` top / `4` bottom
- **Infill:** **`15–20%` Cross Hatch** *(non-crossing, smoother on the A1 mini; fills the thicker Pokémon bodies while rails, tabs, and `2.35 mm` hooks print solid from 4 walls + 4 shells)*
- **Supports:** **OFF** *(all Pokémon start at `Z = 0`)*
- **Brim:** **OFF** *(frame and all 6 flat hooks have large flat bed contact at `Z = 0`)*

## Rationale
- **4 walls + 4 shells + 15–20% Cross Hatch:** Keeps the slim `13.0 mm` screw tabs, dovetails, and `1.0 mm` locating lips rigid/solid for clamping and highway vibration while printing smoother and avoiding self-crossing nozzle scrapes inside the thicker Pokémon bodies.
- **Flat-printed J-hooks:** Trunk-lid back face sits flat on `Z = 0` with the stepped glue pad pointing UP — zero overhangs, zero brim, fast print, and 5 solid layers on the `1.0 mm` rear lip (`~1.15 mm` total behind a `1.2 mm` plate).
- **Support-free:** Do **not** add supports — the tiny `~2.7 mm` ceiling corner of the Right bottom dovetail socket bridges cleanly in 1 layer.
- **Do not scale or mirror:** Exact CA plate fit (`304.8 × 152.4 mm`, `7.00"` bolt spacing).

## Pre-Print Checks
1. **Layer 1 contact:** Full frame outline, Pokémon bases, and all 6 hook footprints sit flat on `Z = 0`.
2. **Bed fit:** Confirm the entire plate sits cleanly inside `180 × 180 mm` with all 6 hooks clear of the frame edges.
3. **Clearances:** `Ø 7.0 mm` bolt holes, dovetail sockets, and `1.35 mm` hook slots are open.
4. **No supports:** Zero support material or floating-region warnings.
