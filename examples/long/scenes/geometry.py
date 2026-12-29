"""Reusable Blender meshes. The gate at y=0 is 16 units wide by 64/7 high."""

from collections import defaultdict
from functools import lru_cache
from math import pi, sin, cos
import bpy
import bmesh
from mathutils import Vector

INK = 0x191E28
BROWN = 0x48352B
COAL = 0x383E47
IRON = 0x67717B
SILVER = 0xB1BEC9
WHITE = 0xF6F2E7
SKIN = 0xCE9673
TAN = 0xA57653
AMBER = 0xE7AA43
LIGHT = 0xFFF295
RED = 0xB22F37
ORANGE = 0xDB6C2E
SIDES = (-1, 1)
TAU = pi * 2
POOL = defaultdict(list)
USED = defaultdict(int)


def s(t, a, b):
    v = max(0, min(1, (t - a) / (b - a)))
    return v * v * (3 - 2 * v)


def pulse(t, a, b, c, d):
    return s(t, a, b) - s(t, c, d)


def curve(t, *keys):
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if t <= b:
            return x + (y - x) * s(t, a, b)
    return keys[-1][1]


def v(x, z, y=0):
    return Vector((x, y, z))


@lru_cache(None)
def mat(rgb):
    material = bpy.data.materials.new(f"{rgb:06x}")
    material.use_nodes = True
    p = material.node_tree.nodes["Principled BSDF"].inputs
    color = tuple(((rgb >> i & 255) / 255) ** 2.2 for i in (16, 8, 0)) + (1.0,)
    p["Base Color"].default_value = color
    p["Emission Color"].default_value = color
    p["Emission Strength"].default_value = 2.4 if rgb == LIGHT else 0.28
    p["Metallic"].default_value = 0.38 if rgb in (SILVER, IRON, AMBER) else 0.015
    p["Roughness"].default_value = 0.32 if rgb in (SILVER, AMBER, IRON) else 0.72
    return material


@lru_cache(None)
def model(kind, c):
    mesh = bpy.data.meshes.new("section")
    if isinstance(kind, tuple):
        # (z, radius x, radius y, forward offset) rings of a solid or hollow surface.
        rings, count, flutes = kind
        pts = []
        faces = []
        for i, (z, rx, ry, offset) in enumerate(rings):
            for n in range(count):
                a = TAU * n / count
                fold = 1 + 0.046 * sin(flutes * a) * max(0, 1 - z)
                pts.append((rx * cos(a) * fold, offset + ry * sin(a) * fold, z))
                if i:
                    p = i * count + n
                    q = i * count + (n + 1) % count
                    faces.append((p - count, q - count, q, p))
        mesh.from_pydata(pts, [], faces)
        mesh.update()
    else:
        b = bmesh.new()
        if kind in ("box", "round"):
            bmesh.ops.create_cube(b, size=1)
            if kind == "round":
                bmesh.ops.bevel(b, geom=list(b.edges), offset=0.09, segments=3, affect="EDGES")
        elif kind == "rod":
            bmesh.ops.create_cone(b, segments=16, radius1=1, radius2=1, depth=1, cap_ends=True)
        else:
            bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=14, radius=0.5)
        b.to_mesh(mesh)
        b.free()
    if kind not in ("box", "round"):
        for f in mesh.polygons:
            f.use_smooth = True
    mesh.materials.append(mat(c))
    return mesh


def start_scene():
    """Discard Blender data handles after restoring factory settings."""
    POOL.clear()
    USED.clear()
    model.cache_clear()
    mat.cache_clear()


def reset():
    """Move the preceding frame off set before reusing its objects."""
    for key, n in USED.items():
        for ob in POOL[key][:n]:
            ob.location.z = -1000
    USED.clear()


def item(kind, c, center, scale, rotation=(0, 0, 0)):
    key = kind, c
    pool = POOL[key]
    i = USED[key]
    if i == len(pool):
        ob = bpy.data.objects.new("part", model(kind, c))
        bpy.context.scene.collection.objects.link(ob)
        pool.append(ob)
    USED[key] += 1
    ob = pool[i]
    ob.location = center
    ob.rotation_euler = rotation
    ob.scale = scale
    return ob


def ball(x, z, w, h, c, y=0, r=0, d=None):
    return item("ball", c, v(x, z, y), (w, d or min(w, h) * 0.86, h), (0, -r, 0))


def box(x, z, w, h, c, y=0, r=0, d=0.13, soft=False):
    return item("round" if soft else "box", c, v(x, z, y), (w, d, h), (0, -r, 0))


def bar(a, b, r, c):
    return item(
        "rod",
        c,
        (a + b) / 2,
        (r, r, max(1e-5, (b - a).length)),
        (b - a).to_track_quat("Z", "Y").to_euler(),
    )


def line(x, z, xx, zz, r, c, y=0, end=None):
    return bar(v(x, z, y), v(xx, zz, y if end is None else end), r, c)


def profile(rings, facets=24, pleats=0):
    def section(z, rx, ry=None, offset=0):
        return z, rx, rx if ry is None else ry, offset

    return tuple(section(*row) for row in rings), facets, pleats


def lathe(kind, x, z, w, h, c, y=0, rot=(0, 0, 0), depth=None):
    return item(kind, c, v(x, z, y), (w, depth or w, h), rot)


def back(wall, floor=COAL, h=1.6):
    box(8, 4, 80, 52, wall, 13)
    box(8, h - 10, 80, 20, floor, 6)
