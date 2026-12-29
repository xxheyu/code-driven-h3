"""Reduce collisions on the keyed 3-D tracks without moving planted wrists or feet.

Each moving sample has a radial extent and an affine dependence on its two joints.
The fit adjusts directions on the unit sphere, never independent vertices. Nearby
frames share a penalty on changes of the correction, independently for each shot.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import minimize
from scipy.spatial.distance import cdist
from scipy.spatial.transform import Rotation

from .solve import Player, length, mv, unit
from .stage import vertices


@dataclass
class Limb:
    player: Player
    side: str
    kind: str

    def __post_init__(self):
        p, s = self.player, self.side
        self.arm = self.kind == "arm"
        names = ("Shoulder", "Elbow", "Hand") if self.arm else ("Hip", "Knee", "Ankle")
        self.root, self.mid, self.end = (p.points[s + k] for k in names)
        self.start = p.limb_parts[s, self.kind]
        self.fixed = np.zeros(len(p.t), dtype=bool)
        if self.arm and s in p.supports:
            self.fixed = p.supports[s][0]
        if not self.arm:
            foot = p.parts[self.start + 5][2]
            sole = (foot[:, 1, :3] @ vertices()["shoe"].T).min(1) + foot[:, 1, 3]
            self.fixed = sole < 1.0

    def update(self, middle, end):
        """Rotate segments in their own frames and preserve wrist and sole placement."""
        p, side = self.player, self.side
        change = middle - self.mid
        shift = end - self.end
        m, joint, n, distal = [mat for _, _, mat in p.parts[self.start + 1 : self.start + 5]]
        for part, direction in ((m, middle - self.root), (n, end - middle)):
            a, b = part[:, :3, 1], unit(direction)
            # Shortest arc keeps the old roll about the bone.
            cross = np.cross(a, b)
            half = np.column_stack([cross, 1 + (a * b).sum(1)])
            rot = Rotation.from_quat(half).as_matrix()
            active = (~self.fixed) & (length(cross)[:, 0] > 1e-9)
            part[active, :3, :3] = rot[active] @ part[active, :3, :3]
        joint[:, :3, 3] += change
        n[:, :3, 3] += change
        if self.arm:
            wrist = p.points[side + "Wrist"]
            # The wrist sits 27 cm down the 32.6 cm elbow-to-palm segment.
            delta = change + (shift - change) * (27 / 32.6)
            wrist += delta
            distal[:, :3, 3] += delta
        else:
            distal[:, :3, 3] += shift
            p.points[side + "Toe"] += shift
            p.parts[self.start + 5][2][:, :3, 3] += shift
        self.mid[:] = middle
        self.end[:] = end


def envelope(shot, limbs):
    """Approximate core volumes using overlapping balls inside the visible meshes."""
    xyz, radius, groups, coeff = [], [], [], []

    def add(points, r, player, key, part, j=0, a=0.0, b=0.0):
        xyz.append(points)
        groups.append((player, key, part))
        radius.append(r)
        coeff.append((j, a, b))

    for p in shot.people.values():
        for geom, _, m in p.parts:
            if geom in ("head", "chest", "pelvis"):
                pos = m[:, :3, 3]
                if geom == "head":
                    add(pos, 9.1, p, "core", "head")
                    add(pos + 4 * m[:, :3, 1], 8, p, "core", "head")
                    continue
                sections = (
                    ((10, 3.8, 8.4), (22, 6, 10.0), (31, 6.4, 10.5))
                    if geom == "chest"
                    else ((4, 5.2, 10),)
                )
                for h, w, r in sections:
                    for dx in (-w, 0.0, w):
                        add(pos + mv(m[:, :3, :3], [dx, h, 0]), r, p, "core", geom)

    for j, limb in enumerate(limbs):
        p, s = limb.player, limb.side
        key = s + limb.kind
        start, mid, end = limb.root, limb.mid, limb.end
        if limb.arm:
            upper = ((6, 5.6), (12, 5.5), (18, 5.2), (24, 4.1), (31, 4.2))
            lower = ((6, 4.8), (12, 4.7), (18, 3.6), (24, 3.2), (29, 3), (34, 4), (38, 3.15))
        else:
            upper = ((8, 8), (14, 8.2), (20, 7.9), (26, 7.4), (32, 6.1), (38, 5.4), (44, 5.9))
            lower = ((6, 5.55), (12, 5.9), (18, 5.7), (24, 4.85), (30, 4), (36, 3.6), (42, 3.4))
            for f in (0.0, 0.39, 0.73, 0.9):
                add(end + f * (p.points[s + "Toe"] - end), 3.9, p, key, "shoe", j, 0.0, 1.0)
        for d, r in upper:
            u = d / upper[-1][0]
            add(
                start + u * (mid - start),
                r,
                p,
                key,
                ("shoulder" if limb.arm else "hip") if d <= 14 else "upper",
                j,
                u,
            )
        for d, r in lower:
            u = d / (32.6 if limb.arm else 44)
            pos = mid + u * (end - mid)
            add(pos, r, p, key, "lower", j, 1 - u, u)

    def enabled(i, j):
        p, member, part = groups[i]
        q, other, region = groups[j]
        if member == other == "core":
            return False
        if p is not q:
            return True
        if member == other:
            return False
        if member == "core":
            if part == "chest" and region == "shoulder":
                return False
            if part == "pelvis" and region == "hip":
                return False
        return True

    allowed = np.array(
        [[i < j and enabled(i, j) for j in range(len(radius))] for i in range(len(radius))]
    )
    return np.stack(xyz, axis=1), np.add.outer(radius, radius), allowed, np.array(coeff)


def interactions(shot, limbs):
    """Keep candidate pairs within 20 cm. Affected limbs may move locally by a few cm."""
    pos, radius, allowed, coef = envelope(shot, limbs)
    a, b = np.where(allowed)
    f, i = np.where(np.stack([cdist(p, p)[a, b] - radius[a, b] for p in pos]) < 20)
    left, right = a[i], b[i]
    d = pos[f, left] - pos[f, right]
    r = radius[left, right]
    return f, d, r, coef[left], coef[right]


def limbs_of(shot):
    return [
        Limb(p, side, kind) for p in shot.people.values() for side in "lr" for kind in ("arm", "leg")
    ]


def overlaps(shot):
    f, d, r, _, _ = interactions(shot, limbs_of(shot))
    residual = np.zeros(len(shot.t))
    np.maximum.at(residual, f, r - np.linalg.norm(d, axis=1))
    return residual


def fit(shot, *, contact_times=(), pins=()):
    """Limit interpenetration and acceleration while respecting planted and pinned limbs."""
    limbs = limbs_of(shot)
    for label, side, kind, start, end in pins:
        for limb in limbs:
            if limb.player is shot.people[label] and limb.side == side and limb.kind == kind:
                limb.fixed = limb.fixed | ((shot.t >= start) & (shot.t <= end))
    f, d, r, u, v = interactions(shot, limbs)
    gap = r - np.linalg.norm(d, axis=1)
    # Correct local overlap and large single-frame reversals only. A planted
    # foot, planted palm and the spine remain fixed throughout this fit.
    width = len(limbs)
    movable = np.zeros((len(shot.t), width), bool)
    for c in (u, v):
        mask = (gap > 1.3) & (c[:, 1:].sum(1) > 0)
        frames = np.clip(f[mask, None] + np.arange(-3, 4), 0, len(shot.t) - 1)
        movable[frames, c[mask, 0, None].astype(int)] = True
    initial = np.stack([np.stack([limb.mid, limb.end], axis=1) for limb in limbs], axis=1)
    acceleration = np.diff(initial, n=2, axis=0)
    for frame, limb in zip(*np.where(length(acceleration).max(axis=(2, 3)) > 17)):
        movable[max(0, frame - 1) : frame + 4, limb] = True
    holds = []
    for start, stop, grabber, palm, target, wrist in shot.grabs:
        # A single grip lasts over several frames. Keep the palm attached as
        # the second hand crosses the holding forearm.
        a, b = (
            next(
                i
                for i, limb in enumerate(limbs)
                if limb.arm and limb.side == side and limb.player is shot.people[label]
            )
            for label, side in [(grabber, palm), (target, wrist)]
        )
        active = (start <= shot.t) & (shot.t <= stop)
        movable[active, a] = movable[active, b] = True
        holds.append((active, a, b))
    movable &= ~np.stack([limb.fixed for limb in limbs], 1)
    if not movable.any():
        return
    indices = np.full(movable.shape, -1)
    indices[movable] = np.arange(movable.sum())

    def influences(c):
        index = indices[f, c[:, 0].astype(int)]
        return np.where(c[:, 1:].sum(1) > 0, index, -1).astype(int)

    i, j = influences(u), influences(v)
    keep = (i >= 0) | (j >= 0)
    i, j = i[keep], j[keep]
    d, r = d[keep], r[keep]
    weights = [np.where((index >= 0)[:, None], c[keep, 1:], 0.0) for c, index in [(u, i), (v, j)]]
    base = np.stack([limb.root for limb in limbs], axis=1)[movable]
    old = initial[movable]
    vectors = np.stack((old[:, 0] - base, old[:, 1] - old[:, 0]), 1)
    lengths = length(vectors)

    def positions(x):
        raw = vectors + x.reshape(vectors.shape)
        axes = unit(raw)
        points = base[:, None] + np.cumsum(axes * lengths, axis=1)
        return points, axes, lengths / length(raw)

    # The authored contacts constrain the neighbouring acceleration fit.
    # Keep the original foot clearance and therefore the timing of steps.
    hit = np.isin(shot.t, contact_times)
    fidelity = 1.0 + 55.0 * np.broadcast_to(hit[:, None], movable.shape)[movable, None, None]
    leg = np.broadcast_to([not obj.arm for obj in limbs], movable.shape)[movable]
    foot = leg & (old[:, 1, 1] < 22)
    limits = np.array([10.0, 13.0])[None, None, :, None]
    ease, repel, grip = 3.3, 188.0, 304.0

    # Attach each grabbing palm to the corresponding wrist throughout the hold.
    grips = [(indices[mask, palm], indices[mask, target]) for mask, palm, target in holds]
    if any(np.any(idx < 0) for pair in grips for idx in pair):
        raise ValueError("Cannot combine grip and support")
    w = np.array([0.6, 1.3])[None, :, None]

    def objective(x):
        new, axes, scale = positions(x)
        shift = new - old
        grad = w * shift * fidelity
        grad[foot, 1, 1] += 36.0 * shift[foot, 1, 1]
        loss = np.sum(grad * shift)
        # Share displacement over time while avoiding a frame-to-frame jerk.
        errors = np.zeros_like(initial)
        errors[movable] = shift
        speed = np.diff(errors, axis=0)
        accel = np.diff(speed, axis=0)
        loss += 1.45 * np.sum(speed**2) + 0.67 * np.sum(accel**2)
        temporal = np.zeros_like(errors)
        temporal[:-1] -= 1.45 * speed
        temporal[1:] += 1.45 * speed
        temporal[:-2] += 0.67 * accel
        temporal[1:-1] -= 1.34 * accel
        temporal[2:] += 0.67 * accel
        # Penalise excess *absolute* acceleration, not velocity. A fast
        # uniform strike is free. Sharp wrist/elbow flips are expensive.
        total_accel = acceleration + accel
        excess = np.maximum(length(total_accel) - limits, 0)
        correction = ease * unit(total_accel) * excess
        loss += ease * np.sum(excess**2)
        temporal[:-2] += correction
        temporal[1:-1] -= 2 * correction
        temporal[2:] += correction
        grad += temporal[movable]
        offset = (
            d
            + np.einsum("nk,nkd->nd", weights[0], shift[i])
            - np.einsum("nk,nkd->nd", weights[1], shift[j])
        )
        dist = length(offset)[:, 0]
        overlap = np.maximum(r - 0.37 - dist, 0.0)
        loss += repel * np.dot(overlap, overlap)
        active = overlap > 0
        force = -repel * unit(offset[active]) * overlap[active, None]
        for idx, val, weight in ((i, force, weights[0]), (j, -force, weights[1])):
            np.add.at(grad, idx[active], val[:, None] * weight[active, :, None])
        for a, b in grips:
            t = 27 / 32.6
            error = shift[a, 1] - (1 - t) * shift[b, 0] - t * shift[b, 1]
            loss += grip * np.sum(error**2)
            grad[a, 1] += grip * error
            grad[b, 0] -= grip * (1 - t) * error
            grad[b, 1] -= grip * t * error
        # Back-propagate through both unit-length directions.
        grad[:, 0] += grad[:, 1]
        grad = scale * (grad - axes * (axes * grad).sum(2, keepdims=True))
        return loss, 2 * grad.ravel()

    result = minimize(
        objective,
        np.zeros(vectors.size),
        jac=True,
        method="L-BFGS-B",
        options={"maxiter": 145, "ftol": 1e-9},
    )
    final = initial.copy()
    final[movable] = positions(result.x)[0]
    if not np.isfinite(final).all():
        raise ValueError(f"Nonfinite pose near frame {shot.t[0]}")
    for index, limb in enumerate(limbs):
        limb.update(final[:, index, 0], final[:, index, 1])
