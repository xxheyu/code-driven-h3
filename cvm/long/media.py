"""Frame-exact proxy windows and five-second H3 deliveries."""

from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

import av
import numpy as np

from cvm.media import read_frames, validate_video, video_output
from . import FPS, FRAMES, HEIGHT, HISTORY, SECONDS, VISIBLE, WIDTH

RATE = 48000


def validate_proxy(path, count):
    validate_video(path, count * VISIBLE)


def indices(index, first, stop):
    """Use one shared pose on continuation. Never pad into the next shot."""
    if not 0 <= first <= index < stop:
        raise ValueError(f"Segment {index} outside shot [{first}, {stop})")
    start = index * VISIBLE - int(index > first)
    return [min(start + offset, stop * VISIBLE - 1) for offset in range(FRAMES)]


def _read(path, ids):
    return read_frames(path, ids, (WIDTH, HEIGHT))


def window(path, index, first, stop):
    return _read(path, indices(index, first, stop))


def frame(path, index):
    return _read(path, [index])[0]


def history(path):
    return _read(path, range(VISIBLE - HISTORY, VISIBLE))


def write_clip(path, frames, sound, rate, continuation):
    """Discard the shared frame and its audio together, before encoding once."""
    offset = int(continuation)
    start = round(offset * rate / FPS)
    samples = sound[:, start : start + SECONDS * rate].detach().float().cpu().numpy()
    if len(frames) != FRAMES or samples.shape != (2, SECONDS * rate):
        raise ValueError("Incomplete H3 video or stereo audio")
    # Short edge fades suppress clicks between independently synthesized waveforms.
    samples = np.clip(samples, -1, 1, order="C")
    fade = np.linspace(0, 1, rate // 100)
    samples[:, : len(fade)] *= fade
    samples[:, -len(fade) :] *= fade[::-1]
    audio = av.AudioFrame.from_ndarray(samples, format="fltp", layout="stereo")
    audio.sample_rate = rate
    audio.pts = 0  # Signal the AAC encoder delay as preroll, outside the five seconds.
    with video_output(path) as temp, av.open(str(temp), "w", options={"movflags": "+faststart"}) as out:
        video = out.add_stream("libx264", rate=FPS)
        video.width, video.height, video.pix_fmt = WIDTH, HEIGHT, "yuv420p"
        video.options = {"threads": "4", "crf": "14"}
        track = out.add_stream("aac", rate=RATE)
        track.bit_rate = 192000
        for image in frames[offset : offset + VISIBLE]:
            out.mux(video.encode(av.VideoFrame.from_image(image)))
        out.mux(video.encode())
        out.mux(track.encode(audio))
        out.mux(track.encode())


def join(paths, dest):
    """Copy H.264 unchanged. Decode AAC per input to remove priming and end padding."""
    if not paths:
        raise ValueError("No clips to join")
    with video_output(dest) as temp, TemporaryDirectory() as work:
        if len(paths) == 1:
            shutil.copyfile(paths[0], temp)
            return
        manifest = Path(work) / "clips.ffconcat"
        inputs, filters, streams = [], [], []
        with manifest.open("w") as listing:
            for i, path in enumerate(paths, 1):
                # Fixed names keep arbitrary user paths out of the concat syntax.
                link = Path(work) / f"{i}.mp4"
                link.symlink_to(path.resolve())
                print(f"file {link.name}\nduration {SECONDS}", file=listing)
                inputs.extend(["-i", str(link)])
                filters.append(
                    f"[{i}:a]atrim=end_sample={SECONDS * RATE},asetpts=PTS-STARTPTS[a{i}]"
                )
                streams.append(f"[a{i}]")
        filters.append(f"{''.join(streams)}concat=n={len(paths)}:v=0:a=1[a]")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-nostdin",
                "-y",
                "-copyts",
                "-f",
                "concat",
                "-i",
                str(manifest),
                *inputs,
                "-filter_complex",
                ";".join(filters),
                "-map",
                "0:v:0",
                "-map",
                "[a]",
                "-c:v",
                "copy",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
                "-movflags",
                "+faststart",
                str(temp),
            ],
            check=True,
        )
