"""One H3 request per five seconds, with an explicitly shared boundary pose."""

from PIL import Image
import torch

from cvm.video import stream_seed
from . import FPS, FRAMES, HEIGHT, HISTORY, STEPS, WIDTH
from .guidance import Guidance, retime
from .story import CONTINUOUS, prompt


def align_opening(condition, frame_rows, history_start, history_length):
    """Co-locate the first picture and target frame in H3's rotary coordinates."""
    origin = condition.align_first_frame(frame_rows)
    if history_length:
        ids = condition.layout["video_indices"]
        pos = condition.layout["position_ids"]
        past = ids[history_start : history_start + history_length]
        start = origin - (HISTORY - 1) * (40 / FPS)
        pos[past, 0] += start - pos[past[0], 0]


@torch.inference_mode()
def generate(runner, program, segment, opening, history, frames, tracks, seed):
    from diffusers.modular_pipelines.minimax_h3.modular_pipeline import (
        audio_latent_num_frames,
        video_latent_num_frames,
    )

    if segment.continuation != (history is not None):
        raise ValueError("Only continuations require the preceding clip")
    scene = program["scene"]
    g = runner.generation

    def encode(pair, stream, step=-1):
        ref, latent = pair
        return ref, latent, runner.reference_rows(latent, stream_seed(seed, stream, step))

    first = Image.fromarray(history[-1]) if history is not None else opening
    stills = [
        encode(runner.image(first, size=(WIDTH, HEIGHT)), "target_first_frame_condition_noise", -20)
    ]
    _, anchor, first_rows = stills[0]
    if g.patch_size[0] != 1 or anchor.shape[2] != 1:
        raise ValueError("The opening must occupy one temporal slice")
    length = video_latent_num_frames(FRAMES, g.vae_frames_per_chunk, g.vae_latents_per_chunk)
    shape = (*anchor.shape[:2], length, *anchor.shape[3:])
    geometry = (*shape[2:], audio_latent_num_frames(FRAMES))
    past = []
    if history is not None:
        if scene != "giant":
            stills.append(encode(runner.image(opening, size=(WIDTH, HEIGHT)), "identity"))
        past.append(encode(runner.video_reference(history), "previous_clip"))
    guide = None
    if frames is not None:
        proxy = encode(runner.video_reference(frames), "ref2va_condition_noise")
        if proxy[1].shape != shape:
            raise ValueError("Proxy and opening must match the target geometry")
        guide = Guidance(scene, segment, frames, tracks, proxy[1], anchor, g.patch_size)

    def condition(guided):
        # Large single-take camera orbits give the proxy priority over history.
        history_refs = [] if guided and scene in CONTINUOUS else past
        items = stills + history_refs + ([proxy] if guided else [])
        refs, latents, rows = zip(*items)
        text = prompt(program, segment, proxy=guided)
        cond = runner.condition(text, list(refs), list(latents), torch.cat(rows), geometry)
        align_opening(
            cond,
            len(first_rows),
            sum(len(s[2]) for s in stills),
            len(history_refs[0][2]) if history_refs else 0,
        )
        if guide is not None and guide.timing is not None:
            retime(cond, guide.timing, proxy=guided)
        return cond

    runner.before_text()
    base = condition(False)
    full = condition(True) if guide is not None else None
    return runner.sample(
        shape,
        base,
        seed=seed,
        steps=STEPS,
        full=full,
        keep_steps=guide.keep if guide else 0,
        anchor=anchor,
        guide=guide,
    )
