"""Parametric watertight binary STL generator for the Tapo C210 inverted (270 deg) outside-corner bracket.

Wraps around an outside wall corner (solid wall occupies X <= 0, Y <= 0; room air is the remaining 270 deg).
Features:
- Continuous L-angle wall wrap with two 30 x 54.5 x 4 mm vertical tabs (for 3M Medium Command Strips)
  and a 1.5 x 1.5 mm inner corner relief notch for proud paint/corner beads
- Compact 87.0 x 87.0 x 54.5 mm bounding box (fits the 180 x 180 mm A1 mini bed)
- Two 28 x 32 x 4 mm triangular gussets extending directly along the planes of the two wall tabs
- Lightweight A-frame shelf (4.5 mm thick) with central cable-routing / weight-reduction cutout
- Two 3.3 mm self-tapping pilot holes (38.0 mm spacing, sized for ~3.5 mm / #6 drywall screws)
  with bottom-entry 0.5 mm lead-in chamfers and 10 mm OD x 3.5 mm top bosses (8.0 mm total engagement)
"""

from __future__ import annotations

import math
import pathlib
import struct


class MeshBuilder:
    def __init__(self) -> None:
        self.vertices: list[tuple[float, float, float]] = []
        self.triangles: list[tuple[int, int, int]] = []
        self._vmap: dict[tuple[int, int, int], int] = {}

    def add_vertex(self, x: float, y: float, z: float) -> int:
        key = (round(x * 100_000), round(y * 100_000), round(z * 100_000))
        if key in self._vmap:
            return self._vmap[key]
        idx = len(self.vertices)
        self.vertices.append((key[0] / 100_000.0, key[1] / 100_000.0, key[2] / 100_000.0))
        self._vmap[key] = idx
        return idx

    def add_tri(self, a: int, b: int, c: int) -> None:
        if a != b and b != c and c != a:
            self.triangles.append((a, b, c))

    def add_quad(self, a: int, b: int, c: int, d: int) -> None:
        self.add_tri(a, b, c)
        self.add_tri(a, c, d)

    def validate_and_write_stl(self, stl_path: pathlib.Path) -> str:
        dir_edges: dict[tuple[int, int], int] = {}
        signed_vol = 0.0
        xs = [v[0] for v in self.vertices]
        ys = [v[1] for v in self.vertices]
        zs = [v[2] for v in self.vertices]

        for a_i, b_i, c_i in self.triangles:
            ax, ay, az = self.vertices[a_i]
            bx, by, bz = self.vertices[b_i]
            cx, cy, cz = self.vertices[c_i]
            signed_vol += (
                ax * (by * cz - bz * cy)
                - ay * (bx * cz - bz * cx)
                + az * (bx * cy - by * cx)
            ) / 6.0
            for u, v in ((a_i, b_i), (b_i, c_i), (c_i, a_i)):
                dir_edges[(u, v)] = dir_edges.get((u, v), 0) + 1

        non_manifold = sum(1 for cnt in dir_edges.values() if cnt != 1)
        boundary = sum(1 for (u, v) in dir_edges if (v, u) not in dir_edges)

        with stl_path.open("wb") as f:
            header = b"Tapo C210 Outer (270 deg) Corner Bracket (mm)".ljust(80, b"\x00")[:80]
            f.write(header)
            f.write(struct.pack("<I", len(self.triangles)))
            for a_i, b_i, c_i in self.triangles:
                ax, ay, az = self.vertices[a_i]
                bx, by, bz = self.vertices[b_i]
                cx, cy, cz = self.vertices[c_i]
                ux, uy, uz = bx - ax, by - ay, bz - az
                vx, vy, vz = cx - ax, cy - ay, cz - az
                nx = uy * vz - uz * vy
                ny = uz * vx - ux * vz
                nz = ux * vy - uy * vx
                nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
                if nlen > 1e-12:
                    nx, ny, nz = nx / nlen, ny / nlen, nz / nlen
                else:
                    nx, ny, nz = 0.0, 0.0, 1.0
                f.write(struct.pack("<12fH", nx, ny, nz, ax, ay, az, bx, by, bz, cx, cy, cz, 0))

        return (
            f"Triangles={len(self.triangles)}, Vertices={len(self.vertices)}, "
            f"Volume_cm3={signed_vol / 1000.0:.2f}, "
            f"BBox_mm=({max(xs)-min(xs):.1f} x {max(ys)-min(ys):.1f} x {max(zs)-min(zs):.1f}), "
            f"BoundaryEdges={boundary}, NonManifoldEdges={non_manifold}"
        )


