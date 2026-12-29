"""Generate a film in five-second segments from a storyboard or a text prompt."""

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path

from PIL import Image

from inference import add_devices
from inference.workspace import digest, record, start
from cvm import SEED
from cvm.long import SECONDS, STEPS, VISIBLE, media, story


def prepare(args):
    folder = args.output
    start(
        folder, args.resume,
        prompt=args.prompt,
        seconds=args.seconds,
        program=digest(args.program),
        proxy=digest(args.code_video),
        tracks=digest(args.tracks),
    )
    path = folder / "program.json"
    if args.program:
        program = story.validate(json.loads(args.program.read_text()))
    elif path.exists():
        program = story.validate(json.loads(path.read_text()))
    else:
        program = story.compile_program(args.prompt, args.seconds or 60, folder)
    record(path, program)
    timeline = list(story.segments(program))
    if args.reference_image and len(args.reference_image) != len(program["shots"]):
        raise ValueError("Supply one --reference-image per camera shot, in shot order")
    if args.native:
        return program, timeline, None, None

    proxy = args.code_video or folder / "proxy.mp4"
    tracks = args.tracks if args.code_video else folder / "tracks.json"
    if not args.code_video and not proxy.exists():
        if program["scene"] == "external":
            raise ValueError("An external storyboard requires --code-video")
        from cvm.long.proxy import render

        print(f"Rendering {len(timeline) * SECONDS}s with Blender", flush=True)
        render(folder, len(timeline))
    media.validate_proxy(proxy, len(timeline))
    return program, timeline, proxy, story.read_tracks(tracks, len(timeline))


def openings(args, program, timeline, proxy):
    from cvm import reference

    photos = []
    for seg in timeline:
        if seg.continuation:
            continue
        dest = args.output / f"opening-{seg.shot + 1:02}.png"
        if not dest.exists():
            if args.reference_image:
                with Image.open(args.reference_image[seg.shot]) as image:
                    image.convert("RGB").save(dest)
            else:
                frame = args.output / f"frame-{seg.shot + 1:02}.png"
                Image.fromarray(media.frame(proxy, seg.index * VISIBLE)).save(frame)
                shot = program["shots"][seg.shot]
                reference.generate(
                    frame,
                    dest,
                    backend=args.image_backend,
                    opening=program["setting"] + "\n" + shot["opening"],
                )
        photos.append(dest)
    return photos


def generate(args, program, timeline, proxy, tracks):
    from cvm.long import h3
    from cvm.video import load_h3

    folder = args.output
    record(
        folder / "settings.json",
        dict(
            model=str(args.model_root.resolve()),
            native=args.native,
            seed=args.seed,
            steps=STEPS,
            proxy=digest(proxy),
            tracks=digest(args.tracks or folder / "tracks.json") if tracks else None,
            photos=[digest(p) for p in args.reference_image],
            backend=args.image_backend,
        ),
    )
    photos = openings(args, program, timeline, proxy)
    clips = []
    runner = None
    with ExitStack() as stack:
        for seg in timeline:
            index, seed = seg.index, args.seed + seg.index
            clip = folder / f"clip-{index + 1:02}.mp4"
            previous = clips[-1] if seg.continuation else None
            photo = photos[seg.shot]
            record(
                clip.with_suffix(".json"),
                dict(
                    seed=seed,
                    shot=seg.shot + 1,
                    photo=digest(photo),
                    history=digest(previous),
                    early=story.prompt(program, seg, proxy=True) if proxy else None,
                    late=story.prompt(program, seg, proxy=False),
                ),
            )
            if not clip.exists():
                if runner is None:
                    runner = stack.enter_context(
                        load_h3(args.model_root, args.text_device, args.generation_device)
                    )
                print(
                    f"Generating {index + 1}/{len(timeline)}, shot {seg.shot + 1}, seed {seed}",
                    flush=True,
                )
                window = (index, seg.first, seg.stop)
                past = media.history(previous) if previous else None
                frames = media.window(proxy, *window) if proxy else None
                motion = [tracks[i] for i in media.indices(*window)] if tracks else None
                images, sound = h3.generate(runner, program, seg, photo, past, frames, motion, seed)
                rate = int(runner.generation.audio_sampling_rate)
                media.write_clip(clip, images, sound, rate, seg.continuation)
                del images, sound, frames, past
            media.validate_proxy(clip, 1)
            clips.append(clip)
    output = folder / "video.mp4"
    if runner is not None or not output.exists():
        media.join(clips, output)
    media.validate_proxy(output, len(clips))
    return output


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--program", type=Path, help="Replay a JSON storyboard")
    source.add_argument("--prompt", help="Plan a new scene with Codex")
    parser.add_argument("--seconds", type=int, help="Duration for --prompt, default 60")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--proxy-only",
        action="store_true",
        help="Stop before generating photographs or loading H3",
    )
    mode.add_argument(
        "--native", action="store_true", help="H3 with shared openings and history only"
    )
    parser.add_argument(
        "--code-video", type=Path, help="Use a 24 fps, 7:4 MP4 instead of rendering"
    )
    parser.add_argument("--tracks", type=Path, help="Optional projected landmarks for --code-video")
    parser.add_argument(
        "--reference-image",
        type=Path,
        nargs="+",
        default=[],
        help="One photograph per shot",
    )
    parser.add_argument(
        "--image-backend",
        default=os.getenv("CVM_REFERENCE_BACKEND", "codex"),
        choices=["codex", "openai", "openrouter", "auto"],
    )
    parser.add_argument(
        "--model-root",
        type=Path,
        default=os.getenv("CVM_MODEL_ROOT", "models/MiniMax-H3-ref2va"),
    )
    parser.add_argument("--seed", type=int, default=SEED)
    add_devices(parser)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--resume",
        action="store_true",
        help="Reuse completed work with identical inputs",
    )
    args = parser.parse_args(argv)
    args.output = args.output.expanduser().resolve()
    if args.prompt is not None and not args.prompt.strip():
        parser.error("Empty prompt")
    if args.seconds is not None and (
        not args.prompt or args.seconds < SECONDS or args.seconds % SECONDS
    ):
        parser.error("--seconds requires --prompt and a positive multiple of five")
    if args.native and (args.code_video or not args.reference_image):
        parser.error("--native takes the shared --reference-image files and no proxy")
    if args.tracks and not args.code_video:
        parser.error("--tracks requires --code-video")
    if not args.proxy_only and not args.model_root.is_dir():
        parser.error("Set --model-root to the local MiniMax H3 checkpoint")
    for path in (args.program, args.code_video, args.tracks, *args.reference_image):
        if path and not path.is_file():
            parser.error(f"Input does not exist: {path}")
    program, timeline, proxy, tracks = prepare(args)
    result = proxy if args.proxy_only else generate(args, program, timeline, proxy, tracks)
    print(f"Saved {len(timeline) * SECONDS}s: {result}")


if __name__ == "__main__":
    main()
