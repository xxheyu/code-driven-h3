"""Small articulated doubles. Local forward is -Y and positive yaw faces +X."""

from math import cos, dist, floor, pi, sin, sqrt

from .models import align, blend, make, rig, smooth, span


def window(t, a, b, ramp=0.3):
    return smooth(t, a, a + ramp) * smooth(-t, -b, ramp - b)


def track(keys, t):
    """Each key is (time, x, y, ...). A repeated value is a genuine hold."""
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            return blend(a[1:], b[1:], smooth(t, a[0], b[0]))
    return tuple(keys[-1][1:])


def world(xy, angle, p):
    x, y, z = p
    return (
        xy[0] + x * cos(angle) - y * sin(angle),
        xy[1] + x * sin(angle) + y * cos(angle),
        z,
    )


def planted(route, t, side, interval):
    """Keep the stance foot fixed and swing the other between two successive footprints."""
    n = floor((t / interval - (side > 0)) / 2)
    start = (2 * n + (side > 0)) * interval
    u = smooth(t, start, start + interval)

    def anchor(time):
        x, y, a = route(time)
        return world((x, y), a, (side * 0.14, 0, 0))

    old = anchor(start - interval / 2)
    new = anchor(start + 1.5 * interval)
    px, py, _ = blend(old, new, u)
    x, y, a = route(t)
    dx, dy, _ = world((0, 0), -a, (px - x, py - y, 0))
    return dx, dy, min(0.13, 0.24 * dist(old, new)) * sin(pi * u)


def joint(a, b, pole, length):
    """Two equal segments, bending towards the projected pole vector."""
    axis = (b - a).normalized()
    perpendicular = (pole - axis * axis.dot(pole)).normalized()
    return (a + b) / 2 + perpendicular * sqrt(max(0, length**2 - (a - b).length_squared / 4))


def actor(color, route, *, skin):
    from mathutils import Vector

    root = rig()
    torso = rig(root)
    trousers = 0x24293A
    hair = 0x282128
    make("oval", (0, 0, 0.05), (0.38, 0.295, 0.30), trousers, torso)
    make("oval", (0, 0, 0.30), (0.42, 0.31, 0.58), color, torso)
    make("oval", (0, 0, 0.43), (0.46, 0.29, 0.28), color, torso)
    make("oval", (0, 0, 0.55), (0.129, 0.129, 0.21), skin, torso)
    make("oval", (0, -0.02, 0.72), (0.235, 0.245, 0.305), skin, torso)
    make("oval", (0, -0.14, 0.704), (0.052, 0.045, 0.06), skin, torso)
    make("oval", (0, 0.009, 0.772), (0.244, 0.244, 0.24), hair, torso)
    make("oval", (0, 0.105, 0.84), (0.118, 0.13, 0.13), hair, torso)
    make("tube", (0, 0, 0.084), (0.40, 0.304, 0.067), color, torso)

    def limb(radius, paint):
        return span((0, 0, 0), (0, 0, 1), radius, paint, root)

    limbs = {}
    for s in [-1, 1]:
        limbs[s] = (
            limb(0.073, color),
            limb(0.061, skin),
            make("oval", (0, 0, 0), (0.117, 0.12, 0.151), skin, root),
            limb(0.094, trousers),
            limb(0.076, trousers),
            make("oval", (0, 0, 0), (0.155, 0.290, 0.133), 0x151719, root),
        )

    def move(t, *, hands, drop, rise, bow, spin, spread):
        x, y, angle = route(t)
        root.location = (x, y, rise)
        root.rotation_euler.z = angle + spin
        pelvis = 0.90 - drop
        torso.location.z = pelvis
        torso.rotation_euler = (bow, 0, 0)
        rot = torso.rotation_euler.to_matrix()
        for s, (arm, sleeve, palm, thigh, shin, shoe) in limbs.items():
            dx, dy, dz = planted(route, t, s, 0.25)
            foot = Vector((dx + s * spread, dy, dz))
            # A small residual at rapid pivots is handled by a weight shift onto the toes.
            hip = Vector((s * 0.105, 0, pelvis))
            ankle = foot + Vector((0, 0, 0.09))
            if (hip - ankle).length > 0.91:
                horizontal = ankle - hip
                horizontal.z = 0
                r = sqrt(max(0, 0.91**2 - (hip.z - ankle.z) ** 2))
                ankle.xy = (hip + horizontal.normalized() * r).xy
            knee = joint(hip, ankle, Vector((s * 0.27, -1, 0)), 0.456)
            align(thigh, hip, knee, 0.094)
            align(shin, knee, ankle, 0.076)
            shoe.location = ankle + Vector((0, -0.046, -0.026))
            shoulder = torso.location + rot @ Vector((s * 0.19, 0, 0.445))
            hand = Vector(hands[s])
            if (hand - shoulder).length > 0.677:
                hand = shoulder + (hand - shoulder).normalized() * 0.677
            elbow = joint(shoulder, hand, Vector((s * 0.55, 0.56, -0.75)), 0.34)
            align(arm, shoulder, elbow, 0.073)
            align(sleeve, elbow, hand, 0.061)
            palm.location = hand

    return move
