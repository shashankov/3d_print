# Tapo C210 Outside (270°) Low-Profile Corner Mount — Print Instructions

## Part / Goal
Indoor **outside (270° / inverted) corner** bracket for a TP-Link Tapo C210 camera (~200 g), designed to stick flush to a protruding wall corner or pillar using two 3M Medium Command Strips (one per wall). When mounted, the flat top of the shelf sits flush above the camera (`0 mm` sticking up above it), the camera hangs **upside-down** against the shelf underside, and two tapered legs extend `120 mm` **down** behind the camera so the strips hold mostly vertical shear and the lower foot presses against the wall in compression (cutting outward peel below vertical shear). Prioritize low long-term PLA creep across the shelf and clean, solid `Ø3.3 mm` self-tapping pilot holes for ~3.5 mm (#6) coarse drywall screws, while keeping the print support-free and reasonably fast.

## Expected Geometry (Verify After Import)
- **Bounding box:** `88.0 × 88.0 × 120.0 mm` (fits the `180 × 180 × 180 mm` A1 mini bed)
- **Volume:** `~44.91 cm³` solid (watertight, `758` triangles)
- **Key features:** Flat `7.0 mm`-thick solid shield shelf, continuous `6 × 6 mm` mitered 45° corner bevel rib along the shelf-to-wall seam, `1.0 × 1.0 mm` inner corner relief notch down the wall corner seam, double-tapered downward legs (`30 × 3.2 mm` upper zone tapering to `18 × 2.6 mm` lower foot), `38.0 mm` mounting hole spacing, and two `Ø3.3 mm` through-holes with `0.5 mm` lead-in chamfers on the camera side (top face as printed).

## Orientation & Settings
- **Orientation:** Place the **flat shelf top down** on the build plate (`Z = 0` face; legs, bevel rib, and chamfered screw holes pointing **up**). Center on the bed.
- **Printer / Nozzle:** Bambu Lab A1 mini, stock `0.4 mm` nozzle
- **Material:** PLA *(color left to owner's default)*
- **Preset:** `0.24mm Draft @BBL A1M` *(or `0.28mm Extra Draft @BBL A1M` for a faster print)*
- **Wall loops:** `3`
- **Top / Bottom shell layers:** `4`
- **Sparse infill:** `15%` Gyroid
- **Supports:** Off
- **Brim:** Off *(use Outer Brim only if bed adhesion becomes a concern on your build plate)*

## Rationale
- **Support-free by design:** Zero overhangs anywhere above Layer 1; leg tapers narrow upward and the `6 × 6 mm` bevel rib rises at 45°. Do not add supports.
- **Load & creep margin:** The solid `7.0 mm` shelf with `4` shell layers and `15%` Gyroid infill keeps continuous dead-load bending stress around `~0.20 MPa`, resisting long-term PLA creep under a `~200 g` camera without excessive print time.
- **Solid thin walls & fasteners:** `3` wall loops print the `2.6 mm` lower foot completely solid with no infill gaps and keep enough solid plastic around the `Ø3.3 mm` holes for ~3.5 mm (#6) coarse drywall screws without splitting.
- **Bed adhesion:** Layer 1 makes `~38.9 cm²` of continuous flat contact, so a brim is normally unnecessary even at `120 mm` height.
- **Do not alter:** Keep the `38.0 mm` hole spacing, open through-holes, flat wall-contact back faces, and `1.0 × 1.0 mm` corner relief notch intact.

## Pre-Print Checks
1. Confirm the entire flat shield shelf (`~38.9 cm²`) makes full contact with Layer 1 and both `Ø3.3 mm` screw through-holes are open and unobstructed from top to bottom.
2. Confirm no supports are generated and no floating-region warnings appear.
3. Confirm the part height (`120.0 mm`) and footprint (`88.0 × 88.0 mm`) sit comfortably inside the `180 × 180 × 180 mm` build volume.
4. *(Assembly note for after printing)*: Attach the camera base plate from the underside **before** sticking the bracket to the wall (check the `60°` cable-exit side first), and orient both 3M Medium Command Strips on the wide upper leg zones with their **pull-tabs pointing up** for easy removal.
