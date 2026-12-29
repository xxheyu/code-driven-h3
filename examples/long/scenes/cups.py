"""Opposed hands, independent screen-depth tracks, one ball. Distances in metres."""

from math import cos, pi, sin

from .models import frame_camera, make, material, rig, smooth

P = 0.22
# Each swap lists the cup on the back arc first.
SWAPS = [
    (5.6, 7.4, "AB"),
    (8.3, 9.7, "AC"),
    (15.8, 19.2, "BA"),
    (20.6, 21.9, "AC"),
    (22.9, 24.4, "AB"),
    (30.6, 32.1, "BA"),
    (32.9, 34.4, "CA"),
    (40.6, 42, "AC"),
    (43, 44.4, "CA"),
    (45.5, 47.6, "AB"),
    (48.5, 49.7, "CA"),
    (50.4, 51.7, "BA"),
    (52.4, 54.5, "AC"),
]
LIFTS = [
    (-3, -2, 2.2, 3.6, "B", 1),
    (12, 12.85, 13.5, 14.4, "C", 1),
    (26.6, 27.6, 28.5, 29.5, "C", 1),
    (36.9, 37.8, 38.5, 39.5, "B", 1),
    (55.7, 56.7, 61, 62, "A", -1),
    (57.7, 58.8, 61, 62, "B", 1),
]
CHIPS = [(0.6, 1.9, -P, 0), (10.6, 11.8, 0, -P), (35.5, 36.9, -P, P)]


def layout(t):
    q = {"A": (-P, 0, 0), "B": (0, 0, 0), "C": (P, 0, 0)}
    for t0, t1, (a, b) in SWAPS:
        if t <= t0:
            break
        if t >= t1:
            q[a], q[b] = q[b], q[a]
            continue
        theta = pi * smooth(t, t0, t1)
        x1, x2 = q[a][0], q[b][0]
        d = (x2 - x1) * 0.5
        y = abs(d) * sin(theta)
        mid = (x1 + x2) / 2
        q[a] = (mid - d * cos(theta), y, 0)
        q[b] = (mid + d * cos(theta), -y, 0)
        break
    for a, b, c, d, k, _ in LIFTS:
        if a <= t <= d:
            q[k] = (*q[k][:2], 0.192 * (smooth(t, a, b) - smooth(t, c, d)))
    q["chip"] = (
        -P + sum((v - u) * smooth(t, a, b) for a, b, u, v in CHIPS),
        -0.335,
        0.005,
    )
    return q


def hands(t, q):
    # Each hand releases vertically before reaching out again.
    targets = {s: (s * 0.30, s * 0.49, 0.17) for s in [1, -1]}
    for a, b, k, s in [
        *((a, b, k[j], s) for a, b, k in SWAPS for j, s in enumerate((1, -1))),
        *((a, d, k, s) for a, _, _, d, k, s in LIFTS),
        *((a, b, "chip", -1) for a, b, _, _ in CHIPS),
        (25.18, 25.61, "hover", 1),
    ]:
        f = smooth(t, a - 0.32, a) - smooth(t, b, b + 0.32)
        if f <= 0:
            continue
        x, y, z = q[k] if k != "hover" else (0, 0, 0.04)
        z += 0.014 if k == "chip" else 0.134
        px, py, pz = targets[s]
        targets[s] = (
            px * (1 - f) + x * f,
            py * (1 - f) + y * f,
            pz * (1 - f) + z * f + 0.085 * sin(pi * f),
        )
    return targets


