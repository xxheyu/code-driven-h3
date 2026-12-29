"""Preview the two-car edit on CPU. Its lane operations need only the saved tracks."""

from pathlib import Path

import numpy as np
from PIL import Image

from cvm.action.edit import write
from cvm.edit import FRAMES, HEIGHT, VISIBLE, WIDTH
from cvm.edit.program import Program
from cvm.edit.proxy import render


def main():
    source = Path(__file__).parent / "edit" / "race.py"
    program = Program.parse(source.read_text(encoding="utf-8"))
    # Lane positions come entirely from the program. Supply just the source canvas shape.
    canvas = np.broadcast_to(np.uint8(0), (FRAMES, HEIGHT, WIDTH, 3))
    frames, motion = render(program, canvas)
    path = Path("outputs/race-preview.mp4")
    path.parent.mkdir(exist_ok=True)
    write(path, (Image.fromarray(rgb) for rgb in frames[:VISIBLE]), VISIBLE)
    print(f"Saved {path}")
    for i in (36, 84, VISIBLE - 1):
        red, blue = motion[i]["centers"]
        print(f"Frame {i:3d}   red {red / WIDTH:3.0%}   blue {blue / WIDTH:3.0%}")


if __name__ == "__main__":
    main()
