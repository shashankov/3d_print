# Print Instructions — 2025 Camry CA Plate Frame (Delta Episode: Mega Rayquaza vs. Deoxys + 6 J-Hooks)

## Part / Goal
Two-piece interlocking CA license plate frame for a 2025 Toyota Camry LE (Hybrid) with 3D tiered starter Pokémon along the bottom rail, **Mega Rayquaza** (top-left ┌) vs. **Deoxys Normal Form** (top-right ┐) built onto the outer corners (`CVC 5201` legal; backup camera zone clear), slim U-tabs clearing `SEP` / `CA 2027`, and **6 universal rear J-hooks** (3 to mount + 3 backups) packed in a `3 × 2` grid inside the Left half's window (2 print jobs total). Mounts outdoors with the two top M6 bolts (`7.00"` spacing); hooks glue to the flat back of the bottom rail (left, center across dovetail seam, right).

## Expected Geometry
- **Combined Left plate (Left + Mega Rayquaza + 6 hooks in window):** `~178.5 × 178.9 × 7.2 mm` (Rayquaza relief `4.6 mm` with `1.6 mm` line-art; hooks lie flat at `12.0 × 22.0 × 3.3 mm`), `~31.1 cm³`, `~17,256` tris, watertight, flat at `Z = 0`.
- **Right half (Right + Deoxys):** `~178.0 × 178.8 × 7.2 mm` (Deoxys relief `4.6 mm` with `1.6 mm` line-art), `~31.3 cm³`, `~16,312` tris, watertight, flat at `Z = 0`.
- **Key features:** 1 slim U-tab per half (`13.0 mm` wide, `Ø 7.0 mm` M6 hole), male/female dovetails (top/bottom center), 9 bottom Pokémon (`Z = 0..7.2 mm`), 6 hooks (`1.5 mm` plate slot + `0.8 mm` chamfer).

## Settings & Orientation
- **Printer / Nozzle:** Bambu Lab A1 mini (`180 × 180 × 180 mm`), `0.4 mm` nozzle
- **Material:** **PLA** *(lighter color preferred for sun exposure on a dark trunk; exact color per owner default)*
- **Orientation:** **As exported — flat back down (`Z = 0`)**, 3D relief facing **UP**
- **Layer Preset:** `0.20mm Standard @BBL A1M` *(strongly recommended over Draft so the `1.6 mm` Rayquaza/Deoxys and bottom Pokémon line-art stays crisp)*
- **Wall Generator:** **Arachne** *(required to preserve thin engraved line-art on Rayquaza's crest/tendrils and Deoxys's DNA coils)*
- **Wall Loops:** **`4`** *(makes `1.8 mm` hook lips, `3.0 mm` U-tab walls, and thin corner fin tips solid)*
- **Top / Bottom Shells:** `4` top / `4` bottom
- **Infill:** **`15–20%` Gyroid** *(adds rigidity across outer L-corners, rails, and dovetails against highway wind vibration)*
- **Supports:** **OFF** *(all relief features start at `Z = 0`)*
- **Brim:** **OFF** *(both frame halves sit at `178.5 × 178.9 mm` & `178.0 × 178.8 mm`, leaving only ~`0.5–1 mm` bed margin — a brim would fail bed fit, and all 6 flat hooks already have large bed contact!)*

## Rationale
- **Brim MUST stay off:** Tight `178.5 × 178.9 mm` bed fit; frame halves and flat-printed hooks need zero brim.
- **4 walls + 15–20% Gyroid:** Outer corner reliefs experience highway airflow leverage; 4 walls solidify thin fin/tendril tips, `3.0 mm` U-tab walls, and `1.8 mm` J-hook lips without excess weight.
- **Flat-printed J-hooks:** Trunk-lid back face sits flat on `Z = 0` with the stepped glue pad pointing UP — zero overhangs, zero brim, fast print, and 4 walls/4 shells make the `3.3 mm` hooks effectively solid.
- **Support-free:** Do **not** add supports — the tiny `~2.7 mm` ceiling corner of the Right bottom dovetail socket bridges cleanly in 1 layer.
- **Do not scale or mirror:** Exact CA plate fit (`304.8 × 152.4 mm`, `7.00"` bolt spacing).

## Pre-Print Checks
1. **Bed fit (CRITICAL):** Center each half tightly inside `180 × 180 mm` with **frame brim OFF**; confirm no out-of-bounds warning.
2. **Hook spacing (Left plate):** Confirm all 6 flat hooks sit clear of neighbors and frame edges inside the empty window.
3. **Layer 1 & clearances:** Full flat back, Pokémon bases, and hook footprints sit on `Z = 0`; `Ø 7.0 mm` holes, dovetails, and `1.5 mm` hook slots are open.
4. **No supports:** Zero support material or floating-region warnings.
