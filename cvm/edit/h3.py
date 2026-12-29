"""Local guidance for the stock MiniMax H3 ref2va pipeline."""

import torch
import torch.nn.functional as F
from diffusers.modular_pipelines.minimax_h3.before_denoise import patchify_video_latents
from diffusers.modular_pipelines.minimax_h3.denoise import (
    MiniMaxH3LoopSchedulerStep,
    MiniMaxH3Ref2VADenoiseStep,
)
from diffusers.modular_pipelines.minimax_h3.encoders import (
    MiniMaxH3Ref2VAReferenceEncoderStep,
    encode_vae_condition,
)
from diffusers.utils.export_utils import encode_video

from cvm import GENERATION_DEVICE, TEXT_DEVICE
from cvm.video import load_h3, stream_seed

from . import FPS, FRAMES, HEIGHT, STEPS, VISIBLE, WIDTH
from .targets import expand, plan


def prepare(pipe, program, source, guide, motion, original):
    def encode(images):
        pixels = torch.from_numpy(images).permute(3, 0, 1, 2)[None].to(pipe._execution_device)
        return (
            encode_vae_condition(
                pipe.vae,
                pixels,
                pipe.pixel_mean,
                pipe.pixel_std,
                pipe.keyframe_encode_seed,
            )
            .float()
            .cpu()
        )

    def pack(x):
        return patchify_video_latents(x.contiguous(), pipe.patch_size).to(pipe._execution_device)

    if source.shape != guide.shape:
        raise ValueError("H3 reference and proxy must be on the same time and pixel grid")
    base = original.float().cpu()
    mask, target = plan(program, source, guide, motion, base, encode)
    core = expand(mask, scale=3, radius=program.guidance.radius)
    soft = F.avg_pool3d(core, (1, 3, 3), 1, (0, 1, 1), count_include_pad=False)
    return pack(base), pack(target), pack(soft.expand_as(base))


def correct(noisy, prediction, sigma, index, settings, source, target, mask):
    """Steer H3's predicted clean sample, fading out before the final updates."""

    def ramp(free):
        return max(0.0, min(1.0, (STEPS - index - free) / (settings.fade + 1)))

    keep = settings.exterior * ramp(2) * (1 - mask)
    edit = settings.interior * ramp(settings.free) * mask
    clean = noisy + sigma * prediction
    return prediction + (keep * (source - clean) + edit * (target - clean)) / sigma


def install(flow, program, guide, motion):
    """Share the clean VAE encoding with the scheduler, without a second visual reference."""
    constraints = None

    class EditEncoder(MiniMaxH3Ref2VAReferenceEncoderStep):
        def __call__(self, components, state):
            nonlocal constraints
            (source,) = state.get("normalized_references")
            components, state = super().__call__(components, state)
            (original,) = state.get("condition_latents")
            constraints = prepare(components, program, source.frames, guide, motion, original)
            return components, state

    class EditStep(MiniMaxH3LoopSchedulerStep):
        def __call__(self, components, block_state, i, t):
            settings = program.guidance
            if i < STEPS - min(settings.free, 2):
                n = block_state.num_condition_video_rows
                noisy = block_state.latents[n:].float()
                if n != len(noisy) or noisy.shape != constraints[0].shape:
                    raise ValueError("Expected one aligned reference followed by the target rows")
                # Reference rows and audio pass through to the original H3 step unchanged.
                prediction = block_state.noise_pred.float()
                prediction[0, n:] = correct(
                    noisy, prediction[0, n:], 1 - t.to(noisy), i, settings, *constraints
                )
                block_state.noise_pred = prediction
            return super().__call__(components, block_state, i, t)

    flow.sub_blocks["vae_encoder"] = EditEncoder()
    flow.sub_blocks["denoise.denoise"].sub_blocks["update"] = EditStep()


@torch.inference_mode()
def generate(
    source,
    prompt,
    model,
    output,
    seed,
    *,
    control=None,
    text_device=TEXT_DEVICE,
    generation_device=GENERATION_DEVICE,
):
    with load_h3(model, text_device, generation_device, normalize=True) as runner:

        class EditLoop(MiniMaxH3Ref2VADenoiseStep):
            def __call__(self, components, state):
                with runner.denoising():
                    return super().__call__(components, state)

        pipe = runner.generation
        pipe.blocks.sub_blocks["denoise.denoise"] = EditLoop()
        if control is not None:
            install(pipe.blocks, *control)
        inputs = runner.conditioner(
            prompt=prompt,
            references=[source],
            width=WIDTH,
            height=HEIGHT,
            num_frames=FRAMES,
            output=[
                "width",
                "height",
                "num_frames",
                "normalized_references",
                "prompt_embeds",
                "text_token_tags",
            ],
        )
        inputs["prompt_embeds"] = inputs["prompt_embeds"].to(runner.device)
        noise_seed = stream_seed(seed, "sdedit_base_noise")
        result = pipe(
            **inputs,
            num_inference_steps=STEPS + 1,
            generator=torch.Generator(device="cpu").manual_seed(noise_seed),
            output_type="pil",
            output=["videos", "audio", "sampling_rate"],
        )
        if len(pipe.scheduler.timesteps) != STEPS:
            raise ValueError(f"Expected {STEPS} H3 updates")
    rate = int(result["sampling_rate"])
    encode_video(
        result["videos"][0][:VISIBLE],
        fps=FPS,
        output_path=str(output),
        audio=result["audio"][0][..., : VISIBLE * rate // FPS].contiguous(),
        audio_sample_rate=rate,
    )
