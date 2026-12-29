"""Cut silent, variable-length scenes from full H3 windows, without interpolating poses."""

from fractions import Fraction

import av

from cvm import FPS, HD_SIZE
from cvm.media import validate_video, video_output


def write(path, frames, count, *, raw=False):
    with video_output(path) as temp:
        with av.open(str(temp), "w", options={"movie_timescale": "24000", "movflags": "+faststart"}) as out:
            stream = out.add_stream("libx264", rate=FPS)
            stream.width, stream.height = HD_SIZE
            stream.pix_fmt = "yuv420p"
            # Match H3's default x264 encoding for the tail frame reused by follow.
            if not raw:
                stream.options = {"preset": "fast", "crf": "14", "threads": "4", "g": str(FPS)}
            for i, frame in enumerate(frames):
                if not isinstance(frame, av.VideoFrame):
                    frame = av.VideoFrame.from_image(frame)
                frame.pts = i
                frame.time_base = Fraction(1, FPS)
                frame.pict_type = 0
                out.mux(stream.encode(frame))
            out.mux(stream.encode())
        validate_video(temp, count)


def select(path, indices):
    """Read an ordered subset. Fail on a dropped frame instead of shifting a contact."""
    wanted = set(indices)
    with av.open(str(path)) as source:
        video = source.streams.video[0]
        origin = video.start_time or 0
        for i, frame in enumerate(source.decode(video=0)):
            if (frame.pts - origin) * frame.time_base * FPS != i or frame.is_corrupt:
                raise ValueError(f"Invalid timestamp or frame at {i} in {path}")
            if i in wanted:
                yield frame
            if i == indices[-1]:
                return
    raise ValueError(f"Missing frame {indices[-1]} in {path}")


def assemble(edit, windows, dest):
    count = sum(len(cut["frames"]) for cut in edit)
    if dest.exists():
        # Workspace checks have already verified the program and every input window.
        validate_video(dest, count)
    else:
        frames = (frame for cut in edit for frame in select(windows[cut["take"]], cut["frames"]))
        write(dest, frames, count)
    return dest
