"""Generate a scene declaration, then an edit program, from numbered source frames."""

import cv2
import numpy as np

from cvm.codex import ask

SCENE = """Describe the visible shot for a local video edit. Do not apply the edit yet.
The sheet is ordered left to right and top to bottom. White numbers are frame indices.
Each tile is scaled down by 3. Use ORIGINAL 1344x768 coordinates, at 24 fps.
Return these two Python assignments using only strings, integers and lists:
subject = "a short noun phrase identifying the original subject to edit"
scene = Scene("visible appearance, motion, action times and occlusions", "camera and background",
    [Layer("name", "kind", [h0,h1,min_s,min_v], [[0,x,y,w,h], ..., [123,x,y,w,h]], radius), ...])
Layer names must be unique. Include a separate layer for each subject affected, including reflections.
Use OpenCV HSV with hue 0..179. A red range may wrap like [170,8,95,30].
Search boxes use top left x,y. Stay within the frame. Interpolate through enough keys to include
the entire target, shadow and any equipment, even in fast motion. Cover frames 0 through 123.
Kinds: cloth for garment, actor for full person, label for white paper, reflection for reflected
color, ball for sphere, car for vehicle, color otherwise. Radius is in pixels for balls and 0 otherwise.
For lights use tight boxes on the individual lenses. For dye use the whole interior of each tank."""

EDIT = """Translate the instruction into exactly one assignment: edits = [operation, ...]
Use positional arguments, literals and the layer names from the scene. Times are zero-based at
24 fps, covering frames 0..119 with four extra frames to 123 for the VAE. Intervals exclude end.
Select one operation family:
Replay(name, [[output_frame,source_frame],...]) for per-object time remapping, freeze, reverse.
Lane(name, [[frame,percent_of_frame_width],...]) for a car's horizontal center. -1 keeps initial x.
For both include breakpoints spanning 0..123. Use at most two independent layers.
Delay(name, offset, begin, end) adds a shifted copy of a subject on a fixed background. Up to two
copies. begin,end bound its visibility in the source. Require at least 17 initial empty frames.
Passes(name, advance, delay, begin, end) for a red foreground skater crossing in the middle third.
Move the pass earlier and add a mirrored pass in the last third. Both offsets are positive frames.
Impact(name, frame) adds a red ball that takes over a rightward moving white ball's velocity.
Flash(["left","middle","right"], interval_frames, ["100","010",...]) binary states covering 120 frames.
Recolor(name, begin, end, "#RRGGBB") changes colored material. May combine with other Recolor
operations or Stripe(name, center_fraction, thickness_fraction) for a horizontal white chest stripe.
Remove(name) removes a moving ball on a static background with its shadow.
Print(name, "short text") writes black text on a white paper label.
Roll(name, [[frame,x,y],...]) adds a blue basketball matching the original radius, visible only
over the keyed interval. Coordinates are its center and may start or end offscreen.
If unsupported return edits = [] instead of inventing an operation."""


def contact_sheet(frames, path):
    tiles = []
    for i in [*range(0, 111, 11), 123]:
        tile = cv2.resize(frames[i], (448, 256), interpolation=cv2.INTER_AREA)
        cv2.rectangle(tile, (0, 0), (41, 22), (25, 25, 25), -1)
        cv2.putText(
            tile, str(i), (3, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.51, (255,) * 3, 1, cv2.LINE_AA
        )
        tiles.append(tile)
    grid = np.vstack([np.hstack(tiles[i : i + 3]) for i in range(0, 12, 3)])
    if not cv2.imwrite(str(path), cv2.cvtColor(grid, cv2.COLOR_RGB2BGR)):
        raise OSError(path)


def compile_program(frames, instruction, folder):
    image = folder / "frames.jpg"
    contact_sheet(frames, image)
    request = f"\nRequested edit: {instruction}"
    scene = ask(folder, SCENE + request, image)
    edits = ask(folder, f"{EDIT}\n{scene}{request}")
    return f"instruction = {instruction!r}\n{scene}\n{edits}\n"
