"""Articulated doubles with joint poles, tailored silhouettes and hand targets."""

from math import asin, atan2, cos, sin, pi, sqrt
from mathutils import Euler
from .geometry import v, item, bar, profile, INK, BROWN, WHITE, SKIN, COAL, SIDES

SKULL = profile(
    [
        (-0.50, 0, 0, -0.16),
        (-0.47, 0.125, 0.156, -0.16),
        (-0.34, 0.257, 0.295, -0.08),
        (-0.2, 0.292, 0.38, -0.023),
        (-0.08, 0.344, 0.382, 0),
        (0.12, 0.363, 0.395, 0.01),
        (0.3, 0.32, 0.34, 0.024),
        (0.42, 0.232, 0.24, 0),
        (0.5, 0),
    ]
)
BODICE = profile(
    [
        (-0.05, 0),
        (-0.033, 0.115, 0.088),
        (0.064, 0.12, 0.092),
        (0.159, 0.103, 0.086),
        (0.23, 0.124, 0.099, -0.006),
        (0.284, 0.143, 0.093),
        (0.314, 0.108, 0.074),
        (0.345, 0.042, 0.054),
        (0.346, 0),
    ]
)
UPPER = profile([(-0.06, 0), (0, 0.85), (0.27, 1), (0.6, 0.89), (0.96, 0.63), (1.06, 0)])
LOWER = profile([(-0.03, 0), (0, 0.8), (0.23, 1), (0.67, 0.72), (1, 0.54), (1.03, 0)])


def head(x, z, h, face, y, blink=0, glasses=False):
    rot = Euler((0, 0, asin(face)))
    m = rot.to_matrix()
    center = v(x, z, y)

    def p(a, b, d):
        return center + m @ v(a * h, b * h, d * h)

    def detail(a, b, d, w, q, depth, color):
        return item("ball", color, p(a, b, d), v(w, q, depth) * h, rot)

    item(SKULL, SKIN, center, (h, h, h), rot)
    detail(0, -0.105, -0.378, 0.106, 0.123, 0.139, SKIN)
    detail(0, -0.045, -0.363, 0.078, 0.208, 0.079, SKIN)
    detail(0, -0.235, -0.404, 0.154, 0.022, 0.05, 0x643F38)
    for sign in SIDES:
        detail(sign * 0.335, -0.082, 0.027, 0.094, 0.185, 0.106, SKIN)
        detail(0.142 * sign, 0.003, -0.339, 0.127, 0.049 - 0.041 * blink, 0.079, 0x372A22)
        if blink < 0.66:
            detail(0.134 * sign, 0.012, -0.381, 0.018, 0.014, 0.015, WHITE)
        bar(
            p(0.076 * sign, 0.087, -0.378),
            p(0.225 * sign, 0.071, -0.31),
            0.014 * h,
            BROWN,
        )
        if glasses:
            for i in range(12):
                a, b = i * pi / 6, (i + 1) * pi / 6

                def eye(u):
                    return p(0.156 * sign + 0.128 * cos(u), 0.008 + 0.087 * sin(u), -0.408)

                bar(eye(a), eye(b), 0.013 * h, INK)
    if glasses:
        bar(p(-0.034, 0.017, -0.423), p(0.034, 0.017, -0.423), 0.012 * h, INK)
    detail(0, 0.274, 0.055, 0.773, 0.553, 0.842, BROWN)
    detail(0, 0.008, 0.231, 0.69, 0.714, 0.455, BROWN)
    for sign in SIDES:
        detail(sign * 0.297, 0.14, 0.058, 0.145, 0.377, 0.605, BROWN)
    for i in range(6):
        detail(
            (i - 2.5) * 0.085,
            0.302 - 0.017 * abs(i - 2),
            -0.252,
            0.183,
            0.232 + 0.017 * sin(i),
            0.248,
            BROWN,
        )


