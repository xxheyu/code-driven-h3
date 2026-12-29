"""Transport the roll angle through a shot, preserving the orientation of planted hands."""

import numpy as np
from scipy.spatial.transform import Rotation


def transport(axis, hint, locked=None):
    """Select a continuous tangent to unit directions, with exact locked normals.

    The shortest rotations between successive directions supply zero-twist
    frames. Solve the remaining angle on a circle, so a nearly parallel
    hint cannot reverse a palm between two pictures.
    """
    axis = np.asarray(axis)
    hint = hint - (axis * hint).sum(1, keepdims=True) * axis
    length = np.linalg.norm(hint, axis=1)
    fixed = np.zeros(len(axis), bool) if locked is None else locked
    strength = np.minimum(length / 0.75, 1.0)
    p, q = axis[:-1], axis[1:]
    dot = np.clip((p * q).sum(1), -1, 1)
    if (dot <= -0.99999).any() or (length[fixed] < 1.0e-6).any():
        raise ValueError("Invalid axial constraint")
    swing = Rotation.from_quat(np.column_stack((np.cross(p, q), 1 + dot))).as_matrix()
    x = np.empty_like(axis)
    x[0] = np.cross(axis[0], np.eye(3)[np.argmin(abs(axis[0]))])
    x[0] /= np.linalg.norm(x[0])
    for k, matrix in enumerate(swing):
        x[k + 1] = matrix @ x[k]
    z = np.cross(axis, x)
    angle = np.arctan2((hint * z).sum(1), (hint * x).sum(1))
    # Coarse circular dynamic program. Axis swing and roll share a budget.
    grid = np.arange(72) * np.pi / 36
    choices = np.broadcast_to(grid, (len(axis), len(grid))).copy()
    choices[fixed] = angle[fixed, None]
    cost = 2 * strength[:, None] * (1 - np.cos(choices - angle[:, None]))
    pred = np.zeros_like(cost, dtype=int)
    limit = np.minimum(
        0.93, 2 * np.arccos(np.minimum(1, np.cos(np.deg2rad(44.8)) / np.sqrt(0.5 * (1 + dot))))
    )
    delta = np.abs(grid[:, None] - grid)
    wrap = np.minimum(delta, 2 * np.pi - delta)
    for t in range(1, len(axis)):
        step = wrap
        if fixed[t] or fixed[t - 1]:
            delta = np.abs(choices[t - 1, :, None] - choices[t]) % (2 * np.pi)
            step = np.minimum(delta, 2 * np.pi - delta)
        energy = cost[t - 1, :, None] + 1.04 * step**2 + 180 * np.maximum(0, step - limit[t - 1]) ** 2
        pred[t] = energy.argmin(axis=0)
        cost[t] += energy.min(axis=0)
    idx = np.zeros(len(axis), int)
    idx[-1] = cost[-1].argmin()
    for t in range(len(axis) - 1, 0, -1):
        idx[t - 1] = pred[t, idx[t]]
    # Take out grid quantisation with a light symmetric filter, leaving all
    # hard contacts intact. All motion stays on the original unit sphere.
    phi = np.unwrap(choices[np.arange(len(axis)), idx])
    if len(phi) > 2:
        blend = ~fixed[1:-1] & (limit[1:] > 0.75) & (limit[:-1] > 0.75)
        phi[1:-1] += 0.18 * blend * np.diff(phi, n=2)
    return x * np.cos(phi[:, None]) + z * np.sin(phi[:, None])


def empty_palm(axis, hint, support):
    fixed = None
    if support is not None:
        fixed = support[0]
        hint = hint.copy()
        hint[fixed] = [0.0, -1.0, 0.0]
    z = transport(axis, hint, fixed)
    return np.stack((np.cross(axis, z), axis, z), axis=2)


def prepare_support(axis, curl, active):
    """Extend the fingers and turn out over two frames before bearing weight."""
    frames = np.flatnonzero(active)
    diff = abs(np.arange(len(axis))[:, None] - frames[None])
    nearest = frames[diff.argmin(1)]
    w = np.asarray([1.0, 0.37, 0.10, 0.0])[np.minimum(3, diff.min(1))]
    y = axis + w[:, None] * (axis[nearest] - axis)
    return y / np.linalg.norm(y, axis=1, keepdims=True), curl + w * (-0.025 - curl)
