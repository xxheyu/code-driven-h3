"""A continuous cliff before contact, independent rigid fragments afterwards."""

from functools import lru_cache

import numpy as np
from scipy.spatial import Voronoi

from cvm.action.rig.solve import rot


def face(points):
    x, y = points.T
    d = np.hypot(x, y)
    return (
        -29
        - np.maximum(0, np.abs(x) - 105) * 0.39
        + np.minimum(d / 165, 1)
        * (
            11 * np.sin(0.051 * x + 0.009 * y)
            + 8 * np.cos(0.031 * x - 0.013 * y)
            + 9 * np.sin(0.027 * x - 0.018 * y)
        )
    )


def rough_stone(xy, mid):
    """Subdivide each edge identically on both sides of a developing crack.

    Two continuous shears bend the shared seam. The same height field on
    every face lets strata span many pieces before they separate.
    """
    edge = (
        xy[:, None] * np.arange(6, 0, -1)[None, :, None]
        + np.roll(xy, -1, axis=0)[:, None] * np.arange(6)[None, :, None]
    ) / 6
    rim = edge.reshape(-1, 2)
    n = len(rim)
    centre = np.r_[mid, face(mid[None])[0] - 48]
    rings = np.arange(1, 6)[:, None, None] * 0.2
    uv = np.vstack([mid[None], (mid + rings * (rim - mid)).reshape(-1, 2)])
    x, y = uv.T
    x += 5.6 * np.sin(y / 16.3) + 1.8 * np.sin(y / 5.2)
    y += 5.4 * np.sin(x / 18.7) + 1.9 * np.sin(x / 4.3)
    d = np.clip((np.hypot(x, y) - 70) / 145, 0.18, 1)
    z = face(uv) + d * (
        6 * np.sin(0.09 * x - 0.051 * y)
        + 3 * np.sin(0.16 * x + 0.19 * y)
        + 1.3 * np.sin(0.37 * x - 0.53 * y)
    )
    front = np.column_stack([x, y, z])
    # An uneven heel, recessed and slightly tapered, casts a new shadow
    # on the back wall as the fragments lift away.
    back = front[-n:].copy()
    back[:, :2] = 0.88 * back[:, :2] + 0.12 * mid
    back[:, 2] -= 101 + 14 * np.sin(back[:, 0] / 24)
    verts = np.vstack([front, back, centre - [1, 2, 66]])
    faces = []
    for j in range(n):
        k = (j + 1) % n
        faces.append([0, 1 + j, 1 + k])
        for layer in range(5):
            a = 1 + layer * n + j
            b = 1 + layer * n + k
            faces.extend([[a, a + n, b + n], [a, b + n, b]])
        faces.append([len(verts) - 1, 1 + 5 * n + k, 1 + 5 * n + j])
    return centre, (((verts - centre) * 0.999).tolist(), faces)


@lru_cache(None)
def fracture():
    rng = np.random.default_rng(253)
    sites = np.vstack(
        [
            rng.uniform([-470, -430], [460, 430], (57, 2)),
            rng.normal(0, 87, (23, 2)),
            rng.uniform([-430, -334], [433, 344], (122, 2)),
            rng.normal([0, -20], [106, 108], (71, 2)),
        ]
    )
    guard = np.arange(-600, 660, 120)
    anchors = np.vstack([np.column_stack([guard * 0 + side, guard]) for side in (-594, 594)])
    grid = Voronoi(np.vstack([sites, anchors, anchors[:, ::-1]]))
    pieces = {}
    for i in range(len(sites)):
        ids = grid.regions[grid.point_region[i]]
        if -1 in ids:
            raise ValueError("Open fracture cell")
        xy = grid.vertices[ids] @ np.array([[1.0, -0.18], [0.27, 1.69]])
        mid = xy.mean(axis=0)
        delta = xy - mid
        xy = xy[np.argsort(np.arctan2(delta[:, 1], delta[:, 0]))]
        pieces[f"slab{i}"] = rough_stone(xy, mid)
    return pieces


def indentation(time):
    """Depth behind the original cliff plane, in centimetres."""
    return np.interp(time, [84.94, 85.27, 86.1, 88, 92, 95], [0, 34, 62, 69, 45, 0])


def break_wall(shot, shapes):
    rng = np.random.default_rng(312)
    for key, (mid, mesh) in fracture().items():
        shapes[key] = mesh
        x, y, _ = mid
        r = max(1.0, np.hypot(x, y))
        u, v = x / r, y / r
        delay = r / 64 + 0.28 * rng.random()
        t = np.maximum(shot.t - 85 - delay, 0)
        speed = rng.uniform(3.9, 10.4)
        lateral = (0.73 * u + 0.36 * np.sign(x)) * speed
        # Around the body the broken pieces move into the cliff first.
        # Then the two sides peel apart under their own weight.
        zspeed = speed * (0.44 if r < 140 else 0.88)
        recoil = -np.exp(-(((shot.t - 85.47) / 0.64) ** 2)) * 18 * np.exp(-r / 121)
        dz = recoil + zspeed * t
        if r < 130:
            dz -= 0.92 * speed * np.minimum(10, t)
        # The slab directly behind the stuntman recedes with him,
        # while the surrounding ring kicks forwards into the light.
        dz -= recoil * (shot.t < 85)
        inside = np.clip((168 - np.hypot(1.55 * x, y)) / 63, 0, 1)
        dz -= inside * indentation(np.minimum(shot.t, 88)) * 1.28
        shift = np.column_stack([lateral * t, 0.53 * speed * v * t - 0.95 * t * t, dz])
        angle = rot("ZYX", t * rng.uniform(-3.2, 3.7), t * rng.uniform(-5, 4), t * rng.uniform(-3.8, 5))
        shot.props.put(key, mid + [-12, 1218, 0] + shift, angle, shade=0.292 + 0.024 * (len(mesh[0]) % 4))
