"""Guide H3's clean prediction with the proxy, leaving fine detail to late steps."""

import cv2
import numpy as np
import torch
from torch.nn.functional import avg_pool3d

from cvm.video import unpatchify
from . import FPS, FRAMES
from .story import CONTINUOUS


def clock(frames, amount):
    """Map frame time to accumulated motion, preserving endpoints and a speed floor."""
    tiny = np.stack([cv2.resize(f, (112, 64), interpolation=cv2.INTER_AREA) for f in frames])
    diff = np.abs(np.diff(tiny.astype(np.float32), axis=0))
    motion = np.sqrt(np.maximum(diff - 3, 0).mean((1, 2, 3)))
    window = np.hanning(17)
    smooth = np.convolve(np.pad(motion, 8, mode="edge"), window / window.sum(), mode="valid")
    speed = 1 - amount + amount * np.minimum(smooth / max(smooth.mean(), 0.08), 2.75)
    time = np.arange(len(frames))
    drift = np.r_[0, np.cumsum(speed / speed.mean())] - time
    return time + drift * min(1, FPS * 0.8 / max(1, np.abs(drift).max()))


def retime(condition, ticks, *, proxy):
    """Warp video and sound on the 40 Hz rotary clock. Leave past footage unchanged."""
    layout = condition.layout
    pos, ids = layout["position_ids"], layout["video_indices"]
    time = torch.as_tensor(ticks, device=pos.device)
    start = len(condition.rows)
    target = ids[start:]

    def adjust(rows, origin):
        x = (pos[rows, 0].double() - origin) * (FPS / 40)
        left = x.long().clamp(0, len(time) - 2)
        y = time[left].lerp(time[left + 1], x - left)
        delta = torch.where((x > 0) & (x < len(time) - 1), y - x, 0)
        pos[rows, 0] += (delta * (40 / FPS)).to(pos)

    origin = pos[target[0], 0].double().clone()
    adjust(target, origin)
    adjust(layout["audio_indices"], origin)
    if proxy:
        ref = ids[start - len(target) : start]
        adjust(ref, pos[ref[0], 0].double().clone())


def regions(tracks, ticks, h, w, *, swept, envelope):
    """Soft ellipses in image coordinates. Overlaps never double the applied force."""
    y, x = np.ogrid[:h, :w]
    x, y = (x + 0.5) / w, (y + 0.5) / h
    masks = np.zeros((len(ticks), h, w), np.float32)
    radii = {}
    if envelope:
        for row in tracks:
            for key, point in row.items():
                radii[key] = np.maximum(radii.get(key, 0), point[2:4])
    offsets = [(0, 1), (-2, 0.76), (2, 0.72)] if swept else [(0, 1)]
    for mask, tick in zip(masks, ticks):
        for offset, weight in offsets:
            row = tracks[min(FRAMES - 1, max(0, tick + offset))]
            for key, (u, v, rx, ry, confidence) in row.items():
                if envelope:
                    rx, ry = radii[key]
                if swept:
                    rx, ry = max(rx, 2.25 / w), max(ry, 2.25 / h)
                d = ((x - u) / rx) ** 2 + ((y - v) / ry) ** 2
                np.maximum(
                    mask, weight * confidence * np.exp((-0.64 if swept else -1) * d), out=mask
                )
    return masks


def contrast(x):
    low = avg_pool3d(x, (1, 3, 3), 1, (0, 1, 1), count_include_pad=False)
    return low - low.mean((-1, -2), keepdim=True)


def change(x):
    return x - avg_pool3d(x, (7, 1, 1), 1, (3, 0, 0), count_include_pad=False)


def calibrate(layout, opening, mask, continuation):
    """Fit color-channel differences from the opening, without copying textures."""
    channels = layout.shape[1]
    x = layout[0, :, 0].flatten(1)
    y = opening[0, :, 0].flatten(1)
    weights = 0.12 + mask[0, 0, 0].flatten()
    gram = (x * weights) @ x.T
    reg = 0.6 * gram.diagonal().mean().clamp(min=1e-4)
    residual = ((y - x) * weights) @ x.T
    transform = torch.linalg.solve(gram + torch.eye(channels, device=x.device) * reg, residual.T).T
    corr = (x * weights * y).sum() / (gram.trace() * (y * weights * y).sum()).clamp(min=1e-6).sqrt()
    confidence = (corr * 2).clamp(0, 1) * (0.46 if continuation else 1)
    drift = (transform @ layout[0].reshape(channels, -1)).view_as(layout)
    return layout + 0.48 * confidence * drift.clamp(-0.82, 0.82)


# Proxy steps, last guided step, local gain, clock warp, early boost, detail, RGB tolerance.
PROFILES = {
    "parasol": (22, 35, 0.84, 0.44, 3.4, 0.49, 17),
    "hockey": (23, 38, 0.84, 0.26, 2.35, 0.57, 18),
    "agility": (19, 36, 0.54, 0.53, 0, 0, 0),
}


