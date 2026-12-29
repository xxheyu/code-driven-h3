"""Sky fight. Vary the wind-up for each punch in the repeating exchange."""

import numpy as np

from cvm.action.rig.solve import Player, keys, mv, rot, along
from cvm.action.rig.stage import Props, Shot, lathe
from .controls import anchored, relative, row
from .fracture import break_wall, indentation


def ring():
    verts, faces = [], []
    for i in range(40):
        a = np.pi * i / 20
        for j in range(8):
            b = np.pi * j / 4
            r = 13 + 0.74 * np.cos(b)
            verts.append([r * np.cos(a), 0.74 * np.sin(b), r * np.sin(a)])
            k, q = i * 8 + j, i * 8 + (j + 1) % 8
            faces.append([k, q, (q + 8) % 320, (k + 8) % 320])
    return verts, faces


SHAPES = {
    "quiff": lathe(
        [(0, 0.73, 0.6, 0), (0.28, 1, 0.94, 0), (0.7, 0.46, 0.5, 0.19), (1, 0.025, 0.023, 0.51)], 9
    ),
    "halo": ring(),
    "cliff": lathe(
        [
            (-1, 0.36, 0.45, -0.21),
            (-0.45, 0.97, 0.75, 0.08),
            (0.17, 1, 0.98, 0),
            (0.79, 0.78, 0.74, -0.14),
            (1, 0.32, 0.42, -0.22),
        ],
        7,
        0.16,
    ),
}


def scenery(label):
    env = Props([0])
    start = label in {"charge", "guard"}
    floor = 0 if start else -510
    env.box([0, floor - 4, 0], [9500, 8, 6800], 0.32)
    rng = np.random.default_rng(801)
    for layer in [0, 1]:
        for i in range(21):
            x = -3260 + i * 322
            y = rng.uniform(380, 1260) + 290 * layer
            env.put(
                "ridge",
                [x, floor - 80, -1800 - 1290 * layer + rng.uniform(-285, 240)],
                rot("YZ", rng.uniform(-180, 180), rng.uniform(-21, 20)),
                [rng.uniform(275, 460), y, rng.uniform(265, 400)],
                rng.uniform(0.18, 0.33) + 0.11 * layer,
            )
    if start:
        for i in range(30):
            x, z = rng.uniform(-550, 670), rng.uniform(-485, -74)
            env.put(
                "cliff",
                [x, 0, z],
                rot("ZX", rng.uniform(-80, 80), rng.uniform(-45, 45)),
                rng.uniform(17, 100, 3),
                0.32,
            )
    if label == "cliff":
        for i in range(-4, 5):
            env.put(
                "cliff",
                [i * 233, 729, -329 - 120 * abs(i)],
                rot("Z", 7 * i),
                [275, 1060 - abs(i) * 137, 235],
                0.25 + 0.025 * (i % 3),
            )
    return env


def finish(shot, label, index):
    # Different silhouettes and gloves survive even at the crash wide angle.
    for name, player in shot.people.items():
        skull = player.points["head"]
        head = next(m[:, :3, :3] for g, _, m in player.parts if g == "head")
        hero = name == "a"
        p = shot.props
        p.put("ball", skull + mv(head, [0, 6, -2]), head, [9.7, 8.1, 10.7], 0.73 if hero else 0.65)
        for j in range(11):
            turn = 360 * j / 11
            x = np.sin(np.radians(turn))
            back = np.cos(np.radians(turn))
            pitch = (-28 if hero else -8) + (28 if hero else 15) * back
            if j < 2 and hero:
                pitch = 72 - 20 * j
            radius = 5.6 if hero else 5.0
            height = (17 if hero else 20) - (j % 3) * 2.5
            if hero and j < 2:
                height, radius = 8, 3.3
            vector = head @ rot("ZX", -x * (49 if hero else 23), pitch)
            p.put(
                "quiff",
                skull + mv(head, [x * 6, 7, back * 7 - 1]),
                vector,
                [radius, height, radius],
                0.81 if hero else 0.72,
            )
        if hero:
            upright = head[:, :, 1]
            # Avoid spinning the halo around the skull with a chin tuck.
            normal = 0.45 * upright + [0, 0.55, 0]
            p.put(
                "halo",
                skull + 26 * upright + [0, 6, 0],
                along(normal, np.array([0.0, 0.0, 1.0])),
                shade=1.1,
            )
            for g, _, m in player.parts:
                if g in ("thigh", "shin"):
                    p.put(g, m[:, :3, 3], m[:, :3, :3], [1.34, 1.0, 1.31], 0.88)
        else:
            for side in "lr":
                wrist = player.points[side + "Wrist"]
                p.rod(wrist + (player.points[side + "Elbow"] - wrist) * 0.5, wrist, 5.35, 1.0)
                ankle = player.points[side + "Ankle"]
                p.rod(ankle + (player.points[side + "Knee"] - ankle) * 0.64, ankle, 6.56, 0.98)


