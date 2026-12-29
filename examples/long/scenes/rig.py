"""World coordinates in Blender: X across the frame, Y away from the viewer, Z up."""

from contextlib import contextmanager
from math import sin, cos, radians
from mathutils import Matrix, Euler, Vector
from .geometry import bar, item, profile, reset, start_scene

CREAM = 0xF6F2E7
BLACK = 0x1C2430
METAL = 0xB1BEC9
GOLD = 0xE7AA43
RED = 0xD42B28
BLUE = 0x1256B8
JADE = 0x11886B
AMBER = 0xE78024
ASH = 0x556069
BROWN = 0x754531
SKIN = 0xD69878
LEMON = 0xFFDE19

_transform = Matrix.Identity(4)
_marks = {}
_view = None


def animate(scene):
    """Turn local scene geometry and camera marks into a projected frame."""

    start_scene()

    def draw(shot, t, cam):
        global _view
        reset()
        _marks.clear()
        _view = None
        scene(shot, t)
        return finish(cam)

    return draw


@contextmanager
def pose(x=0, y=0, z=0, yaw=0, pitch=0, bank=0):
    global _transform
    before = _transform
    _transform = (
        before @ Matrix.Translation((x, y, z)) @ Euler((pitch, bank, yaw)).to_matrix().to_4x4()
    )
    try:
        yield
    finally:
        _transform = before


def xyz(p):
    return _transform @ Vector(p)


def shape(kind, x, y, z, w, d, h, c, rot):
    rotation = (_transform.to_3x3() @ Euler(rot).to_matrix()).to_euler()
    return item(kind, c, xyz((x, y, z)), (w, d, h), rotation)


def ball(x, y, z, w, d, h, c, rot=(0, 0, 0)):
    return shape("ball", x, y, z, w, d, h, c, rot)


def box(x, y, z, w, d, h, c, soft=True, rot=(0, 0, 0)):
    return shape("round" if soft else "box", x, y, z, w, d, h, c, rot)


def shell(points, x, y, z, w, d, h, c, n=32, folds=0, rot=(0, 0, 0)):
    return shape(profile(points, n, folds), x, y, z, w, d, h, c, rot)


def rod(a, b, r, c):
    return bar(xyz(a), xyz(b), r, c)


def disc(x, y, z, r, h, c, rot=(0, 0, 0)):
    return shape("rod", x, y, z, r, r, h, c, rot)


def ring(x, y, z, r, thick, c, rot=(0, 0, 0), n=48):
    p = thick / r
    return shell(
        [
            (0, 1 + p),
            (0.65, 1 + 0.72 * p),
            (1, 1),
            (0.65, 1 - 0.72 * p),
            (0, 1 - p),
            (-0.66, 1 - 0.72 * p),
            (-1, 1),
            (-0.66, 1 + 0.72 * p),
            (0, 1 + p),
        ],
        x,
        y,
        z,
        r,
        r,
        thick,
        c,
        n,
        rot=rot,
    )


def mark(name, x, y, z, rx, ry=None, confidence=1.0):
    if name in _marks:
        raise ValueError(name)
    _marks[name] = (xyz((x, y, z)), rx, ry or rx, confidence)


def camera(x, y, z, width, elevation, bearing=0, focal=67):
    global _view
    a, b = radians(elevation), radians(bearing)
    axis = Vector((cos(a) * sin(b), -cos(a) * cos(b), sin(a)))
    target = Vector((x, y, z))
    location = target + axis * (width * focal / 36)
    _view = (location, (-axis).to_track_quat("-Z", "Y"), focal)


def finish(cam):
    if _view is None:
        raise ValueError("Missing camera")
    pos, rot, focal = _view
    cam.location = pos
    cam.rotation_mode = "XYZ"
    cam.rotation_euler = rot.to_euler()
    cam.data.sensor_width = 36
    cam.data.lens = focal
    cam.data.clip_end = 500
    # The 7:4 image uses sensor width for both axes.
    uv = {}
    for name, (p, w, h, conf) in _marks.items():
        x, y, z = rot.inverted() @ (p - pos)
        if z >= -0.01:
            raise ValueError((name, p, pos))
        scale = focal / (-36 * z)
        uv[name] = [
            round(i, 6)
            for i in (
                0.5 + x * scale,
                0.5 - y * scale * 1.75,
                w * scale,
                h * scale * 1.75,
                conf,
            )
        ]
    return uv
