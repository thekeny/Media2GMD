"""Adaptive axis-aligned rectangle approximation, no compiler or external executable."""

import heapq

import numpy as np
from PIL import Image


def partition(img, limit, tolerance, bg):
    """Split high-error regions first. Each candidate cut minimizes the combined squared error."""
    h, w, _ = img.shape
    a = img.astype(np.float64)
    data = np.concatenate((a, (a * a).sum(2, keepdims=True)), 2)
    sat = np.pad(data.cumsum(0).cumsum(1), ((1, 0), (1, 0), (0, 0)))
    todo = []
    fixed = []

    def add(boxes):
        x, y, u, v = boxes.T
        n = (u - x) * (v - y)
        totals = sat[v, u] + sat[y, x] - sat[v, x] - sat[y, u]
        means = totals[:, :3] / n[:, None]
        error = (totals[:, 3] - (means * totals[:, :3]).sum(1)) / 3
        colors = np.rint(means).astype(int)
        for (x, y, u, v), rgb, err, area in zip(
            boxes.tolist(), colors.tolist(), error.tolist(), n.tolist()
        ):
            if err <= tolerance * tolerance * area + 0.0001 or area == 1:
                if tuple(rgb) != bg:
                    fixed.append((x, y, u - x, v - y, *rgb))
            else:
                heapq.heappush(todo, (-err, x, y, u, v, *rgb))

    def cut(boxes):
        x, y, u, v = boxes.T
        (u - x) * (v - y)
        whole = (sat[v, u] + sat[y, x] - sat[v, x] - sat[y, u])[:, :3]
        best = np.full(len(x), -1.0)
        pivot = np.zeros(len(x), int)
        horizontal = np.zeros(len(x), bool)
        for axis, size in enumerate((u - x, v - y)):
            # Score a batch of possible cuts with integral-image sums.
            k = np.arange(1, size.max())
            if not len(k):
                continue
            valid = k[None, :] < size[:, None]
            steps = np.minimum(k[None, :], size[:, None] - 1)
            p = (x if not axis else y)[:, None] + steps
            if axis:
                left = (
                    sat[p, u[:, None]]
                    - sat[p, x[:, None]]
                    + (sat[y, x] - sat[y, u])[:, None]
                )
            else:
                left = (
                    sat[v[:, None], p]
                    - sat[y[:, None], p]
                    + (sat[y, x] - sat[v, x])[:, None]
                )
            frac = steps / size[:, None]
            diff = left[:, :, :3] - frac[:, :, None] * whole[:, None]
            gain = np.sum(diff * diff, axis=2) / np.maximum(frac * (1 - frac), 1e-10)
            gain[~valid] = -2.0
            idx = gain.argmax(1)
            score = gain[np.arange(len(x)), idx]
            take = score > best
            best[take] = score[take]
            pivot[take] = p[np.arange(len(x)), idx][take]
            horizontal[take] = bool(axis)
        first, second = boxes.copy(), boxes.copy()
        first[horizontal, 3] = second[horizontal, 1] = pivot[horizontal]
        first[~horizontal, 2] = second[~horizontal, 0] = pivot[~horizontal]
        return np.concatenate((first, second))

    add(np.array([[0, 0, w, h]]))
    while todo and len(fixed) + len(todo) < limit:
        n = min(
            len(todo), limit - len(fixed) - len(todo), max(1, min(128, len(todo) // 3))
        )
        add(cut(np.array([heapq.heappop(todo)[1:5] for _ in range(n)])))
    fixed.extend(
        (x, y, u - x, v - y, r, g, b)
        for _, x, y, u, v, r, g, b in todo
        if (r, g, b) != bg
    )
    return fixed


def merge(rect, axis):
    if not len(rect):
        return rect
    other = 1 - axis
    a = rect[
        np.lexsort((rect[:, axis], rect[:, other], rect[:, other + 2], rect[:, 4]))
    ]
    boundary = a[1:, axis] != a[:-1, axis] + a[:-1, axis + 2]
    for k in (other, other + 2, 4):
        boundary |= a[1:, k] != a[:-1, k]
    starts = np.r_[0, np.flatnonzero(boundary) + 1]
    result = a[starts]
    result[:, axis + 2] = np.add.reduceat(a[:, axis + 2], starts)
    return result


def quantize(groups, colors, bg):
    """Train one palette across poses so an unchanged RGB value keeps the same GD channel."""
    n = sum(map(len, groups))
    if not n:
        return [], [[] for _ in groups]
    rgb = np.array([r[4:] for g in groups for r in g], dtype=np.uint8)
    # Pad the final row minimally. Pillow's P image has one byte per palette index.
    width = min(n, 1024)
    padded = np.pad(rgb, ((0, (-n) % width), (0, 0)), mode="edge")
    im = Image.fromarray(padded.reshape(-1, width, 3))
    reduced = im.quantize(
        colors=colors, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE
    )
    pal = np.asarray(reduced.getpalette(), int).reshape(-1, 3)
    idx = np.asarray(reduced).ravel()[:n]
    palette, inverse = np.unique(pal[idx], axis=0, return_inverse=True)
    ids = inverse.reshape(-1)
    out = []
    j = 0
    for g in groups:
        if not g:
            out.append([])
            continue
        a = np.array(g, int)[:, :5].copy()
        a[:, 4] = ids[j : j + len(g)]
        j += len(g)
        a = a[(palette[a[:, 4]] != bg).any(1)]
        for _ in range(2):
            a = merge(merge(a, 0), 1)
        out.append(a.tolist())
    return palette.tolist(), out