def charge(t, notes):
    b = Player(
        t,
        [
            [0, 0, 80, 0, 13, 2, 7],
            [6, 0, 75, -4, 8, 0, 6],
            [11, -4, 69, -5, 5, 5, 4],
            [13.5, 0, 71, 0, 12, -2, 4],
            [14.3, 5, 80, 4, 24, -6, 16],
            [15.6, 1, 78, 1, 19, -2, 8],
            [18, 0, 74, 0, 17, -1, 4],
        ],
        [
            [0, 30, 119, 39, 0, 119, 44],
            [4, 27, 122, 46, 5, 122, 50],
            [11, 24, 113, 42, -3, 113, 44],
            [13.4, 34, 119, 51, 7, 118, 54],
            [14.4, 46, 131, 65, 22, 130, 74],
            [17, 42, 121, 64, 21, 118, 68],
        ],
        [54, 8, 21, -55, 8, -12],
        toes=[40, 0, 0, -16, 0, 0],
        curl=[0.32, 0.35],
    )
    shot = Shot(
        t,
        [
            [0, 55, 88, 13, 202, -15, 4, 537],
            [11, 44, 90, 16, 197, -16, 4, 508],
            [13.8, 31, 100, 30, 188, -19, 2, 491],
            [15, 57, 122, 60, 164, -22, 0, 531],
            [18, 246, 146, 227, 154, -35, 1, 544],
        ],
        b=b,
    )
    orb = np.array(notes["props"]["energyball"])
    pulse = [[0, 0.08], [3, 0.34]] + [[f, h * 0.126] for f, _, _, _, h, _ in orb if 4 <= f <= 17]
    r = keys(t, pulse)[:, 0]
    centre = (b.points["lHand"] + b.points["rHand"]) / 2
    delta = np.maximum(t - 13.85, 0)
    centre += row(t, delta * 36, delta * 4, delta * 64)[:, 1:] + [5, 0, 16]
    shot.props.put("ball", centre, scale=np.repeat(r[:, None], 3, 1), shade=1.43)
    shot.props.points["orb"] = centre
    return shot


def debris(shot, origin, start, count, speed):
    rng = np.random.default_rng(count)
    for i in range(count):
        t = shot.t
        dt = np.maximum(0, t - start - rng.uniform(0, 1.8))
        scale = rng.uniform(2.8, 14, 3)
        spread = rng.normal(size=3) * [17, 18, 16]
        velocity = (
            np.array([rng.uniform(-1, 1), rng.uniform(-0.34, 1.25), rng.uniform(-0.16, 0.85)]) * speed
        )
        xyz = origin + spread + dt[:, None] * velocity
        xyz[:, 1] -= 1.74 * dt * dt
        radius = scale * np.clip(dt[:, None] * 3, 0.002, 1)
        shot.props.put(
            "cliff",
            xyz,
            rot("ZXY", dt * rng.uniform(-32, 35), dt * 26, dt * 7),
            radius,
            0.24 + 0.05 * (i % 5),
        )


def guard(t):
    # Brace a fraction before the flash. The closer forearm covers
    # the cheek while the far hand comes across to shield the temple.
    guard_arms = [
        [18, -29, 39, 27, -23, 50, -36],
        [20, -43, 46, 21, -39, 56, -26],
        [21.6, -43, 71, 19, -47, 72, -14],
        [23.3, -33, 84, 15, -52, 84, 4],
        [23.95, -31, 83, 15, -51, 84, 5],
        [24.5, -18, 84, 17, -33, 85, 7],
        [25.45, -8, 86, 18, -23, 84, 1],
        [28, -17, 78, 16, -34, 78, 1],
    ]
    a = Player(
        t,
        [
            [18, 43, 76, 33, -119, 13, 0],
            [21, 47, 66, 34, -112, 15, 1],
            [23, 46, 65, 30, -125, 18, -9],
            [24.1, 53, 64, 35, -142, 10, -5],
            [25.4, 65, 60, 39, -153, -5, -1],
            [28, 68, 52, 36, -146, 6, -7],
        ],
        guard_arms,
        [1, 8, 69, 82, 8, 11],
        relative=True,
    )
    shot = Shot(
        t,
        [
            [18, -16, 121, 49, 148, -6, 6, 365],
            [21.8, -12, 126, 43, 126, 9, 4, 349],
            [23.9, -9, 126, 39, 122, 14, 5, 346],
            [24.4, -14, 133, 51, 123, 12, 8, 344],
            [25.0, 10, 126, 54, 124, 8, 5, 346],
            [28, 21, 120, 43, 137, 6, 2, 349],
        ],
        a=a,
    )
    shot.props.put("cliff", [-61, 33, -18], rot("Z", 16), [118, 91, 69], 0.295)
    shot.props.put("cliff", [-83, 59, -12], rot("ZX", 45, 20), [76, 56, 51], 0.405)
    loc = keys(
        t,
        [
            [18, -329, 157, -307],
            [21, -206, 146, -149],
            [23.8, -49, 124, -6],
            [24.4, -38, 119, 0],
            [27, -35, 114, 12],
        ],
    )
    size = keys(t, [[18, 21], [22, 26], [23.85, 31], [24.5, 65], [25.3, 45], [26.9, 8], [28, 0.9]])
    shot.props.put("ball", loc, scale=np.repeat(size, 3, 1), shade=1.73)
    shot.props.points["orb"] = loc
    debris(shot, [-43, 127, 10], 23.92, 73, 34)
    return shot