def build():
    import bpy

    wood, green, brass = 0x613F2A, 0x235449, 0xE9B85A
    make("box", (0, 0, -0.04), (2.6, 1.6, 0.07), wood)
    make("box", (0, 0, -0.006), (1.4, 1.04, 0.012), green)
    for s in [-1, 1]:
        make("box", (0, s * 0.455, 0.001), (1.36, 0.004, 0.001), brass)
        make("box", (s * 0.57, 0, 0.001), (0.004, 0.91, 0.001), brass)
    make("box", (0, -0.335, 0.001), (0.76, 0.003, 0.001), brass)
    for x in [-P, 0, P]:
        make("box", (x, -0.335, 0.001), (0.004, 0.075, 0.001), brass)
    cups = {}
    for key, c, band in [
        ("A", 0xBF6439, 0x422519),
        ("B", 0x175ACC, 0xDCE8F4),
        ("C", 0xB5C5CB, 0x20232B),
    ]:
        obj = rig()
        cups[key] = obj
        # Open end at z=0. Leave a real cavity under the rim.
        mesh = bpy.data.meshes.new("Shell")

        vs = [
            (r * cos(j * pi / 24), r * sin(j * pi / 24), z)
            for z, r in [(0, 0.060), (0.103, 0.047)]
            for j in range(48)
        ]
        faces = [(i, (i + 1) % 48, 48 + (i + 1) % 48, 48 + i) for i in range(48)]
        mesh.from_pydata(vs, [], faces)
        mesh.materials.append(material(c))
        wall = bpy.data.objects.new("Shell", mesh)
        bpy.context.scene.collection.objects.link(wall)
        wall.parent = obj
        make("tube", (0, 0, 0.104), (0.095, 0.095, 0.008), c, obj)
        make("tube", (0, 0, 0.117), (0.017, 0.017, 0.023), band, obj)
        make("oval", (0, 0, 0.131), (0.036, 0.036, 0.021), band, obj)
        for j in range(48):
            angle = pi * j / 24
            z = 0.09 if key == "A" else 0.009
            r = 0.061 - 0.126 * z
            make(
                "box",
                (r * cos(angle), r * sin(angle), z),
                (0.002, 0.0085, 0.008),
                band,
                obj,
                (0, 0, angle),
            )
    ball = make("oval", (0, 0, 0), (0.049,) * 3, 0xEC1630)
    chip = make("tube", (0, 0, 0), (0.054, 0.054, 0.01), brass)
    fingers = {}
    for s in (1, -1):
        arm = rig()
        fingers[s] = arm
        arm.rotation_euler.z = pi if s < 0 else 0
        skin = 0xC48F6B if s > 0 else 0xE0B592
        make("oval", (0, 0.063, 0.039), (0.092, 0.112, 0.056), skin, arm)
        make(
            "tube",
            (0, 0.41, 0.035),
            (0.086, 0.086, 0.624),
            0x202533 if s > 0 else 0xF4ECD9,
            arm,
            (pi / 2, 0, 0),
        )
        make(
            "tube",
            (0, 0.115, 0.035),
            (0.091, 0.091, 0.025),
            0xF0C179 if s > 0 else 0x927760,
            arm,
            (pi / 2, 0, 0),
        )
        for x, y in [
            (-0.024, 0.012),
            (0.021, 0.009),
            (0.033, 0.026),
            (0.041, 0.042),
            (0.043, 0.063),
        ]:
            make("oval", (x, y, 0.015), (0.022, 0.054, 0.042), skin, arm, (-0.53, 0, 0))

    def draw(shot, t, cam):
        q = layout(t)
        for k, obj in cups.items():
            obj.location = q[k]
        ball.location = (*q["B"][:2], 0.0245)
        chip.location = q["chip"]
        for s, xyz in hands(t, q).items():
            fingers[s].location = xyz
            if s < 0:
                fingers[s].rotation_euler.z = pi + 0.86 * smooth(t, 55, 56.45)
        high = sum(
            smooth(t, a, a + 1.25) - smooth(t, b - 1.25, b)
            for a, b in [(3.6, 11.75), (14.4, 26.6), (29.5, 36.75), (39.5, 55.7)]
        )
        bias = (
            -0.055 * smooth(t, 9.6, 12)
            + 0.112 * smooth(t, 28.6, 37.3)
            - 0.057 * smooth(t, 39.5, 42)
        )
        view = (
            (0.065 * sin(0.29 * t), -0.99 + 0.63 * high, 1.10 + 0.34 * high),
            (bias, -0.06, 0.08),
            37 + 1.5 * cos(t * 0.4),
        )

        targets = {k: ((*q[k][:2], q[k][2] + 0.06), 0.125) for k in cups}
        targets["chip"] = (chip.location, 0.075)
        targets["ball"] = (ball.location, 0.07)
        return frame_camera(cam, view, targets)

    return draw