def add_rect_z(m: MeshBuilder, x0: float, x1: float, y0: float, y1: float, z: float, up: bool) -> None:
    v00 = m.add_vertex(x0, y0, z)
    v10 = m.add_vertex(x1, y0, z)
    v11 = m.add_vertex(x1, y1, z)
    v01 = m.add_vertex(x0, y1, z)
    if up:
        m.add_quad(v00, v10, v11, v01)
    else:
        m.add_quad(v00, v01, v11, v10)


def add_wall_z(m: MeshBuilder, x0: float, y0: float, x1: float, y1: float, z0: float, z1: float) -> None:
    b0 = m.add_vertex(x0, y0, z0)
    b1 = m.add_vertex(x1, y1, z0)
    t0 = m.add_vertex(x0, y0, z1)
    t1 = m.add_vertex(x1, y1, z1)
    m.add_quad(b0, b1, t1, t0)


def point_in_tri(
    px: float, py: float, ax: float, ay: float, bx: float, by: float, cx: float, cy: float
) -> bool:
    c1 = (bx - ax) * (py - ay) - (by - ay) * (px - ax)
    c2 = (cx - bx) * (py - by) - (cy - by) * (px - bx)
    c3 = (ax - cx) * (py - cy) - (ay - cy) * (px - cx)
    return c1 >= -1e-9 and c2 >= -1e-9 and c3 >= -1e-9


def add_poly_z(
    m: MeshBuilder,
    pts: list[tuple[float, float]],
    z_bot: float,
    z_top: float,
    do_bot: bool = True,
    do_top: bool = True,
) -> None:
    idx = list(range(len(pts)))
    guard = 0
    while len(idx) > 3 and guard < 500:
        guard += 1
        clipped = False
        for i in range(len(idx)):
            ip = idx[(i - 1) % len(idx)]
            ic = idx[i]
            inext = idx[(i + 1) % len(idx)]
            ax, ay = pts[ip]
            bx, by = pts[ic]
            cx, cy = pts[inext]
            if (bx - ax) * (cy - ay) - (by - ay) * (cx - ax) <= 1e-9:
                continue
            if any(
                k not in (ip, ic, inext) and point_in_tri(pts[k][0], pts[k][1], ax, ay, bx, by, cx, cy)
                for k in idx
            ):
                continue
            if do_top:
                m.add_tri(m.add_vertex(ax, ay, z_top), m.add_vertex(bx, by, z_top), m.add_vertex(cx, cy, z_top))
            if do_bot:
                m.add_tri(m.add_vertex(ax, ay, z_bot), m.add_vertex(cx, cy, z_bot), m.add_vertex(bx, by, z_bot))
            idx.pop(i)
            clipped = True
            break
        if not clipped:
            break
    if len(idx) != 3:
        raise ValueError(f"Ear-clipping failed to finish polygon (remaining={len(idx)}): {pts}")
    ax, ay = pts[idx[0]]
    bx, by = pts[idx[1]]
    cx, cy = pts[idx[2]]
    if do_top:
        m.add_tri(m.add_vertex(ax, ay, z_top), m.add_vertex(bx, by, z_top), m.add_vertex(cx, cy, z_top))
    if do_bot:
        m.add_tri(m.add_vertex(ax, ay, z_bot), m.add_vertex(cx, cy, z_bot), m.add_vertex(bx, by, z_bot))


