"""Edit a five-second source clip with an independent proxy and MiniMax H3."""

import argparse
import json
import os
from pathlib import Path

import cv2
import numpy as np

from inference import add_devices
from cvm import SEED
from cvm.edit import FPS, FRAMES, HEIGHT, VISIBLE, WIDTH
from cvm.edit.program import Program


def read_source(path):
    from diffusers.modular_pipelines.minimax_h3 import MiniMaxH3VideoReference

    source = MiniMaxH3VideoReference.from_file(str(path))
    n, h, w, _ = source.frames.shape
    if (w, h, source.fps) != (WIDTH, HEIGHT, FPS) or n not in (VISIBLE, FRAMES):
        raise ValueError(f"Expected {WIDTH}x{HEIGHT} at {FPS} fps, {VISIBLE} or {FRAMES} frames")
    if n < FRAMES:
        # Pad only the VAE tail. The exported shot always ends at frame 119.
        source.frames = np.pad(
            source.frames, ((0, FRAMES - n), (0, 0), (0, 0), (0, 0)), mode="edge"
        )
    return source


def edit_prompt(
    instruction,
    audio,
    subject="the subject specified by the edit",
    sound="Original location sound.",
    detail="",
):
    reference = "<Audio 1> is the original scene audio.\n" if audio else ""
    retention = "\n<Audio 1>: fully_copy - retain natural location sounds." if audio else ""
    task = "video editing + audio reuse" if audio else "video editing"
    return f"""subject_definitions:
<Video 1> is the source video for this editing task.
{reference}<Subject 1> is {subject} in <Video 1>.

summary:
[{task}] Edit <Video 1>. {instruction}

retention_analysis:
<Video 1> (source video editing): fully_preserved - retain original photographic appearance, framing, environment and unaffected regions and motion.
<Subject 1> (in [Shot 1]): partially_preserved - apply only the specified change.{retention}

detailed_description:
[Shot 1] A continuous live action shot from the same camera as <Video 1>. {(instruction + " " + detail).strip()}

overall_soundscape:
{sound if audio else "Natural location sounds."}

non_diegetic_music:
None."""


def make_control(source, program, folder):
    import torch
    from diffusers.utils.export_utils import encode_video

    from cvm.edit.proxy import render

    guide, motion = render(program, source.frames)
    # Keep the exact RGB time codes in memory. The H.264 file is for viewing only.
    encode_video(
        torch.from_numpy(guide[:VISIBLE]),
        fps=FPS,
        output_path=str(folder / "proxy.mp4"),
    )
    (folder / "motion.json").write_text(json.dumps(motion, indent=2) + "\n")
    return program, guide, motion


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    request = parser.add_mutually_exclusive_group(required=True)
    request.add_argument("--prompt", help="Edit instruction. Uses Codex to generate a program.")
    request.add_argument("--program", type=Path, help="Replay an existing program without Codex.")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--proxy-only", action="store_true", help="Render the proxy without H3.")
    mode.add_argument("--native", action="store_true", help="Run the unmodified H3 baseline.")
    parser.add_argument(
        "--model-root",
        type=Path,
        default=os.getenv("CVM_MODEL_ROOT", "models/MiniMax-H3-ref2va"),
    )
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--output", type=Path, required=True, help="New output directory")
    add_devices(parser)
    args = parser.parse_args(argv)
    if not args.source.is_file() or (args.program and not args.program.is_file()):
        parser.error("Source or program file does not exist")
    if args.prompt is not None and not args.prompt.strip():
        parser.error("The edit prompt must not be empty")
    if not args.proxy_only and not args.model_root.is_dir():
        parser.error("Set --model-root to the local H3 checkpoint directory")
    folder = args.output.resolve()
    if folder.exists() and any(folder.iterdir()):
        parser.error(f"Refusing to overwrite {folder}")

    cv2.setNumThreads(1)
    source = read_source(args.source)
    folder.mkdir(parents=True, exist_ok=True)
    control = None
    if args.native and args.prompt:
        prompt = edit_prompt(args.prompt, source.has_audio)
    else:
        from cvm.edit.compile import compile_program

        text = (
            args.program.read_text()
            if args.program
            else compile_program(source.frames, args.prompt, folder)
        )
        program = Program.parse(text)
        (folder / "program.py").write_text(text)
        prompt = edit_prompt(
            program.instruction,
            source.has_audio,
            program.subject,
            program.sound,
            program.detail,
        )
        if not args.native:
            control = make_control(source, program, folder)
    (folder / "prompt.txt").write_text(prompt)
    if not args.proxy_only:
        from cvm.edit.h3 import generate

        generate(
            source,
            prompt,
            args.model_root,
            folder / "video.mp4",
            args.seed,
            control=control,
            text_device=args.text_device,
            generation_device=args.generation_device,
        )
    print(f"Saved edit to {folder}")


if __name__ == "__main__":
    main()
