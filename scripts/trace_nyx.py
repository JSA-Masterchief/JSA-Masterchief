#!/usr/bin/env python3
"""Trace a render of Nyx (my VRoid design, DEF) into flat vector shapes.

One-off, run by hand. It is not part of the 12-hour workflow: the output,
assets/nyx-trace.json, is committed and build_lab.py reads it.

Inputs are two renders of the same pose from the Nyx repo's avatar: a
colour pass and a silhouette pass (black on white). The colour pass is split
into regions by k-means, and each region is redrawn in the card's palette:
dark by default, warmer as the source gets lighter, brass where the source
is saturated (the orange tabs, gold trims, the eyes). Nothing photographic
survives, so the card stays pure vector and works inside GitHub's image CSP.

    pip install opencv-python-headless numpy
    python scripts/trace_nyx.py "listen|color.png|mask.png" "wave|color.png|mask.png" ...
"""
import json
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CROP = (0.012, 0.62)      # rows kept, as fractions of the render: crown to mid-thigh
OUT_H = 390.0              # traced height in card pixels; the card frame clips the bottom
K = 11                     # colour regions
EPS = 1.3                  # path simplification, in source pixels
MIN_AREA = 14              # drop specks smaller than this, in source pixels
LINE_MIN = 44              # shortest engraved line kept, in source pixels


def mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def hexc(c):
    return "#%02x%02x%02x" % c


def tone(rgb):
    """Source colour -> card colour. Everything goes dark; the source's own
    structure decides how dark. Skin stays the lightest so the face reads,
    hair goes to deep bronze, clothes to near-black, saturated bits to brass."""
    lab = cv2.cvtColor(np.uint8([[rgb[::-1]]]), cv2.COLOR_BGR2LAB)[0, 0].astype(float)
    L = lab[0] / 255.0
    chroma = np.hypot(lab[1] - 128, lab[2] - 128) / 60.0
    if chroma > 0.55:                          # orange tabs, gold trims
        return (201, 164, 92)
    if L > 0.85:                               # skin
        return (96, 80, 58)
    if chroma > 0.18:                          # hair, shaded by its own lightness
        return mix((30, 23, 16), (56, 43, 27), min(1.0, (L - 0.3) / 0.35))
    return mix((12, 12, 14), (44, 40, 35), min(1.0, L ** 1.2))   # clothes, straps


def num(v):
    t = f"{v:.1f}".rstrip("0").rstrip(".")
    return "0" if t == "-0" else t


def poly(pts, close):
    """Points -> compact path data: one absolute move, then relative steps."""
    x0, y0 = pts[0]
    d = [f"M{num(x0)} {num(y0)}l"]
    px, py = round(x0, 1), round(y0, 1)
    for x, y in pts[1:]:
        x, y = round(x, 1), round(y, 1)
        dx, dy = num(x - px), num(y - py)
        d.append(f"{dx}{'' if dy.startswith('-') else ' '}{dy} ")
        px, py = x, y
    return "".join(d).rstrip() + ("z" if close else "")


def path_of(contours, sx, ox, oy):
    d = []
    for c in contours:
        if cv2.contourArea(c) < MIN_AREA:
            continue
        c = cv2.approxPolyDP(c, EPS, True)
        if len(c) < 3:
            continue
        d.append(poly([(p[0][0] * sx + ox, p[0][1] * sx + oy) for p in c], True))
    return "".join(d)


def trace(img, msk, sx, ox, centers):
    """One frame -> silhouette, colour regions and engraved lines."""
    inside = msk < 128
    sil = cv2.morphologyEx(inside.astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    silhouette = path_of(cs, sx, ox, 0)

    smooth = cv2.bilateralFilter(img, 7, 40, 7)
    lab = cv2.cvtColor(smooth, cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    dist = ((lab[:, None, :] - centers[None, :, :]) ** 2).sum(-1)
    lab_img = dist.argmin(1).reshape(inside.shape).astype(np.int32)
    lab_img[~inside] = -1
    regions = []
    for k in range(len(centers)):
        m = (lab_img == k).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        if not m.any():
            continue
        c = cv2.cvtColor(np.uint8([[centers[k]]]), cv2.COLOR_LAB2BGR)[0, 0]
        fill = tone(tuple(int(v) for v in c[::-1]))
        cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        d = path_of(cs, sx, ox, 0)
        if d:
            regions.append({"fill": hexc(fill), "lum": sum(fill), "d": d})
    regions.sort(key=lambda r: r["lum"])       # darkest first, highlights on top

    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    edges = cv2.Canny(g, 60, 140)
    edges[cv2.erode(inside.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0] = 0
    cs, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    lines = []
    for c in cs:
        if cv2.arcLength(c, False) < LINE_MIN:
            continue
        c = cv2.approxPolyDP(c, EPS, False)
        lines.append(poly([(p[0][0] * sx + ox, p[0][1] * sx) for p in c], False))
    return {"silhouette": silhouette, "regions": [{"fill": r["fill"], "d": r["d"]} for r in regions],
            "lines": "".join(lines)}


def main(frames):
    """frames: [(name, colour.png, mask.png)]. The first frame fixes the
    palette (k-means centres) and the horizontal centre, so frames swap
    without the colours or the figure jumping."""
    loaded = []
    for name, cp, mp in frames:
        img, msk = cv2.imread(cp), cv2.imread(mp, cv2.IMREAD_GRAYSCALE)
        h = msk.shape[0]
        y0, y1 = int(CROP[0] * h), int(CROP[1] * h)
        loaded.append((name, img[y0:y1], msk[y0:y1]))
    name0, img0, msk0 = loaded[0]
    inside0 = msk0 < 128
    ys, xs = np.nonzero(inside0)
    sx = OUT_H / img0.shape[0]
    ox = -(xs.min() + xs.max()) / 2 * sx
    smooth = cv2.bilateralFilter(img0, 7, 40, 7)
    lab = cv2.cvtColor(smooth, cv2.COLOR_BGR2LAB)[inside0].astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5)
    _, _, centers = cv2.kmeans(lab, K, None, crit, 4, cv2.KMEANS_PP_CENTERS)
    out = {"height": OUT_H, "frames": {}}
    for name, img, msk in loaded:
        out["frames"][name] = trace(img, msk, sx, ox, centers)
    path = os.path.join(ROOT, "assets", "nyx-trace.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"wrote assets/nyx-trace.json: {os.path.getsize(path) // 1024} KB, {len(loaded)} frames")


if __name__ == "__main__":
    # python scripts/trace_nyx.py "name|colour.png|mask.png" ["name|colour.png|mask.png" ...]
    main([tuple(a.split("|")) for a in sys.argv[1:]])
