"""Declarative scene and edit programs. Generated Python is parsed, never executed."""

import ast
import re
from dataclasses import dataclass
from typing import NamedTuple

import numpy as np

from . import FRAMES, HEIGHT, VISIBLE, WIDTH


def interpolate(keys, frame):
    times, *values = np.asarray(keys, float).T
    return [round(float(np.interp(frame, times, v))) for v in values]


class Layer(NamedTuple):
    name: str
    kind: str
    hsv: list
    boxes: list
    radius: int = 0
    protect: tuple = ()
    outline: tuple = ()  # Polygon relative to a car’s leading edge or lane center.
    wheels: tuple = ()

    def box(self, frame):
        return interpolate(self.boxes, frame)


class Scene(NamedTuple):
    description: str
    camera: str
    layers: list[Layer]


class Replay(NamedTuple):
    target: str
    keys: list
    regions: tuple = ()  # Additional moving areas, e.g. a trampoline mat.


class Lane(NamedTuple):
    target: str
    keys: list  # Horizontal center as a percentage of frame width.


class Delay(NamedTuple):
    target: str
    frames: int
    begin: int
    end: int


class Passes(NamedTuple):
    target: str
    advance: int
    delay: int
    begin: int
    end: int


class Impact(NamedTuple):
    target: str
    frame: int


class Flash(NamedTuple):
    targets: list[str]
    interval: int
    states: list[str]


class Recolor(NamedTuple):
    target: str
    begin: int
    end: int
    rgb: str
    pigments: tuple = ()  # Optional calibrated pair of RGB material samples.


class Stripe(NamedTuple):
    target: str
    center: float
    thickness: float


class Remove(NamedTuple):
    target: str


class Print(NamedTuple):
    target: str
    text: str


class Roll(NamedTuple):
    target: str
    keys: list
    texture_end: int | None = None  # Last frame with the original ball fully visible.


class Guidance(NamedTuple):
    interior: float = 0.86
    exterior: float = 0.84
    radius: int = 1
    free: int = 1
    fade: int = 2


OPS = (Replay, Lane, Delay, Passes, Impact, Flash, Recolor, Stripe, Remove, Print, Roll)
CONSTRUCTORS = {cls.__name__: cls for cls in (Layer, Scene, Guidance, *OPS)}


def literal(node):
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
        constructor = CONSTRUCTORS.get(node.func.id)
        if constructor:
            args = [literal(x) for x in node.args]
            kwargs = {kw.arg: literal(kw.value) for kw in node.keywords}
            return constructor(*args, **kwargs)
    if isinstance(node, ast.List):
        return [literal(x) for x in node.elts]
    return ast.literal_eval(node)


def check_keys(keys, size, *, complete=True):
    if not keys or any(len(k) != size or not 0 <= k[0] < FRAMES for k in keys):
        raise ValueError(f"Invalid keyframes: {keys}")
    if any(b[0] <= a[0] for a, b in zip(keys, keys[1:])):
        raise ValueError("Keyframes must be strictly increasing")
    if complete and (keys[0][0] != 0 or keys[-1][0] < VISIBLE - 1):
        raise ValueError("Keyframes must span the whole shot")


@dataclass
class Program:
    scene: Scene
    edits: list
    instruction: str
    subject: str = "the subject specified by the edit"
    sound: str = "Original location sound."
    detail: str = ""
    guidance: Guidance = Guidance()

    @classmethod
    def parse(cls, text):
        values = {}
        for node in ast.parse(text).body:
            if isinstance(node, ast.ImportFrom) and node.module == "cvm.edit.program":
                continue
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                raise ValueError("Expected a single assignment per declaration")
            key = node.targets[0]
            if not isinstance(key, ast.Name) or key.id in values:
                raise ValueError(f"Invalid declaration on line {node.lineno}")
            values[key.id] = literal(node.value)
        program = cls(**values)
        program.validate()
        return program

    @property
    def layers(self):
        return {layer.name: layer for layer in self.scene.layers}

    def validate(self):
        if not isinstance(self.scene, Scene) or not all(
            isinstance(x, Layer) for x in self.scene.layers
        ):
            raise ValueError("Expected Scene with Layer declarations")
        g = self.guidance
        if not (
            0 <= g.interior <= 1 and 0 <= g.exterior <= 1 and min(g.radius, g.free, g.fade) >= 0
        ):
            raise ValueError("Invalid guidance weights or schedule")
        layers = self.layers
        if not self.instruction.strip() or not layers or len(layers) != len(self.scene.layers):
            raise ValueError("Expected an instruction and uniquely named layers")
        for layer in layers.values():
            for x1, y1, x2, y2 in layer.protect:
                if not (0 <= x1 < x2 <= WIDTH and 0 <= y1 < y2 <= HEIGHT):
                    raise ValueError(f"Invalid protected region: {layer.name}")
            check_keys(layer.boxes, 5)
            for _, x, y, w, h in layer.boxes:
                if not (0 <= x < x + w <= WIDTH and 0 <= y < y + h <= HEIGHT):
                    raise ValueError(f"Search window outside the video: {layer.name}")
            a, b, s, v = layer.hsv
            if not (0 <= a < 180 and 0 <= b < 180 and 0 <= s <= 255 and 0 <= v <= 255):
                raise ValueError(f"Invalid HSV range: {layer.name}")
        self.check_edits(layers)

    def check_edits(self, layers):
        if not self.edits or not all(isinstance(op, OPS) for op in self.edits):
            raise ValueError("Expected at least one supported edit")
        first = self.edits[0]
        if isinstance(first, Recolor):
            if not all(isinstance(op, (Recolor, Stripe)) for op in self.edits):
                raise ValueError("Recolor can only be combined with another Recolor or Stripe")
        elif isinstance(first, (Replay, Delay, Lane)):
            if len(self.edits) > 2 or not all(type(op) is type(first) for op in self.edits):
                raise ValueError("Use one or two operations of the same type")
        elif len(self.edits) != 1 or isinstance(first, Stripe):
            raise ValueError("Unsupported operation combination")
        for op in self.edits:
            names = op.targets if isinstance(op, Flash) else [op.target]
            if not names or not set(names) <= layers.keys():
                raise ValueError(f"Unknown layer in {op}")
            if isinstance(op, Recolor) and not re.fullmatch(r"#[0-9a-fA-F]{6}", op.rgb):
                raise ValueError("Expected a #RRGGBB color")
            if isinstance(op, (Replay, Lane, Roll)):
                check_keys(
                    op.keys, 3 if isinstance(op, Roll) else 2, complete=not isinstance(op, Roll)
                )
            if isinstance(op, Replay) and layers[op.target].outline and len(self.edits) != 1:
                raise ValueError("A calibrated profile requires a single timeline")
            if isinstance(op, Replay) and any(not 0 <= t < FRAMES for _, t in op.keys):
                raise ValueError("Replay points outside the source")
            if isinstance(op, (Roll, Impact)) and layers[op.target].radius <= 0:
                raise ValueError("A ball radius in pixels is required")
            if isinstance(op, Impact) and not 0 <= op.frame < VISIBLE:
                raise ValueError("Collision outside the visible shot")
            if isinstance(op, Flash):
                if (
                    op.interval < 1
                    or len(op.states) * op.interval < VISIBLE
                    or any(len(s) != len(names) or set(s) - {"0", "1"} for s in op.states)
                ):
                    raise ValueError("Each beat needs one binary state per lamp")
            if isinstance(op, (Recolor, Passes, Delay)) and not 0 <= op.begin < op.end <= FRAMES:
                raise ValueError(f"Invalid interval in {op}")
