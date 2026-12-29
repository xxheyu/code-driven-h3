"""Change scale with the lens. Train and paw are independently timed solids."""

from math import sin, cos, pi, exp
from .geometry import (
    back,
    reset,
    start_scene,
    v,
    item,
    box,
    ball,
    line,
    profile,
    lathe,
    s,
    pulse,
    WHITE,
    INK,
    COAL,
    TAN,
    SKIN,
    AMBER,
    SILVER,
    IRON,
    LIGHT,
    BROWN,
    ORANGE,
    RED,
    SIDES,
)
from .cast import head, actor, hand

EAR = profile([(0, 0.54), (0.19, 0.48), (0.96, 0.08), (1, 0)])
NIGHT = 0x192236
BRASS = 0xCC8D27


def train(x, z, h, face=1, y=0):
    def part(a, b, w, q, c, d=0):
        box(
            x + a * h * face,
            z + b * h,
            w * h,
            q * h,
            c,
            y + d * h,
            d=0.072 * h,
            soft=True,
        )

    part(0, 0, 0.94, 1, BRASS)
    part(0, 0.49, 0.93, 0.12, IRON)
    part(0, -0.19, 0.94, 0.091, WHITE, -0.052)
    part(0, -0.49, 0.96, 0.11, INK, -0.01)
    part(0, 0.11, 0.21, 0.61, COAL, -0.067)
    part(0, 0.41, 0.21, 0.089, LIGHT, -0.096)
    for a in SIDES:
        part(0.266 * a, 0.123, 0.253, 0.334, NIGHT, -0.06)
        for r, c, d in ((0.16, INK, -0.11), (0.116, LIGHT, -0.161)):
            ball(x + 0.299 * a * h * face, z - 0.239 * h, r * h, r * h, c, y + h * d)
        part(0.261 * a, -0.51, 0.18, 0.146, COAL)
    for i in range(10):
        b = -0.723 - 0.495 * i
        part(b, 0.01, 0.515, 0.93, BRASS, 0.141)
        part(b, 0.127, 0.355, 0.35, NIGHT, 0.089)
        part(b, 0.266, 0.326, 0.039, AMBER, 0.04)
        part(b, -0.15, 0.52, 0.079, WHITE, 0.076)
        part(b, 0.49, 0.516, 0.09, IRON, 0.13)
        part(b, -0.46, 0.512, 0.08, COAL, 0.112)
        ball(x + b * h * face, z - 0.496 * h, 0.223 * h, 0.218 * h, INK, y + 0.084 * h)
        ball(x + b * h * face, z - 0.496 * h, 0.10 * h, 0.10 * h, IRON, y - 0.013 * h)


def city(j):
    for i in range(9):
        x = -6 + i * 3.87
        if j == 1 and 2 < x < 14:
            continue
        top = 3.6 + ((i * 7) % 5) * 1.49
        height = 12 if j < 4 else top - 1.32
        if j >= 4 and (x < -2.7 or x > 18.65):
            continue
        box(x, top - height / 2, 3.68, height, COAL if j < 4 else 0x887465, 7, d=2.89)
        box(x, top, 3.79, 0.25, IRON, 7, d=3.14)
        for k in range(12):
            if j >= 4 and top - 0.74 - k // 3 * 1.21 < 1.68:
                continue
            box(
                x + (k % 3 - 1),
                top - 0.74 - k // 3 * 1.21,
                0.45,
                0.69,
                LIGHT if (i + k) % 3 == 0 else INK,
                5.436,
            )
        line(x, top, x, top + 1.26, 0.038, IRON, 6)
    if j in (0, 4, 5):
        box(10, 6, 16, 0.34, IRON, 5.2)
        for i in range(10):
            a = 2.6 + 1.53 * i
            line(a, 6, a + 0.76, 7.42, 0.081, COAL, 4.9)
            line(a + 0.76, 7.42, a + 1.53, 6, 0.081, COAL, 4.9)
    if j in (0, 2, 3):
        for i in range(40):
            x = i * 1.39 % 18
            box(x, 0.22 + (i * 2.75) % 2, 0.14 + i % 6 * 0.062, 0.026, 0x969FAD, 1.71)


