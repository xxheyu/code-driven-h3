"""An air-hockey rally unfolded across cushions. The disc and mallet rims meet."""

from math import sin, pi
from .geometry import s, curve
from .rig import (
    animate,
    pose,
    mark,
    disc,
    box,
    ball,
    rod,
    ring,
    camera,
    RED,
    CREAM,
    BLUE,
    LEMON,
    ASH,
    BLACK,
    SKIN,
)

PUCK = 0.482
BAT = 0.806
RAIL = 3.69 - PUCK
X = 4.48
# Time of next strike, side of first bank as seen by camera (+1 top, -1 bottom),
# receiving paddle's Y. The serving side alternates after each touch.
PLAY = [
    [
        (0, 0, 0),
        (2.14, 1, 1.33),
        (4.35, -1, -1.47),
        (6.17, 0, 1.96),
        (7.73, 1, -0.07),
        (9.74, -1, 0.97),
        (11.35, 0, -1.99),
        (12.83, 0, 1.21),
        (14.5, 1, 0.65),
        (16.25, -1, -1.58),
        (17.67, 0, 1.62),
        (19.73, 1, -0.82),
    ],
    [
        (0, 0, 1.76),
        (1.84, 0, -1.8),
        (4.42, 1, 0.25),
        (6.43, -1, 1.44),
        (8.06, 0, -2.01),
        (9.67, 0, 1.16),
        (11.88, 1, -1),
        (14.01, -1, 0.14),
        (15.74, 0, 1.39),
        (17.6, 1, -2.04),
        (19.61, 0, 0.37),
    ],
    [
        (0, 0, -1.63),
        (1.98, -1, 0.55),
        (4.22, 1, 1.57),
        (6.23, -1, -1.46),
        (8.31, 1, 0.66),
        (10.08, 0, -0.44),
        (11.9, 1, 1.13),
        (13.67, 0, -1.36),
        (15.75, -1, -1.35),
        (17.59, 0, 1.49),
        (19.82, 0, 0),
    ],
]


def game(j, t):
    row = PLAY[j]
    serve = 1 if j == 1 else -1
    # The return player slides into the blocking line just before impact.
    bats = []
    for side in (-1, 1):
        impact = [(time, y) for i, (time, _, y) in enumerate(row) if serve * (-1) ** i == side]
        keys = [(0, 0)] if side != serve else []
        for n, (time, y) in enumerate(impact):
            if j == 2 and time > 19:
                y = 2.16
            keys.extend(
                [
                    (max(time - 1.25, 0), y if n == 0 and side == serve else -0.18 * y),
                    (max(0, time - 0.23), y),
                    (time + 0.31, y),
                ]
            )
        keys = sorted(dict(keys).items())
        y = curve(t, *keys)
        near = min(abs(t - time) for time, _ in impact)
        x = side * (X + PUCK + BAT + 0.63 * s(near, 0.0, 0.76))
        bats.append((x, y))
    for n, ((a, _, u), (b, wall, v)) in enumerate(zip(row, row[1:])):
        if t <= b:
            break
    sign = serve * (-1) ** n
    last = j == 2 and b > 19
    f = min(1, max(0, (t - a) / (b - a)))
    x = sign * (X - f * (X + (7.98 if last else X)))
    y = u + f * ((2 * wall * RAIL - v if wall else v) - u)
    if wall and abs(y) > RAIL:
        y = 2 * wall * RAIL - y
    return bats, x, y


def mallet(c, side, x, y, t):
    with pose(x, y, 0, yaw=pi if side == -1 else 0):
        mark("red" if side < 0 else "blue", 0, 0, 0.12, 0.98)
        disc(0, 0, 0.13, BAT, 0.235, c)
        ring(0, 0, 0.233, 0.622, 0.042, c)
        disc(0, 0, 0.48, 0.308, 0.65, c)
        ball(0, 0, 0.825, 0.81, 0.81, 0.36, c)
        rod((0.44, 0, 0.78), (1.19, 0.04, 0.94), 0.385, SKIN)
        ball(0.18, 0.01, 0.81, 0.936, 0.94, 0.69, SKIN)
        for n in range(4):
            y = -0.305 + 0.208 * n
            p = (-0.245 - 0.08 * sin(n), y, 0.88)
            rod((0.15, y, 1.044), p, 0.124, SKIN)
            rod(p, (-0.335, y, 0.6), 0.115, SKIN)
            ball(*p, 0.28, 0.24, 0.23, SKIN)
        rod((0.35, -0.31, 0.86), (-0.12, -0.464, 0.585), 0.154, SKIN)
        rod(
            (0.95, 0.015, 0.9),
            (4.72, -0.6 + 0.05 * sin(4 * t), 1.85),
            0.56,
            0x7C3443 if c == RED else 0x22395F,
        )
        rod((1, 0.02, 0.91), (1.16, -0.014, 0.95), 0.58, CREAM)


def scene(j, t):
    bats, x, y = game(j, t)
    camera(
        0.245 * sin(t * 0.76),
        0,
        0.19,
        [17.5, 18.3, 17.84][j] - 0.51 * sin(0.42 * t),
        [86, 60, 78][j] + 2 * sin(t * 0.5),
        [0, 3, -3][j] + 1.8 * sin(0.55 * t),
        [61, 58, 62][j],
    )
    box(0, 0, -1, 55, 55, 0.34, 0x1B1429, False)
    box(0, 0, -0.39, 16.8, 8.61, 0.724, 0x303241)
    box(0, 0, -0.07, 15.02, 7.41, 0.14, 0xDDE1D7)
    for k in (-1, 1):
        box(0, k * 3.922, 0.146, 15.94, 0.461, 0.393, ASH)
        box(0, k * 3.92, 0.351, 15.946, 0.098, 0.042, 0x45BEC9)
        for b in (-1, 1):
            box(k * 7.73, b * 2.639, 0.147, 0.499, 2.328, 0.395, ASH)
            box(k * 7.75, b * 2.68, 0.35, 0.088, 2.317, 0.039, RED if k < 0 else BLUE)
        box(k * 7.88, 0, -0.122, 0.744, 2.98, 0.209, BLACK)
        box(k * 4.05, 0, 0.005, 0.041, 7.35, 0.01, BLUE)
        for yy in (-2.09, 2.09):
            ring(k * 5, yy, 0.012, 0.871, 0.031, RED if k < 0 else BLUE)
    box(0, 0, 0.012, 0.061, 7.39, 0.014, RED)
    ring(0, 0, 0.014, 1.519, 0.041, 0x24798E)
    disc(0, 0, 0.015, 0.143, 0.02, 0x24798E)
    for n, (a, b) in enumerate(bats):
        mallet((RED, BLUE)[n], (-1, 1)[n], a, b, t)
    z = 0.129 - 0.96 * s(t, 19.74, 19.95) if j == 2 else 0.129
    with pose(x, y, z, yaw=t * 9):
        disc(0, 0, 0, PUCK, 0.209, LEMON)
        ring(0, 0, 0.1, 0.347, 0.019, 0xC29613)
        disc(0.21, 0, 0.11, 0.056, 0.022, 0x966F27)
        mark("puck", 0, 0, 0.035, 0.649, 0.649, 1.33 if z > 0 else 0)


def build():
    return animate(scene)
