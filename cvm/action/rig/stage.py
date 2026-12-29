"""Scene construction and motion samples shared by preview and Blender."""

import json
from functools import lru_cache
from pathlib import Path

import numpy as np

from .shapes import profiles
from .solve import Geometry, camera, project, rot


def lathe(rows, sides=18, flutes=0):
    vertices = []
    faces = []
    for i, (y, rx, rz, dx) in enumerate(rows):
        for j, a in enumerate(np.arange(sides) * np.pi * 2 / sides):
            r = 1 + flutes * np.sin(9 * a + 2 * y)
            vertices.append((dx + r * rx * np.cos(a), y, r * rz * np.sin(a)))
            if i:
                s = (i - 1) * sides
                v = s + j
                u = s + (j + 1) % sides
                faces.append([v, v + sides, u + sides, u])
    end = (len(rows) - 1) * sides
    faces += [list(range(sides)), [end + j for j in reversed(range(sides))]]
    return vertices, faces


def models():
    m = profiles().copy()
    m["ball"] = lathe([(np.sin(h), np.cos(h), np.cos(h), 0) for h in np.linspace(-1.51, 1.51, 15)], 24)
    m["digit"] = lathe(
        [
            (y, r, r, 0)
            for y, r in [
                (-0.25, 0.12),
                (-0.2, 0.7),
                (-0.102, 0.93),
                (0.0001, 1),
                (0.42, 0.92),
                (0.87, 0.94),
                (0.99, 0.9),
                (1.17, 0.65),
                (1.24, 0.15),
            ]
        ],
        10,
    )
    m["rod"] = lathe([(0, 0.865, 0.865, 0), (0.02, 1, 1, 0), (0.98, 1, 1, 0), (1, 0.865, 0.865, 0)])
    m["cube"] = (
        [
            [-0.5, -0.5, -0.5],
            [0.5, -0.5, -0.5],
            [0.5, 0.5, -0.5],
            [-0.5, 0.5, -0.5],
            [-0.5, -0.5, 0.5],
            [0.5, -0.5, 0.5],
            [0.5, 0.5, 0.5],
            [-0.5, 0.5, 0.5],
        ],
        [[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [2, 3, 7, 6], [0, 4, 7, 3], [1, 2, 6, 5]],
    )
    m["ridge"] = lathe(
        [
            (0, 1, 1, 0),
            (0.35, 0.78, 0.83, -0.1),
            (0.75, 0.38, 0.48, 0.08),
            (0.92, 0.21, 0.25, 0.01),
            (1, 0.02, 0.01, -0.04),
        ],
        7,
        0.18,
    )
    return m


class Props(Geometry):
    """Rigid scenery in a single take, independent of the ground support solver."""

    def box(self, position, dimensions, shade=0.32, spin=0):
        self.put("cube", position, rot("Z", float(spin)) if spin else None, dimensions, shade)


@lru_cache(None)
def vertices():
    return {k: np.array(v[0]) for k, v in models().items()}


def ground(p):
    """Allow a shoulder, back or hand to carry the weight during inversion."""
    # Lift the whole hierarchy at once to preserve rigid links.
    points = vertices()
    lows = np.stack([(m[:, 1, :3] @ points[g].T).min(1) + m[:, 1, 3] for g, _, m in p.parts])
    lift = np.maximum(-lows.min(0), 0)
    for _, _, mat in p.parts:
        mat[:, 1, 3] += lift
    for pos in p.points.values():
        pos[:, 1] += lift


class Shot:
    """A camera and performers on a single continuous frame axis."""

    def __init__(self, t, lens, **people):
        self.t = t
        self.view = camera(t, lens)
        # A low angle can go through the floor between two lens keys.
        # The Blender near plane is 2.2 cm from the lens.
        heights = self.view[0][:, 1]
        if not np.isfinite(heights).all() or heights.min() < 3:
            raise ValueError(f"Camera too close to floor near frame {t[np.argmin(heights)]}")
        self.people = people
        self.grabs = []
        self.pins = ()
        self.props = Props(t)
        for player in self.people.values():
            player.hands()
            ground(player)


def export(out, name, shots, *, scenery=None, palette=None, extra_shapes=None):
    """Write one transform per rigid part per frame. No geometry or pose interpolation on cuts."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    frames = np.concatenate([shot.t for shot in shots])
    if len(np.unique(frames)) != len(frames) or not (np.diff(frames) == 1).all():
        raise ValueError("Missing or repeated motion frame")
    view = [np.concatenate(channel) for channel in zip(*(shot.view for shot in shots))]
    static = scenery.parts if scenery is not None else ()
    shapes = {**models(), **(extra_shapes or {})}
    palette = {"a": 0.94, "b": 0.81, "set": 1.0, **(palette or {})}
    nodes = []
    transforms = []
    seen = {}
    tracked = {}
    for geom, shade, mat in static:
        nodes.append([geom, shade])
        transforms.append(np.repeat(mat, len(frames), 0))
    for shot in shots:
        at = shot.t - frames[0]
        for label, player in {**shot.people, "set": shot.props}.items():
            indices = {}
            for geom, shade, matrix in player.parts:
                j = indices.get((geom, shade), 0)
                indices[geom, shade] = j + 1
                ident = (label, geom, shade, j)
                if ident not in seen:
                    seen[ident] = len(nodes)
                    tint = palette[label]
                    nodes.append([geom, shade * tint])
                    transforms.append(np.zeros((len(frames), 4, 4)))
                transforms[seen[ident]][at] = matrix
            for key, xyz in player.points.items():
                pos = project(shot.view, xyz)
                track = tracked.setdefault(label + "_" + key, np.full((len(frames), 5), np.nan))
                track[at] = np.column_stack([xyz, pos])
    m = np.stack(transforms, axis=1).astype(np.float32)
    if not np.isfinite(m).all():
        raise ValueError("Nonfinite transforms")
    active = m[:, :, 3, 3] > 0
    determinants = np.linalg.det(m[:, :, :3, :3])
    if (determinants[active] < 1e-9).any():
        raise ValueError("Invalid transform")
    shapes = {g: shapes[g] for g, _ in nodes}
    (out / "models.json").write_text(
        json.dumps(dict(nodes=nodes, shapes=shapes, theme=name), separators=(",", ":"))
    )
    np.savez(
        out / "motion.npz",
        frames=frames,
        eye=view[0],
        basis=view[1],
        span=view[2],
        transform=m,
        **tracked,
    )
    return frames
