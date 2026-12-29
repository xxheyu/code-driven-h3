"""Blender 4.5 batch renderer. A centimetre here maps to 0.01 Blender units."""

import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Matrix, Vector


def configure(scene, options):
    scene.render.engine = "CYCLES"
    scene.render.resolution_x = options.width
    scene.render.resolution_y = options.width * 4 // 7
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.render.fps = 24
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "BW"
    scene.render.image_settings.compression = 12
    scene.view_settings.view_transform = "Standard"
    scene.cycles.samples = options.samples
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.use_animated_seed = False
    scene.cycles.max_bounces = 2
    scene.cycles.diffuse_bounces = 1
    scene.cycles.glossy_bounces = 1
    scene.cycles.use_denoising = True
    scene.cycles.denoiser = "OPENIMAGEDENOISE"
    scene.cycles.denoising_quality = "BALANCED"
    scene.cycles.denoising_prefilter = "ACCURATE"
    scene.cycles.sample_clamp_indirect = 3.0
    if options.gpu:
        prefs = bpy.context.preferences.addons["cycles"].preferences
        prefs.compute_device_type = "CUDA"
        prefs.refresh_devices()
        for device in prefs.devices:
            device.use = device.type == "CUDA"
        if not any(d.use for d in prefs.devices):
            raise RuntimeError("Missing isolated CUDA device")
        scene.cycles.device = "GPU"


def add(scene, name, data):
    obj = bpy.data.objects.new(name, data)
    scene.collection.objects.link(obj)
    obj.rotation_mode = "QUATERNION"
    return obj


def lighting(scene):
    sky = bpy.data.worlds.new("Seamless")
    sky.use_nodes = True
    sky.node_tree.nodes["Background"].inputs["Color"].default_value = (0.49, 0.49, 0.49, 1)
    sky.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.85
    sky.cycles.sampling_method = "NONE"
    scene.world = sky
    for name, location, power, radius in [
        ("Key", (-4.5, 7, 4), 2.16, 6.5),
        ("Rim", (4, 4, -6), 0.88, 12),
    ]:
        light = add(scene, name, bpy.data.lights.new(name, "SUN"))
        light.rotation_quaternion = Vector(location).to_track_quat("Z", "Y")
        light.data.energy = power
        light.data.angle = math.radians(radius)


def build(scene, info):
    meshes = {}
    materials = {}
    objs = []
    for name, brightness in info["nodes"]:
        key = name, round(brightness, 3)
        if key not in meshes:
            verts, faces = info["shapes"][name]
            mesh = bpy.data.meshes.new(name)
            mesh.from_pydata(
                verts,
                [],
                faces,
                shade_flat=name in ("cube", "ridge") or name.startswith("stone"),
            )
            mesh.update()
            if brightness not in materials:
                mat = bpy.data.materials.new(f"White {brightness:.3f}")
                mat.use_nodes = True
                shader = mat.node_tree.nodes["Principled BSDF"]
                base = brightness * 0.78
                shader.inputs["Base Color"].default_value = (base, base, base, 1)
                shader.inputs["Roughness"].default_value = 0.65
                shader.inputs["Specular IOR Level"].default_value = 0.19
                if info["theme"] == "sky" and brightness > 1.25:
                    shader.inputs["Emission Color"].default_value = (1, 1, 1, 1)
                    shader.inputs["Emission Strength"].default_value = 2.5 * brightness
                materials[brightness] = mat
            mesh.materials.append(materials[brightness])
            meshes[key] = mesh
        objs.append(add(scene, name, meshes[key]))
    return objs


def main():
    cmd = argparse.ArgumentParser()
    cmd.add_argument("data", type=Path)
    cmd.add_argument("output", type=Path)
    cmd.add_argument("--samples", type=int, default=24)
    cmd.add_argument("--width", type=int, default=1344)
    cmd.add_argument("--gpu", action="store_true")
    cmd.add_argument("--frames", type=int, nargs="+")
    args = cmd.parse_args(sys.argv[sys.argv.index("--") + 1 :])
    args.output.mkdir(exist_ok=True, parents=True)
    base = args.data
    info = json.loads((base / "models.json").read_text())
    with np.load(base / "motion.npz") as data:
        matrix, frames, eye, axes, span = (
            data[k] for k in ("transform", "frames", "eye", "basis", "span")
        )
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    configure(scene, args)
    lighting(scene)
    bodies = build(scene, info)
    cam = add(scene, "Motion lens", bpy.data.cameras.new("Lens"))
    cam.data.clip_start = 0.022
    cam.data.clip_end = 120.0
    cam.data.sensor_fit = "VERTICAL"
    cam.data.sensor_height = 24
    scene.camera = cam
    for i, f in enumerate(frames):
        if args.frames is not None and f not in args.frames:
            continue
        dest = args.output / f"{f:04}.png"
        scene.frame_set(int(f) + 1)
        cam.location = eye[i] * 0.01
        cam.rotation_quaternion = Matrix(axes[i]).to_quaternion()
        cam.data.lens = 24 / float(span[i])
        for obj, m in zip(bodies, matrix[i]):
            obj.hide_render = bool(m[3, 3] < 0.5)
            if obj.hide_render:
                continue
            obj.matrix_world = Matrix(m.tolist())
            obj.scale *= 0.01
            obj.location *= 0.01
        bpy.context.view_layer.update()
        if abs(cam.data.angle_y - 2 * math.atan(span[i] / 2)) > 1e-4:
            raise ValueError(f"Lens at {f}")
        scene.render.filepath = str(args.output / f"{f:04}.tmp.png")
        bpy.ops.render.render(write_still=True)
        Path(scene.render.filepath).replace(dest)
        print("FINISHED FRAME", int(f), flush=True)


if __name__ == "__main__":
    main()