class Guidance:
    def __init__(self, scene, segment, frames, tracks, proxy, opening, patch):
        self.shape, self.patch = proxy.shape, patch
        self.layout = contrast(proxy)
        self.composition = scene in CONTINUOUS and tracks is not None
        self.peak = 0
        self.timing = None
        past = segment.continuation
        _, _, n, h, w = proxy.shape
        # H3's VAE emits five latents per 17 frames, then two for the last five.
        ticks = [17 * (i // 5) + 4 * (i % 5) for i in range(n)]
        if ticks[-1] != FRAMES - 1:
            raise ValueError("Unexpected H3 latent time grid")
        onset = torch.as_tensor(ticks, device=proxy.device)[None, None, :, None, None]
        if tracks is not None:
            volume = regions(
                tracks,
                ticks,
                h,
                w,
                swept=not self.composition,
                envelope=scene in ("parasol", "hockey"),
            )
            mask = torch.from_numpy(volume)[None, None].to(proxy)
        if self.composition:
            self.keep, self.steps = 22, 32 if past else 36
            self.weight = (0.20 + 0.46 * mask) * (onset / 16).clamp(max=1)
            return

        self.motion = change(self.layout)
        energy = self.motion.abs().mean(1, keepdim=True)
        if tracks is None:
            # With only a video, derive the moving regions from the proxy itself.
            self.keep, self.steps = 20, 33
            self.timing = clock(frames, 0.68)
            strength = 0.2
            if scene == "giant":
                strength = 0.045 + 1.1 * (0.21, 0.11, 0.22, 0.14, 0.12, 0.17)[segment.shot]
            energy = avg_pool3d(energy, (3, 7, 7), 1, (1, 3, 3), count_include_pad=False)
            active = energy / (energy.mean((-1, -2), keepdim=True) + 0.045)
            self.weight = strength * (onset / 15).clamp(max=1) * (0.24 + active.clamp(max=1.15))
            self.tracked = False
            return

        self.tracked = True
        self.keep, self.steps, local, tempo, self.peak, self.detail, decay = PROFILES.get(
            scene, (20, 37, 0.59, 0.5, 0, 0, 0)
        )
        self.timing = clock(frames, tempo)
        energy = avg_pool3d(energy, (3, 5, 5), 1, (1, 2, 2), count_include_pad=False)
        active = (energy / (0.075 + energy.mean((-1, -2), keepdim=True))).clamp(max=1)
        mask = (0.84 * mask + 0.16 * active).clamp(max=1.18)
        self.weight = (onset / (14 if past else 10)).clamp(max=1) * (
            (0.12 if self.peak else 0.066) + local * mask
        )
        self.origin = contrast(opening)
        if self.peak:
            self.edges = change(proxy - self.layout)

            def pool(f):
                small = cv2.resize(frames[f], (w, h), interpolation=cv2.INTER_AREA)
                return cv2.GaussianBlur(small.astype(np.float32), (3, 3), 0.76)

            first = pool(0)
            distance = np.stack([np.abs(pool(t) - first).mean(2) for t in ticks])
            still = np.exp(-np.square(distance / decay))
            still[0] = 0
            self.still = (
                0.13 * (0.57 if past else 1) * torch.from_numpy(still)[None, None].to(proxy)
            )
        self.layout = calibrate(self.layout, self.origin, mask, past)
        self.motion = change(self.layout)

    def apply(self, index, latent, velocity, sigma):
        if index >= self.steps:
            return velocity
        from diffusers.modular_pipelines.minimax_h3.before_denoise import patchify_video_latents

        estimate = unpatchify(latent + sigma * velocity, self.shape, self.patch)
        low = contrast(estimate)
        delta = self.layout - low
        release = min(1, (self.steps - index) / 10)
        if self.composition:
            update = self.weight * delta.clamp(-2.4, 2.4)
        elif not self.tracked:
            update = self.weight * (0.75 * delta + 1.6 * (self.motion - change(low))).clamp(-2, 2)
        else:
            update = self.weight * (delta + 0.86 * (self.motion - change(low))).clamp(-2.25, 2.25)
            release = min(1, (self.steps - index) / 9)
            if self.peak:
                edge = self.edges - change(estimate - low)
                edge -= edge.mean((-1, -2), keepdim=True)
                update += self.weight * self.detail * edge.clamp(-1.5, 1.5)
                steady = self.origin - low + 0.35 * (self.layout - self.layout[:, :, :1])
                update = (1 - self.still) * update + self.still * steady.clamp(-1.65, 1.65)
                release *= 0.65 + (self.peak - 0.65) * max(0, 1 - index / 28) ** 1.15
        update -= update.mean((-1, -2), keepdim=True)
        return velocity + (release / sigma) * patchify_video_latents(
            update.contiguous(), self.patch
        )
