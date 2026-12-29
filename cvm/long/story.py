"""A shot starts a new camera. Its actions are consecutive five-second requests."""

from dataclasses import dataclass
import json
import math
from pathlib import Path

from . import SECONDS, VISIBLE

PRESETS = {
    "airshow": (12,),
    "convoy": (12,),
    "cups": (12,),
    "dance": (12,),
    "giant": (2, 2, 1, 2, 2, 3),
    "agility": (4, 4, 4),
    "hockey": (4, 4, 4),
    "parasol": (4, 4, 4),
}
CONTINUOUS = {"airshow", "convoy", "cups", "dance"}


@dataclass(frozen=True)
class Segment:
    index: int
    shot: int
    first: int
    stop: int
    action: str

    @property
    def continuation(self):
        return self.index != self.first


def segments(program):
    first = 0
    for shot, item in enumerate(program["shots"]):
        stop = first + len(item["actions"])
        for index, action in enumerate(item["actions"], first):
            yield Segment(index, shot, first, stop, action)
        first = stop


def _keys(rows, width, duration):
    previous = -1
    if not isinstance(rows, list) or not rows:
        raise ValueError("Expected keyframes")
    for row in rows:
        if (
            not isinstance(row, list)
            or len(row) != width
            or any(type(v) not in (int, float) or not math.isfinite(v) for v in row)
            or not 0 <= row[0] <= duration
            or row[0] <= previous
        ):
            raise ValueError(f"Invalid or unordered keyframe: {row!r}")
        previous = row[0]
    if rows[0][0] != 0:
        raise ValueError("Each track must start at shot time zero")


def validate(program):
    def text(value):
        return isinstance(value, str) and bool(value.strip())

    if not isinstance(program, dict) or not all(
        text(program.get(k)) for k in ("scene", "setting", "sound")
    ):
        raise ValueError("Expected scene, setting and sound strings")
    scene = program["scene"]
    if scene not in PRESETS and scene not in {"keyframes", "external"}:
        raise ValueError(f"Unknown scene: {scene}")
    shots = program.get("shots")
    if not isinstance(shots, list) or not shots:
        raise ValueError("Expected at least one shot")
    for shot in shots:
        if not isinstance(shot, dict) or not all(text(shot.get(k)) for k in ("opening", "camera")):
            raise ValueError("Each shot needs an opening and a camera description")
        actions = shot.get("actions")
        if not isinstance(actions, list) or not actions or not all(map(text, actions)):
            raise ValueError("Each shot needs one or more five-second action strings")
        if scene == "keyframes":
            duration = SECONDS * len(actions)
            _keys(shot.get("view"), 7, duration)
            if any(row[4] <= 0 or not 0 <= row[5] <= 90 for row in shot["view"]):
                raise ValueError("Camera width must be positive and elevation within 0..90")
            objects = shot.get("objects")
            if not isinstance(objects, list) or not objects:
                raise ValueError("Expected a non-empty list of objects")
            for obj in objects:
                if not isinstance(obj, dict) or obj.get("shape") not in ("box", "ball", "cylinder"):
                    raise ValueError("Shapes must be box, ball or cylinder")
                size = obj.get("size")
                if (
                    not isinstance(size, list)
                    or len(size) != 3
                    or not all(type(v) in (float, int) and math.isfinite(v) and v > 0 for v in size)
                ):
                    raise ValueError("Expected three positive dimensions")
                if obj["shape"] == "cylinder" and size[0] != size[1]:
                    raise ValueError("A cylinder needs equal width and depth")
                color = obj.get("color")
                if (
                    not text(color)
                    or len(color) != 6
                    or not all(c in "0123456789abcdefABCDEF" for c in color)
                ):
                    raise ValueError("Expected a six-digit RGB color")
                _keys(obj.get("keys"), 5, duration)
    if scene in PRESETS and tuple(len(s["actions"]) for s in shots) != PRESETS[scene]:
        raise ValueError(f"The {scene} scene requires {PRESETS[scene]} segments per shot")
    return program


def read_tracks(path, count):
    if not path or not path.is_file():
        return None
    tracks = json.loads(path.read_text())
    if not isinstance(tracks, list) or len(tracks) != count * VISIBLE:
        raise ValueError("Expected one track dictionary per displayed frame")
    for i, row in enumerate(tracks):
        if not isinstance(row, dict):
            raise ValueError(f"Expected a track dictionary at frame {i}")
        for key, point in row.items():
            if (
                not isinstance(point, list)
                or len(point) != 5
                or not all(type(v) in (int, float) and math.isfinite(v) for v in point)
                or min(point[2:4]) <= 0
                or point[4] < 0
            ):
                raise ValueError(f"Invalid track {key!r} at frame {i}")
    return tracks if any(tracks) else None


def compile_program(prompt, seconds, folder):
    from cvm.codex import ask

    instructions = (Path(__file__).resolve().parents[2] / "prompts" / "long_video.md").read_text()
    reply = ask(
        folder,
        f"{instructions}\nTotal length: {seconds} seconds, {seconds // SECONDS} actions.\n"
        f"Scene request: {prompt}",
        rules="Return only JSON. No tools or Markdown.",
    )
    program = validate(json.loads(reply))
    if program["scene"] != "keyframes" or sum(1 for _ in segments(program)) * SECONDS != seconds:
        raise ValueError(
            "The generated storyboard does not match the requested duration or scene type"
        )
    return program


def prompt(program, segment, *, proxy):
    shot = program["shots"][segment.shot]
    scene = program["scene"]
    refs = [
        "<Picture 1> is the exact first frame. Preserve its photographic appearance and identities."
    ]
    past = segment.continuation and not (proxy and scene in CONTINUOUS)
    if segment.continuation and scene != "giant":
        refs.append("<Picture 2> is an identity reference only. Keep the positions in <Picture 1>.")
    if past:
        refs.append("<Video 1> is the immediate past. Continue its momentum without replay.")
    if proxy:
        refs.append(
            f"<Video {2 if past else 1}> controls motion only. Follow the timing, paths, contacts, "
            "occlusions and camera. Use the materials and lighting of <Picture 1>."
        )
    task = "keyframe completion" + (" + reference generation" if len(refs) > 1 else "")
    return (
        "subject_definitions:\n" + "\n".join(refs) + "\n\n"
        f"summary:\n[{task}] 写实电影摄影，原速连续实拍。{program['setting']}\n\n"
        "retention_analysis:\n<Picture 1> ([Shot 1] first frame): fully_preserved - preserve "
        "the photographed scale, geometry and color through motion and occlusion.\n\n"
        f"detailed_description:\n[Shot 1] {shot['camera']} 本段从0秒计到5秒。{segment.action} "
        "真实惯性和接触阴影，保留自然运动模糊，避免形变或复制。单镜头到底，无字幕。\n\n"
        f"overall_soundscape:\n{program['sound']} 现场同期声，无旁白。\n\nnon_diegetic_music:\nNone."
    )