def dive(t):
    # A foreshortened charge. Bring the forward glove towards the
    # lens below the chin, keep the rear shoulder and boots trailing.
    root = [
        [35, -77, 246, -252, 20, -60, 48, 19, 38, -46],
        [38, -56, 273, -169, 24, -58, 49, 25, 37, -50],
        [42, -19, 293, -21, 31, -62, 53, 13, 31, -44],
        [45, 7, 308, 96, 39, -64, 57, 28, 30, -45],
        [48.5, 58, 327, 296, 8, -55, 58, 17, 17, -49],
    ]
    legs = [
        [35, -47, -21, -56, -62, -27, -39],
        [42, -55, -29, -59, -73, -26, -21],
        [49, -54, -23, -63, -59, -31, -37],
    ]
    lead = [
        [35, 22, -14, 89, -27, -3, 13],
        [39, 26, -6, 94, -34, 5, 16],
        [43, 29, -2, 101, -23, 9, 10],
        [47, 28, 0, 100, -27, 7, 13],
        [49, 30, -1, 103, -33, 7, 18],
    ]
    b = Player(
        t,
        root,
        lead,
        relative(t, root, legs),
        relative=True,
        lower=[-59, 47],
        toes=[10, -57, -11, 35, -47, 0],
        curl=[0.95, 0.95],
        tilt=[[35, -29, 5, 14], [41, -36, 9, 9], [47, -31, 10, -2], [49, -22, 8, 1]],
    )
    return Shot(
        t,
        [
            [35, -60, 258, -197, 154, -17, -3, 474, 6],
            [42, -3, 306, 29, 120, -14, -2, 408, 6],
            [46, 37, 325, 190, 83, -14, -3, 328, 8],
            [48.5, 81, 339, 355, 55, -13, -4, 278, 8],
        ],
        b=b,
    )


def stage(label, i, t, notes):
    if label == "charge":
        return charge(t, notes)
    if label == "guard":
        return guard(t)
    if label == "rush" and not i:
        return dive(t)
    if label in ("rush", "exchange", "cross"):
        return flurry(t, notes, close=label == "cross")
    if label == "launch":
        return launch(t, i)
    if label == "cliff":
        return cliff(t, i)
    raise ValueError(label)