def cat(x, z, h, t, blink=0):
    ball(x, z, 1.23 * h, h, ORANGE)
    for a in SIDES:
        lathe(
            EAR,
            x + 0.39 * a * h,
            z + 0.236 * h,
            0.45 * h,
            0.571 * h,
            ORANGE,
            0.015,
            (0, 0.264 * a, 0),
        )
        lathe(
            EAR,
            x + 0.396 * a * h,
            z + 0.302 * h,
            0.29 * h,
            0.38 * h,
            0xD79C87,
            -0.109 * h,
            (0, 0.29 * a, 0),
        )
        ex = x + 0.251 * a * h
        for scale, c, d in ((1, BROWN, 0.394), (0.8, AMBER, 0.421), (0.39, INK, 0.45)):
            ball(
                ex,
                z + 0.062 * h,
                0.211 * h * scale,
                h * (0.014 + 0.174 * (1 - blink)),
                c,
                -d * h,
                d=0.077 * h,
            )
        if blink < 0.8:
            ball(ex - 0.022 * h, z + 0.093 * h, 0.038 * h, 0.038 * h, WHITE, -0.498 * h)
        ball(x + 0.123 * a * h, z - 0.177 * h, 0.393 * h, 0.288 * h, WHITE, -0.381 * h)
        for q in range(4):
            line(
                x + 0.198 * a * h,
                z + (-0.127 - 0.03 * q) * h,
                x + (0.79 + 0.048 * q) * a * h,
                z + (-0.02 - 0.112 * q + 0.017 * sin(t * 5 + q)) * h,
                0.0047 * h,
                WHITE,
                -0.525 * h,
            )
        for q in range(3):
            ball(
                x + a * (0.079 + 0.1 * q) * h,
                z + (0.36 - q * 0.031) * h,
                0.047 * h,
                0.195 * h,
                TAN,
                -0.321 * h,
                0.19 * a,
            )
    ball(x, z - 0.098 * h, 0.174 * h, 0.115 * h, 0xBB7166, -0.52 * h)
    line(x, z - 0.15 * h, x, z - 0.261 * h, 0.009 * h, BROWN, -0.539 * h)


def paw(x, z, h, y):
    for i in range(4):
        a = i - 1.5
        ball(
            x + a * 0.239 * h,
            z + 0.05 * abs(a) * h,
            0.348 * h,
            0.439 * h,
            WHITE,
            y - 0.074 * h * (1.5 - abs(a)),
        )


