"""Six dancers on one stage. Positions, arm phrases and lighting share a beat clock."""

from math import cos, pi, sin

from .dancers import actor, track, window
from .models import blend, frame_camera, make, smooth, span


def route(i, t):
    """Even IDs take the downstage lane. All angles are in stage coordinates."""
    s = 1 if i % 2 == 0 else -1
    c = 3.6 * (i // 2 - 1)
    flipped = c + s * 0.9
    line = (-c + s * 0.9, 0.0)
    angles = (0, pi / 3, -pi / 3, 2 * pi / 3, -2 * pi / 3, pi)
    a = angles[i]
    circle = (2.65 * cos(a), 2.65 * sin(a))
    front = (c, -s * 1.60)
    if t <= 5:
        x, y = c - s * 0.9, 0.0
    elif t <= 7:
        x, y = c - s * (0.9 - 0.2 * smooth(t, 5, 6)), 0.0
    elif t <= 10:
        theta = pi * smooth(t, 7, 10)
        radius = 0.70 + 0.20 * smooth(t, 7, 8)
        x, y = c - s * radius * cos(theta), -s * radius * sin(theta)
    elif t <= 15:
        x, y = flipped, (abs(flipped) * 0.64 - 2.05) * smooth(t, 10, 12)
    elif t <= 20:
        x, y = blend((flipped, abs(flipped) * 0.64 - 2.05), front, smooth(t, 15, 17.5))
    elif t <= 25:
        theta = pi * smooth(t, 20, 24.5)
        x, y = c * cos(theta), s * (-1.6 + c / 3.6 * 1.08 * sin(theta))
    elif t <= 30:
        u = smooth(t, 25, 26.9)
        x, y = -c + s * (0.7 * u + 0.2 * smooth(t, 28, 29.5)), -1.6 * s * (1 - u)
    elif t < 40:
        x, y = blend(line, circle, smooth(t, 35, 39))
    else:
        step = 2 * pi / 3
        inside = i in (0, 3, 4)
        split = smooth(t, 45, 46) - smooth(t, 50.9, 52.5)
        r = 2.65 + (-1.34 if inside else 0.87) * split
        a += step * (
            min(1, (t - 40) / 5)
            + (-1 if inside else 1) * smooth(t, 46, 50)
            + (0 if inside else smooth(t, 50, 52.5))
        )
        x, y = blend((r * cos(a), r * sin(a)), line, smooth(t, 52.5, 55))
    return x, y, 0.0


def wave(i, t):
    return max(
        window(t, a, a + 1, 0.36)
        for a in (0.5 + i * 0.5, 40.5 + (0, 1, 5, 2, 4, 3)[i] * 0.5, 55.5 + i * 0.5)
    )


def phrase(i, t):
    s = 1 if i % 2 == 0 else -1
    wave_height = wave(i, t)
    folded = window(t, 4.2, 4.8, 0.29)
    arrow = 14 if i in (1, 4) else 13 if i in (0, 5) else 12
    pulse = window(t, arrow, arrow + 1, 0.42)
    row_low = window(t, 17.55, 18.45, 0.38)
    row_high = window(t, 18.55, 19.45, 0.38)
    low, high = (row_low, row_high) if s > 0 else (row_high, row_low)
    peak = 33 - i // 2
    dt = min(abs(t - peak), abs(t - 34))
    airborne = 0.33 * max(0, 1 - (dt / 0.26) ** 2)
    compression = max(
        window(t, a - 0.5, a + 0.5, 0.18) * (1 - smooth(0.24 - abs(t - a), 0.0, 0.24))
        for a in (peak, 34)
    )
    inner = i in (0, 3, 4)
    split = window(t, 45, 51, 1)
    fan = smooth(t, 59, 59.5)
    dip = max(
        0.24 * pulse,
        0.21 * low,
        0.17 * folded,
        0.16 * compression,
        0.16 * inner * split,
        0.28 * fan * (i in (2, 3)),
    )
    dip = max(dip, 0.12 * wave_height * (1 - wave_height) * 4)
    hands = {}
    meet = smooth(t, 5.6, 6.32) * smooth(-t, -7, -6.65)
    second = window(t, 26.9, 28, 0.42)
    spin = (s * 2 * pi * smooth(t, 20.25, 24.25)) if i in (2, 3) else 0
    for d in [-1, 1]:
        p = (d * 0.32, -0.095, 0.755 - dip)
        high_arm = max(
            wave_height,
            high,
            airborne / 0.33,
            window(t, arrow + 0.6, arrow + 1.25, 0.29),
        )
        wide = max(window(t, 36, 40.15, 0.85), low, split * (not inner))
        p = blend(p, (d * 0.815, -0.05, 1.34 - dip), wide)
        p = blend(p, (d * 0.47, -0.09, 1.91 - dip), high_arm)
        p = blend(p, (d * 0.3, -0.39, 1.21 - dip), window(t, 20, 24.8, 0.67))
        touch = (d * 0.7, -0.13, 1.415)
        out = (d * 0.57, -0.06, 1.82)
        p = blend(p, touch if d == s else out, meet)
        p = blend(p, touch if d == -s else out, second)
        p = blend(p, (d * 0.62, -0.08, 1.76 - dip), fan)
        hands[d] = p
    light = max(
        wave_height,
        meet,
        second,
        fan,
        window(t, peak - 0.5, peak + 0.5, 0.25),
        window(t, 33.5, 34.5, 0.25),
    )
    return dict(
        hands=hands,
        drop=dip,
        rise=airborne,
        bow=0.67 * dip,
        spread=0.52 * dip,
        spin=spin,
    ), light


CAMERA = [
    (0, 0, -11.95, 3.2, 0, 0.1, 0.94, 36),
    (4.6, 1.5, -12.2, 2.85, 0, 0.1, 1.1, 36),
    (6.65, 0, -11.8, 3.5, 0, 0.1, 1, 37),
    (9, -1.7, -9.15, 8.5, 0, 0, 0.86, 36),
    (14, -2.66, -9.84, 7.4, 0, 0, 0.9, 35),
    (17.5, -2.1, -8.6, 9.5, 0, 0, 0.9, 36),
    (21, 0, -2.1, 14.8, 0, 0, 0.78, 36),
    (23.5, 0, -2.1, 14.8, 0, 0, 0.78, 36),
    (27.5, 0.85, -11.5, 4.24, 0, 0, 1, 37),
    (31, 0, -11.9, 1.6, 0, 0, 1, 36),
    (35, 0, -11.9, 1.6, 0, 0, 1, 36),
    (40, 0, -1.35, 15.2, 0, 0, 0.75, 36),
    (45, 0, -1.35, 15.7, 0, 0, 0.75, 36),
    (47, 0, -1.35, 17.2, 0, 0, 0.75, 36),
    (50, 0, -1.35, 17.2, 0, 0, 0.75, 36),
    (52.5, 0, -6.7, 12.4, 0, 0, 0.75, 35),
    (55.5, 0, -11.95, 3.2, 0, 0.1, 0.94, 36),
    (60, 0, -11.95, 3.2, 0, 0.1, 0.94, 36),
]


def build():
    cloth = (0xE1273E, 0xFFFDF1, 0x315ADA, 0xFFD037, 0x13BB72, 0xA540EC)
    skin = (0xE1AF88, 0xA8674D, 0xE5AC83, 0xB07653, 0xE9AF87, 0xD08E6A)
    people = [
        actor(color, lambda t, j=i: route(j, t), skin=skin[i]) for i, color in enumerate(cloth)
    ]
    make("box", (0, 0, -0.14), (26, 19, 0.276), 0x484456)
    for x in range(-12, 13):
        make("box", (x, 0, 0.001), (0.012, 18, 0.002), 0x3C394A)
    for j in range(48):
        a, b = 2 * pi * j / 48, 2 * pi * (j + 1) / 48
        span(
            (2.65 * cos(a), 2.65 * sin(a), 0.001),
            (2.65 * cos(b), 2.65 * sin(b), 0.001),
            0.015,
            0xC28F4C,
        )
    make("box", (0, 6, 4), (32, 1, 10), 0x161D36)
    for x in range(-25, 26):
        make("tube", (x * 0.49, 5.54, 4), (0.51, 0.48, 8), 0x212940)
    for s in [-1, 1]:
        for j in range(3):
            make("tube", (s * (5.5 + j * 0.44), 5.15, 1.72), (0.11, 0.11, 3.44), 0xE7B975)
    lights = [make("tube", (0, 0, 0.009), (1, 1, 0.01), 0xE6BE85) for _ in people]

    def draw(shot, t, cam):
        targets = {}
        for i, (move, lamp) in enumerate(zip(people, lights)):
            state, power = phrase(i, t)
            move(t, **state)
            x, y, _ = route(i, t)
            targets[f"dancer-{i}"] = ((x, y, 1 + state["rise"]), 1.1)
            lamp.location = (x, y, 0.012 if power else -0.3)
            lamp.scale = (power * 1.32, power * 1.32, 0.012)
        cx, cy, cz, x, y, z, lens = track(CAMERA, t)
        return frame_camera(cam, ((cx, cy, cz), (x, y, z), lens), targets)

    return draw
