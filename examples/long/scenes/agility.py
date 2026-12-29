"""Two adult border collies. Each lane has a real clearance volume and independent cues."""

from math import sin, cos, pi
from .geometry import s
from .rig import (
    animate,
    mark,
    camera,
    ball,
    box,
    pose,
    ring,
    shell,
    rod,
    RED,
    BLUE,
    AMBER,
    CREAM,
    BLACK,
    METAL,
    LEMON,
    JADE,
)

# Signed starting x, depth, obstacle, jump or tunnel center times (seconds).
TRACKS = [
    (
        (-1, -2.34, "bar", (2.29, 12.03, 17.940)),
        (1, 2.34, "tube", (7.42, 12.73, 16.91)),
    ),
    (
        (-1, 2.34, "tube", (2.23, 13.1, 17.23)),
        (-1, -2.34, "hoop", (7.06, 11.84, 17.23)),
    ),
    (
        (1, -2.34, "hoop", (2.81, 6.94, 12.33, 17.68)),
        (-1, 2.34, "bar", (1.47, 8.12, 12.33, 16.39)),
    ),
]
FUR = (0x272124, 0xA8562C)
STRIDE = 5.13


def obstacle(y, kind):
    with pose(y=y):
        if kind == "tube":
            with pose(z=1.28, bank=pi / 2):
                shell(
                    [
                        (-2.23, 1.23),
                        (-2.23, 1.275),
                        (2.23, 1.275),
                        (2.23, 1.23),
                        (-2.23, 1.23),
                    ],
                    0,
                    0,
                    0,
                    1,
                    1,
                    1,
                    0x884278,
                    48,
                )
                for k in range(-8, 9):
                    ring(0, 0, k * 0.282, 1.265, 0.064, LEMON if abs(k) > 5 else 0x533664)
            return
        a = 1.42 if kind == "bar" else 1.68
        for q in (-a, a):
            box(0, q, 0.06, 1.39, 0.26, 0.12, METAL)
            rod((0, q, 0), (0, q, 2.1 if kind == "bar" else 3.87), 0.079, CREAM)
            rod((0, q, 0.13), (0, q, 0.72), 0.081, JADE)
        if kind == "bar":
            rod((0, -a, 0.94), (0, a, 0.94), 0.075, CREAM)
            for k in range(-2, 3):
                rod(
                    (0, 0.495 * k - 0.111, 0.94),
                    (0, 0.495 * k + 0.111, 0.94),
                    0.079,
                    RED,
                )
        else:
            ring(0, 0, 2.11, 1.52, 0.144, AMBER, rot=(0, pi / 2, 0), n=64)
            for k in range(4):
                with pose(z=2.11, pitch=k * pi / 2):
                    ball(0, 0, 1.51, 0.32, 0.72, 0.31, CREAM)


