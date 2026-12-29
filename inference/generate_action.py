"""Render a choreographed action sequence and generate its live-action H3 takes."""

import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path

from PIL import Image

from cvm.action import FRAMES, STEPS, edit
from cvm.action.program import prompt, validate
from cvm.media import read_frames, validate_video
from inference import add_devices
from inference.workspace import digest, record, start


def prepare(args, program, takes):
    root = args.output
    start(
        root,
        args.resume,
        native=args.native,
        photo_only=args.photo_only,
        samples=args.samples,
        gpu=args.gpu,
        proxies=[digest(p) for p in args.code_video],
    )
    record(root / "program.json", program)
    for name in takes:
        (root / name).mkdir(exist_ok=True)
    if args.native or args.photo_only:
        return {}

    proxies = {}
    for i, (name, take) in enumerate(takes.items()):
        folder = root / name
        path = args.code_video[i] if args.code_video else folder / "proxy.mp4"
        if not path.exists():
            from cvm.action.proxy import render

            print(f"Rendering {i + 1}/{len(takes)}: {name}", flush=True)
            stats = render(program, take, folder, args.samples, args.gpu)
            record(folder / "geometry.json", stats)
        validate_video(path, FRAMES)
        record(folder / "motion.json", dict(sha256=digest(path), cuts=take.cuts))
        proxies[name] = path
    edit.assemble(program["edit"], proxies, root / "proxy.mp4")
    return proxies


def photographs(args, program, takes, proxies):
    """A shared cast photo can come from a different angle than the first take."""
    from cvm import reference

    photos = {}
    for i, (key, spec) in enumerate(program["photos"].items()):
        path = args.output / f"photo-{key}.png"
        if not path.exists():
            if args.reference_image:
                with Image.open(args.reference_image[i]) as image:
                    image.convert("RGB").save(path)
            else:
                take = takes[spec["take"]]
                look = program["looks"][take.look]
                frame = args.output / f"frame-{key}.png"
                Image.fromarray(read_frames(proxies[take.name], [0])[0]).save(frame)
                reference.generate(
                    frame,
                    path,
                    backend=args.image_backend,
                    opening=(
                        "The proxy is unpainted. Use the following real wardrobe and set colors. "
                        + look["setting"]
                        + " "
                        + " and ".join(look["cast"])
                        + ". "
                        + spec["opening"]
                    ),
                )
        photos[key] = path
    return photos


def generate(args, program, takes, proxies):
    from cvm.action import h3
    from cvm.video import load_h3

    root = args.output
    record(
        root / "settings.json",
        dict(
            model=str(args.model_root.resolve()),
            seed=args.seed,
            steps=STEPS,
            photos={key: digest(p) for key, p in zip(program["photos"], args.reference_image)},
            backend=args.image_backend,
        ),
    )
    photos = {} if args.native else photographs(args, program, takes, proxies)
    clips = {}
    runner = None
    with ExitStack() as stack:
        for i, (name, take) in enumerate(takes.items()):
            folder = root / name
            look = program["looks"][take.look]
            description = take.description(look)
            seed = take.seed if args.seed is None else args.seed + i
            params = dict(seed=seed, text=prompt(description, None if args.native else look["cast"]))
            photo = None
            if not args.native:
                if take.follow:
                    photo = folder / "opening.png"
                    last = next(edit.select(clips[take.follow], [FRAMES - 1]))
                    last.to_image().save(photo)
                else:
                    photo = photos[take.photo]
                params["anchor"] = bool(take.anchor or take.follow)
            if proxies:
                params.update(
                    early=prompt(description, look["cast"], motion=True),
                    pairs=take.pairs(program.get("motion", {}).get("events", [])),
                    keep=take.keep,
                )
            record(folder / "prompt.json", dict(**params, photo=digest(photo)))
            path = folder / "h3.mp4"
            if not path.exists():
                if runner is None:
                    runner = stack.enter_context(
                        load_h3(
                            args.model_root, args.text_device, args.generation_device, native=args.native
                        )
                    )
                print(f"Generating {i + 1}/{len(takes)}: {name}, seed {seed}", flush=True)
                frames = read_frames(proxies[name], range(FRAMES)) if proxies else None
                images, sound = h3.generate(runner, photo=photo, proxy=frames, **params)
                edit.write(path, images, FRAMES, raw=True)
                del frames, images, sound
            validate_video(path, FRAMES)
            record(folder / "result.json", dict(sha256=digest(path)))
            clips[name] = path
    return edit.assemble(program["edit"], clips, root / "video.mp4")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--program", required=True, type=Path, help="Action plan JSON")
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--resume", action="store_true", help="Reuse completed takes with matching inputs")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--proxy-only", action="store_true", help="Stop before making photos or loading H3")
    mode.add_argument(
        "--native", action="store_true", help="Run H3 text-to-video with the same action script"
    )
    mode.add_argument("--photo-only", action="store_true", help="Use the same photos but no motion proxy")
    parser.add_argument(
        "--code-video", nargs="+", type=Path, default=[], help="One 141-frame proxy per take"
    )
    parser.add_argument(
        "--reference-image", nargs="+", type=Path, default=[], help="Images in program photos order"
    )
    parser.add_argument(
        "--image-backend",
        choices=["codex", "openai", "openrouter", "auto"],
        default=os.getenv("CVM_REFERENCE_BACKEND", "codex"),
    )
    parser.add_argument("--samples", type=int, default=24, help="Blender Cycles samples per pixel")
    parser.add_argument("--gpu", action="store_true", help="Render with Blender CUDA on visible devices")
    parser.add_argument("--seed", type=int, help="Override program seeds, incrementing per take")
    parser.add_argument(
        "--model-root", type=Path, default=os.getenv("CVM_MODEL_ROOT", "models/MiniMax-H3-ref2va")
    )
    add_devices(parser)
    args = parser.parse_args(argv)
    args.output = args.output.expanduser().resolve()
    for path in (args.program, *args.code_video, *args.reference_image):
        if not path.is_file():
            parser.error(f"Input does not exist: {path}")
    program = json.loads(args.program.read_text())
    takes = validate(program)
    if args.samples < 1 or (args.seed is not None and args.seed < 0):
        parser.error("Expected positive samples and nonnegative seeds")
    if not args.proxy_only and not args.model_root.is_dir():
        parser.error("Set --model-root to your local MiniMax H3 checkpoint")
    if args.native and args.reference_image:
        parser.error("--native does not take reference images")
    if args.photo_only and not args.reference_image:
        parser.error("--photo-only requires --reference-image")
    if args.reference_image and len(args.reference_image) != len(program["photos"]):
        parser.error("Supply photos in this order: " + ", ".join(program["photos"]))
    if args.native or args.photo_only:
        if args.code_video:
            parser.error("The baseline accepts no proxy")
    elif args.code_video or program["scene"] == "external":
        if len(args.code_video) != len(takes):
            parser.error("Supply proxies in this order: " + ", ".join(takes))
    proxies = prepare(args, program, takes)
    result = args.output / "proxy.mp4" if args.proxy_only else generate(args, program, takes, proxies)
    print(f"Saved {result}")


if __name__ == "__main__":
    main()
