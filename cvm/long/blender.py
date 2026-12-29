"""Blender-only entry point for a validated storyboard. Runs with --factory-startup."""

import json
import sys
from importlib import import_module
from math import radians
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from cvm.long import FPS, HEIGHT, VISIBLE, WIDTH  # noqa: E402
from cvm.long.story import CONTINUOUS, validate  # noqa: E402


def interpolate(keys, t):
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            return [x + u * (y - x) for x, y in zip(a[1:], b[1:])]
    return keys[-1][1:]


def keyframes(shots):
    from examples.long.scenes import rig

    def scene(shot, t):
        spec = shots[shot]
        rig.camera(*interpolate(spec["view"], t))
        for i, obj in enumerate(spec["objects"]):
            x, y, z, yaw = interpolate(obj["keys"], t)
            w, d, h = obj["size"]
            color = int(obj["color"], 16)
            with rig.pose(x, y, z, yaw=radians(yaw)):
                if obj["shape"] == "cylinder":
                    rig.disc(0, 0, 0, w / 2, h, color)
                else:
                    shape = rig.box if obj["shape"] == "box" else rig.ball
                    shape(0, 0, 0, w, d, h, color)
                if len(obj["keys"]) > 1:
                    rig.mark(str(i), 0, 0, 0, max(w, d) / 2, max(h, d) / 2)

    return rig.animate(scene)


def render(path, directory):
    program = validate(json.loads(path.read_text()))
    name, shots = program["scene"], program["shots"]
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 3 if name in CONTINUOUS else 6
    scene.cycles.max_bounces = 0
    scene.cycles.use_adaptive_sampling = scene.cycles.use_denoising = False
    scene.cycles.seed = 42 if name == "giant" else 43
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = (
        (840, 480) if name in CONTINUOUS else (WIDTH, HEIGHT)
    )
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.view_settings.view_transform = "Standard"
    scene.render.image_settings.file_format = "TARGA_RAW"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = str(directory / "frame-####")
    scene.world = bpy.data.worlds.new("Sky")
    scene.world.cycles.sampling_method = "NONE"
    scene.world.color = (0.36, 0.45, 0.56) if name in CONTINUOUS else (0.36, 0.39, 0.44)
    lights = (
        [(2.15, (0.48, -0.51, -0.35)), (0.6, (-0.8, 0.95, 0.3))]
        if name in CONTINUOUS
        else [(2.52, (0.74, 0.52, -0.16))]
    )
    for power, rotation in lights:
        sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
        scene.collection.objects.link(sun)
        sun.data.energy, sun.data.angle, sun.rotation_euler = power, 0.1, rotation
    cam = bpy.data.objects.new("Lens", bpy.data.cameras.new("Lens"))
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.data.clip_start, cam.data.clip_end = 0.001, 10000

    # Only bundled modules are executable. Prompt-generated programs are data.
    draw = (
        keyframes(shots)
        if name == "keyframes"
        else import_module(f"examples.long.scenes.{name}").build()
    )
    timeline = [
        (j, n / FPS) for j, shot in enumerate(shots) for n in range(len(shot["actions"]) * VISIBLE)
    ]
    scene.frame_start, scene.frame_end = 1, len(timeline)
    # Create every mesh once before Blender starts evaluating animation callbacks.
    tracks = [draw(j, t, cam) for j, t in timeline]
    if any(tracks):
        (directory / "tracks.json").write_text(json.dumps(tracks, allow_nan=False))
    seen = set()

    def update(scene, *_):
        index = scene.frame_current - 1
        draw(*timeline[index], cam)
        seen.add(index)

    bpy.app.handlers.frame_change_pre.append(update)
    scene.frame_set(1)
    bpy.ops.render.render(animation=True)
    if len(seen) != len(timeline):
        raise RuntimeError("A Blender animation callback failed. Check the render log.")


if __name__ == "__main__":
    render(*map(Path, sys.argv[sys.argv.index("--") + 1 :]))
