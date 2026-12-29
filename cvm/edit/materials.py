"""Independent radiance samples for local changes in VAE space."""

import cv2
import numpy as np

from . import HEIGHT, WIDTH
from .program import Stripe
from .proxy import hue_select, matte


def grid(x, y, rx, ry, reach):
    box = np.s_[
        max(0, y - ry * reach) : min(HEIGHT, y + ry * reach + 1),
        max(0, x - rx * reach) : min(WIDTH, x + rx * reach + 1),
    ]
    yy, xx = np.mgrid[box].astype("float32")
    return box, (xx - x) / rx, (yy - y) / ry


def lamps(guide, motion):
    # Model incident light on isolated lenses and metal. Light emitted by three
    # lamps adds on the bezel between them. The material comes from H3's source.
    before = np.full_like(guide, 41)
    after = np.empty_like(guide)
    for i, row in enumerate(motion):
        exposure = np.zeros((HEIGHT, WIDTH, 3), np.float32)
        for x, y, rx, ry in row["lenses"]:
            box, u, v = grid(x, y, rx, ry, 2)
            d = np.hypot(u, v)
            glass = np.clip((1.01 - d) * 24, 0, 1)
            before[i][box] += (glass[..., None] * [87, 18, 0]).astype("uint8")
            if guide[i, y, x, 1] > 100:
                core = np.exp(-2.6 * d**2)
                light = glass[..., None] * [90, 87, 2]
                light += core[..., None] * [100, 64, 71]
                light += np.exp(-1.14 * d**2)[..., None] * [86, 34, 5]
                exposure[box] += light
        after[i] = np.clip(before[i] + exposure, 0, 255)
    return before, after


def foreground(frames, top):
    """Keep the moving near helmet, reject the small skates just above its path."""

    # Outside this strip only the near skater, ice and reflection change.
    top = min(top, HEIGHT - 38)
    out = frames.copy()
    out[:, :top] = 176
    ramp = np.linspace(0, 1, 38, dtype="float32")[:, None]
    for img in out:
        strip = img[top : top + len(ramp)]
        red = (strip[..., 0].astype(float) > 1.4 * strip[..., 1] + 14).astype("float32")
        helmet = cv2.GaussianBlur(cv2.dilate(red, np.ones((7, 13), np.uint8)), (5, 5), 1)
        weight = np.maximum(helmet, ramp)[..., None]
        strip[:] = 176 + weight * (strip.astype("float32") - 176)
    return out


def sphere(source, guide, motion):
    # Fit the felt gradient from empty strips, using a single RGB triplet per scanline.
    color = np.median(source[::24, :, 16:110:6, :], axis=(0, 2))
    color = cv2.GaussianBlur(color[:, None, :], (1, 25), 6)
    before = np.broadcast_to(color.astype(np.uint8), guide.shape).copy()
    after = before.copy()
    for i, row in enumerate(motion):
        x, y, r = row["red"]
        box, u, v = grid(x, y, r, r, 2)
        norm = np.hypot(u, v)
        # Side view. Match the narrow contact ellipse and two ceiling glints of
        # the existing cue ball. Preserve its measured illumination, not its pigment.
        contact = np.exp(-(((u / 0.74) ** 2 + ((v - 1.025) / 0.107) ** 2) ** 1.32))
        cloth = before[i][box] * (1 - 0.96 * contact[..., None])
        j = max(i, row["hit"])
        cx, cy, _ = motion[j]["cue"]
        sample = cv2.remap(source[j], cx + u * (r - 2), cy + v * (r - 2), cv2.INTER_LINEAR).astype(
            np.float32
        )
        light = sample[..., 1:2] / 220
        gloss = ((sample[..., 2:3] - 217) / 38).clip(0, 1) ** 1.7
        bounce = np.clip(v - 0.4, 0, 1)[..., None] * [0, 39, 27]
        ball = light**1.3 * [197, 12, 7] + gloss * [73, 206, 196] + bounce
        alpha = np.clip((1.01 - norm) * 31, 0, 1)[..., None]
        after[i][box] = (cloth * (1 - alpha) + ball * alpha).clip(0, 255)
    return before, after


def light_field(source, size=(224, 128)):
    # Recover broad window-light bands without copying boards, lines or source texture.
    samples = [
        cv2.resize(frame[:, :, 1], size, interpolation=cv2.INTER_AREA) for frame in source[::16]
    ]
    light = cv2.resize(
        np.median(samples, axis=0).astype("float32"), (WIDTH, HEIGHT), interpolation=cv2.INTER_CUBIC
    )
    return np.stack([light + 29, light, light - 26], axis=-1).clip(12, 242).astype(np.uint8)


