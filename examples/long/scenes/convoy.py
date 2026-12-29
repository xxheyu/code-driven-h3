"""Four precision drivers, one continuous closed-course take. Metres, seconds, +Y forward."""

from math import atan2, cos, pi, sin

from .models import (
    DARK,
    GLASS,
    METAL,
    ORANGE,
    WHITE,
    blend,
    frame_camera,
    make,
    material,
    rig,
    smooth,
)

KEYS = [
    [(-7, 0), (-2.4, 0), (2.4, 0), (7, 0)],
    [(-7, -4), (-2.4, 5), (2.4, -4), (7, 5)],
    [(-2.4, -4), (-7, 5), (7, -4), (2.4, 5)],
    [(-2.4, 4), (-7, -4), (7, 4), (2.4, -4)],
    [(2.4, 4), (-7, -4), (7, 4), (-2.4, -4)],
    [(3.6, 2), (-9.5, -2), (9.5, 2), (-3.6, -2)],
    [(3.7, -4), (-9.5, 4), (9.5, -4), (-3.7, 4)],
    [(0, -8), (-8, 0), (8, 0), (0, 8)],
    [(-8, 0), (0, 8), (0, -8), (8, 0)],
    [(0, 8), (8, 0), (-8, 0), (0, -8)],
    [(0, 7), (3.2, 0), (-3.2, 0), (0, -7)],
    [(-3, -4), (8, 4), (-8, 4), (3, -4)],
    [(-2.4, 0), (7, 0), (-7, 0), (2.4, 0)],
]

# Rig offset right, behind, above. The camera has its own trajectory, never parented to a car.
RIG = [
    (0, 20, 9),
    (9, 21, 15),
    (0, 13, 31),
    (-12, 20, 12),
    (0, 9, 33),
    (8, 19, 20),
    (-8, 22, 14),
    (0, 11, 35),
    (4, 10, 35),
    (-5, 13, 34),
    (7, 22, 15),
    (0, 23, 18),
    (0, 11, 34),
]
COLORS = (0xDE2922, 0x1549C9, 0xFFC819, 0xF6F5EF)
SPEED = 17


def place(x, y):
    return 23 * (1 - cos(y * pi / 156)) + x, y, 0


def offset(t, i):
    n = min(11, max(0, int(t // 5)))
    a, b = KEYS[n][i], KEYS[n + 1][i]
    if n == 1:
        return blend(a, b, smooth((t - (5 if i in (0, 1) else 6)) / 4))
    if n in (7, 8):
        # One smooth rotation over two intervals, without pausing at 40 s.
        theta = pi * smooth(t, 35, 45)
        x, y = KEYS[7][i]
        return x * cos(theta) + y * sin(theta), y * cos(theta) - x * sin(theta)
    return blend(a, b, smooth((t - n * 5) / (4 if n == 11 else 5)))


def point(t, i):
    x, y = offset(t, i)
    return place(x, SPEED * t + y)


def camera(t):
    n = min(11, max(0, int(t // 5)))
    dx, back, height = blend(RIG[n], RIG[n + 1], smooth(t / 5 - n))
    x, y, _ = place(0, SPEED * t)
    return (x + dx, y - back, height), (x, y, 0.65), 29


def heading(t, i):
    x, y, _ = point(t - 0.01, i)
    u, v, _ = point(t + 0.01, i)
    return -atan2(u - x, v - y)


def build():
    import bpy

    make("box", (0, 510, -0.26), (380, 1500, 0.45), 0xB69E71)

    def ribbon(x, width, color, z, start=-90, stop=1160):
        mesh = bpy.data.meshes.new("lane")
        vs = [
            (a, y, z)
            for y in range(start, stop + 1, 2)
            for a in (place(x - width / 2, y)[0], place(x + width / 2, y)[0])
        ]
        mesh.from_pydata(vs, [], [(j, j + 1, j + 3, j + 2) for j in range(0, len(vs) - 2, 2)])
        mesh.materials.append(material(color))
        obj = bpy.data.objects.new("road", mesh)
        bpy.context.scene.collection.objects.link(obj)

    ribbon(0, 27, 0x575B5D, 0)
    for side in (-1, 1):
        ribbon(side * 12.6, 0.18, WHITE, 0.012)
        ribbon(side * 13.2, 0.53, 0xCF443D, 0.01)
        for y in range(-20, 1120, 10):
            x = place(side * 13.2, y)[0]
            angle = -atan2(0.463 * sin(y * pi / 156), 1)
            make("box", (x, y, 0.025), (0.55, 4, 0.04), WHITE, rot=(0, 0, angle))
            x = place(side * 15, y)[0]
            make("box", (x, y, 0.41), (0.37, 11.5, 0.82), METAL, rot=(0, 0, angle))
            if y % 40 == 0:
                make("box", (x + side * 7, y, 1.6), (4, 12, 3.2), 0x80887D)
    for j, y in enumerate(range(420, 431, 2)):
        x = place(0, y)[0]
        make("tube", (x, y, 0.64), (1.6, 1.6, 1.28), ORANGE if j % 2 else DARK)
    for i in range(2):
        for k in range(26):
            y = SPEED * 59.5 + i
            x = place(k - 12.5, y)[0]
            make("box", (x, y, 0.01), (1, 1, 0.02), WHITE if (i + k) % 2 else 0x121213)

    cars = []
    for i, paint in enumerate(COLORS):
        r = rig()
        cars.append(r)
        make("box", (0, 0, 0.64), (1.95, 4.2, 0.68), paint, r)
        make("oval", (0, 0.04, 0.93), (1.94, 4.26, 0.5), paint, r)
        make("box", (0, -0.12, 1.14), (1.64, 2.36, 0.46), GLASS, r)
        make("box", (0, -0.20, 1.4), (1.63, 1.65, 0.12), paint, r)
        for x in (-0.3, 0.3) if i == 0 else (0,):
            size = [(0.18, 1.66), (0.44, 1.66), (1, 1), (1.6, 0.48)][i]
            make(
                "box",
                (x, -0.20, 1.468),
                (*size, 0.03),
                [WHITE, COLORS[2], DARK, ORANGE][i],
                r,
            )
        make("box", (0, -1.93, 1.14), (1.86, 0.22, 0.08), DARK, r)
        for side in (-1, 1):
            for y in (-1.35, 1.35):
                make(
                    "tube",
                    (0.9 * side, y, 0.35),
                    (0.7, 0.7, 0.25),
                    0x192127,
                    r,
                    (0, pi / 2, 0),
                )
                make(
                    "tube",
                    (1.032 * side, y, 0.35),
                    (0.4, 0.4, 0.03),
                    METAL,
                    r,
                    (0, pi / 2, 0),
                )
            for y, color in ((-2.1, 0xF43C14), (2.1, 0xFFFFCE)):
                make("box", (0.62 * side, y, 0.75), (0.5, 0.06, 0.16), color, r)

    def draw(shot, t, cam):
        for i, r in enumerate(cars):
            r.location = point(t, i)
            r.rotation_euler.z = heading(t, i)
        targets = {
            label: ((*car.location.xy, 0.75), 3)
            for label, car in zip(("red", "blue", "gold", "white"), cars)
        }
        return frame_camera(cam, camera(t), targets)

    return draw
