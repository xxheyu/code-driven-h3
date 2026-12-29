"""Signed hand/foot clearance from a target's convex hull, in centimetres."""

from functools import lru_cache

import numpy as np
from scipy.spatial import ConvexHull

from .stage import vertices


@lru_cache(None)
def planes(shape):
    return ConvexHull(vertices()[shape]).equations


def surface(player, limb):
    if limb.endswith("Wrist"):
        first = player.limb_parts[limb[0], "hand"]
        return player.parts[first : first + 16]  # Palm and fifteen finger segments.
    if limb.endswith("Ankle"):
        return [player.parts[player.limb_parts[limb[0], "leg"] + 5]]
    shape = "pelvis" if limb == "hip" else limb
    return [next(part for part in player.parts if part[0] == shape)]


def gap(parts, target, i):
    points = np.vstack(
        [vertices()[kind] @ matrix[i, :3, :3].T + matrix[i, :3, 3] for kind, _, matrix in parts]
    )
    kind, _, matrix = target
    hull = planes(kind)
    normal = hull[:, :3] @ np.linalg.inv(matrix[i, :3, :3])
    distances = (points - matrix[i, :3, 3]) @ normal.T + hull[:, 3]
    distances /= np.linalg.norm(normal, axis=1)
    return float(distances.max(axis=1).min())


def contacts(shot, events, offset):
    result = []
    for time, attack, target in events:
        if not shot.t[0] <= time <= shot.t[-1]:
            continue
        a, limb = attack.split("_")
        b, body = target.split("_")
        i = int(abs(shot.t - time).argmin())
        parts = surface(shot.people[a], limb)
        (hit,) = surface(shot.people[b], body)
        distance = gap(parts, hit, i)
        result.append(dict(frame=offset + i, part=attack, target=target, clearance_cm=round(distance, 2)))
    return result