def sample_ball(source, layer, op, x, u, v):
    # Match the rotation to horizontal travel, including the return trip.
    path = [key[1] for key in op.keys]
    distance = (x - min(path)) / max(1, max(path) - min(path))
    end = op.texture_end
    if end is None:
        end = max(i for i in range(len(source)) if layer.box(i)[2] >= layer.radius * 2)
    j = round(distance * end)
    left, top, w, h = layer.box(j)
    mask = hue_select(source[j][top : top + h, left : left + w], layer.hsv)
    _, _, stats, centers = cv2.connectedComponentsWithStats(mask)
    if len(stats) <= 1:
        raise ValueError(f"Lost the source ball at frame {j}")
    cx = left + int(centers[1 + stats[1:, cv2.CC_STAT_AREA].argmax(), 0])
    cy = top + h // 2
    radius = layer.radius * 0.94
    rgb = cv2.remap(source[j], cx + u * radius, cy + v * radius, cv2.INTER_LINEAR).astype(
        np.float32
    )
    r, g, b = cv2.split(rgb)
    pigment = np.maximum(r - g * 0.99, 0)
    return np.stack([r - 0.91 * pigment, g + 0.28 * pigment, b + 1.62 * pigment], axis=-1)


def illuminate(field, radiance, u, v):
    # Ellipse on the floor, independent view reflection and soft ambient occlusion.
    sun = np.clip((field[:, :, 1].astype(np.float32) - 80) / 118, 0, 1)
    d = ((u - 0.64 - 0.69 * (v - 1.42)) / 1.18) ** 2 + ((v - 1.42) / 0.71) ** 2
    shadow = 1 - np.clip((1.04 - d) * 8, 0, 1) * (0.15 + 0.48 * sun)
    contact = 1 - 0.90 * np.exp(-1.8 * (u * u + 8 * (v - 0.97) ** 2))
    reflection = np.clip(3 * (1.05 - u * u - (v - 1.92) ** 2), 0, 1) * 0.41
    floor = field * (shadow * contact)[:, :, None]
    floor += (np.array([12, 22, 58]) - floor) * reflection[:, :, None]
    # The swatch supplies sphere structure at the resolution of the VAE.
    normal = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
    diffuse = 0.75 + 0.32 * normal + 0.15 * sun
    ball = radiance * diffuse[:, :, None]
    alpha = np.clip((1 - np.hypot(u, v)) * 32 + 0.5, 0, 1)[:, :, None]
    return np.clip(floor * (1 - alpha) + ball * alpha, 0, 255).astype(np.uint8)


def basketball(source, active, motion, layer, op):
    # Two synthetic radiometric probes. The reference is never a destination for drawing.
    before = np.broadcast_to(light_field(source), source.shape).copy()
    after = before.copy()
    for i, (mask, row) in enumerate(zip(active, motion, strict=True)):
        if not mask.any():
            continue
        x, y = row["center"]
        r = row["radius"]
        ymin, ymax = max(0, y - r - 5), min(HEIGHT, y + 3 * r + 5)
        xmin, xmax = max(0, x - 2 * r), min(WIDTH, x + 3 * r)
        yy, xx = np.mgrid[ymin:ymax, xmin:xmax].astype(np.float32)
        u, v = (xx - x) / r, (yy - y) / r
        sample = sample_ball(source, layer, op, x, u, v)
        sample[:, :, 2] += 0.32 * np.maximum(sample[:, :, 2] - sample[:, :, 0], 0)
        roi = np.s_[i, ymin:ymax, xmin:xmax]
        after[roi] = illuminate(before[roi], sample, u, v)
    return before, after


def pigments(program, source, guide):
    """Compare two material samples on a neutral field, preserving fabric shading."""
    before = np.full_like(guide, 100)
    after = before.copy()
    for op in program.edits:
        if isinstance(op, Stripe):
            after[guide.min(-1) > 225] = (204, 209, 208)
            continue
        layer = program.layers[op.target]
        color = list(bytes.fromhex(op.rgb[1:]))
        for i, frame in enumerate(source):
            mask = matte(frame, layer, i) > 0
            if not mask.any():
                continue
            pixels = frame[mask].astype("float32")
            old, new = op.pigments or (np.median(pixels, axis=0), color)
            if layer.kind == "cloth" and (op.begin > 0 or op.end < len(source)):
                # Measure coverage at a blurred hem using the dominant color channel.
                k = np.argmax(old)
                value = pixels[:, k]
                other = np.delete(pixels, k, axis=1).max(1)
                alpha = np.clip(((value - other) / np.maximum(value, 1) - 0.14) / 0.55, 0, 1)[
                    :, None
                ]
                light = np.clip(value / max(1, old[k]), 0.24, 1.85)[:, None]
                old = 100 + (light * old - 100) * alpha
                new = 100 + (light**0.64 * new - 100) * alpha
            before[i][mask] = np.clip(old, 0, 255)
            after[i][mask] = np.clip(new, 0, 255) if op.begin <= i < op.end else before[i][mask]
    return before, after