def add_hole_square(
    m: MeshBuilder,
    cx: float,
    cy: float,
    r: float,
    boss_r: float,
    boss_h: float,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_bot: float,
    z_top: float,
    segs: int = 32,
) -> None:
    z_boss = z_top + boss_h
    chamfer = 0.5
    z_flare = z_bot + chamfer
    r_flare = r + chamfer
    tc = [
        m.add_vertex(x1, y1, z_top),
        m.add_vertex(x0, y1, z_top),
        m.add_vertex(x0, y0, z_top),
        m.add_vertex(x1, y0, z_top),
    ]
    bc = [
        m.add_vertex(x1, y1, z_bot),
        m.add_vertex(x0, y1, z_bot),
        m.add_vertex(x0, y0, z_bot),
        m.add_vertex(x1, y0, z_bot),
    ]
    b_bot, b_top, h_top, h_mid, h_bot = [], [], [], [], []
    for k in range(segs):
        ang = k * 2.0 * math.pi / segs
        ca, sa = math.cos(ang), math.sin(ang)
        b_bot.append(m.add_vertex(cx + boss_r * ca, cy + boss_r * sa, z_top))
        b_top.append(m.add_vertex(cx + boss_r * ca, cy + boss_r * sa, z_boss))
        h_top.append(m.add_vertex(cx + r * ca, cy + r * sa, z_boss))
        h_mid.append(m.add_vertex(cx + r * ca, cy + r * sa, z_flare))
        h_bot.append(m.add_vertex(cx + r_flare * ca, cy + r_flare * sa, z_bot))

    step = segs // 4
    for q in range(4):
        ks, ke = q * step, (q + 1) * step
        nq = (q + 1) % 4
        for k in range(ks, ke):
            kn = (k + 1) % segs
            m.add_tri(tc[q], b_bot[kn], b_bot[k])
            m.add_tri(bc[q], h_bot[k], h_bot[kn])
        m.add_tri(tc[q], tc[nq], b_bot[ke % segs])
        m.add_tri(bc[q], h_bot[ke % segs], bc[nq])

    for k in range(segs):
        kn = (k + 1) % segs
        m.add_quad(b_bot[k], b_bot[kn], b_top[kn], b_top[k])
        m.add_quad(b_top[k], b_top[kn], h_top[kn], h_top[k])
        m.add_quad(h_top[k], h_top[kn], h_mid[kn], h_mid[k])
        m.add_quad(h_mid[k], h_mid[kn], h_bot[kn], h_bot[k])


