# Tapo C210 Corner Camera Mount — Print Instructions

## Goal
Print a lightweight, support-free indoor corner bracket for a TP-Link Tapo C210 camera (~200 g). The bracket sticks into a 90° wall corner using 3M Medium Command Strips on the two vertical tabs, with the tabs and triangular gussets pointing **up**. The camera hangs **upside-down** flush against the flat underside of the bridge, and its mounting plate is attached from the **bottom** using ~3.5 mm (#6) coarse drywall screws driven into the two raised bosses on the opposite side. Prioritize fast, light printing where possible, while keeping the screw bosses solid enough for self-tapping drywall screws without splitting or stripping.

## Expected Geometry (Verify After Import)
- **Bounding box:** `106.0 × 106.0 × 54.5 mm` (fits the `180 × 180 mm` A1 mini bed)
- **Volume:** `~26.00 cm³` (watertight, `852` triangles)
- **Features:** `38 mm` hole spacing, `Ø3.3 mm` pilot holes with `0.5 mm` bottom-entry lead-in chamfers, `Ø10 × 3.5 mm` bosses on the top side, two `20 × 32 × 4 mm` gusset triangles, two `30 × 54.5 × 4 mm` wall tabs.

## Orientation
- Place the **flat underside down** on the build plate (`Z = -4.5 mm` face on the bed; wall tabs, gussets, and raised screw bosses pointing **up**).
- Center on the build plate.

## Bambu Studio Settings
- **Printer / Nozzle:** Bambu Lab A1 mini, `0.4 mm` nozzle
- **Material:** PLA
- **Preset:** `0.24mm Draft @BBL A1M` (or `0.28mm Extra Draft @BBL A1M` for a faster print)
- **Wall loops:** `3` *(keep at 3 so the screw bosses stay solid around the `Ø3.3 mm` holes)*
- **Top / Bottom shell layers:** `3–4`
- **Sparse infill:** `10–15%` Gyroid
- **Supports:** Off *(design is fully support-free)*
- **Brim:** Off *(use Outer Brim only if bed adhesion becomes an issue)*

## Pre-Print Checks
1. Confirm the flat bridge bottom makes full contact with Layer 1 and both bottom-entry chamfered screw holes are open and unobstructed.
2. Confirm no supports are generated and no floating-region warnings appear.
3. Confirm the part fits comfortably within the `180 × 180 mm` build plate boundaries.