def dog(t, i, run, leap, drop, angle, visible):
    coat = FUR[i]
    bib = (RED, BLUE)[i]
    h = 0.962 + 0.067 * run * cos(19 * t) - 0.125 * drop
    with pose(z=h, bank=angle):
        # Scapula and hindquarters, bib with reflective binding, white ruff and tail.
        ball(0, 0, 0, 1.89, 0.79, 0.881, coat)
        ball(0.515, 0, 0.069, 0.883, 0.838, 0.924, CREAM)
        ball(0.096, 0, 0.101, 1.088, 0.933, 0.94, bib)
        mark(("red", "blue")[i], 0.14, 0, 0.1, 1.29, 1.08, visible)
        for u in (-1, 1):
            rod((0.17, u * 0.437, -0.077), (0.34, u * 0.364, 0.34), 0.032, CREAM)
        base = (-0.747, 0, 0.14)
        tip = (-1.24, 0.15 * cos(t * 8 + i), 0.14 + 0.32 * sin(t * 8 + i))
        end = (-1.72, 0.25 * cos(t * 8 + i), 0.07 + 0.4 * sin(t * 8 + i))
        rod(base, tip, 0.134, coat)
        rod(tip, end, 0.109, CREAM)
        ball(*end, 0.256, 0.219, 0.195, CREAM)
        for q in (-1, 1):
            for d in (-1, 1):
                phase = 15.5 * t + i + q * 1.71 + d * 0.71
                pace = 0.524 * run * sin(phase) * (1 - leap)
                tuck = 0.39 * run * max(0, cos(phase)) + 0.47 * leap
                a = (0.603 * q, d * 0.217, 0.04)
                b = (
                    a[0] + 0.63 * pace - 0.09 * q + 0.166 * q * leap,
                    a[1],
                    -0.4 + 0.234 * tuck,
                )
                f = (a[0] + pace + 0.49 * q * leap, a[1], -h + 0.107 + tuck)
                rod(a, b, 0.159, coat)
                ball(*b, 0.317, 0.292, 0.327, coat)
                rod(b, f, 0.089, CREAM)
                ball(f[0] + 0.04, f[1], f[2], 0.311, 0.224, 0.202, CREAM)
        neck = (0.95, 0, 0.412 - 0.2 * drop)
        rod((0.62, 0, 0.145), neck, 0.343, CREAM)
        with pose(*neck, yaw=0.134 * sin(t * 4 + i) * (1 - run), bank=-0.038 * sin(t * 5.63)):
            ball(0.092, 0, 0.066, 0.79, 0.68, 0.765, coat)
            ball(0.411, 0, -0.047, 0.508, 0.374, 0.323, CREAM)
            ball(0.63, 0, -0.041, 0.154, 0.274, 0.176, BLACK)
            ball(0.42, 0, -0.22, 0.368, 0.218, 0.089, 0xAB665A)
            ball(0.316, 0, 0.194, 0.315, 0.102, 0.46, CREAM)
            for d in (-1, 1):
                ball(0.306, 0.215 * d, 0.168, 0.119, 0.111, 0.117, BLACK)
                ball(0.34, 0.245 * d, 0.195, 0.046, 0.04, 0.038, CREAM)
                shell(
                    [(0, 0.174), (0.105, 0.149), (0.41, 0.006)],
                    -0.044,
                    0.194 * d,
                    0.303,
                    1,
                    0.79,
                    1,
                    coat,
                    rot=(-d * 0.32, -0.22 - 0.2 * run, 0),
                )


def canine(j, t, i):
    sign, y, kind, beats = TRACKS[j][i]
    x = sign * STRIDE
    yaw = pi if sign > 0 else 0
    for k, b in enumerate(beats):
        # Compress acceleration and takeoff, tuck all four paws, land, then turn.
        travel = s(t, b - 1.315, b + 1.315)
        x += 2 * STRIDE * sign * (-1) ** (k + 1) * travel
        if b < 16:
            yaw += pi * s(t, b + 1.32, b + 2.09)
    dt = min((t - b for b in beats), key=abs)
    speed = max(0, 1 - (dt / 1.31) ** 2)
    flight = max(0, 1 - (dt / 0.625) ** 2) if kind != "tube" else 0
    z = (1.15 if kind == "bar" else 0.93) * flight
    drop = s(4.3 - abs(x), 0, 1.6) if kind == "tube" else 0
    confidence = s(abs(x), 1.2, 2.62) if kind == "tube" else 1
    with pose(x, y, z, yaw=yaw):
        dog(t, i, speed, flight, drop, 0.64 * dt * flight, confidence)


def scene(j, t):
    camera(
        0.285 * sin(t * 0.82),
        0,
        1.47,
        [17.15, 17.74, 17.85][j] - 0.55 * sin(0.33 * t),
        [22, 30, 24][j] + 3 * sin(0.42 * t),
        [-17, 23, -26][j] + 6.6 * sin(t * 0.57),
        [65, 50, 70][j],
    )
    box(0, 0, -0.22, 90, 68, 0.438, 0x67914B, False)
    box(0, 30, 9, 155, 1, 46, 0xACCCCF, False)
    for k in range(-10, 11):
        x = k * 2.21
        ball(x, 15, 2.12, 6, 5, 7 + 2 * cos(k * 23), 0x415D43)
        box(x, 7.85, 0.981, 0.169, 0.172, 2.02, 0xDAC99F)
        for a in (1.55, 0.82):
            box(x, 7.85, a, 2.22, 0.164, 0.165, 0xD8CBAB, False)
        box(x, 0, 0.004, 1.14, 0.061, 0.016, CREAM)
    for y in (-4.57, 4.57):
        box(0, y, 0.005, 24, 0.08, 0.017, CREAM)
        for a in (-5.4, 5.4):
            shell([(0, 0.23), (0.57, 0.068), (0.58, 0)], a, y, 0, 1, 1, 1, AMBER)
            ring(a, y, 0.332, 0.137, 0.042, CREAM)
    for i, (_, y, kind, _) in enumerate(TRACKS[j]):
        obstacle(y, kind)
        canine(j, t, i)


def build():
    return animate(scene)
