"""Common controls for the four martial arts takes. Distances are in cm."""

import numpy as np

from cvm.action.rig.solve import keys, mv
from cvm.action.rig.stage import Props


def row(t, *parts):
    return np.column_stack((t, *parts))


def sample(t, x, f):
    if len(x) == 1:
        return x[0]
    return np.array([np.interp(f, t, v) for v in x.T])


def separate(t, left, right):
    return row(t, keys(t, left), keys(t, right))


def anchored(t, home, keys_at):
    """Carry a hand with its shoulder except on contact, when its target
    is attached to the other performer's body. Specify offsets at the
    extrema to avoid a drifting wrist on the way into a punch.
    """
    data = []
    for f, offset in keys_at:
        shift = np.array(offset) if np.ndim(offset) == 1 else sample(t, offset - home, f)
        data.append((f, *shift))
    return home + keys(t, data)


def relative(t, root, offsets):
    centre = keys(t, root)[:, :3]
    return row(t, *(centre + p for p in np.split(keys(t, offsets), 2, axis=1)))


def box_group(obj, base, rotation, pieces):
    for local, size, color in pieces:
        obj.put("cube", base + mv(rotation, local), rotation, size, color)


def room(kind):
    env = Props([0])
    box = env.box
    box([0, -4, 0], [4800, 8, 4500], 0.42)
    if kind == "chair":
        box([0, 218, -385], [3000, 440, 14], 0.34)
        for x in range(-880, 880, 385):
            box([x, 158, -372], [148, 173, 10], 0.21)
            for dx in [-31, 31]:
                box([x + dx, 158, -360], [58, 153, 12], 0.285)
                for y in range(98, 229, 17):
                    box([x + dx, y, -351], [52, 9, 6], 0.315)
            box([x, 67, -353], [155, 10, 54], 0.4)
        box([0, 11, -372], [2800, 22, 25], 0.25)
        return env
    box([0, 188, -603], [2600, 389, 26], 0.23)
    for x in range(-820, 906, 145):
        box([x, 201, -540], [17, 402, 18], 0.32)
        box([x + 72, 220, -571], [115, 202, 16], 0.47)
        for dx in [0, 27, 54, 81, 108]:
            box([x + 18 + dx, 220, -561], [4, 202, 5], 0.21)
        for y in [117, 171, 223, 276, 320]:
            box([x + 72, y, -561], [117, 5, 6], 0.26)
    for y in [6, 95, 351]:
        box([0, y, -555], [2350, 9, 24], 0.31)
    if kind == "hall":
        for x in [-400, -183, 110, 360]:
            box([x, 44, -372], [55, 9, 55], 0.31)
            box([x, 77, -395], [55, 65, 9], 0.34)
            for s in (-1, 1):
                for d in (-1, 1):
                    box([x + 22 * s, 20, -372 + 22 * d], [5, 40, 5], 0.29)
        for i in range(-9, 10):
            box([i * 71, -0.06, 0], [0.61, 0.16, 1500], 0.32)
            box([0, -0.06, i * 71], [1500, 0.16, 0.61], 0.32)
    if kind == "tables":
        for i in range(13):
            x = 273 - i * 31
            box([x, (i + 1) * 17 - 4, -428], [33, 8, 110], 0.28)
            box([x, (i + 1) * 17 + 39, -379], [4, 79, 5], 0.31)
        box([88, 197, -379], [472, 8, 8], 0.3, -28.75)
        box([88, 96, -379], [465, 24, 8], 0.25, -28.75)
    return env