def hand(x, z, length, a, y, side=1, curl=0):
    """Palm centre and direction in the camera plane. Thumb opposes the four fingers."""

    def p(u, w, depth=0):
        return v(
            x + length * (u * cos(a) - side * w * sin(a)),
            z + length * (u * sin(a) + side * w * cos(a)),
            y + depth * length,
        )

    item("ball", SKIN, p(0, 0), v(0.64, 0.49, 0.24) * length, (0, -a, 0))
    for i in range(4):
        spread = (i - 1.5) * 0.112
        q = 0.64 + 0.09 * cos(1.35 * (i - 2))
        root = p(0.16, spread)
        knuckle = p(0.43 - 0.062 * curl, spread * 1.12, -0.04)
        tip = p(q - 0.24 * curl, spread * 1.25, -0.035 - 0.18 * curl)
        for start, end, r in [(root, knuckle, 0.062), (knuckle, tip, 0.052)]:
            bar(start, end, r * length, SKIN)
            item("ball", SKIN, end, (r * length * 2,) * 3)
    bar(p(-0.12, 0.157), p(0.148, 0.324, -0.09), 0.089 * length, SKIN)
    bar(
        p(0.148, 0.324, -0.09),
        p(0.397, 0.284 - 0.125 * curl, -0.107),
        0.073 * length,
        SKIN,
    )
    item("ball", SKIN, p(0.397, 0.284 - 0.125 * curl, -0.107), (0.15 * length,) * 3)


def limb(a, b, r, c, kind):
    return item(kind, c, a, (r, r, (b - a).length), (b - a).to_track_quat("Z", "Y").to_euler())


def joint(a, b, length, pole):
    d = b - a
    axis = d.normalized()
    n = (pole - axis * pole.dot(axis)).normalized()
    return (a + b) / 2 + n * sqrt(max(0, length * length - 0.25 * d.length_squared))


def actor(x, z, h, c, t, face, walk, lean, hands):
    yaw = asin(face)
    front = v(sin(yaw), 0, -cos(yaw))
    axis = v(cos(yaw), 0, sin(yaw))
    phase = 6.4 * t
    foot = v(x, z)
    hip = foot + v(0, 0.50 + 0.012 * abs(walk) * (1 - cos(phase * 2))) * h
    angle = -0.78 * lean
    stem = v(sin(-angle), cos(angle)) * h
    neck = hip + stem * 0.324
    pose = (Euler((0, -angle, 0)).to_matrix() @ Euler((0, 0, yaw)).to_matrix()).to_euler()
    item(BODICE, c, hip, (h, h, h), pose)
    p = neck + stem * 0.087
    bar(neck - stem * 0.04, p, h * 0.041, SKIN)
    head(p.x, p.z, 0.174 * h, face, p.y, blink=max(0, 1 - abs(t % 3.4 - 2.36) * 11))
    for sign in SIDES:
        a = phase + (pi if sign == 1 else 0)
        ankle = (
            foot
            + axis * 0.066 * h * sign
            + front * 0.173 * h * walk * cos(a)
            + v(0, 0.057 + 0.089 * abs(walk) * max(0, -sin(a))) * h
        )
        upper = hip + axis * sign * 0.062 * h
        knee = joint(upper, ankle, 0.231 * h, front)
        limb(upper, knee, 0.062 * h, COAL, UPPER)
        limb(knee, ankle, 0.047 * h, COAL, LOWER)
        item("ball", COAL, knee, (0.081 * h,) * 3)
        shoe = ankle + front * 0.029 * h - v(0, 0.022 * h)
        item(
            "round",
            INK,
            shoe,
            (0.09 * h, 0.16 * h, 0.067 * h),
            (walk * sin(a) * 0.28, 0, yaw),
        )
        shoulder = hip + stem * 0.273 + axis * 0.119 * sign * h
        p = (
            shoulder
            + v(0, -0.344 + abs(walk) * 0.048) * h
            + axis * sign * 0.016 * h
            - front * (0.137 * h * walk * cos(a))
        )
        if sign in hands:
            p = v(*hands[sign])
        elbow = joint(shoulder, p, 0.183 * h, -front * 0.34 + v(0, -1) + sign * axis * 0.31)
        limb(shoulder, elbow, 0.05 * h, c, UPPER)
        item("ball", c, shoulder, (0.096 * h,) * 3)
        item("ball", SKIN, elbow, (0.071 * h,) * 3)
        limb(elbow, p, 0.036 * h, SKIN, LOWER)
        if sign in hands:
            hand(
                p.x,
                p.z,
                0.094 * h,
                atan2(p.z - elbow.z, p.x - elbow.x),
                p.y,
                sign,
                0.77,
            )
        else:
            item("ball", SKIN, p, v(0.058, 0.092, 0.05) * h)