def flurry(t, notes, *, close=False):
    # The animation reuses the same five cels twice. Measure the strike
    # frames, drop only duplicate holds from the lists and articulate each
    # cycle with a distinct hip lead, shoulder extension and follow-through.
    a_root, b_root, a_legs, b_legs = [], [], [], []
    events = {e[0] for e in notes["events"]}
    exchanges = [f for f in (49, 54, 59) if f in events]
    if len(exchanges) != 3:
        raise ValueError("No exchange key")
    for i, f in enumerate(exchanges):
        rise = 290 + 5 * i
        z = i * 4
        for dt, ax, ay, az, ya, ba, na, bx, by, bz, yb, bb, nb in [
            (-0.51, 55, 5, 4, -90, 12, 0, -55, 5, -5, 77, -10, -4),
            (-0.19, 60, 15, 5, -75, 23, -5, -47, 3, -6, 80, -6, 0),
            (0, 60, 16, 5, -46, 37, -7, -40, -4, -6, 84, 0, 3),
            (0.22, 51, 8, 6, -40, 43, -2, -36, -1, -4, 58, 18, -17),
            (0.41, 46, -1, 7, -61, 37, -1, -47, 3, -2, 73, 20, -27),
            (0.78, 38, -4, 6, -101, 30, 5, -56, 3, -5, 111, 2, -14),
            (1, 45, -6, 6, -108, 26, 16, -63, 0, -6, 134, -9, -7),
            (1.2, 52, -10, 11, -133, 7, 24, -58, -1, -7, 148, -16, -3),
            (1.46, 56, -13, 13, -128, 10, 26, -48, 1, -9, 131, -15, -1),
            (1.78, 49, -12, 14, -117, 18, 13, -45, 0, -10, 120, -16, 0),
            (2, 47, -13, 12, -108, 24, 12, -45, 5, -11, 119, -25, 11),
            (2.29, 47, -15, 11, -100, 25, 18, -43, 5, -11, 116, -31, 20),
            (2.85, 42, -10, 12, -73, 20, 11, -45, 4, -11, 103, -30, 16),
            (3.45, 50, -6, 12, -86, 11, 2, -43, 2, -8, 85, -16, 4),
            (3.8, 58, -6, 9, -110, 19, -1, -45, 1, -6, 78, -6, 2),
            (4, 56, -7, 7, -148, 23, 4, -47, 4, -5, 73, -20, 7),
            (4.22, 52, -8, 8, -150, 27, 1, -52, 5, -4, 68, -46, 27),
            (4.4, 52, -4, 7, -127, 22, 0, -57, 5, -3, 62, -50, 32),
        ]:
            if i == 2 and dt > 0.5:
                break
            extra = np.interp(
                dt, [-0.51, 0.14, 0.40, 0.8, 1.18, 1.45, 1.93, 4.22], [7, 6, 8, 8, 7, 4, 1, 1]
            )
            # The counter starts while B's head is still falling away.
            # Let his hips come through before his upper body recovers.
            u = [-0.19, 0, 0.24, 0.58, 0.84, 1, 1.23, 1.78, 2.5, 3.4, 3.85]
            bx += np.interp(dt, u, [0, 0, 12, 18, 23, 20, 16, 0, 0, 9, 0])
            bb += np.interp(dt, u, [0, 0, 11, 26, 27, 23, 17, 0, 0, -3, 0])
            nb += np.interp(dt, [0, 0.35, 1, 1.48, 1.78], [0, -9, -12, -7, 0])
            ax -= np.interp(dt, [2.39, 3.38, 3.8], [0, 10, 0])
            ba += np.interp(dt, [2.39, 3.38, 3.8], [0, 6, 0])
            # Make the two body shots read at different heights. The
            # halo stays clear of the opposing shoulder.
            low = np.interp(dt, [1.34, 1.94, 2.25, 3.25], [0, 1, 1, 0])
            ay -= 8 * low
            az += 5 * low
            by += 3 * low
            bb += 10 * low
            ba -= 6 * low
            ax -= 5.5 * low
            # A's chin turns away with the white glove. The shoulders
            # lag by one exposure, then dive back inside B's reach.
            shock = np.interp(dt, [1, 1.2, 1.46, 1.78, 2], [0, 1, 0.92, 0.23, 0])
            twist = -48 * shock
            na -= 46 * shock
            ya -= 12 * shock
            ba -= 9 * shock
            clinch = np.interp(dt, [1.5, 1.9, 2.25, 2.85, 3.45], [0, 0.76, 1, 0.72, 0])
            ax -= (7 if close else 11) * clinch
            bx += 7 * clinch
            ay -= (10 if close else 5) * clinch
            az += 4 * clinch
            ba += 10 * clinch
            bb -= 6 * clinch
            ax += extra
            bx -= extra
            a_root.append(
                (
                    f + dt,
                    ax,
                    ay + rise,
                    az + z,
                    ya,
                    ba,
                    5 - i * 3,
                    -75 + (ya + 70) * 0.47,
                    -80 + 0.29 * (ya + 80) + twist,
                    na,
                )
            )
            b_root.append(
                (
                    f + dt,
                    bx,
                    by + rise,
                    bz + z,
                    yb,
                    bb,
                    -5 + i * 2,
                    83 + (yb - 80) * 0.45,
                    78 + (yb - 80) * 0.47,
                    nb,
                )
            )
        a_legs.extend(
            [
                (f - 0.5, -4, -74, 33, 40, -56, -31),
                (f + 0.3, 12, -77, 21, 52, -43, -34),
                (f + 1, 46, -63, 29, -19, -68, -30),
            ]
        )
        b_legs.extend(
            [
                (f - 0.5, -30, -67, -24, -31, -60, 34),
                (f + 0.02, 5, -52, -23, 14, -49, 23),
                (f + 0.42, 29, -30, -21, 44, -27, 19),
            ]
        )
        if i < 2:
            b_legs.append((f + 0.86, 31, -37, -15, 7, -43, 24))
            b_legs.append((f + 1.4, -18, -49, -24, -24, -61, 20))
            a_legs.extend([(f + 2, -25, -46, 24, 27, -64, -27), (f + 4, 21, -63, 35, 33, -62, -29)])
            b_legs.extend([(f + 2, -6, -60, -29, -30, -59, 22), (f + 4, 20, -46, -34, -20, -70, 23)])
    # Hold the last face hit until the single simultaneous reply.
    # Stagger the release so both arms have room to complete their arcs.
    a_root.extend(
        [
            [59.82, 52, 300, 13, -67, 30, 3, -68, -79, 2],
            [60.47, 48, 301, 12, -99, 17, 5, -80, -81, 2],
            [61, 53, 297, 12, -58, 17, 1, -62, -71, 1],
            [61.25, 49, 298, 9, -48, 15, -8, -57, -127, -18],
            [61.54, 51, 296, 9, -55, 22, -6, -62, -132, -9],
            [62, 55, 287, 8, -72, 27, -7, -80, -77, -3],
            [64, 90, 250, 11, -103, 35, 3, -93, -81, -6],
            [66, 115, 232, 15, -117, 28, 11, -98, -72, -5],
            [68, 127, 247, 15, -84, 14, 4, -74, -73, -3],
        ]
    )
    b_root.extend(
        [
            [59.82, -39, 304, 6, 82, 47, -2, 89, 79, -26],
            [60.47, -43, 306, 3, 101, 26, -3, 91, 83, -19],
            [61, -49, 308, 0, 121, -3, -3, 100, 83, 2],
            [61.27, -55, 311, 0, 105, 18, -6, 94, 88, -9],
            [62, -62, 329, -4, 63, 42, -4, 74, 72, -16],
            [64, -90, 352, -11, 32, 54, 3, 63, 40, -15],
            [66, -121, 365, -12, 20, 44, 9, 31, 15, -10],
            [68, -147, 363, -14, -45, 29, 16, -25, -62, 9],
        ]
    )
    b_legs.extend([(59.98, 32, -33, -18, 39, -35, 22), (60.68, 26, -56, -15, 2, -54, 25)])
    a_legs.extend(
        [[61, 10, -60, 29, 52, -46, -34], [63, 46, -64, 16, -18, -59, -25], [68, 52, -55, 23, 36, -67, -29]]
    )
    b_legs.extend(
        [[61, 19, -70, -16, -46, -56, 25], [64, 63, -36, -8, 32, -65, 21], [68, 57, -37, 23, 25, -59, 31]]
    )

    def pose(root, legs, sign):
        return Player(
            t,
            root,
            [sign * 24, 43, 18, sign * 19, 47, -15],
            relative(t, root, legs),
            relative=True,
            toes=[sign * 78, -46, 3, sign * 86, -37, -4],
        )

    a0, b0 = pose(a_root, a_legs, -1), pose(b_root, b_legs, 1)
    al, ar, bl, br = [], [], [], []
    for i, f in enumerate(exchanges):
        # A is the halo wearer on the right. Contact offsets land on the
        # surface of the skull/ribs, never through the centre of a torso.
        ar.extend(
            [
                (f - 0.5, [-17, -7, -4]),
                (f - 0.21, [-27, 3, -4]),
                (f, b0.points["head"] + [10.5 if close else 11.5, -2, 3]),
                (f + 0.14, b0.points["head"] + [10.5 if close else 11.5, -2, 3]),
                (f + 0.65, [-28, 2, 0]),
                (f + 1.18, [-7, -14, -6]),
            ]
        )
        al.extend(
            [
                (f - 0.5, [-24, 13, -3]),
                (f + 0.2, [-5, 7, 11]),
                (f + 0.88, [-8, -16, 6]),
                (f + 1.34, [-11, -15, 6]),
            ]
        )
        bl.extend([(f - 0.5, [21, 18, -12]), (f + 0.3, [14, 48, -29]), (f + 1.2, [19, 13, -22])])
        br.extend(
            [
                (f - 0.5, [27, 6, 1]),
                (f + 0.39, [8, -14, 5]),
                (f + 0.72, [21, 0, 4]),
                (f + 1, a0.points["head"] + [-11.25, -2, 4]),
                (f + 1.13, a0.points["head"] + [-11.25, -2, 4]),
                (f + 1.56, [24, 1, 5]),
            ]
        )
        if i == 2:
            br[-4:] = [(59.83, [14, -18, 6]), (60.41, [22, -6, 8])]
            ar[-2:] = [(59.83, [-48, 5, -1]), (60.38, [-19, -7, -6])]
            break
        al.extend(
            [
                (f + 2, [-24, -9, 11]),
                (f + 2.46, [-9, -23, 9]),
                (f + 3.66, [6, -17, 6]),
                (f + 4, b0.points["hip"] + ([17, 27, 2.5] if close else [19, 26, 5])),
                (f + 4.22, b0.points["hip"] + ([23, 23, 5] if close else [25, 22, 7])),
                (f + 4.37, [-33, -14, 4]),
            ]
        )
        bl.extend(
            [
                (f + 2, [16, -28, -8]),
                (f + 2.63, [12, -32, -6]),
                (f + 3.73, [17, -11, -8]),
            ]
        )
        ar.extend(
            [
                (f + 2, b0.points["hip"] + ([16, 23, 4])),
                (f + (2.88), b0.points["hip"] + [23, 23, 2]),
                (f + (3.59), [-2, -8, -8]),
                (f + 4, [24, -17, -7]),
                (f + 4.31, [17, -4, -9]),
            ]
        )
        br.extend(
            [
                (f + 2, a0.points["hip"] + ([-15, 28, 5])),
                (f + (2.92), a0.points["hip"] + [-21, 22, 7]),
                (f + (3.6), [8, -24, 13]),
                (f + 4, [-8, -50, 10]),
                (f + 4.26, [-9, -41, 14]),
            ]
        )
    ar.extend(
        [
            (60.6, [-24, -17, -7]),
            (61, b0.points["chest"] + [14, -13, 2]),
            (61.24, b0.points["chest"] + [14, -13, 2]),
            (61.75, [-54, -15, 6]),
            (62.6, [-19, 4, -6]),
            (66, [-44, -2, 4]),
            (68, [-20, 4, 3]),
        ]
    )
    al.extend([(61, [-9, -5, 7]), (62, [-23, 17, 3]), (65, [-8, 8, 13]), (68, [-19, 6, 5])])
    bl.extend([(61.5, [32, 15, -25]), (64, [47, -19, -22]), (68, [49, -18, -21])])
    br.extend(
        [
            (60.72, [16, -4, 4]),
            (61, a0.points["head"] + [-11.8, -3, 1]),
            (61.13, a0.points["head"] + [-13, -3, 1]),
            (61.65, [48, 13, 21]),
            (64, [-9, -54, 19]),
            (68, [19, -48, 9]),
        ]
    )

    def arms(body, left, right):
        return row(
            t, anchored(t, body.points["lShoulder"], left), anchored(t, body.points["rShoulder"], right)
        )

    a = Player(
        t,
        a_root,
        arms(a0, al, ar),
        relative(t, a_root, a_legs),
        toes=[-78, -46, 3, -86, -37, -4],
        curl=[0.99, 0.93],
    )
    b = Player(
        t,
        b_root,
        arms(b0, bl, br),
        relative(t, b_root, b_legs),
        knee=[1, 0.12, -0.46, 1, 0.14, 0.39],
        toes=[78, -46, 3, 86, -37, -4],
        curl=[[49, 0.59, 0.92], [56, 0.77, 0.88], [61, 0.91, 0.99], [63, 0.24, 0.31]],
    )
    if close:
        # Travel around the fighters as the punch changes direction.
        return Shot(
            t,
            [
                [48.5, 2, 349, 0, 135, 15, 1, 382, -4],
                [49, 4, 346, 0, 129, 8, -1, 372, -3],
                [49.7, 6, 343, 0, 134, -3, -4, 371, 1],
                [50.3, 9, 345, 0, 143, -12, -7, 384, 4],
                [51.3, 2, 334, 0, 127, -20, -8, 374, 3],
                [52.5, 2, 327, 0, 134, -17, -9, 386, -1],
                [53.38, 0, 317, 0, 139, -11, -8, 391, -3],
            ],
            a=a,
            b=b,
        )
    return Shot(
        t,
        [
            [48.5, 0, 315, 0, 204, -1, -9, 513, -2],
            [49.3, 0, 323, 0, 171, 1, -10, 474, 0],
            [51.6, 2, 321, 0, 165, -4, -8, 459, 2],
            [54, 2, 324, 0, 173, 6, -6, 477, 3],
            [56.4, 3, 282, 0, 255, -1, -8, 565, -3],
            [59, 2, 322, 0, 177, -7, -7, 476, -4],
            [61, -2, 329, 0, 169, -7, -6, 464, -2],
            [63, -9, 320, 0, 234, -3, -8, 503, 0],
            [68, -10, 324, 0, 278, 3, -11, 547, 1],
        ],
        a=a,
        b=b,
    )


