"""Render the full motion plan before cutting any H3 windows."""

from pathlib import Path

from cvm.blender import render_frames
from . import VISIBLE


def render(folder, count):
    return render_frames(
        Path(__file__).with_name("blender.py"),
        folder / "program.json",
        folder / "proxy.mp4",
        count * VISIBLE,
        "frame-%04d.tga",
        1,
    )
