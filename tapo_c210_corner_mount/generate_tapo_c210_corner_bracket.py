"""Parametric watertight binary STL generator for the Tapo C210 corner bracket.

Generates a compact 45-degree corner bridge (106x106 mm footprint) with two independent rectangular vertical wall tabs
(for 3M Medium Command Strips), two taller 20x32x4 mm triangular gussets, and
two 3.3 mm self-tapping pilot holes (sized for ~3.5 mm / #6 drywall screws)
with bottom-entry 0.5 mm lead-in chamfers and 10 mm OD bosses.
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
            header = b"Tapo C210 Corner Bridge Bracket (mm)".ljust(80, b"\x00")[:80]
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
    if len(idx) == 3:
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


def build_tapo_c210_corner_bracket(stl_path: pathlib.Path) -> str:
    m = MeshBuilder()

    wall_t = 4.0
    shelf_t = 4.5
    tab_h = 50.0
    tab_start = 76.0
    tab_end = 106.0
    gusset_t = 4.0
    gusset_s = 20.0   # horizontal reach onto bridge
    gusset_h = 32.0   # vertical height up wall tab

    back_k = 84.0
    front_k = 109.5
    b_wall = back_k - wall_t   # 80.0
    f_wall = front_k - wall_t  # 105.5

    cx, cy = 48.0, 48.0
    hole_spacing = 38.0
    hole_r = 1.65     # 3.3 mm self-tapping pilot hole for ~3.5 mm (#6) drywall screws
    boss_r = 5.0      # 10.0 mm OD boss -> 3.35 mm wall thickness
    boss_h = 3.5      # 4.5 mm shelf + 3.5 mm boss = 8.0 mm total engagement
    sq_half = 5.5
    d = (hole_spacing * 0.5) / math.sqrt(2.0)
    h1x, h1y = cx - d, cy + d
    h2x, h2y = cx + d, cy - d

    s1x0, s1x1, s1y0, s1y1 = h1x - sq_half, h1x + sq_half, h1y - sq_half, h1y + sq_half
    s2x0, s2x1, s2y0, s2y1 = h2x - sq_half, h2x + sq_half, h2y - sq_half, h2y + sq_half

    # Tab 1 (Wall 1): X in [76, 106], Y in [0, 4], Z in [-4.5, 50]
    t1x = [tab_start, b_wall, b_wall + gusset_t, f_wall, tab_end]
    for i in range(len(t1x) - 1):
        add_rect_z(m, t1x[i], t1x[i + 1], 0.0, wall_t, -shelf_t, False)
        add_rect_z(m, t1x[i], t1x[i + 1], 0.0, wall_t, tab_h, True)
        add_wall_z(m, t1x[i], 0.0, t1x[i + 1], 0.0, -shelf_t, 0.0)
        add_wall_z(m, t1x[i], 0.0, t1x[i + 1], 0.0, 0.0, gusset_h)
        add_wall_z(m, t1x[i], 0.0, t1x[i + 1], 0.0, gusset_h, tab_h)
        if i == 1:
            add_wall_z(m, t1x[i + 1], wall_t, t1x[i], wall_t, gusset_h, tab_h)
        elif i == 2:
            add_wall_z(m, t1x[i + 1], wall_t, t1x[i], wall_t, 0.0, gusset_h)
            add_wall_z(m, t1x[i + 1], wall_t, t1x[i], wall_t, gusset_h, tab_h)
        else:
            add_wall_z(m, t1x[i + 1], wall_t, t1x[i], wall_t, -shelf_t, 0.0)
            add_wall_z(m, t1x[i + 1], wall_t, t1x[i], wall_t, 0.0, gusset_h)
            add_wall_z(m, t1x[i + 1], wall_t, t1x[i], wall_t, gusset_h, tab_h)

    for z0, z1 in ((-shelf_t, 0.0), (0.0, gusset_h), (gusset_h, tab_h)):
        add_wall_z(m, tab_start, wall_t, tab_start, 0.0, z0, z1)
        add_wall_z(m, tab_end, 0.0, tab_end, wall_t, z0, z1)

    # Tab 2 (Wall 2): Y in [76, 106], X in [0, 4], Z in [-4.5, 50]
    t2y = [tab_start, b_wall, b_wall + gusset_t, f_wall, tab_end]
    for i in range(len(t2y) - 1):
        add_rect_z(m, 0.0, wall_t, t2y[i], t2y[i + 1], -shelf_t, False)
        add_rect_z(m, 0.0, wall_t, t2y[i], t2y[i + 1], tab_h, True)
        add_wall_z(m, 0.0, t2y[i + 1], 0.0, t2y[i], -shelf_t, 0.0)
        add_wall_z(m, 0.0, t2y[i + 1], 0.0, t2y[i], 0.0, gusset_h)
        add_wall_z(m, 0.0, t2y[i + 1], 0.0, t2y[i], gusset_h, tab_h)
        if i == 1:
            add_wall_z(m, wall_t, t2y[i], wall_t, t2y[i + 1], gusset_h, tab_h)
        elif i == 2:
            add_wall_z(m, wall_t, t2y[i], wall_t, t2y[i + 1], 0.0, gusset_h)
            add_wall_z(m, wall_t, t2y[i], wall_t, t2y[i + 1], gusset_h, tab_h)
        else:
            add_wall_z(m, wall_t, t2y[i], wall_t, t2y[i + 1], -shelf_t, 0.0)
            add_wall_z(m, wall_t, t2y[i], wall_t, t2y[i + 1], 0.0, gusset_h)
            add_wall_z(m, wall_t, t2y[i], wall_t, t2y[i + 1], gusset_h, tab_h)

    for z0, z1 in ((-shelf_t, 0.0), (0.0, gusset_h), (gusset_h, tab_h)):
        add_wall_z(m, 0.0, tab_start, wall_t, tab_start, z0, z1)
        add_wall_z(m, wall_t, tab_end, 0.0, tab_end, z0, z1)

    # Diagonal bridge (Z: -4.5..0) with 2 self-tapping bosses
    add_hole_square(m, h1x, h1y, hole_r, boss_r, boss_h, s1x0, s1x1, s1y0, s1y1, -shelf_t, 0.0)
    add_hole_square(m, h2x, h2y, hole_r, boss_r, boss_h, s2x0, s2x1, s2y0, s2y1, -shelf_t, 0.0)

    g1x0, g1x1, g1y0, g1y1 = b_wall, b_wall + gusset_t, wall_t, wall_t + gusset_s
    g2y0, g2y1, g2x0, g2x1 = b_wall, b_wall + gusset_t, wall_t, wall_t + gusset_s
    add_rect_z(m, g1x0, g1x1, g1y0, g1y1, -shelf_t, False)
    add_rect_z(m, g2x0, g2x1, g2y0, g2y1, -shelf_t, False)

    add_poly_z(m, [(g1x1, wall_t), (f_wall, wall_t), (s2x1, s2y1), (s2x1, s2y0), (g1x1, g1y1)], -shelf_t, 0.0)
    add_poly_z(m, [(g1x0, wall_t), (g1x0, g1y1), (g1x1, g1y1), (s2x1, s2y0), (s2x0, s2y0)], -shelf_t, 0.0)
    add_poly_z(
        m,
        [(f_wall, wall_t), (wall_t, f_wall), (s1x1, s1y1), (s1x1, s1y0), (s1x0, s1y0), (s2x0, s2y0), (s2x0, s2y1), (s2x1, s2y1)],
        -shelf_t,
        0.0,
    )
    add_poly_z(m, [(wall_t, g2y1), (g2x1, g2y1), (s1x1, s1y1), (wall_t, f_wall)], -shelf_t, 0.0)
    add_poly_z(m, [(wall_t, g2y0), (s1x0, s1y0), (s1x0, s1y1), (s1x1, s1y1), (g2x1, g2y1), (g2x1, g2y0)], -shelf_t, 0.0)

    add_wall_z(m, f_wall, wall_t, wall_t, f_wall, -shelf_t, 0.0)
    add_wall_z(m, wall_t, b_wall, s1x0, s1y0, -shelf_t, 0.0)
    add_wall_z(m, s1x0, s1y0, s2x0, s2y0, -shelf_t, 0.0)
    add_wall_z(m, s2x0, s2y0, b_wall, wall_t, -shelf_t, 0.0)

    # Two 20x32x4 mm triangular gussets
    i0 = m.add_vertex(g1x0, g1y0, 0.0)
    i1 = m.add_vertex(g1x0, g1y1, 0.0)
    ia = m.add_vertex(g1x0, g1y0, gusset_h)
    o0 = m.add_vertex(g1x1, g1y0, 0.0)
    o1 = m.add_vertex(g1x1, g1y1, 0.0)
    oa = m.add_vertex(g1x1, g1y0, gusset_h)
    m.add_tri(ia, i1, i0)
    m.add_tri(oa, o0, o1)
    m.add_quad(ia, oa, o1, i1)

    i0 = m.add_vertex(g2x0, g2y0, 0.0)
    i1 = m.add_vertex(g2x1, g2y0, 0.0)
    ia = m.add_vertex(g2x0, g2y0, gusset_h)
    o0 = m.add_vertex(g2x0, g2y1, 0.0)
    o1 = m.add_vertex(g2x1, g2y1, 0.0)
    oa = m.add_vertex(g2x0, g2y1, gusset_h)
    m.add_tri(ia, i0, i1)
    m.add_tri(oa, o1, o0)
    m.add_quad(ia, i1, o1, oa)

    return m.validate_and_write_stl(stl_path)


if __name__ == "__main__":
    out_stl = pathlib.Path(__file__).resolve().parent / "tapo_c210_corner_bracket.stl"
    print(build_tapo_c210_corner_bracket(out_stl))
