"""Solve contacts on the full H3 clock, then render all passes with Cycles."""

from importlib import import_module
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

from cvm.blender import render_frames
from . import FRAMES
from .program import PRESETS
from .rig.clearance import fit, overlaps
from .rig.contact import contacts
from .rig.solve import keys, project, mv
from .rig.stage import export, ground

PALETTE = dict(a=0.99, b=0.74, c=0.85, d=0.66, e=0.76)


def register(shot, notes):
    """Fit lateral camera travel, robust to occlusion, anime holds and changed lenses.

    Do not change fight spacing to fit a hand drawn perspective. Estimate
    a common in-plane correction from both people and regularise it per cut.
    """
    t = shot.t
    eye, basis, span = shot.view
    shifts = {}
    for label, player in shot.people.items():
        projected = {k: project(shot.view, player.points[k]) / [896, 512] for k in ("head", "hip")}
        for f, *xy in notes["tracks"].get(label, []):
            if f < t[0] - 0.1 or f > t[-1] + 0.1:
                continue
            j = np.argmin(abs(t - f))
            for k, joint in enumerate(("head", "hip")):
                observed = np.asarray(xy[2 * k : 2 * k + 2]) / 1000
                if (observed < 0).any() or (observed > 1).any():
                    continue
                xyz = player.points[joint]
                depth = np.dot(eye[j] - xyz[j], basis[j, :, 2])
                screen = projected[joint][j]
                if depth <= 0 or np.max(abs(screen - observed)) > 0.38:
                    continue
                shift = (screen - observed) * [1.75, -1.0]
                shifts.setdefault(t[j], []).append(
                    np.clip(shift, [-0.14, -0.10], [0.14, 0.10]) * depth * span[j]
                )
    if shifts:
        curve = [[f, *np.median(shifts[f], axis=0)] for f in sorted(shifts)]
        smooth = gaussian_filter1d(keys(t, curve), min(8, len(t) / 6), axis=0)
        eye += 0.62 * mv(basis[:, :, :2], smooth)
    return len(shifts)


def solve(program, take, folder):
    name = program["scene"]
    if name not in PRESETS:
        raise ValueError("Supply --code-video for an external program")
    notes = program["motion"]
    module = import_module(f"examples.action.scenes.{name}")
    time, cuts = take.clock, take.cuts
    shots, paths, quality = [], 0, []
    events = notes.get("contacts", {}).get(take.name, [])
    measures = {"contacts": []}
    for i, (start, end) in enumerate(zip(cuts, cuts[1:] + [FRAMES])):
        t = time[start:end]
        shot = module.stage(take.name, i, t, notes)
        if shot.people:
            beats = [t[abs(t - f).argmin()] for f, *_ in notes["events"] if t[0] <= f <= t[-1]]
            fit(shot, contact_times=beats, pins=shot.pins)
            for player in shot.people.values():
                player.smooth_roll()
                del player.parts[player.hand_start :]
                player.hands(final=True)
                ground(player)
            quality.extend(overlaps(shot))
            paths += register(shot, notes)
        measures.update(module.finish(shot, take.name, i) or {})
        measures["contacts"].extend(contacts(shot, events, start))
        shot.t = np.arange(start, end)
        shots.append(shot)
    if len(measures["contacts"]) != len(events):
        raise ValueError(f"{take.name}: planned contact outside the camera cuts")
    worst = float(max(quality, default=0))
    if worst > 5:
        raise ValueError(f"{take.name}: body overlap {worst:.2f} cm exceeds 5 cm")
    export(
        folder,
        name,
        shots,
        scenery=module.scenery(take.name),
        palette=PALETTE,
        extra_shapes=getattr(module, "SHAPES", None),
    )
    return dict(cuts=cuts, registered_keys=paths, max_overlap_cm=round(worst, 2), **measures)


def render(program, take, folder, samples, gpu):
    stats = solve(program, take, folder)
    script = Path(__file__).with_name("rig") / "cycles.py"
    options = ["--samples", str(samples)]
    if gpu:
        options.append("--gpu")
    render_frames(
        script,
        folder,
        folder / "proxy.mp4",
        FRAMES,
        "%04d.png",
        0,
        options=options,
        encoding=("-threads", "6", "-crf", "12", "-preset", "medium"),
    )
    return stats
