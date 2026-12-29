"""Condition one action window on full-rate motion and selected pairs of poses."""

import cv2
import numpy as np
import torch

from cvm import FPS
from cvm.video import stream_seed
from . import FRAMES, HEIGHT, STEPS, WIDTH


def pose_encoder(pairs):
    """Keep Qwen's 13 temporal patches near the token budget of its default 6."""
    from diffusers.modular_pipelines.minimax_h3.encoders import MiniMaxH3Ref2VATextEncoderStep

    ids = np.asarray(pairs)
    if ids.shape != (13, 2) or ids.dtype.kind not in "iu":
        raise ValueError("Expected thirteen pairs of frame indices")
    flat = ids.ravel()
    if flat[0] < 0 or flat[-1] >= FRAMES or (flat[1:] <= flat[:-1]).any():
        raise ValueError("Expected strictly increasing frame indices within the action window")

    class PoseEncoder(MiniMaxH3Ref2VATextEncoderStep):
        @staticmethod
        def _sample_video_condition_frames(frames, fps, sample_fps, temporal_patch):
            if fps != FPS or temporal_patch != 2 or len(frames) != FRAMES:
                raise ValueError("Unexpected H3 timeline or temporal patch")
            images = [cv2.resize(frames[i], (896, 512), interpolation=cv2.INTER_AREA) for i in flat]
            return images, (ids.mean(axis=1) / FPS).tolist()

    return PoseEncoder()


def native(runner, text, seed):
    """Run H3's stock text-only workflow, including its own layout and scheduler."""
    pipe = runner.generation
    encoded = runner.conditioner(prompt=text, output=["prompt_embeds", "text_token_tags"])
    encoded["prompt_embeds"] = encoded["prompt_embeds"].to(runner.device)
    steps = 0

    def before_decode(module, args, output):
        nonlocal steps
        steps += 1
        if steps == STEPS and runner.device != runner.text_device:
            # Free both halves for VAE decode. Keep heads on the pipeline's execution device.
            module.transformer_blocks.cpu()
            torch.cuda.empty_cache()

    with runner.denoising(), runner.transformer.register_forward_hook(before_decode):
        result = pipe(
            **encoded,
            generator=torch.Generator(device="cpu").manual_seed(
                stream_seed(seed, "sdedit_base_noise")
            ),
            num_inference_steps=STEPS + 1,
            num_frames=FRAMES,
            width=WIDTH,
            height=HEIGHT,
            output_type="pil",
            output=["videos", "audio"],
        )
    if steps != STEPS:
        raise ValueError(f"Expected {STEPS} native updates, saw {steps}")
    return result["videos"][0], result["audio"][0].contiguous()


@torch.inference_mode()
def generate(
    runner, *, seed, text, early=None, photo=None, proxy=None, pairs=None, keep=0, anchor=False
):
    from diffusers.modular_pipelines.minimax_h3.modular_pipeline import (
        audio_latent_num_frames,
        video_latent_num_frames,
    )

    g = runner.generation
    if proxy is None and (keep or pairs is not None or early is not None):
        raise ValueError("Motion conditioning requires a proxy")
    if getattr(g, "transformer", None) is not None:
        if photo is not None or anchor or proxy is not None:
            raise ValueError("Text-only generation takes no references")
        runner.before_text()
        return native(runner, text, seed)

    if photo is None:
        raise ValueError("Provide a cast photo or load H3 with native=True")
    if proxy is not None:
        if not early or not 1 <= keep <= STEPS:
            raise ValueError("Expected a motion prompt and a valid proxy step count")
        if proxy.shape != (FRAMES, HEIGHT, WIDTH, 3) or proxy.dtype != np.uint8:
            raise ValueError(f"Expected {FRAMES} RGB uint8 frames at {WIDTH}x{HEIGHT}")
        encoder = pose_encoder(pairs)
        video, motion = runner.video_reference(proxy)
        video_rows = runner.reference_rows(motion, stream_seed(seed, "ref2va_condition_noise"))
    image, still = runner.image(photo, size=(WIDTH, HEIGHT))
    if still.shape[2] != 1 or g.patch_size[0] != 1:
        raise ValueError("Expected a single opening latent frame")
    rows = runner.reference_rows(
        still, stream_seed(seed, "target_first_frame_condition_noise", -20)
    )
    length = video_latent_num_frames(FRAMES, g.vae_frames_per_chunk, g.vae_latents_per_chunk)
    shape = (*still.shape[:2], length, *still.shape[3:])
    geometry = (*shape[2:], audio_latent_num_frames(FRAMES))
    runner.before_text()
    base = runner.condition(text, [image], [still], rows, geometry)
    if anchor:
        base.align_first_frame(len(rows))
    full = None
    if proxy is not None:
        if motion.shape != shape:
            raise ValueError("Proxy and target latent geometry differ")
        full = runner.condition(
            early,
            [image, video],
            [still, motion],
            torch.cat([rows, video_rows]),
            geometry,
            encoder=encoder,
        )
        if anchor:
            full.align_first_frame(len(rows))
    return runner.sample(
        shape,
        base,
        seed=seed,
        steps=STEPS,
        num_frames=FRAMES,
        full=full,
        keep_steps=keep,
        anchor=still if anchor else None,
    )