def build_tapo_c210_outer_corner_bracket(stl_path: pathlib.Path) -> str:
    m = MeshBuilder()

    # Key parametric dimensions (mm)
    wall_t = 4.0      # vertical tab and gusset thickness
    shelf_t = 4.5     # horizontal shelf thickness (Z: -4.5 .. 0.0)
    tab_h = 50.0      # vertical tab height above shelf top (total height = 54.5)
    tab_len = 30.0    # each wall tab extends along its wall from corner to -tab_len
    relief = 1.5      # inner corner relief notch to clear proud paint/corner beads
    gusset_s = 28.0   # horizontal reach of each gusset onto the shelf arm
    gusset_h = 32.0   # vertical height of each gusset up the corner spine
    g_end = wall_t + gusset_s  # 32.0

    # Camera mounting geometry (camera hangs upside-down at Z = -4.5, opposite tabs/gussets)
    cx, cy = 35.0, 35.0
    hole_spacing = 38.0
    hole_r = 1.65     # 3.3 mm self-tapping pilot hole for ~3.5 mm (#6) drywall screws
    boss_r = 5.0      # 10.0 mm OD boss -> 3.35 mm wall thickness
    boss_h = 3.5      # 4.5 mm shelf + 3.5 mm boss = 8.0 mm total thread engagement
    sq_half = 5.5

    d = (hole_spacing * 0.5) / math.sqrt(2.0)
    h1x, h1y = cx - d, cy + d
    h2x, h2y = cx + d, cy - d
    s1x0, s1x1, s1y0, s1y1 = h1x - sq_half, h1x + sq_half, h1y - sq_half, h1y + sq_half
    s2x0, s2x1, s2y0, s2y1 = h2x - sq_half, h2x + sq_half, h2y - sq_half, h2y + sq_half

    # Shelf outer contour points (symmetric across Y = X)
    sh_x, sh_y = 13.0, 57.0     # left shoulder above s1
    fr_x, fr_y = 28.0, 57.0     # top-left front corner (fr_x + fr_y = 85.0)
    m_front = ((fr_x + fr_y) * 0.5, (fr_x + fr_y) * 0.5)  # (42.5, 42.5)

    # Central triangular cutout for cable routing & weight reduction
    c_root = (8.0, 8.0)
    c_left = (12.0, 44.0)       # c_left[0] + c_left[1] = 56.0
    m_back = ((c_left[0] + c_left[1]) * 0.5, (c_left[0] + c_left[1]) * 0.5)  # (28.0, 28.0)

    def mirror(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [(y, x) for x, y in reversed(pts)]

    # 1. Vertical L-tabs + corner spine (Z: -4.5 .. 50.0) with 1.5 mm inner corner relief.
    #    Bottom (Z = -4.5) and top (Z = 50.0) caps:
    tab_rects = [
        (-tab_len, -relief, 0.0, relief),      # Tab 1 main lower
        (-tab_len, -relief, relief, wall_t),   # Tab 1 main upper
        (-relief, 0.0, relief, wall_t),        # Tab 1 past relief
        (0.0, relief, relief, wall_t),         # Spine A left (shared with Tab 1 & Gusset 1)
        (relief, wall_t, relief, wall_t),      # Spine A right (shared with Spine B & Gusset 1 & Gusset 2)
        (relief, wall_t, 0.0, relief),         # Spine B (shared with Tab 2 & Gusset 2)
        (relief, wall_t, -relief, 0.0),        # Tab 2 past relief
        (0.0, relief, -tab_len, -relief),      # Tab 2 main left
        (relief, wall_t, -tab_len, -relief),   # Tab 2 main right
    ]
    for x0, x1, y0, y1 in tab_rects:
        add_rect_z(m, x0, x1, y0, y1, -shelf_t, False)
        add_rect_z(m, x0, x1, y0, y1, tab_h, True)

    #    Outer vertical walls of L-tabs & spine (split cleanly at Z = 0 and Z = gusset_h where needed)
    z_bands_full = ((-shelf_t, 0.0), (0.0, gusset_h), (gusset_h, tab_h))

    #    Wall 1-facing back surface (Y = 0, normal -Y) & relief step
    for z0, z1 in z_bands_full:
        add_wall_z(m, -tab_len, 0.0, -relief, 0.0, z0, z1)
        add_wall_z(m, -relief, 0.0, -relief, relief, z0, z1)
        add_wall_z(m, -relief, relief, 0.0, relief, z0, z1)
        add_wall_z(m, 0.0, relief, relief, relief, z0, z1)
        add_wall_z(m, relief, relief, relief, 0.0, z0, z1)
        add_wall_z(m, relief, 0.0, relief, -relief, z0, z1)
        add_wall_z(m, relief, -relief, 0.0, -relief, z0, z1)
        add_wall_z(m, 0.0, -relief, 0.0, -tab_len, z0, z1)

    #    Outer tab ends (split at relief so seams match tab_rects)
    for z0, z1 in z_bands_full:
        add_wall_z(m, -tab_len, wall_t, -tab_len, relief, z0, z1)
        add_wall_z(m, -tab_len, relief, -tab_len, 0.0, z0, z1)
        add_wall_z(m, 0.0, -tab_len, relief, -tab_len, z0, z1)
        add_wall_z(m, relief, -tab_len, wall_t, -tab_len, z0, z1)

    #    Tab 1 front face (Y = wall_t, normal +Y)
    for z0, z1 in z_bands_full:
        add_wall_z(m, -relief, wall_t, -tab_len, wall_t, z0, z1)
        add_wall_z(m, 0.0, wall_t, -relief, wall_t, z0, z1)
    #    X in [0, wall_t], Y = wall_t meets Gusset 1 for Z in [-4.5, gusset_h]; exposed only above gusset_h
    add_wall_z(m, relief, wall_t, 0.0, wall_t, gusset_h, tab_h)
    add_wall_z(m, wall_t, wall_t, relief, wall_t, gusset_h, tab_h)

    #    Tab 2 front face (X = wall_t, normal +X)
    for z0, z1 in z_bands_full:
        add_wall_z(m, wall_t, -tab_len, wall_t, -relief, z0, z1)
        add_wall_z(m, wall_t, -relief, wall_t, 0.0, z0, z1)
    #    Y in [0, wall_t], X = wall_t meets Gusset 2 for Z in [-4.5, gusset_h]; exposed only above gusset_h
    add_wall_z(m, wall_t, 0.0, wall_t, relief, gusset_h, tab_h)
    add_wall_z(m, wall_t, relief, wall_t, wall_t, gusset_h, tab_h)

    # 2. Gusset bases (Z: -4.5 .. 0.0, top is covered by triangular gussets; split at relief to match spine)
    add_rect_z(m, 0.0, relief, wall_t, g_end, -shelf_t, False)
    add_rect_z(m, relief, wall_t, wall_t, g_end, -shelf_t, False)
    add_rect_z(m, wall_t, g_end, 0.0, relief, -shelf_t, False)
    add_rect_z(m, wall_t, g_end, relief, wall_t, -shelf_t, False)

    #    Outer vertical edges of Gusset bases (Z: -4.5 .. 0.0)
    add_wall_z(m, 0.0, g_end, 0.0, wall_t, -shelf_t, 0.0)
    add_wall_z(m, wall_t, 0.0, g_end, 0.0, -shelf_t, 0.0)

    # 3. Shelf deck (Z: -4.5 .. 0.0) with 2 self-tapping pilot holes + bosses
    add_hole_square(m, h1x, h1y, hole_r, boss_r, boss_h, s1x0, s1x1, s1y0, s1y1, -shelf_t, 0.0)
    add_hole_square(m, h2x, h2y, hole_r, boss_r, boss_h, s2x0, s2x1, s2y0, s2y1, -shelf_t, 0.0)

    p_l1 = [(wall_t, wall_t), c_root, c_left, (wall_t, g_end)]
    p_l2 = [(0.0, g_end), (relief, g_end), (wall_t, g_end), c_left, (s1x0, s1y0), (s1x0, s1y1), (sh_x, sh_y)]
    p_l3a = [(sh_x, sh_y), (s1x0, s1y1), (s1x1, s1y1), (fr_x, fr_y)]
    p_l3b = [c_left, m_back, m_front, (fr_x, fr_y), (s1x1, s1y1), (s1x1, s1y0), (s1x0, s1y0)]

    for poly in (p_l1, p_l2, p_l3a, p_l3b):
        add_poly_z(m, poly, -shelf_t, 0.0)
        add_poly_z(m, mirror(poly), -shelf_t, 0.0)

    #    Outer vertical rim of shelf (Z: -4.5 .. 0.0)
    outer_chain_left = [
        (0.0, g_end),
        (sh_x, sh_y),
        (fr_x, fr_y),
        m_front,
    ]
    for i in range(len(outer_chain_left) - 1):
        ax, ay = outer_chain_left[i]
        bx, by = outer_chain_left[i + 1]
        # Outer face normal points away from shelf interior -> right-hand side of CCW edge (from bx,by to ax,ay? No: CCW edge has interior on LEFT, so add_wall_z(a, b) has normal (+dy, -dx) pointing RIGHT = outward!)
        add_wall_z(m, bx, by, ax, ay, -shelf_t, 0.0)
        # Mirror edge across Y = X, reversed so interior remains on left
        add_wall_z(m, ay, ax, by, bx, -shelf_t, 0.0)

    #    Inner cutout vertical walls (Z: -4.5 .. 0.0; interior of cutout faces inward, so normal points into cutout)
    cutout_chain_left = [c_root, c_left, m_back]
    for i in range(len(cutout_chain_left) - 1):
        ax, ay = cutout_chain_left[i]
        bx, by = cutout_chain_left[i + 1]
        add_wall_z(m, ax, ay, bx, by, -shelf_t, 0.0)
        add_wall_z(m, by, bx, ay, ax, -shelf_t, 0.0)

    # 4. Two 28 x 32 x 4 mm triangular gussets extending directly along the tab planes
    #    Gusset 1: X in [0, 4], Y in [4, 32], Z from 32 (at Y=4) tapering to 0 (at Y=32)
    i0 = m.add_vertex(0.0, wall_t, 0.0)
    i1 = m.add_vertex(0.0, g_end, 0.0)
    ia = m.add_vertex(0.0, wall_t, gusset_h)
    m1 = m.add_vertex(relief, g_end, 0.0)
    ma = m.add_vertex(relief, wall_t, gusset_h)
    o0 = m.add_vertex(wall_t, wall_t, 0.0)
    o1 = m.add_vertex(wall_t, g_end, 0.0)
    oa = m.add_vertex(wall_t, wall_t, gusset_h)
    m.add_tri(ia, i1, i0)          # -X face
    m.add_tri(oa, o0, o1)          # +X face
    m.add_quad(ia, ma, m1, i1)     # sloped hypotenuse left half (+Y, +Z)
    m.add_quad(ma, oa, o1, m1)     # sloped hypotenuse right half (+Y, +Z)

    #    Gusset 2: Y in [0, 4], X in [4, 32], Z from 32 (at X=4) tapering to 0 (at X=32)
    i0 = m.add_vertex(wall_t, 0.0, 0.0)
    i1 = m.add_vertex(g_end, 0.0, 0.0)
    ia = m.add_vertex(wall_t, 0.0, gusset_h)
    m1 = m.add_vertex(g_end, relief, 0.0)
    ma = m.add_vertex(wall_t, relief, gusset_h)
    o0 = m.add_vertex(wall_t, wall_t, 0.0)
    o1 = m.add_vertex(g_end, wall_t, 0.0)
    oa = m.add_vertex(wall_t, wall_t, gusset_h)
    m.add_tri(ia, i0, i1)          # -Y face
    m.add_tri(oa, o1, o0)          # +Y face
    m.add_quad(ia, i1, m1, ma)     # sloped hypotenuse left half (+X, +Z)
    m.add_quad(ma, m1, o1, oa)     # sloped hypotenuse right half (+X, +Z)

    return m.validate_and_write_stl(stl_path)


if __name__ == "__main__":
    out_stl = pathlib.Path(__file__).resolve().parent / "tapo_c210_outer_corner_bracket.stl"
    print(build_tapo_c210_outer_corner_bracket(out_stl))
