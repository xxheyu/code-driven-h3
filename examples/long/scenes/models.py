"""Low-detail 3-D doubles. Local forward is +Y and Z is up, lengths in metres."""

WHITE = 0xE9E7DA
DARK = 0x31383B
GLASS = 0x394C54
METAL = 0xB2B4B4
ORANGE = 0xF56A19


def smooth(t, start=0, end=1):
    """Smoothly interpolate between two key times, holding the endpoints."""
    u = min(1.0, max(0.0, (t - start) / (end - start)))
    return u * u * (3 - 2 * u)


def blend(a, b, u):
    return tuple(x + (y - x) * u for x, y in zip(a, b, strict=True))


def material(color):
    import bpy

    name = f"proxy-{color:06x}"
    if name in bpy.data.materials:
        return bpy.data.materials[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    v = tuple(((color >> k & 255) / 255) ** 2.2 for k in (16, 8, 0)) + (1,)
    bs = m.node_tree.nodes.get("Principled BSDF").inputs
    bs["Base Color"].default_value = v
    bs["Roughness"].default_value = 0.72
    bs["Emission Color"].default_value = v
    bs["Emission Strength"].default_value = 0.38
    return m


def primitive(kind, color):
    import bmesh
    import bpy

    name = f"{kind}-{color:06x}"
    if name in bpy.data.meshes:
        return bpy.data.meshes[name]
    mesh = bpy.data.meshes.new(name)
    bm = bmesh.new()
    if kind == "box":
        bmesh.ops.create_cube(bm, size=1)
    elif kind == "tube":
        bmesh.ops.create_cone(
            bm,
            cap_ends=True,
            segments=16,
            radius1=0.5,
            radius2=0.5,
            depth=1,
        )
    else:
        bmesh.ops.create_icosphere(bm, subdivisions=3 if kind == "oval" else 1, radius=0.5)
    bm.to_mesh(mesh)
    bm.free()
    if kind == "oval":
        for p in mesh.polygons:
            p.use_smooth = True
    mesh.materials.append(material(color))
    return mesh


def make(kind, pos, size, color, parent=None, rot=(0, 0, 0)):
    import bpy

    data = primitive(kind, color) if kind else None
    o = bpy.data.objects.new(kind or "rig", data)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.location = pos
    o.scale = size
    o.rotation_euler = rot
    return o


def rig(parent=None):
    return make(None, (0, 0, 0), (1, 1, 1), 0, parent)


def span(a, b, r, c, parent=None):
    obj = make("tube", a, (1, 1, 1), c, parent)
    align(obj, a, b, r)
    return obj


def align(o, a, b, r):
    from mathutils import Vector

    v, w = Vector(a), Vector(b)
    o.location = (v + w) * 0.5
    o.scale = (2 * r, 2 * r, (v - w).length)
    o.rotation_euler = (w - v).to_track_quat("Z", "Y").to_euler()


def frame_camera(cam, view, targets):
    """Frame the shot and project world-space centers and radii to image fractions."""
    import bpy
    from mathutils import Vector

    origin, aim, lens = view
    cam.location = origin
    cam.rotation_mode = "QUATERNION"
    cam.rotation_quaternion = (Vector(aim) - cam.location).to_track_quat("-Z", "Y")
    cam.data.sensor_width, cam.data.lens = 36, lens
    cam.data.clip_start, cam.data.clip_end = 0.001, 10000
    rotation = cam.rotation_quaternion.inverted()
    render = bpy.context.scene.render
    aspect = render.resolution_x / render.resolution_y
    points = {}
    for name, (center, radius) in targets.items():
        x, y, z = rotation @ (Vector(center) - cam.location)
        if z >= 0:
            continue
        scale = lens / (-36 * z)
        r = min(0.23, max(0.046, radius * scale))
        points[name] = [0.5 + x * scale, 0.5 - y * scale * aspect, r, r * aspect, 1]
    return points