def launch(t, index):
    # At frame 79 the instep passes just under the
    # centre of mass. The far knee stays flexed until the boot is clear.
    # Stay folded under the diving strike through the camera cut.
    # The pelvis leads the upward reversal at the rising instep.
    a_root = [
        [68, 127, 247, 15, -84, 14, 4, -74, -73, -3],
        [70, 67, 299, 13, -67, 5, -1, -62, -77, 7],
        [72, -9, 360, 7, -93, 1, -5, -75, -83, 16],
        [74, -99, 387, -2, -145, 11, -15, -107, -96, 22],
        [76, -201, 383, 0, -188, 34, -12, -135, -120, 17],
        [77, -225, 359, 5, -157, 38, -5, -133, -101, 17],
        [77.5, -238, 338, 10, -139, 41, -4, -121, -98, 14],
        [78.4, -226, 297, 8, -102, 19, -14, -95, -79, 9],
        [78.8, -229, 284, 10, -76, -7, 2, -75, -69, 5],
        [79, -230, 278, 12, -64, -19, 8, -71, -68, 5],
        [79.25, -232, 282, 14, -51, -27, 12, -65, -60, -2],
        [79.7, -240, 299, 17, -25, -28, 5, -55, -50, -13],
        [80.15, -252, 315, 21, -12, -25, 2, -47, -44, -18],
        [81, -265, 321, 23, -5, -18, 5, -36, -40, -22],
    ]
    b_root = [
        [68, -147, 363, -14, -45, 29, 16, -25, -62, 9],
        [70, -168, 357, -15, -65, 23, 20, -45, -81, 14],
        [72, -199, 351, -11, -42, 30, 32, -62, -68, 9],
        [74, -229, 344, -7, -25, 45, 45, -44, -43, 3],
        [76, -257, 330, -11, -17, 57, 53, -35, -19, 4],
        [76.94, -269, 322, -13, 0, 52, 38, -20, -10, 8],
        [77.36, -276, 313, -14, 5, 71, 37, -19, -11, 14],
        [77.64, -280, 302, -14, 13, 80, 35, -10, 6, 20],
        [78, -285, 294, -14, 41, 77, 29, 30, 50, 8],
        [78.42, -292, 285, -10, 96, 59, 18, 81, 120, 12],
        [78.78, -304, 289, -9, 124, 9, 7, 110, 117, 18],
        [79, -307, 304, -7, 135, -19, 0, 124, 117, 15],
        [79.2, -316, 331, -5, 140, -31, -1, 134, 111, 23],
        [79.52, -324, 368, -1, 123, 1, 2, 133, 118, 6],
        [80, -366, 515, 7, 94, 15, 7, 112, 111, -9],
        [81, -469, 786, 21, 19, -17, -6, 46, 25, -14],
    ]
    feet = relative(
        t,
        a_root,
        [
            [68, 52, -55, 23, 36, -67, -29],
            [71, 37, -60, 22, 34, -54, -28],
            [73, 3, -52, 33, 8, -65, -14],
            [75, -17, -39, 19, 56, -57, -11],
            [76.4, -21, -29, 33, 56, -38, -9],
            [77.5, 13, -41, 32, 39, -51, -9],
            [78.3, 24, -69, 19, 13, -37, -22],
            [78.7, 9, -79, 21, -31, -15, -20],
            [79, -4, -80, 23, -48, 41, -13],
            [79.25, -7, -81, 21, -56, 61, -14],
            [79.54, -13, -78, 19, -47, 73, -14],
            [79.93, -16, -81, 26, -34, 79, -4],
            [80.45, -17, -81, 17, -30, 79, 7],
            [81, -8, -80, 22, -40, 72, 10],
        ],
    )
    a = Player(
        t,
        a_root,
        [
            [68, -33, 45, 21, -34, 50, -12],
            [70, -26, 81, 32, -31, 31, -17],
            [72, 2, 99, 26, -20, 38, -7],
            [74, 37, 94, 19, 28, 38, -31],
            [76, -57, 39, 34, 24, 76, -27],
            [77, -70, 3, 20, 7, 84, -36],
            [77.28, -75, -11, 18, 9, 83, -32],
            [78, -86, -7, 14, 25, 61, -31],
            [78.8, 18, 56, 32, 31, 5, -29],
            [79.5, 43, 26, 37, 21, 3, -28],
            [81, 40, 17, 18, -6, 11, -31],
        ],
        feet,
        relative=True,
        toes=[
            [68, -71, -38, 0, -79, -51, 0],
            [76, -117, -49, -11, -140, -33, 6],
            [78, -104, -48, -6, -101, -36, 9],
            [78.7, -70, -48, 8, -93, -3, 14],
            [79, -50, -61, 5, -82, 56, 9],
            [79.66, -33, -68, 2, -47, 80, 0],
            [81, -9, -54, -5, -20, 59, 9],
        ],
        knee=[
            [68, -1, 0, 1, -1, 0, -1],
            [76, -1, 1, 1, -1, -1, -1],
            [78, -1, 0, 1, -1, 0, -0.2],
            [79.42, -0.8, 0, 1, -1, 1, 0.6],
            [81, 0, 0, 1, -0.2, 0.5, 1],
        ],
    )
    b = Player(
        t,
        b_root,
        [
            [68, 2, 10, -27, -26, -5, 29],
            [70, 41, 18, -33, -68, 24, 15],
            [73, 4, 0, -57, -91, -17, 22],
            [76, -50, -27, -23, -89, -20, 22],
            [78, -53, -22, 8, -92, -16, 52],
            [78.82, -5, -4, -34, -36, 62, 41],
            [79.08, 11, 1, -38, -46, 45, 43],
            [79.26, 45, 24, -33, -46, 73, 34],
            [79.7, 43, 6, -22, -57, 19, 26],
            [81, 56, 39, -4, -50, 41, 15],
        ],
        relative(
            t,
            b_root,
            [
                [68, 57, -37, 23, 25, -59, 31],
                [72, 51, -29, -18, 39, -50, -13],
                [76, 53, -35, -27, 32, -68, -19],
                [77.5, 18, -54, -39, -1, -63, -36],
                [78.7, -32, -65, -27, -53, -45, 14],
                [79, -21, -72, -31, -61, -41, 7],
                [79.55, 7, -77, -27, -26, -73, 12],
                [81, 18, -77, 11, -21, -76, -4],
            ],
        ),
        relative=True,
        toes=[
            [68, -65, -44, -7, -67, -43, 2],
            [78, -21, -62, 1, -39, -29, 3],
            [81, 16, -61, 1, 12, -46, 2],
        ],
        curl=[0.52, 0.54],
    )
    if index == 0:
        lens = [
            [68, -13, 339, 0, 262, 5, -8, 515, 1],
            [70, -58, 359, 0, 235, -2, -5, 494, -1],
            [73, -134, 382, 1, 202, 4, 8, 437, 4],
            [75.5, -217, 389, 0, 207, 8, 12, 403, 8],
            [77.5, -246, 364, 0, 188, 6, 9, 396, 6],
        ]
    else:
        lens = [
            [77.5, -263, 341, 3, 194, -14, -9, 471, -4],
            [78.9, -267, 324, 4, 161, -13, -13, 495, -5],
            [79.32, -274, 335, 2, 155, -14, -12, 482, -9],
            [80.13, -296, 386, 7, 178, -10, -14, 528, -7],
            [81, -297, 389, 15, 206, -7, -23, 500, -5],
        ]
    return Shot(t, lens, a=a, b=b)


