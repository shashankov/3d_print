# 3D Printing Workspace Guidelines

Instructions for agents designing, verifying, visualizing, and preparing 3D prints in this workspace.

## Printer & Material Defaults
- **Printer:** Bambu Lab A1 mini (`180 × 180 × 180 mm` build volume, stock `0.4 mm` nozzle).
- **Material:** **PLA only** by default (do not recommend PETG unless explicitly requested).
- **Slicer baseline (Bambu Studio):**
  - `0.24mm Draft @BBL A1M` (or `0.28mm Extra Draft @BBL A1M` for faster prints)
  - `3` wall loops *(adjust upward for high-stress or fastener areas)*
  - `3–4` top/bottom shell layers
  - `10–15%` Gyroid infill
  - **Supports off** — design parts to be support-free and export them flat-face-down in print orientation.
  - **Brim off** *(note Outer Brim only if a tall or narrow part risks bed adhesion issues)*.

## Workspace Layout & Naming
- Place each project in its own subfolder.
- Standard per-project files:
  - `generate_<part>.py` — standalone parametric binary STL generator (mm)
  - `<part>.stl` — watertight mesh exported in print orientation (`Z = 0` or lowest flat face on the bed)
  - `<part>_preview.png` — multi-view Z-buffered preview render
  - `print_instructions*.md` — handoff notes for slicing and printing
- Offline 3D viewer at workspace root: `stl_viewer.html` (supports drag-and-drop, build-plate overlay, and live stats).

## Python Environment
- `.venv\Scripts\python.exe` — stdlib only; use for STL generators and mesh verification scripts.
- System `python` — has `numpy`, `PIL`, and `matplotlib`; use for Z-buffered preview PNG rendering (avoid painter's-algorithm rendering, which causes overlap artifacts).

## Design Checklist
1. **Confirm real-world constraints first:** envelope dimensions, mounting orientation, access/cable clearances, and fastener entry direction. Never shrink user-measured dimensions without asking.
2. **FDM tolerances & fasteners:** account for hole shrinkage, add a small lead-in chamfer on the entry side, and prefer through-holes when possible so longer fasteners do not bottom out.
3. **Structure & load paths:** check bending, leverage, and how forces act on the mounting method (e.g., shear vs. peel for adhesives). Keep mating/contact faces flat and thin structural features thick enough to print solidly with the chosen nozzle and wall loops.
4. **Clean procedural meshes:** prefer lofting matched cross-section rings over ad-hoc splitting to avoid T-junctions, and avoid folded fan triangles when transitioning between circular and polygonal regions.

## Required Verification Before Finishing
1. **Mesh checks (programmatic):** watertight (`BoundaryEdges == 0`, `NonManifoldEdges == 0`), positive signed volume, stored normals match triangle winding, flat bed/mating face normals aligned strictly with the expected axis, and bounding box fits `180 × 180 × 180 mm`.
2. **Clearance checks (programmatic):** verify no geometry intrudes into mating surfaces, walls, or clearance envelopes.
3. **Visual check:** render a supersampled Z-buffered multi-view PNG (with helpful reference overlays) and inspect it with `read_file`.

## Writing Print Instructions & Queue Handoff
Write each project's `print_instructions*.md` as a concise, standalone handoff for the **receiving AI agent on the Bambu machine**, which checks the instructions against the model before slicing and printing (the owner approves every print):
- **Structured `Part` / `Settings` / `Rationale` (+ optional `Needed by`):**
  - **Part / Goal (at the top):** what the part does, loads/use environment, and mounting orientation.
  - **Expected Geometry:** bounding box, approximate volume, triangle count, and key functional features (holes, chamfers, thin ribs, mating faces) so the receiving agent can verify the import isn't scaled or corrupted.
  - **Settings & Orientation:** printer/nozzle, **PLA only** by default *(omit PETG/TPU unless requested)*, flat face on the bed, layer preset, wall loops, top/bottom layers, infill pattern/percentage, supports, and brim. Leave undecided preferences open (e.g., color, minor infill/brim tweaks) so the owner's defaults apply.
  - **Rationale:** *why* those settings—where the load goes, critical mating/fastener surfaces and tolerances, whether it was designed support-free, and anything that must not change. Contradictions or added supports go to the owner to decide, so a clear rationale prevents delays.
- **Pre-Print Checks:** 2–4 quick verifiable slicer checks (Layer 1 bed contact, open holes/clearances, no unintended supports or floating-region warnings, bed fit).
- **Formatting & Limits:** keep it concise, scannable, and **under 4,000 characters** (the queue API limit; do not silently truncate). **Omit the local STL filename** inside the file so instructions stay reusable for queue handoff.

### Queue Handoff
- When asked to submit, list, check, cancel, or update the print queue skill—or asked how the queue works (`printq-submit help`)—read and follow `.agents/skills/printq-submit/SKILL.md`.
- Pass paired `print_instructions*.md` files via `instructions@<path>` (using PowerShell `curl.exe` with double-quoted paths). Skip `saved_*` backup folders, confirm which file(s) to send when a folder has variants or split parts, and respect the **5 waiting jobs** limit.
- Always surface the job `note` from `list`/`status` (owner's message or question about the job).
- Never expose, print, commit, or copy the skill's bearer token. When updating the skill from upstream, redact the token, delete any temp download immediately, and preserve workspace customizations.
