"""Place 3 universal rear J-hooks flat on Z = 0 inside the empty window of a Left frame half
STL so the Left frame half + all 3 hooks can print together in a single Bambu Lab A1 mini job.
"""

from __future__ import annotations

import os
import struct
import sys
from collections import Counter

import numpy as np


def _read_stl(path):
    with open(path, "rb") as f:
        f.read(80)
        n = struct.unpack("<I", f.read(4))[0]
        data = np.frombuffer(f.read(n * 50), dtype=[("n", "3f4"), ("v", "9f4"), ("a", "u2")])
    return data["n"].copy(), data["v"].reshape(-1, 3, 3).copy()


def _write_stl(path, normals, verts, header="Combined print plate"):
    hdr = header.encode("ascii")[:80].ljust(80, b"\x00")
    n = len(verts)
    out = np.empty(n, dtype=[("n", "3f4"), ("v", "9f4"), ("a", "u2")])
    out["n"] = normals
    out["v"] = verts.reshape(n, 9)
    out["a"] = 0
    with open(path, "wb") as f:
        f.write(hdr)
        f.write(struct.pack("<I", n))
        f.write(out.tobytes())


DEFAULT_6HOOK_POSITIONS = [
    (-112.0, -16.0), (-76.0, -16.0), (-40.0, -16.0),
    (-112.0,  16.0), (-76.0,  16.0), (-40.0,  16.0),
]


def combine_left_and_hooks(left_stl: str, hook_stl: str, out_stl: str, hook_positions=None):
    if hook_positions is None:
        hook_positions = DEFAULT_6HOOK_POSITIONS
    ln, lv = _read_stl(left_stl)
    hn, hv = _read_stl(hook_stl)

    # Ensure hook sits at Z_min = 0 and centered in X/Y before placing
    h_mn = hv.reshape(-1, 3).min(axis=0)
    h_mx = hv.reshape(-1, 3).max(axis=0)
    h_cx = 0.5 * (h_mn[0] + h_mx[0])
    h_cy = 0.5 * (h_mn[1] + h_mx[1])
    h_base_z = h_mn[2]

    all_n = [ln]
    all_v = [lv]
    for xc, yc in hook_positions:
        shifted = hv.copy()
        shifted[:, :, 0] += (xc - h_cx)
        shifted[:, :, 1] += (yc - h_cy)
        shifted[:, :, 2] -= h_base_z
        all_n.append(hn.copy())
        all_v.append(shifted)

    cn = np.vstack(all_n)
    cv = np.vstack(all_v)
    _write_stl(out_stl, cn, cv, f"Left frame half + {len(hook_positions)} universal J-hooks (plate)")

    # Validate
    vert_map = {}
    edge_counts = Counter()

    def vid(p):
        k = (round(float(p[0]), 4), round(float(p[1]), 4), round(float(p[2]), 4))
        if k not in vert_map:
            vert_map[k] = len(vert_map)
        return vert_map[k]

    for tri in cv:
        a, b, c = vid(tri[0]), vid(tri[1]), vid(tri[2])
        for e0, e1 in ((a, b), (b, c), (c, a)):
            edge_counts[(min(e0, e1), max(e0, e1))] += 1
    boundary = sum(1 for c in edge_counts.values() if c == 1)
    non_man = sum(1 for c in edge_counts.values() if c > 2)
    mn = cv.reshape(-1, 3).min(axis=0)
    mx = cv.reshape(-1, 3).max(axis=0)
    vol = float((np.einsum("ij,ij->i", cv[:, 0], np.cross(cv[:, 1], cv[:, 2])) / 6.0).sum() / 1000.0)
    print(
        f"{os.path.basename(out_stl)}: tris={len(cv)}, vol={vol:.2f} cm^3, "
        f"bbox=({mx[0]-mn[0]:.1f} x {mx[1]-mn[1]:.1f} x {mx[2]-mn[2]:.1f}) mm, "
        f"Z=[{mn[2]:.2f}, {mx[2]:.2f}], boundary={boundary}, non_manifold={non_man}"
    )


if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    if len(sys.argv) == 4:
        combine_left_and_hooks(sys.argv[1], sys.argv[2], sys.argv[3])
    else:
        combine_left_and_hooks(
            os.path.join(here, "camry_2025_ca_pokemon_frame_left.stl"),
            os.path.join(here, "camry_2025_rear_j_hook.stl"),
            os.path.join(here, "camry_2025_ca_pokemon_frame_left_with_6hooks_plate.stl"),
        )
