"""Frame-accurate MP4 I/O shared by the HD generation workflows."""

from contextlib import contextmanager

import av
import numpy as np

from . import FPS, HD_SIZE


def validate_video(path, frames):
    with av.open(str(path)) as src:
        if "mp4" not in src.format.name or len(src.streams.video) != 1:
            raise ValueError(f"Expected an MP4 with one video stream: {path}")
        video = src.streams.video[0]
        if (video.frames, video.average_rate) != (frames, FPS):
            raise ValueError(f"Expected {frames} frames at {FPS} fps: {path}")
        if video.width * HD_SIZE[1] != video.height * HD_SIZE[0]:
            raise ValueError(f"Expected a 7:4 proxy: {path}")


def read_frames(path, ids, size=HD_SIZE):
    """Seek to the preceding keyframe, then decode consecutive frames plus tail padding."""
    width, height = size
    with av.open(str(path)) as src:
        video = src.streams.video[0]
        origin = video.start_time or 0
        if video.average_rate != FPS:
            raise ValueError(f"Expected {FPS} fps: {path}")
        src.seek(origin + int(ids[0] / (FPS * video.time_base)), stream=video)
        pixels = np.empty((len(ids), height, width, 3), dtype=np.uint8)
        # The scale filter preserves the proxy's chroma siting when upsampling.
        resize = None
        if (video.width, video.height) != (width, height):
            resize = av.filter.Graph()
            scale = resize.add("scale", f"{width}:{height}:flags=lanczos:threads=2")
            resize.add_buffer(template=video).link_to(scale)
            scale.link_to(resize.add("buffersink"))
            resize.configure()
        i = 0
        for item in src.decode(video=0):
            n = round((item.pts - origin) * video.time_base * FPS)
            if n < ids[0]:
                continue
            if n != ids[i]:
                raise ValueError(f"Expected frame {ids[i]}, got {n}: {path}")
            if resize is not None:
                resize.push(item)
                item = resize.pull()
            pixels[i] = item.to_ndarray(format="rgb24")
            if n == ids[-1]:
                pixels[i + 1 :] = pixels[i]
                return pixels
            i += 1
    raise ValueError(f"Missing frame {ids[i]}: {path}")


@contextmanager
def video_output(path):
    temp = path.with_suffix(".partial.mp4")
    try:
        yield temp
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)
