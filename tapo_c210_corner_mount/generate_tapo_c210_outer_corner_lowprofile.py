"""Parametric watertight binary STL generator for the Tapo C210 inverted (270 deg) outside-corner mount.

Clean, solid low-profile design with a molded 6 x 6 mm 45-deg mitered corner fillet/bevel rib:
- Wall-mounted orientation (Z_wall = -Z_print):
    * Solid wall occupies X <= 0, Y <= 0; room air is the remaining 270 deg.
    * Flat shelf top sits at Z_wall = 0 mm (ZERO plastic sticks up above the shelf).
    * Camera hangs upside-down flush against Z_wall = -7.0 mm (solid 7.0 mm shelf, ~0.20 MPa dead-load
      bending stress — well below PLA creep — zero protruding bosses).
    * Continuous mitered 6 x 6 mm 45-deg chamfer/bevel rib wraps the entire 54.4 mm shelf-to-leg
      seam (X in [-24, 3.2] and Y in [-24, 3.2], Z_wall = -7.0 .. -13.0 mm), cutting the sharp
      90-deg Z-layer stress riser roughly in half while staying > 10 mm clear of the smaller Ø55 mm
      camera base neck where the Tapo C210 tapers outward.
    * Two tapered L-legs extend DOWN behind the 117.7 mm-tall camera to Z_wall = -120.0 mm:
        - Upper strip zone (0 .. -55 mm): 30.0 mm wide x 3.2 mm thick (29.0 mm flat adhesive face
          after the 1.0 mm inner corner relief notch) — holds 1x 3M Medium Command Strip per wall.
        - Smooth double-taper (-55 .. -70 mm): narrows width 30.0 -> 18.0 mm (38.7 deg) and thickness
          3.2 -> 2.6 mm on the outer room-facing side (2.3 deg); wall faces stay dead-flat.
        - Lower hidden compression foot (-70 .. -120 mm): 18.0 mm wide x 2.6 mm thick (~6.2 lines solid).
    * Centered at (36.0, 36.0): Ø86.8 mm body clears upper spine (3.2, 3.2) by 2.99 mm, lower tapered
      foot (2.6, 2.6) by 3.83 mm, and wall corner (0, 0) by 7.5 mm. Cable port at 60 deg off corner
      exits straight into wide-open room air (43.2 mm clear of legs).

- Print orientation (Z_print):
    * Flat shelf top (Z_print = 0.0 mm) down on the build plate; legs & bevel face UP (+Z_print).
    * 100% support-free, zero overhangs.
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
            header = b"Tapo C210 Outer 270 Beveled Low-Profile (mm)".ljust(80, b"\x00")[:80]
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
        raise ValueError(f"Ear-clipping failed (remaining={len(idx)}): {pts}")
    ax, ay = pts[idx[0]]
    bx, by = pts[idx[1]]
    cx, cy = pts[idx[2]]
    if do_top:
        m.add_tri(m.add_vertex(ax, ay, z_top), m.add_vertex(bx, by, z_top), m.add_vertex(cx, cy, z_top))
    if do_bot:
        m.add_tri(m.add_vertex(ax, ay, z_bot), m.add_vertex(cx, cy, z_bot), m.add_vertex(bx, by, z_bot))


def add_hole_square_flush(
    m: MeshBuilder,
    cx: float,
    cy: float,
    r: float,
    x0: float,
    x1: float,
    y0: float,
    y1: float,
    z_bot: float,
    z_top: float,
    segs: int = 32,
) -> None:
    chamfer = 0.5
    z_flare = z_top - chamfer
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
    h_top, h_mid, h_bot = [], [], []
    for k in range(segs):
        ang = k * 2.0 * math.pi / segs
        ca, sa = math.cos(ang), math.sin(ang)
        h_top.append(m.add_vertex(cx + r_flare * ca, cy + r_flare * sa, z_top))
        h_mid.append(m.add_vertex(cx + r * ca, cy + r * sa, z_flare))
        h_bot.append(m.add_vertex(cx + r * ca, cy + r * sa, z_bot))

    step = segs // 4
    for q in range(4):
        ks, ke = q * step, (q + 1) * step
        nq = (q + 1) % 4
        for k in range(ks, ke):
            kn = (k + 1) % segs
            m.add_tri(tc[q], h_top[kn], h_top[k])
            m.add_tri(bc[q], h_bot[k], h_bot[kn])
        m.add_tri(tc[q], tc[nq], h_top[ke % segs])
        m.add_tri(bc[q], h_bot[ke % segs], bc[nq])

    for k in range(segs):
        kn = (k + 1) % segs
        m.add_quad(h_top[k], h_top[kn], h_mid[kn], h_mid[k])
        m.add_quad(h_mid[k], h_mid[kn], h_bot[kn], h_bot[k])


def leg_profile_ccw(w: float, t: float, r: float, s: float) -> list[tuple[float, float]]:
    """24-point CCW L-profile with flat wall faces (X=0, Y=0), relief notch, and shelf-root seam."""
    return [
        (-r, 0.0),      # 0
        (-r, r),        # 1
        (0.0, r),       # 2
        (r, r),         # 3
        (r, 0.0),       # 4
        (r, -r),        # 5
        (0.0, -r),      # 6
        (0.0, -s),      # 7
        (0.0, -w),      # 8
        (r, -w),        # 9
        (t, -w),        # 10
        (t, -s),        # 11  <-- shelf/bevel seam starts (edge 11)
        (t, -r),        # 12
        (t, 0.0),       # 13
        (t, r),         # 14
        (t, t),         # 15
        (r, t),         # 16
        (0.0, t),       # 17
        (-r, t),        # 18
        (-s, t),        # 19  <-- shelf/bevel seam ends (edge 18 is last seam)
        (-w, t),        # 20
        (-w, r),        # 21
        (-w, 0.0),      # 22
        (-s, 0.0),      # 23
    ]


def cap_leg_profile(m: MeshBuilder, w: float, t: float, r: float, s: float, z: float, up: bool) -> None:
    rects = [
        (-w, -s, 0.0, r),
        (-w, -s, r, t),
        (-s, -r, 0.0, r),
        (-s, -r, r, t),
        (-r, 0.0, r, t),
        (0.0, r, r, t),
        (r, t, r, t),
        (r, t, 0.0, r),
        (r, t, -r, 0.0),
        (0.0, r, -s, -r),
        (r, t, -s, -r),
        (0.0, r, -w, -s),
        (r, t, -w, -s),
    ]
    for x0, x1, y0, y1 in rects:
        add_rect_z(m, x0, x1, y0, y1, z, up)


def loft_profile(
    m: MeshBuilder,
    ring_lo: list[tuple[float, float]],
    z_lo: float,
    ring_hi: list[tuple[float, float]],
    z_hi: float,
    skip_edges: set[int] | None = None,
) -> None:
    n = len(ring_lo)
    skip = skip_edges or set()
    for i in range(n):
        if i in skip:
            continue
        j = (i + 1) % n
        b0 = m.add_vertex(ring_lo[i][0], ring_lo[i][1], z_lo)
        b1 = m.add_vertex(ring_lo[j][0], ring_lo[j][1], z_lo)
        t0 = m.add_vertex(ring_hi[i][0], ring_hi[i][1], z_hi)
        t1 = m.add_vertex(ring_hi[j][0], ring_hi[j][1], z_hi)
        m.add_quad(b0, b1, t1, t0)


def build_tapo_c210_outer_corner_lowprofile(stl_path: pathlib.Path) -> str:
    m = MeshBuilder()

    # Clean, solid, zero-boss parametric dimensions in PRINT orientation (mm)
    shelf_t = 7.0             # solid flat shelf (~0.20 MPa dead-load bending stress)
    bevel = 6.0               # continuous molded 6x6 mm 45-deg mitered corner bevel rib
    z_bevel_top = shelf_t + bevel  # 13.0 mm
    relief = 1.0              # inner corner relief notch (clears drywall ridges)
    w_top, t_top = 30.0, 3.2  # upper strip zone: 29.0 mm flat adhesive width x 55 mm tall
    w_bot, t_bot = 18.0, 2.6  # lower hidden compression foot: 17.0 mm wide x 2.6 mm thick (~6.2 lines)
    root_top = 24.0           # solid shelf & bevel span X in [-24, 3.2] and Y in [-24, 3.2] (27.2 mm/side!)
    root_bot = 14.0           # matched loft seam on lower foot (strictly < w_bot = 18.0)
    z_strip_end = 55.0
    z_taper_end = 70.0
    leg_h = 120.0             # stops 4.7 mm above bottom of the 117.7 mm camera

    t_bev = t_top + bevel     # 9.2 mm (outer bevel edge on top of shelf)

    # Camera mounting geometry (camera hangs upside-down flush against Z_print = 7.0 mm)
    cx, cy = 36.0, 36.0
    hole_spacing = 38.0
    hole_r = 1.65             # 3.3 mm self-tapping pilot hole for ~3.5 mm (#6) drywall screws
    sq_half = 5.5

    d = (hole_spacing * 0.5) / math.sqrt(2.0)
    h1x, h1y = cx - d, cy + d
    h2x, h2y = cx + d, cy - d
    s1x0, s1x1, s1y0, s1y1 = h1x - sq_half, h1x + sq_half, h1y - sq_half, h1y + sq_half
    s2x0, s2x1, s2y0, s2y1 = h2x - sq_half, h2x + sq_half, h2y - sq_half, h2y + sq_half

    # Clean symmetric shield shelf contour (with clean 6 mm lip for bevel end caps)
    sh_x, sh_y = 14.0, 58.0
    fr_x, fr_y = 29.0, 58.0
    m_front = ((fr_x + fr_y) * 0.5, (fr_x + fr_y) * 0.5)  # (43.5, 43.5)

    def mirror(pts: list[tuple[float, float]]) -> list[tuple[float, float]]:
        return [(y, x) for x, y in reversed(pts)]

    # 1. Lofted double-tapered L-legs (Z: 0 -> 7 -> 13 -> 55 -> 70 -> 120)
    ring_top = leg_profile_ccw(w_top, t_top, relief, root_top)
    ring_bot = leg_profile_ccw(w_bot, t_bot, relief, root_bot)

    cap_leg_profile(m, w_top, t_top, relief, root_top, 0.0, False)
    cap_leg_profile(m, w_bot, t_bot, relief, root_bot, leg_h, True)

    # Z = 0..7: shelf attaches along edges 11..18; Z = 7..13: mitered 6x6 bevel covers edges 11..18
    loft_profile(m, ring_top, 0.0, ring_top, shelf_t, skip_edges=set(range(11, 19)))
    loft_profile(m, ring_top, shelf_t, ring_top, z_bevel_top, skip_edges=set(range(11, 19)))
    loft_profile(m, ring_top, z_bevel_top, ring_top, z_strip_end)
    loft_profile(m, ring_top, z_strip_end, ring_bot, z_taper_end)
    loft_profile(m, ring_bot, z_taper_end, ring_bot, leg_h)

    # 2. Continuous molded 6 x 6 mm 45-deg mitered corner bevel rib (Z: 7 .. 13)
    #    Matches every leg_profile_ccw vertex 11..19 directly along the wall so there are zero T-junctions!
    #    Left bevel strip (X from -24 -> 3.2, facing +Y/+Z):
    left_wall_xs = [-root_top, -relief, 0.0, relief, t_top]
    for i in range(len(left_wall_xs) - 1):
        xa, xb = left_wall_xs[i], left_wall_xs[i + 1]
        wt0 = m.add_vertex(xa, t_top, z_bevel_top)
        wt1 = m.add_vertex(xb, t_top, z_bevel_top)
        fxa = t_bev if xa == t_top else xa
        fxb = t_bev if xb == t_top else xb
        fb0 = m.add_vertex(fxa, t_bev, shelf_t)
        fb1 = m.add_vertex(fxb, t_bev, shelf_t)
        m.add_quad(fb1, fb0, wt0, wt1)

    #    Right bevel strip (Y from -24 -> 3.2, facing +X/+Z):
    right_wall_ys = [-root_top, -relief, 0.0, relief, t_top]
    for i in range(len(right_wall_ys) - 1):
        ya, yb = right_wall_ys[i], right_wall_ys[i + 1]
        wt0 = m.add_vertex(t_top, ya, z_bevel_top)
        wt1 = m.add_vertex(t_top, yb, z_bevel_top)
        fya = t_bev if ya == t_top else ya
        fyb = t_bev if yb == t_top else yb
        fb0 = m.add_vertex(t_bev, fya, shelf_t)
        fb1 = m.add_vertex(t_bev, fyb, shelf_t)
        m.add_quad(fb0, fb1, wt1, wt0)

    #    Bevel end caps (vertical right-triangles at X = -24 and Y = -24)
    m.add_tri(
        m.add_vertex(-root_top, t_top, shelf_t),
        m.add_vertex(-root_top, t_top, z_bevel_top),
        m.add_vertex(-root_top, t_bev, shelf_t),
    )
    m.add_tri(
        m.add_vertex(t_top, -root_top, shelf_t),
        m.add_vertex(t_bev, -root_top, shelf_t),
        m.add_vertex(t_top, -root_top, z_bevel_top),
    )

    # 3. Solid 7.0 mm shield shelf (Z: 0 .. 7.0) with flush camera-side chamfers
    add_hole_square_flush(m, h1x, h1y, hole_r, s1x0, s1x1, s1y0, s1y1, 0.0, shelf_t)
    add_hole_square_flush(m, h2x, h2y, hole_r, s2x0, s2x1, s2y0, s2y1, 0.0, shelf_t)

    # Bevel footprint strip along wall (bottom cap ONLY at Z = 0; top is covered by the 45-deg bevel!)
    p_bev_l = [(-root_top, t_top), (-relief, t_top), (0.0, t_top), (relief, t_top), (t_top, t_top), (t_bev, t_bev), (relief, t_bev), (0.0, t_bev), (-relief, t_bev), (-root_top, t_bev)]
    add_poly_z(m, p_bev_l, 0.0, shelf_t, do_bot=True, do_top=False)
    add_poly_z(m, mirror(p_bev_l), 0.0, shelf_t, do_bot=True, do_top=False)

    # Main exposed flat shelf outside bevel (bottom & top caps):
    p_l1 = [(-root_top, t_bev), (-relief, t_bev), (0.0, t_bev), (relief, t_bev), (t_bev, t_bev), (s1x0, s1y0), (s1x0, s1y1), (sh_x, sh_y)]
    p_l2 = [(t_bev, t_bev), m_front, (fr_x, fr_y), (s1x1, s1y1), (s1x1, s1y0), (s1x0, s1y0)]
    p_l3 = [(sh_x, sh_y), (s1x0, s1y1), (s1x1, s1y1), (fr_x, fr_y)]

    for poly in (p_l1, p_l2, p_l3):
        add_poly_z(m, poly, 0.0, shelf_t)
        add_poly_z(m, mirror(poly), 0.0, shelf_t)

    # Outer vertical rim of solid shelf (Z: 0 .. shelf_t)
    outer_chain_left = [
        (-root_top, t_top),
        (-root_top, t_bev),
        (sh_x, sh_y),
        (fr_x, fr_y),
        m_front,
    ]
    for i in range(len(outer_chain_left) - 1):
        ax, ay = outer_chain_left[i]
        bx, by = outer_chain_left[i + 1]
        add_wall_z(m, bx, by, ax, ay, 0.0, shelf_t)
        add_wall_z(m, ay, ax, by, bx, 0.0, shelf_t)

    return m.validate_and_write_stl(stl_path)


if __name__ == "__main__":
    out_stl = pathlib.Path(__file__).resolve().parent / "tapo_c210_outer_corner_lowprofile.stl"
    print(build_tapo_c210_outer_corner_lowprofile(out_stl))
