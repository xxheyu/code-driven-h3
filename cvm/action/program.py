"""Map source poses to H3 windows, then cut original exposures onto the delivery clock."""

from dataclasses import dataclass
from functools import cached_property
import math
import re

import numpy as np

from cvm import FPS
from . import FRAMES, STEPS

PRESETS = {
    "sky": ("charge", "guard", "rush", "cross", "exchange", "launch", "cliff"),
    "hall": ("entry", "intercept", "burst", "trap", "heel"),
    "chair": ("bluff", "duck", "hop", "topple"),
    "tables": ("sweep", "vault", "bridge", "catch", "counter"),
}


@dataclass(frozen=True)
class Take:
    name: str
    seed: int
    look: str
    beats: list
    marks: list | tuple = ((0, 0), (FRAMES - 1, FRAMES - 1))
    photo: str | None = None
    follow: str | None = None
    anchor: bool = False
    keep: int = 39

    @cached_property
    def clock(self):
        if not all(type(x) is int and type(y) in (int, float) for x, y in self.marks):
            raise ValueError(f"{self.name}: expected integer window frames and numeric source times")
        marks = np.asarray(self.marks)
        if (
            len(marks) < 2
            or marks.dtype.kind not in "iuf"
            or not np.isfinite(marks).all()
            or (np.diff(marks, axis=0) <= 0).any()
            or marks[0, 0] != 0
            or marks[-1, 0] != FRAMES - 1
        ):
            raise ValueError(f"{self.name}: marks must increase from frame 0 to {FRAMES - 1}")
        return np.interp(np.arange(FRAMES), *marks.T)

    @cached_property
    def cuts(self):
        clock = self.clock
        cuts = [int(clock.searchsorted(start)) for start, _ in self.beats]
        if (
            not cuts
            or self.beats[0][0] != clock[0]
            or cuts[-1] >= FRAMES
            or any(a >= b for a, b in zip(cuts, cuts[1:]))
        ):
            raise ValueError(f"{self.name}: invalid camera cuts")
        return cuts

    def pairs(self, events):
        """One temporal patch per bin. Keep both poses on the same side of a cut."""
        clock, cuts = self.clock, self.cuts[1:]
        hits = [int(abs(clock - f).argmin()) for f, *_ in events if clock[0] <= f <= clock[-1]]
        edges = np.linspace(0, FRAMES, 14, dtype=int)
        pairs = []
        for lo, end in zip(edges, edges[1:]):
            options = []
            for a in range(lo, end - 2):
                for b in range(a + 2, end):
                    if any(a < c <= b for c in cuts):
                        continue
                    score = abs(5 - (b - a)) + 0.28 * abs((a + b) - (lo + end - 1))
                    score += min([abs(a - i) for i in hits] + [3])
                    options.append((score, a, b))
            if not options:
                raise ValueError(f"{self.name}: too many cuts around frame {lo}")
            _, first, last = min(options)
            pairs.append([first, last])
        return pairs

    def description(self, look):
        clock = self.clock

        def timestamp(match):
            frame = float(match[1])
            if not clock[0] <= frame <= clock[-1]:
                raise ValueError(f"{self.name}: action outside window at {frame}")
            return f"{abs(clock - frame).argmin() / FPS:.2f} 秒时，"

        scene = look["setting"] + (
            "实景动作电影，皮肤有细小汗珠，衣料有重量。力从腰胯传到四肢，出手末段突然加速，"
            "撞击时短促变形，头肩随惯性继续运动。画面干净，没有文字。"
        )
        cast = " and ".join(look["cast"])
        intro = (
            f"Live-action footage at real speed, captured on location. {scene} The cast includes {cast}. "
        )
        lines = []
        for i, ((_, action), start) in enumerate(zip(self.beats, self.cuts), 1):
            cue = intro if i == 1 else f"At 00:{start / FPS:06.3f}, "
            action = re.sub(r"\{(\d+(?:\.\d+)?)\}", timestamp, action)
            lines.append(f"[Shot {i}] {cue}{action}")
        return (
            "\n".join(lines)
            + "\n\noverall_soundscape:\nSilence. No speech, score or music.\n\nnon_diegetic_music:\nNone."
        )


