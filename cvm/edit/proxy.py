"""Render edit commands on black. All frames, including the source, are RGB uint8."""

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import HEIGHT, VISIBLE, WIDTH
from .program import (
    Delay,
    Flash,
    Impact,
    Lane,
    Passes,
    Print,
    Recolor,
    Remove,
    Replay,
    Roll,
    Stripe,
    interpolate,
)


def roi(box):
    x, y, w, h = box
    return np.s_[y : y + h, x : x + w]


def hue_select(image, hsv):
    h, s, v = cv2.split(cv2.cvtColor(image, cv2.COLOR_RGB2HSV))
    a, b, low, light = hsv
    band = (h >= a) & (h <= b) if a <= b else (h >= a) | (h <= b)
    return (band & (s >= low) & (v >= light)).astype("uint8") * 255


def largest(mask):
    contours = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)[0]
    if not contours:
        raise ValueError("Lost the target in its search window. Check the scene keyframes.")
    return max(contours, key=cv2.contourArea)


def matte(frame, layer, i):
    box = layer.box(i)
    image = frame[roi(box)]
    selected = hue_select(image, layer.hsv)
    selected = cv2.morphologyEx(selected, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    selected = cv2.morphologyEx(selected, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    if layer.kind == "cloth":
        a, b, s, v = layer.hsv
        halo = cv2.dilate(selected, np.ones((7, 7), np.uint8))
        nearby = hue_select(image, [(a - 4) % 180, (b + 2) % 180, int(0.66 * s), v])
        selected |= halo & nearby
        if 100 < a < 135:
            # Exclude disconnected patches of sky from the blue garment.
            _, labels, stats, _ = cv2.connectedComponentsWithStats(selected)
            sizes = stats[:, cv2.CC_STAT_AREA]
            sizes[0] = 0
            selected = (sizes[labels] > 1100).astype("uint8") * 255
    full = np.zeros((HEIGHT, WIDTH), np.uint8)
    full[roi(box)] = selected
    for x1, y1, x2, y2 in layer.protect:
        full[y1:y2, x1:x2] = 0
    return full


def print_label(rgb, frame, layer, i, text):
    x, y, w, h = layer.box(i)
    _, s, v = cv2.split(cv2.cvtColor(frame[y : y + h, x : x + w], cv2.COLOR_RGB2HSV))
    white = ((s < 55) & (v >= layer.hsv[3])).astype("uint8")
    c = largest(cv2.morphologyEx(white, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)))
    poly = cv2.approxPolyDP(cv2.convexHull(c), 0.025 * cv2.arcLength(c, True), True)[:, 0]
    if len(poly) != 4:
        poly = cv2.boxPoints(cv2.minAreaRect(c)).astype("int32")
    points = sorted(poly.tolist(), key=lambda p: p[1])
    corners = np.int32(sorted(points[:2]) + sorted(points[2:], reverse=True)) + [x, y]
    cv2.fillConvexPoly(rgb, corners, (238, 238, 238))
    font = ImageFont.truetype("DejaVuSans-Bold.ttf", 140)
    img = Image.new("L", (660, 220))
    ImageDraw.Draw(img).text((330, 102), text, anchor="mm", fill=255, font=font)
    rect = np.float32([[0, 0], [659, 0], [659, 219], [0, 219]])
    warp = cv2.getPerspectiveTransform(rect, np.float32(corners))
    ink = cv2.warpPerspective(np.asarray(img), warp, (WIDTH, HEIGHT)).astype("float32") / 255
    rgb[:] = rgb * (1 - 0.93 * ink[..., None])
    return corners.tolist()


def appearance(rgb, frame, layer, op, i, row):
    if isinstance(op, Roll):
        x, y = interpolate(op.keys, i)
        row.update(center=[x, y], radius=layer.radius)
        if op.keys[0][0] <= i <= op.keys[-1][0]:
            cv2.circle(rgb, (x, y), layer.radius, (16, 79, 235), -1, cv2.LINE_AA)
    elif isinstance(op, Remove):
        x, y, w, h = layer.box(i)
        mask = hue_select(frame[y : y + h, x : x + w], layer.hsv)
        mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        (cx, cy), r = cv2.minEnclosingCircle(largest(mask))
        x, y, r = round(x + cx), round(y + cy), round(r)
        if min(x, WIDTH - x) < layer.radius:
            r = max(layer.radius, r)
        cv2.ellipse(rgb, (x + 12, y + r), (r + 33, 29), 0, 0, 360, (163, 40, 163), -1)
        cv2.circle(rgb, (x, y), r + 6, (241, 32, 222), -1)
    elif isinstance(op, Print):
        row["corners"] = print_label(rgb, frame, layer, i, op.text)
    elif isinstance(op, Recolor) and op.begin <= i < op.end:
        color = np.array(list(bytes.fromhex(op.rgb[1:])))
        if layer.kind == "reflection":
            color = (color * 0.62).astype(np.uint8)
        # Black is reserved for inactive pixels, even when the requested dye is black.
        rgb[matte(frame, layer, i) > 0] = color if color.any() else (1, 1, 1)
    elif isinstance(op, Stripe):
        mask = matte(frame, layer, i)
        _, y, _, h = cv2.boundingRect(mask)
        cols = np.nonzero(mask[y + h // 2 : y + 3 * h // 4])[1]
        if len(cols):
            mid = int(np.median(cols))
            a = round(y + h * (op.center - op.thickness / 2))
            b = round(y + h * (op.center + op.thickness / 2))
            strip = rgb[max(0, a) : b, max(0, mid - 42) : mid + 42]
            strip[strip[:, :, 1] > 100] = 246


def track_ball(frame, layer, i):
    x, y, w, h = layer.box(i)
    _, s, v = cv2.split(cv2.cvtColor(frame[y : y + h, x : x + w], cv2.COLOR_RGB2HSV))
    contour = largest(((s < 80) & (v > 150)).astype("uint8"))
    a, b, width, _ = cv2.boundingRect(contour)
    if abs(width - 2 * layer.radius) > 15:
        raise ValueError(f"Unexpected cue ball diameter at frame {i}: {width}")
    return [x + a + width // 2, y + b + layer.radius, layer.radius]


def retime(channel, op, layer, images, i, t):
    if isinstance(op, Delay):
        j = t - op.frames
        if not op.begin <= j < op.end:
            return -1
    else:
        j = interpolate(op.keys, t)[0]
    box = layer.box(j)
    if isinstance(op, Replay):
        # Include the vacated location as well as the new pose.
        x, y, w, h = layer.box(i)
        a, b, u, v = box
        channel[min(y, b) : max(y + h, b + v), min(x, a) : max(x + w, a + u)] = 30
        for x1, y1, x2, y2 in op.regions:
            channel[y1:y2, x1:x2] = 30
    channel[roi(box)] = 30
    image = images[j][roi(box)]
    if isinstance(op, Delay):
        delta = cv2.absdiff(image, images[0][roi(box)])
        mask = np.uint8(delta.max(2) > 37) * 255
    else:
        mask = hue_select(image, layer.hsv)
        if layer.kind == "actor":
            mask |= cv2.inRange(image, (0, 0, 0), (68, 68, 68))
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    if not mask.any():
        cv2.rectangle(mask, (0, 0), (box[2] - 1, box[3] - 1), 255, 2)
    channel[roi(box)][mask > 0] = 128 + j
    return j


def passes(rgb, op, layer, images, i, t, row):
    # Subtract the original foreground pass, then add a forward and a reflected pass.
    third = VISIBLE // 3
    mirror = t >= 2 * third
    if mirror:
        j = t - op.delay
    elif t < third:
        j = t + op.advance
    else:
        j = t - third
    if not 0 <= j < len(images):
        raise ValueError(f"Pass points outside source at frame {i}")
    if op.begin <= i < op.end:
        x, y, w, h = box = layer.box(i)
        rgb[y:, max(0, x - 80) : x + w + 190] = (63, 0, 57)
        mask = hue_select(images[i][roi(box)], layer.hsv)
        rgb[roi(box)][mask > 0] = (100, 0, 91)
    if op.begin - 1 <= j < op.end:
        x, y, w, h = layer.box(j)
        region = np.s_[y:, max(0, x - 70) : x + w + 184]
        dst = rgb[:, ::-1] if mirror else rgb
        dst[region] = (42, 12, 0)
        mask = cv2.absdiff(images[j][region], images[0][region]).max(2) > 21
        dst[region][mask] = (128 + j, 31, 12)
    rgb[-1, 0, 0] = 128 + j
    row.update(samples=[j], mirror=mirror)


def lane(channel, layer, op, i):
    x, y, w, h = layer.box(i)
    left, _, width, _ = layer.box(0)
    start = left + width // 2
    keys = [[f, start if pos < 0 else pos * WIDTH / 100] for f, pos in op.keys]
    cx = interpolate(keys, i)[0]
    channel[y : y + h, x : x + w] = 42
    # Top-down vehicle silhouette relative to the tracked center.
    profile = (
        np.int32(layer.outline)
        if layer.outline
        else np.int32([[-w // 2, -h // 3], [w // 2, -h // 3], [w // 2, h // 3], [-w // 2, h // 3]])
    )
    stencil = np.zeros(channel.shape, np.uint8)
    if not 0 <= cx < WIDTH:
        raise ValueError(f"Lane center outside the frame at {i}")
    cv2.fillConvexPoly(stencil, profile + [cx, y + h // 2], 255)
    channel[stencil > 0] = 236
    return cx


def leading_edge(frame, layer):
    xs = np.nonzero(hue_select(frame, layer.hsv))[1]
    if not len(xs):
        raise ValueError(f"Lost leading edge of {layer.name}")
    return int(np.percentile(xs, 99.9))


def flash(rgb, op, layers, i, t, row):
    row["lenses"] = []
    row["lamps"] = op.states[t // op.interval]
    for name, state in zip(op.targets, row["lamps"], strict=True):
        x, y, w, h = layers[name].box(i)
        center = x + w // 2, y + h // 2
        radii = w // 2, h // 2
        row["lenses"].append([*center, *radii])
        color = (253, 201, 44) if state == "1" else (48, 28, 14)
        cv2.ellipse(rgb, center, radii, 0, 0, 360, color, -1)


def collision(rgb, op, track, i, t, row):
    # At contact the new ball is one diameter ahead. Only it moves after contact.
    j = min(t, op.frame)
    x, y, r = track[j]
    u, v, _ = track[max(i, op.frame)]
    cx, cy = u + 2 * r, v
    row.update(samples=[j], hit=op.frame, cue=track[i], red=[cx, cy, r])
    for px, py in [(x, y), (cx, cy), track[i][:2]]:
        cv2.circle(rgb, (px, py), round(r * 1.55), (31, 15, 15), -1)
    cv2.circle(rgb, (x, y), r, (128 + j,) * 3, -1)
    cv2.circle(rgb, (cx, cy), r, (128 + j, 11, 11), -1)


def profile_replay(rgb, op, layer, edges, i, row):
    j = interpolate(op.keys, i)[0]
    row.update(sample=j, x=edges[j], original_x=edges[i])
    color = (230, 44, 36)
    cv2.fillPoly(rgb, [np.int32(layer.outline) + [edges[j], 0]], color)
    for dx, y, r in layer.wheels:
        cv2.circle(rgb, (edges[j] + dx, y), r, color, -1)


def render(program, source):
    """Return the full-resolution control frames and the matching motion records."""
    layers = program.layers
    first = program.edits[0]
    if isinstance(first, Impact):
        track = [track_ball(img, layers[first.target], i) for i, img in enumerate(source)]
    if isinstance(first, Replay) and layers[first.target].outline:
        edges = [leading_edge(img, layers[first.target]) for img in source]
    guide = np.zeros_like(source)
    motion = []
    for i, rgb in enumerate(guide):
        t = min(i, VISIBLE - 1)
        row = {"frame": i}
        for k, op in enumerate(program.edits):
            if isinstance(op, Flash):
                flash(rgb, op, layers, i, t, row)
                continue
            layer = layers[op.target]
            if isinstance(op, Replay) and layer.outline:
                profile_replay(rgb, op, layer, edges, i, row)
            elif isinstance(op, (Replay, Delay)):
                j = retime(rgb[..., 2 * k], op, layer, source, i, t)
                row.setdefault("samples", []).append(j)
            elif isinstance(op, Passes):
                passes(rgb, op, layer, source, i, t, row)
            elif isinstance(op, Lane):
                cx = lane(rgb[..., 2 * k], layer, op, i)
                row.setdefault("centers", []).append(cx)
            elif isinstance(op, Impact):
                collision(rgb, op, track, i, t, row)
            else:
                appearance(rgb, source[i], layer, op, i, row)
        # Red and blue carry independent source frame indices. Dim pixels mark vacated areas.
        for k, expected in enumerate(row.get("samples", [])):
            if max(-1, int(rgb[..., 2 * k].max()) - 128) != expected:
                raise ValueError(f"Invalid source frame code at {i}")
        motion.append(row)
    if not guide.any():
        raise ValueError("Empty edit map. Check the layer windows and HSV ranges.")
    return guide, motion
