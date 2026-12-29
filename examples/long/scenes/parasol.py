"""Paper canopies rotate, fold and bloom on a stone compass rose."""

from math import pi, cos, sin, sqrt
from .geometry import s, TAU
from .rig import (
    animate,
    box,
    ball,
    rod,
    ring,
    shell,
    pose,
    camera,
    mark,
    RED,
    JADE,
    GOLD,
    CREAM,
    BLACK,
    BROWN,
    SKIN,
)

# quarter turns of the ensemble, x/y radii, folded canopies in stable R J W G order.
STEPS = [
    [
        (0, 4.6, 2.75, ""),
        (1, 3.9, 3.25, "RW"),
        (2, 4.6, 2.6, "JG"),
        (1, 5.3, 2.35, ""),
        (0, 3, 2.8, "RG"),
        (-1, 3.8, 2.95, "JW"),
        (-2, 5, 2.45, ""),
        (-1, 2.8, 2.8, "JG"),
        (0, 5.35, 2.25, ""),
    ],
    [
        (0.5, 5.5, 3.1, ""),
        (-0.5, 3, 2.7, "RJ"),
        (-1.5, 5.45, 2.75, "WG"),
        (-0.5, 4.75, 3, ""),
        (0.5, 3.35, 2.7, "RW"),
        (0.5, 5.65, 2.1, "JG"),
        (1.5, 5.4, 2.85, ""),
        (2.5, 3.7, 3.1, "RG"),
        (3.5, 5.15, 3.1, ""),
    ],
    [
        (2, 2.8, 2.8, "JG"),
        (2, 5.45, 2.2, ""),
        (3, 4, 2.7, "RW"),
        (4, 3.35, 3, ""),
        (4, 5.6, 2.1, "WG"),
        (3, 3.2, 2.9, "RJ"),
        (2, 5.45, 2.65, ""),
        (1, 4.6, 2.65, "RJWG"),
        (0, 3.2, 2.8, ""),
    ],
]


def key(j, t, i):
    row = STEPS[j]
    n = max(0, min(len(row) - 2, int(t / 2.5)))
    q = t - 2.5 * n
    a, b = row[n : n + 2]
    f = 0.43 * s(q, 0.1, 2.38) + 0.57 * s(q, 0.035, 2.5)
    r, x, y = [u + (v - u) * f for u, v in zip(a[:3], b[:3])]
    start, end = [float("RJWG"[i] in m[3]) for m in [a, b]]
    fold = start + (end - start) * s(q, 0.51 + 0.11 * (i % 2), 1.59 + 0.16 * (i % 2))
    angle = (r + i) * pi / 2
    return -x * cos(angle), -y * sin(angle), fold


def paper(c, t, fold):
    # Canvas is pulled down the ribs as the sliding hub descends.
    r = 1.25 - 0.985 * fold
    h = 0.415 + 0.85 * fold
    with pose(yaw=t * 1.8):
        # A fixed profile keeps the folding canopy in a single reusable mesh.
        shell([(-1, 1), (-0.37, 0.62), (-0.08, 0.22), (0, 0)], 0, 0, 0, r, r, h, c, 24)
        ring(0, 0, -h, r, 0.0216 * r, GOLD, n=24)
        ring(0, 0, -0.365 * h, 0.62 * r, 0.0128 * r, GOLD, n=24)
        for k in range(12):
            a = TAU * k / 12
            d, e = r * cos(a), r * sin(a)
            rod((0, 0, 0), (0.62 * d, 0.62 * e, -0.37 * h), 0.011, 0x966342)
            rod((0.62 * d, 0.62 * e, -0.37 * h), (d, e, -h), 0.013, 0x966342)
        rod((0, 0, -2.18), (0, 0, 0.112), 0.033, BROWN)
        ball(0, 0, 0.085, 0.16, 0.16, 0.13, GOLD)


