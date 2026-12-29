"""Render a trusted Blender script in a temporary workspace and publish a complete MP4."""

import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from . import FPS
from .media import validate_video, video_output


def render_frames(
    script,
    source,
    output,
    count,
    pattern,
    start,
    *,
    options=(),
    encoding=("-threads", "5", "-preset", "fast", "-crf", "13", "-g", str(FPS)),
):
    blender = os.environ.get("CVM_BLENDER") or shutil.which("blender")
    if not blender:
        raise FileNotFoundError("Set CVM_BLENDER to the Blender 4.5 executable")
    with TemporaryDirectory(prefix="cvm-blender-") as tmp:
        frames = Path(tmp)
        cmd = [
            blender,
            "-b",
            "--factory-startup",
            "-t",
            "16",
            "--python-exit-code",
            "1",
            "-P",
            str(script.resolve()),
            "--",
            str(source.resolve()),
            tmp,
            *options,
        ]
        with (output.parent / "blender.log").open("w") as log:
            proc = subprocess.run(
                cmd,
                stdout=log,
                stderr=subprocess.STDOUT,
                env=dict(os.environ, BLENDER_USER_RESOURCES=tmp, OMP_NUM_THREADS="1"),
            )
            if proc.returncode or not all(
                (frames / (pattern % i)).is_file() for i in range(start, start + count)
            ):
                raise RuntimeError(f"Blender render failed. See {log.name}")
        with video_output(output) as temp:
            subprocess.run(
                [
                    "ffmpeg",
                    "-v",
                    "error",
                    "-nostdin",
                    "-y",
                    "-framerate",
                    str(FPS),
                    "-start_number",
                    str(start),
                    "-i",
                    str(frames / pattern),
                    "-frames:v",
                    str(count),
                    "-c:v",
                    "libx264",
                    *encoding,
                    "-pix_fmt",
                    "yuv420p",
                    "-movflags",
                    "+faststart",
                    str(temp),
                ],
                check=True,
            )
            validate_video(temp, count)
            if (frames / "tracks.json").exists():
                shutil.copyfile(frames / "tracks.json", output.parent / "tracks.json")
    return output
