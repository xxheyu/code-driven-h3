"""Convert RGB commands into a soft edit mask and clean H3 latent targets."""

import cv2
import numpy as np
import torch
import torch.nn.functional as F

from . import materials
from .program import Delay, Flash, Impact, Lane, Passes, Print, Recolor, Remove, Roll


def latent_mask(active, shape):
    # H3 compresses a 17-frame chunk into groups of 1, 4, 4, 4, 4 frames.
    groups = []
    start = 0
    for i in range(shape[2]):
        stop = start + (1 if i % 5 == 0 else 4)
        area = active[start:stop].max(0).astype(np.float32)
        groups.append(cv2.resize(area, shape[3:][::-1], interpolation=cv2.INTER_AREA))
        start = stop
    if start != len(active):
        raise ValueError("Proxy and H3 VAE time grids differ")
    return torch.from_numpy(np.stack(groups))[None, None]


def expand(mask, scale=4, radius=1):
    side = 2 * radius + 1
    return F.max_pool3d((mask * scale).clamp_max(1), (1, side, side), 1, (0, radius, radius))


def background(base, mask):
    # Compare unobstructed observations at matching phases of the VAE chunk.
    blocked = F.max_pool3d(mask, (3, 5, 5), 1, (1, 2, 2)) > 0.005
    valid = base.masked_fill(blocked, float("nan"))
    fallback = valid.nanmedian(2, keepdim=True).values
    result = torch.empty_like(base)
    for i in range(5):
        phase = valid[:, :, i::5].nanmedian(2, keepdim=True).values
        result[:, :, i::5] = torch.where(torch.isnan(phase), fallback, phase)
    if not torch.isfinite(result).all():
        raise ValueError("No clean observations of the background")
    return result


def lanes(program, source, guide, motion, base, encode):
    # Fill the vacated road from other columns at the same height and time.
    mask = latent_mask(guide.max(-1) > 0, base.shape)
    road = base.masked_fill(mask > 0, float("nan")).nanmedian(-1, keepdim=True).values
    if not torch.isfinite(road).all():
        raise ValueError("No unobstructed road available")
    target = base.lerp(road.expand_as(base), expand(mask))
    for k, op in enumerate(program.edits):
        occupied = guide[..., 2 * k] > 128
        shifted = np.empty_like(source)
        layer = program.layers[op.target]
        for i, row in enumerate(motion):
            x, _, width, _ = layer.box(i)
            shift = row["centers"][k] - x - width // 2
            shifted[i] = np.roll(source[i], shift, axis=1)
        front = expand(latent_mask(occupied, base.shape), scale=6)
        target.lerp_(encode(shifted), front)
    return mask, target


def retime(program, source, guide, motion, base, encode):
    targets, masks = [], []
    for k, op in enumerate(program.edits):
        times = [max(0, row["samples"][k]) for row in motion]
        sequence = source[times]
        mask = latent_mask(guide[..., 2 * k] > 0, base.shape)
        if isinstance(op, Passes):
            for i, row in enumerate(motion):
                if row["mirror"]:
                    sequence[i] = sequence[i, :, ::-1].copy()
            # Exclude the far skater from the retimed foreground features.
            top = program.layers[op.target].box(0)[1] + 18
            delta = encode(materials.foreground(sequence, top)) - encode(
                materials.foreground(source, top)
            )
            return torch.where(mask < 0.02, 0.0, mask), base + delta
        targets.append(encode(sequence))
        masks.append(mask)

    first = program.edits[0]
    union = masks[0] if len(masks) == 1 else torch.maximum(*masks)
    if isinstance(first, Delay):
        # Add each copy's difference from the unobstructed background.
        clean = [
            base[:, :, i : i + 5]
            for i in range(0, base.shape[2] - 4, 5)
            if all(i // 5 * 17 + 17 <= op.begin or i // 5 * 17 >= op.end for op in program.edits)
        ]
        if not clean:
            raise ValueError("Delayed copies need at least one unobstructed 17-frame chunk")
        template = torch.stack(clean).median(0).values
        empty = template.repeat(1, 1, (base.shape[2] + 4) // 5, 1, 1)[:, :, : base.shape[2]]
        target = base.clone()
        for mask, shifted in zip(masks, targets, strict=True):
            target += expand(mask) * (shifted - empty)
        return union, target
    if isinstance(first, Impact):
        before, after = materials.sphere(source, guide, motion)
        return union, targets[0] + (encode(after) - encode(before))
    if len(masks) == 1:
        return union, targets[0]
    # Blend only across the transition between the two independent timelines.
    fields = [F.avg_pool3d(m, (1, 5, 5), 1, (0, 2, 2), count_include_pad=False) for m in masks]
    second = fields[1] / (fields[0] + fields[1]).clamp_min(1e-6)
    return union, targets[0].lerp(targets[1], second)


def plan(program, source, guide, motion, base, encode):
    op = program.edits[0]
    if isinstance(op, Lane):
        return lanes(program, source, guide, motion, base, encode)
    if "samples" in motion[0]:
        return retime(program, source, guide, motion, base, encode)

    active = guide.max(-1) > 0
    if "sample" in motion[0]:
        # When a car leaves the image the visible silhouette cannot cover its vacated tail.
        layer = program.layers[op.target]
        left = min(x for x, _ in layer.outline) - 16
        right = max(x for x, _ in layer.outline) + 15
        top = min(y for _, y in layer.outline) - 15
        bottom = max([y for _, y in layer.outline] + [y + r for _, y, r in layer.wheels]) + 11
        for mask, row in zip(active, motion, strict=True):
            x, z = sorted([row["x"], row["original_x"]])
            mask[max(0, top) : bottom, max(0, x + left) : z + right] = True
        return latent_mask(active, base.shape), encode(source[[r["sample"] for r in motion]])
    if isinstance(op, Print):
        for i, row in enumerate(motion):
            paper = cv2.fillConvexPoly(
                np.zeros_like(active[i], np.uint8), np.int32(row["corners"]), 1
            )
            inner = cv2.erode(paper, np.ones((25, 25), np.uint8))
            active[i] = (inner > 0) & (guide[i, :, :, 1] < 143)
    mask = latent_mask(active, base.shape)
    if isinstance(op, Remove):
        return mask, background(base, mask)
    if isinstance(op, Roll):
        before, after = materials.basketball(source, active, motion, program.layers[op.target], op)
        # The ball is opaque. Its shadow and reflection only change the light on the floor.
        opaque = F.avg_pool3d((mask * 4).clamp_max(1), (1, 3, 3), 1, (0, 1, 1))
        r = program.layers[op.target].radius
        dx, dy, reflection = round(0.52 * r), round(0.91 * r), round(1.59 * r)
        active[:, reflection:] |= active[:, :-reflection].copy()
        active[:, dy:, dx:] |= guide[:, :-dy, :-dx].max(-1) > 0
        target = encode(after) + (1 - opaque) * (base - encode(before))
        return latent_mask(active, base.shape), target
    if isinstance(op, Flash):
        before, after = materials.lamps(guide, motion)
    elif isinstance(op, Print):
        before = np.full_like(guide, 202)
        after = before.copy()
        after[active] = np.maximum(guide[active], 24)
    elif isinstance(op, Recolor):
        before, after = materials.pigments(program, source, guide)
        # Carry the correction into the first causal VAE group after a color switch.
        ends = mask.amax((-1, -2), keepdim=True) == 0
        mask[:, :, 1:] += mask[:, :, :-1] * ends[:, :, 1:]
    else:
        raise ValueError(op)
    return mask, base + (encode(after) - encode(before))