def scene(j, t):
    back(NIGHT if j < 4 else 0x735F4D, COAL if j < 4 else TAN, 3.16)
    if j == 4:
        box(8, -7.04, 84, 1.29, 0x665751, 3.5, d=25)
        box(8, -0.61, 23, 13, 0x20212B, 10)
    city(j)
    if j == 0:
        for x in (-6, 4.76):
            line(x, -0.32, 12.29, 3.16, 0.093, SILVER, 0.04, 4)
        for i in range(14):
            f = i / 14
            line(
                12.29 - 18.29 * f,
                3.16 - 3.48 * f,
                12.29 - 7.53 * f,
                3.16 - 3.48 * f,
                0.065,
                BROWN,
                0.32 + 4 * (1 - f),
            )
        line(4, 0, 4, 7.7, 0.121, INK, 1)
        box(4, 6.69, 0.61, 1.49, COAL, 1, soft=True)
        ball(4, 7.12, 0.43, 0.43, RED, 0.68)
        f = s(t, 1.86, 6.25)
        p = min(1, max(0, (t - 5) / 4.9))
        x = 12.38 - 1.67 * f - 60 * p * p
        h = 1.29 + 2.45 * f + 3.39 * s(t, 5.14, 7.13)
        train(x, 3.77 + 0.49 * p, h, -1)
        if t < 2:
            for side in SIDES:
                ball(
                    12.38 + 0.39 * side,
                    3.46,
                    0.17 + 0.16 * s(t, 1, 1.53),
                    0.17 + 0.16 * s(t, 1, 1.53),
                    LIGHT,
                    -0.33,
                )
        return 0, 0, 1
    if j == 1:
        z = 5.43 + 8 * s(t, 8, 9)
        a = s(t, 4.96, 6.76)
        b = 1 - pulse(t, 7.08, 7.36, 7.4, 7.81)
        opening = (0.063 + 0.94 * s(t, 1.06, 2.94)) * b
        ball(9, z, 10, 9, TAN, 1, d=2)
        ball(9, z, 5.63, 4.2, AMBER, -1, d=1.85)
        ball(9.25 - 1.52 * a, z - 0.68 * a, 1.26, 4.12, INK, -1.95, d=0.52)
        for side in SIDES:
            box(9, z + side * (2.51 + 1.87 * opening), 7.49, 5, TAN, -2.64, soft=True)
            box(8 + 7.01 * side, 4, 7.96, 14, COAL, -3.83)
            for i in range(7):
                box(8 + 3.67 * side, i * 1.36, 0.64, 0.76, LIGHT if i % 2 else INK, -4)
                box(8 + 4.63 * side, i * 1.36 - 0.55, 3.87, 0.17, IRON, -4.11)
            if 2.5 < t < 5.18:
                ball(
                    10.94 + 0.23 * side - 3.96 * s(t, 3, 5),
                    z - 0.64,
                    0.24,
                    0.24,
                    LIGHT,
                    -2.42,
                )
        return 0.028 * sin(31 * t) * a, 0, 1
    if j == 2:
        for z in (1.5, 1.69):
            box(8, z, 24, 0.077, SILVER)
        train(5.03 + 2.61 * s(t, -0.28, 3.53), 3.28, 2.79)
        land = s(t, 2.14, 2.62)
        z = 4.81 - 2.48 * land + 0.109 * exp(-(((t - 2.77) / 0.14) ** 2))
        line(12, 11, 10.91, z + 0.81, 1.53, ORANGE)
        for n in range(4):
            ball(11.51 - 0.16 * n, 8.56 - n * 0.74 + z - 4, 3.21, 0.38, TAN, -0.47, 0.16)
        ball(10.7, z + 1, 3.42, 2.89, ORANGE)
        paw(10.43, z, 3.24, -1.31)
        for i in range(30):
            p = (t - 2.47 - 0.002 * i) * 1.32
            if 0 < p < 1:
                ball(
                    10.43 + p * 6 * cos(i),
                    1.73 + p * (1 - p) * (9 + i % 7),
                    0.083,
                    0.185,
                    WHITE,
                    -2.24,
                    t + i,
                )
        return 0, 0.12 * sin(45 * t) * exp(-abs(t - 2.55) * 7), 1
    if j == 3:
        train(4.32, 3.59, 3.74)
        d = s(t, 0, 1.74) + 0.049 * sin(t * 6) - s(t, 6, 6.46)
        cat(9.55 - 1.41 * d, 6.44 - 1.27 * d, 6.82, t, pulse(t, 5, 5.83, 6.25, 7))
        wind = sin(14 * t) * exp(-abs(t - 6.37) * 1.3)
        line(13, 1.76, 13 + wind, 5.66, 0.08, INK, -0.7)
        ball(13 + wind, 5.67, 0.4, 0.56, LIGHT, -0.74)
        return 0, 0.14 * wind, 1 - 0.248 * s(t, 6.6, 8.25)
    box(8, 0.83, 22, 1.07, TAN, d=10)
    for x in (-1, 17):
        box(x, -2.17, 0.68, 6, BROWN)
    if j == 4:
        for a in SIDES:
            x = 8 + a * 14.36
            line(x, -6, x, 11, 0.14, INK)
            box(x, 9, 7.18, 7.69, INK, 1, -a * 0.35, 2)
            box(x, 9, 6.69, 7.22, WHITE, -0.13, -a * 0.35)
            for side in SIDES:
                line(x, -3, x + 2.14 * side, -6, 0.124, INK)
        train(5.33, 2.46, 1.21)
        ball(12, 4.02, 5.33, 4.51, ORANGE, 1)
        lick = pulse(t, 5.17, 5.84, 8.44, 9.73)
        cat(10, 5.34 - 0.68 * lick, 3.58, t)
        for a in SIDES:
            z = 1.95 + (a > 0) * 1.34 * lick
            line(10.5 + a, 3.89, 10 + a, z, 0.57, ORANGE, -0.52)
            paw(10 + a, z, 1.71, -1.48)
        x = 37 - 16.1 * s(t, 6.12, 7.39)
        actor(
            x,
            -5.61,
            19.32,
            TAN,
            t,
            -0.87,
            0.42 * pulse(t, 6, 6.8, 7, 7.7),
            -0.71 * s(t, 6.21, 7.76),
            hands={-1: (x - 4.42, 4.99 + 4.72 * s(t, 8.2, 8.96), -2.71)},
        )
        zoom = 1.13 - 0.54 * s(t, 1.99, 3.28) - 0.21 * s(t, 3.09, 3.98)
        return 1.14 * (1 - s(t, 2, 4)), 0.1 - 2.16 * s(t, 2, 4), zoom
    # Two rails in depth curve behind the sleeping cat.
    for r in (5.82, 6.51):
        for i in range(36):
            a, b = 2 * pi * i / 36, 2 * pi * (i + 1) / 36
            line(
                8 + r * cos(a),
                1.51,
                8 + r * cos(b),
                1.51,
                0.058,
                SILVER,
                0.7 * r * sin(a),
                0.7 * r * sin(b),
            )
    ball(16, 4.5, 8, 6, TAN, 5)
    head(13.69, 7.27 + 0.18 * sin(t), 4.14, -0.7, y=3, glasses=True)
    a = s(t, 0, 1.86)
    x = 11.26 - 0.66 * a
    line(10.6, 1.61, x, 3.92, 0.066, INK)
    ball(x, 4, 0.39, 0.52, LIGHT)
    hx = x + 4.75 * s(t, 2.21, 6.72)
    line(16, 5.89, hx, 3.31, 0.58, SKIN, 1, -0.29)
    hand(hx, 3.23, 1.58, -2.32, y=-0.35, curl=0.71)
    ball(6.89, 3.13, 4.6, 2.48, ORANGE, 1)
    for i in SIDES:
        paw(8.06 + 0.59 * i, 1.97, 1, -0.69)
    cat(
        8.14 + 0.66 * s(t, 7, 10),
        3.23 - 0.39 * s(t, 3, 4.78),
        2.19,
        t,
        1 - pulse(t, 7, 8, 12, 13),
    )
    line(6, 3, 4.62, 3.44 + 0.89 * pulse(t, 12, 12.44, 12.56, 13.41), 0.21, ORANGE)
    p = s(t, 6.99, 14.46)
    arc = 3.96 + 2 * pi * s(t, 6.99, 11.48) + 2.99 * s(t, 11.48, 14.22)
    for car in range(3):
        a = arc - 0.51 * car
        angle = pi / 2 + a

        def piece(along, across, z, size, c):
            x = 8 + 6.1 * cos(a) + along * cos(angle) - across * sin(angle)
            y = 4.27 * sin(a) + along * sin(angle) + across * cos(angle)
            item("round", c, v(x, z, y), size, (0, 0, angle))

        piece(0, 0, 2.32, (2.48, 1.14, 1.48), BRASS)
        piece(0, 0, 3.08, (2.49, 1.24, 0.22), IRON)
        piece(0, 0, 2.13, (2.52, 1.19, 0.12), WHITE)
        for i in range(-2, 3):
            piece(0.45 * i, 0, 2.64, (0.32, 1.19, 0.47), INK)
        piece(0, 0, 2.62, (2.52, 0.92, 0.48), INK)
        for edge in SIDES:
            piece(0.77 * edge, 0, 1.61, (0.4, 1.05, 0.32), INK)
            if not car:
                piece(
                    1.26,
                    edge * 0.33,
                    2.18,
                    (0.09, 0.16, 0.16),
                    LIGHT if t > 6.04 else SILVER,
                )
    return 0.56 * p, 0, 1 - 0.075 * (t / 15)


def build():
    start_scene()

    def draw(shot, t, cam):
        reset()
        dx, dz, zoom = scene(shot, t)
        # At y=0 the 81 mm lens frames a stage 16 units across.
        cam.location = (8 + dx, -36 / zoom, 32 / 7 + dz)
        cam.rotation_mode = "XYZ"
        cam.rotation_euler = (pi / 2, 0, 0)
        cam.data.sensor_width = 36
        cam.data.lens = 81
        return {}

    return draw
