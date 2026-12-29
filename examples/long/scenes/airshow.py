"""Civilian four-ship display over a coastal bay. The jet long axis is local +Y."""

from math import atan2, cos, dist, hypot, pi, sin

from .models import DARK, GLASS, WHITE, align, blend, frame_camera, make, rig, smooth

SPEED, LEVEL = 55, 118
# Red, blue, gold, teal. Values are lateral, fore/aft and vertical displacements in metres.
KEYS = [
    [(0, 18, 0), (-18, 0, 0), (18, 0, 0), (0, -18, 0)],
    [(0, 18, 11), (-25, 0, 10), (25, 0, -10), (0, -18, -11)],
    [(0, 18, 11), (25, 0, 10), (-25, 0, -10), (0, -18, -11)],
    [(-10, 18, -10), (25, 0, 0), (-25, 0, 0), (10, -18, 10)],
    [(0, 18, 0), (18, 0, 0), (-18, 0, 0), (0, -18, 0)],
    [(0, 18, 0), (-18, 0, 0), (18, 0, 0), (0, -18, 0)],
    [(0, 18, 0), (18, 0, 0), (-18, 0, 0), (0, -18, 0)],
    [(-7, 18, 0), (25, 0, 0), (-25, 0, 0), (7, -18, 0)],
    [(-7, -18, 0), (25, 0, 0), (-25, 0, 0), (7, 18, 0)],
    [(-8, 0, 0), (24, 0, 0), (-24, 0, 0), (8, 0, 0)],
    [(-8, 0, 0), (24, 0, 0), (-24, 0, 0), (8, 0, 0)],
    [(-9, 12, -10), (31, -4, 14), (-31, -4, 14), (9, 12, -10)],
    [(0, -18, 0), (18, 0, 0), (-18, 0, 0), (0, 18, 0)],
]
VIEW = [
    (0, -80, 37),
    (-24, -80, 58),
    (20, -75, 68),
    (-18, -77, 63),
    (12, -88, 26),
    (-6, -89, 25),
    (40, -80, 26),
    (15, -84, 56),
    (-10, -66, 80),
    (0, -72, 44),
    (0, -72, 30),
    (0, -82, 36),
    (-40, -60, 80),
]
PAINT = [0xE33228, 0x1549CE, 0xFFCB10, 0x00A487]
TRAIL = [0xFFFCF0, 0x318EF6, 0xFFBD13, 0xEC3843]
ROLL = [46, 48, 45, 47]
ON = [
    [(0, 5), (11, 17), (34, 44), (46, 47.5), (54, 57)],
    [(1, 11), (19, 31), (48, 49.5), (51, 57)],
    [(2, 11), (19, 31), (45, 46.5), (51, 57)],
    [(3, 5), (11, 17), (34, 44), (47, 48.5), (54, 57)],
]


def path(data, t):
    n = max(0, min(11, int(t / 5)))
    u = smooth(t / 5 - n)
    return blend(data[n], data[n + 1], u)


def point(t, i):
    if i in (1, 2) and 20 <= t <= 30:
        angle = 2 * pi * smooth(t, 20, 30)
        r = 18 if i == 1 else -18
        return r * cos(angle), SPEED * t, LEVEL + r * sin(angle)
    x, y, z = path([k[i] for k in KEYS], t)
    return x, SPEED * t + y, LEVEL + z


def angles(t, i):
    a, b, c = [point(t + d, i) for d in (-0.25, 0, 0.25)]
    dx, dy, dz = [x - y for x, y in zip(c, a)]
    # Bank in the direction of lateral acceleration. Each separate aileron roll
    # takes place on a level, straight trajectory, independently of the helix.
    ax = (a[0] + c[0] - 2 * b[0]) / 0.25**2
    bank = atan2(ax, 9.81) + 2 * pi * smooth(t, ROLL[i], ROLL[i] + 1.5)
    return atan2(dz, hypot(dx, dy)), bank, -atan2(dx, dy)


def smoke(t, i):
    return any(a <= t < b for a, b in ON[i])


def camera(t):
    x, y, z = path(VIEW, t)
    return (x, y + SPEED * t, z + LEVEL), (0, SPEED * t, LEVEL), 32


def build():
    make("box", (0, 1600, -1), (5600, 6600, 2), 0x397C96)
    for j in range(55):
        for s in (-1, 1):
            x, y = s * (55 + 110 * (0.5 + 0.5 * sin(j * 0.9 + s))), j * 66 - 90
            if j % 4:
                make("oval", (x, y, -2), (65, 105, 20), 0xB7A27D)
                make("rock", (x + 3 * s, y + 4, 1), (58, 94, 38), 0x5C7554)
            else:
                make("box", (x, y, 1.6), (6, 19, 3.5), WHITE)
                make("box", (x, y, 4.3), (4, 8, 3), 0x99A6AE)
        for k in range(6):
            make(
                "box",
                (65 * sin(5 * j + 3 * k), y + 11 * k, 0.02),
                (6, 1, 0.03),
                0x609BAB,
            )

    jets = []
    trails = []
    for i, c in enumerate(PAINT):
        r = rig()
        jets.append(r)
        r.rotation_mode = "YXZ"
        make("oval", (0, 0, 0), (1.59, 8.4, 1.64), c, r)
        make("oval", (0, 0.94, 0.55), (1.19, 2.6, 1.12), GLASS, r)
        make("oval", (0, 3.63, 0), (0.93, 1.76, 0.94), WHITE if i < 2 else DARK, r)
        make("tube", (0, -3.76, 0), (0.93, 0.93, 1.04), DARK, r, (pi / 2, 0, 0))
        make("box", (0, -2.96, 0.98), (0.21, 1.51, 1.96), c, r, (0.37, 0, 0))
        make("box", (0, -2.62, 1.92), (0.24, 0.98, 0.14), WHITE, r)
        for s in (-1, 1):
            make("box", (s * 2.17, -0.34, 0), (4.3, 1.84, 0.23), c, r, (0, 0, -s * 0.32))
            make(
                "box",
                (s * 4.14, -1.02, 0),
                (0.43, 1.89, 0.25),
                WHITE,
                r,
                (0, 0, -s * 0.32),
            )
            make(
                "box",
                (s * 1.1, -3.09, 0.1),
                (2.12, 0.88, 0.16),
                c,
                r,
                (0, 0, -s * 0.24),
            )
        trails.append([make("tube", (0, 0, 0), (1, 1, 1), TRAIL[i]) for _ in range(32)])

    def exhaust(t, i):
        a, b = point(t - 0.01, i), point(t + 0.01, i)
        L = dist(a, b)
        return tuple(x - 4.3 * (v - u) / L for x, u, v in zip(point(t, i), a, b))

    def draw(shot, t, cam):
        for i, r in enumerate(jets):
            r.location = point(t, i)
            r.rotation_euler = angles(t, i)
            for j, o in enumerate(trails[i]):
                f = t - j / 24
                if not smoke(f, i):
                    o.scale = (0, 0, 0)
                    continue
                radius = (0.37 + 0.025 * j) * min(1, (32 - j) / 8)
                align(o, exhaust(f, i), exhaust(f - 1 / 24, i), radius)
        targets = {
            label: ((*jet.location.xy, jet.location.z + 0.75), 8.5)
            for label, jet in zip(("red", "blue", "gold", "teal"), jets)
        }
        return frame_camera(cam, camera(t), targets)

    return draw