def prompt(description, cast, *, motion=False):
    if not cast:
        return "integrated_multimodal_description:\n" + description
    definitions, rules = [], []
    for i, who in enumerate(cast, 1):
        label = f"<Subject {i}>"
        origin = " The corresponding performer in <Video 1> supplies only their movement." if motion else ""
        definitions.append(f"{label} is {who} from <Picture 1>.{origin}")
        rules.append(
            f"{label} (all appearances): fully_preserved - preserve the real face, build and wardrobe in <Picture 1> across angles."
        )
    env = f"<Subject {len(cast) + 1}>"
    definitions.append(f"{env} is the real location, photographic texture and light in <Picture 1>.")
    rules.append(
        f"{env} (all shots): fully_preserved - retain the location, natural color, available light and fine detail."
    )
    summary = "Photograph the people and location of <Picture 1> in live action at full speed."
    if motion:
        definitions.append(
            "<Video 1> supplies the precise motion, timing and moving camera of the sequence."
        )
        rules.append(
            "<Video 1> (choreography and camera): attribute_transfer - transfer the performers' paths, weight shifts, contacts, shot scales and cuts to the real scene."
        )
        summary += " Follow the choreography and camera of <Video 1> beat for beat. Every visible surface and person has the photographic appearance of <Picture 1>."
    return "\n\n".join(
        [
            "subject_definitions:\n" + "\n".join(definitions),
            "summary:\n[reference generation] " + summary,
            "retention_analysis:\n" + "\n".join(rules),
            "detailed_description:\n" + description,
        ]
    )


def validate(program):
    """Resolve the take order, expand the optional external edit and check references."""

    def text(value):
        return isinstance(value, str) and bool(value.strip())

    def number(value):
        return type(value) in (float, int) and math.isfinite(value)

    try:
        scene, looks, photos = program["scene"], program["looks"], program["photos"]
        if scene not in PRESETS and scene != "external":
            raise ValueError(f"Unknown action scene {scene!r}")
        motion = program.get("motion", {})
        if scene in PRESETS and not (
            isinstance(motion.get("tracks"), dict)
            and isinstance(motion.get("props"), dict)
            and isinstance(motion.get("events"), list)
        ):
            raise ValueError(f"{scene}: expected motion tracks, props and events")
        events = motion.get("events", [])
        if not all(number(frame) for frame, *_ in events):
            raise ValueError("Expected numeric motion event times")
        takes = {}
        for item in program["takes"]:
            take = Take(**item)
            name = take.name
            if (
                not re.fullmatch(r"[a-z][a-z0-9_]*", name)
                or name in takes
                or (scene in PRESETS and name not in PRESETS[scene])
            ):
                raise ValueError(f"Invalid or duplicate take {name!r}")
            if (
                type(take.seed) is not int
                or take.seed < 0
                or type(take.anchor) is not bool
                or type(take.keep) is not int
                or not 1 <= take.keep <= STEPS
            ):
                raise ValueError(f"{name}: check seed, anchor and keep")
            if take.follow is None:
                if take.photo not in photos:
                    raise ValueError(f"{name}: missing photo")
            elif take.follow not in takes or take.photo is not None:
                raise ValueError(f"{name}: follow must replace photo and name a previous take")
            look = looks[take.look]
            if (
                not text(look["setting"])
                or not isinstance(look["cast"], list)
                or not look["cast"]
                or not all(map(text, look["cast"]))
            ):
                raise ValueError(f"{name}: missing setting or cast")
            if not all(number(start) and text(action) for start, action in take.beats):
                raise ValueError(f"{name}: invalid action beat")
            take.description(look)
            take.pairs(events)
            takes[name] = take

        if not takes or set(photos) != {t.photo for t in takes.values() if t.photo}:
            raise ValueError("Expected takes and one opening per named photo")
        for key, photo in photos.items():
            if (
                not re.fullmatch(r"[a-z][a-z0-9_]*", key)
                or not text(photo["opening"])
                or takes[photo["take"]].photo != key
            ):
                raise ValueError(f"Invalid photo setup {key!r}")
        last = {}
        if scene == "external" and "edit" not in program:
            program["edit"] = [dict(take=name, frames=list(range(FRAMES))) for name in takes]
        for cut in program["edit"]:
            name, ids = cut["take"], cut["frames"]
            if (
                name not in takes
                or not isinstance(ids, list)
                or not ids
                or any(type(i) is not int or not 0 <= i < FRAMES for i in ids)
                or ids[0] <= last.get(name, -1)
                or any(a >= b for a, b in zip(ids, ids[1:]))
            ):
                raise ValueError(f"{name}: edit frames must increase without repeats")
            last[name] = ids[-1]
        if last.keys() != takes.keys():
            raise ValueError("The edit must use every take")
        return takes
    except (KeyError, TypeError, IndexError, AttributeError) as exc:
        raise ValueError(f"Invalid action program: {exc}") from exc