def cliff(t, index):
    # Plane at z=-29. Contact, a shallow compression and delayed release
    # leave room for the masonry to separate before gravity takes over.
    root = [
        [82, 108, 569, 529, -11, -24, 6],
        [83, 56, 676, 339, -7, -16, 4],
        [84, 19, 761, 136, -9, -7, -4],
        [84.96, -12, 816, -12, -13, -3, -11],
        [85.27, -13, 817, -22, -9, 1, -7],
        [86.1, -13, 816, -12, -5, 3, 9],
        [88, -14, 811, -9, -7, 7, 1],
        [92, -19, 803, -2, -9, 12, 11],
        [95, -23, 789, 6, -23, 19, 22],
        [96, -27, 779, 21, -39, 34, 21],
        [97.5, -39, 743, 51, -49, 79, 13],
        [99, -41, 686, 84, -55, 146, 14],
        [100.5, -37, 609, 96, -35, 171, 7],
        [103, -36, 428, 118, -18, 177, -4],
        [106, -34, 134, 131, -7, 184, -7],
        [107, -33, 18, 133, -10, 186, -2],
        [108, -32, -109, 144, -14, 188, -8],
        [109, -35, -316, 155, -2, 189, -5],
    ]
    # The upper back hits first. Roll towards the lens and drop head first.
    for knot in root:
        f = knot[0]
        knot[3] += np.interp(f, [92, 95, 96, 97.5, 103], [0, 17, 54, 62, 21])
        if f >= 95:
            knot[5] = np.interp(f, [95, 96, 97.5, 99, 103, 107, 109], [17, 11, -8, -17, -4, 3, 6])
        knot[6] = np.interp(
            f,
            [82, 83, 84, 84.96, 85.27, 86.1, 88, 92, 95, 96, 97.5, 99, 100.5, 103, 109],
            [-38, -32, -21, -9, -2, 16, 3, 11, 48, 102, 140, 167, 177, 183, 186],
        )
        knot[3] -= indentation(f)
        knot[2] += 400
    spine = keys(t, root)
    bank = spine[:, 4]
    transfer = np.clip((t - 92) / 3, 0, 1)
    turn = rot("ZX", bank, spine[:, 5] * transfer)

    def turn_pair(track):
        return row(t, *(spine[:, :3] + mv(turn, p) for p in np.split(keys(t, track), 2, axis=1)))

    arms = turn_pair(
        [
            [82, 81, 28, 11, -80, 34, 12],
            [84, 76, 38, 8, -72, 42, 13],
            [85, 65, 73, 12, -66, 71, 13],
            [85.7, 61, 74, 49, -55, 73, 55],
            [87, 62, 67, 12, -66, 59, 16],
            [91, 65, 47, 10, -64, 46, 9],
            [95, 55, 29, 28, -55, 27, 15],
            [98, 60, 25, 24, -49, 12, 6],
            [101, 22, 4, 15, -25, -3, 4],
            [109, 27, 7, 15, -20, 0, -3],
        ]
    )
    feet = turn_pair(
        [
            [82, 47, -43, 62, -46, -40, 64],
            [85, 42, -69, 8, -32, -78, 7],
            [85.7, 45, -60, 41, -35, -68, 25],
            [87, 42, -67, 7, -40, -65, 5],
            [95, 33, -70, 5, -35, -67, 11],
            [98, 29, -69, -2, -13, -77, 8],
            [101, 22, -79, 7, -13, -82, -2],
            [109, 15, -82, 7, -9, -82, 7],
        ]
    )
    b = Player(
        t,
        root,
        arms,
        feet,
        lock=False,
        lower=row(t, bank, spine[:, 5]),
        tilt=row(t, bank, spine[:, 5], spine[:, 3]),
        toes=row(
            t, bank * 0, -42 - spine[:, 5] * transfer, bank, bank * 0, -45 - spine[:, 5] * transfer, bank
        ),
        curl=[0.19, 0.18],
    )
    if index == 0:
        lens = [
            [82, 41, 595, 445, 244, -9, -27, 416, -2],
            [84.93, 46, 735, 82, 478, -7, -14, 848, -3],
            [85.35, 35, 741, 78, 492, -8, -14, 839, -5],
            [86, 44, 727, 81, 488, -7, -14, 850, -3],
            [94, 47, 712, 80, 552, -5, -11, 968, 1],
            [100, 33, 659, 97, 641, -3, -4, 1030, 0],
            [106.95, 4, 399, 114, 779, -5, 0, 1173, 0],
        ]
    else:
        lens = [[107, -34, -91, 89, 298, 10, 2, 538, 5], [109, -47, -89, 100, 301, 12, -3, 530, 6]]
    for knot in lens:
        knot[2] += 400
        if index:
            knot[2] += 39  # Keep the inverted body in view as the camera stops.
    shot = Shot(t, lens, b=b)
    break_wall(shot, SHAPES)
    debris(shot, [-11, 1223, -10], 85.09, 84, 32)
    debris(shot, [-12, 1218, -7], 85, 42, 25)
    return shot