def dancer(i, c, t, fold, speed):
    z = 0.06 * sin(t * 9 + i) * speed
    with pose(z=z):
        shell(
            [(0, 0.79), (0.06, 0.84), (0.44, 0.66), (1.32, 0.36), (1.49, 0.32)],
            0,
            0.1,
            0.05,
            1,
            0.84,
            1,
            c,
            48,
            12,
        )
        shell(
            [(0, 0.32), (0.4, 0.33), (0.82, 0.45), (0.94, 0.25)],
            0,
            0,
            1.27,
            1,
            0.81,
            1,
            c,
        )
        ring(0, 0, 1.46, 0.34, 0.066, GOLD)
        for d in (-1, 1):
            ball(
                d * 0.16,
                0.12 + speed * 0.38 * sin(t * 6 + d * 1.57),
                0.10,
                0.22,
                0.43,
                0.17,
                BLACK,
            )
        rod((0, 0, 2), (0, 0, 2.4), 0.134, SKIN)
        ball(0, -0.035, 2.44, 0.48, 0.5, 0.655, SKIN)
        ball(0, 0.056, 2.54, 0.539, 0.525, 0.53, BLACK)
        ball(0.05, 0.18, 2.78, 0.35, 0.34, 0.32, BLACK)
        rod((-0.25, 0.12, 2.69), (0.38, 0.07, 2.79), 0.028, GOLD)
        for d in (-1, 1):
            ball(0.105 * d, -0.26, 2.463, 0.048, 0.02, 0.032, BLACK)
        x = 0.36 + 0.09 * sin(i + 3 * t)
        top = 3.53 - 0.32 * fold + 0.14 * cos(t * 2.9 + i)
        y = -0.42 - 0.15 * fold
        grip = (x, y, top - 1.62)
        rod((0.32, 0, 2.05), (0.64, -0.2, 1.66), 0.16, c)
        rod((0.64, -0.2, 1.66), grip, 0.14, c)
        ball(*grip, 0.165, 0.19, 0.25, SKIN)
        elbow = (-0.63, 0.03, 1.74 + 0.21 * cos(i + t * 2.45))
        rod((-0.3, 0, 2.02), elbow, 0.16, c)
        hand = (-0.95, -0.26, elbow[2] + 0.2 * sin(t * 2.39))
        rod(elbow, hand, 0.18, c)
        ball(*hand, 0.25, 0.18, 0.15, SKIN)
        with pose(x, y, top, pitch=0.07 * cos(3 * t + i)):
            paper(c, t + 0.4 * i, fold)
            mark(
                "RJWG"[i],
                0,
                0,
                -0.25 - 0.25 * fold,
                1.29 - 0.74 * fold,
                1.3 - 0.53 * fold,
            )
        mark("dress" + "RJWG"[i], 0, 0, 1.45, 0.69, 1.06, 0.5)


def scene(j, t):
    camera(
        0,
        0,
        [2.15, 1.83, 2.3][j],
        [16.9, 16.2, 16.8][j] - 0.66 * sin(t * 0.36),
        [79, 37, 61][j] + 4 * sin(t * 0.33),
        [0.1, -6, 5][j] + 6 * sin(t * 0.31),
        [80, 55, 69][j],
    )
    box(0, 0, -0.15, 42, 48, 0.28, 0x40504A, False)
    for i in range(-11, 12):
        box(i * 1.62, 0, -0.006, 0.024, 35, 0.016, 0x243735, False)
        box(0, i * 1.62, -0.006, 40, 0.024, 0.016, 0x243735, False)
    for r in (2.35, 3.48, 5.79, 5.93):
        ring(0, 0, 0.008, r, 0.022, 0xC6AB71, n=96)
    for k in range(16):
        with pose(yaw=k * pi / 8):
            ball(0, 2.94, 0.012, 0.245, 0.76, 0.018, 0xBDA572)
            ball(0, 5.58, 0.011, 0.126, 0.214, 0.02, 0xBDA572)
    for k in range(-4, 5):
        x = k * 3.15
        box(x, 8, 0.28, 3.08, 0.65, 0.52, 0x8F8477)
        rod((x, 8, 0.5), (x, 8, 8), 0.225, 0x883322)
        ball(x + 0.98, 7.76, 3.48, 0.85, 0.85, 1.32, RED)
        rod((x + 0.98, 7.76, 2.61), (x + 0.98, 7.76, 4.75), 0.04, GOLD)
    box(0, 10, 3, 40, 0.52, 6, 0x643223)
    for i, c in enumerate((RED, JADE, CREAM, GOLD)):
        x, y, f = key(j, t, i)
        xx, yy, _ = key(j, t - 0.08, i)
        pace = min(sqrt((x - xx) ** 2 + (y - yy) ** 2) * 3, 1)
        angle = 0.56 * sin(2.63 * t + i) + 0.77 * sin(i * pi / 2 - 0.52 * t)
        with pose(x, y, yaw=angle):
            dancer(i, c, t, f, pace)


def build():
    return animate(scene)
