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
    python scripts/trace_nyx.py color.png mask.png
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
EPS = 0.9                  # path simplification, in source pixels
MIN_AREA = 14              # drop specks smaller than this, in source pixels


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


def path_of(contours, sx, ox, oy):
    d = []
    for c in contours:
        if cv2.contourArea(c) < MIN_AREA:
            continue
        c = cv2.approxPolyDP(c, EPS, True)
        if len(c) < 3:
            continue
        pts = [(p[0][0] * sx + ox, p[0][1] * sx + oy) for p in c]
        d.append("M" + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + "Z")
    return "".join(d)


def main(color_png, mask_png):
    img = cv2.imread(color_png)
    msk = cv2.imread(mask_png, cv2.IMREAD_GRAYSCALE)
    h, w = msk.shape
    y0, y1 = int(CROP[0] * h), int(CROP[1] * h)
    img, msk = img[y0:y1], msk[y0:y1]
    inside = msk < 128
    ys, xs = np.nonzero(inside)
    sx = OUT_H / (y1 - y0)
    cx = (xs.min() + xs.max()) / 2
    ox, oy = -cx * sx, 0.0                     # figure centred on x = 0; the card places it

    # silhouette, slightly smoothed so the outline reads as one clean line
    sil = cv2.morphologyEx(inside.astype(np.uint8) * 255, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    cs, _ = cv2.findContours(sil, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    silhouette = path_of(cs, sx, ox, oy)

    # colour regions
    smooth = cv2.bilateralFilter(img, 7, 40, 7)
    px = smooth[inside].reshape(-1, 3).astype(np.float32)
    lab = cv2.cvtColor(px.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_BGR2LAB).reshape(-1, 3).astype(np.float32)
    crit = (cv2.TERM_CRITERIA_EPS + cv2.TERM_CRITERIA_MAX_ITER, 40, 0.5)
    _, labels, _ = cv2.kmeans(lab, K, None, crit, 4, cv2.KMEANS_PP_CENTERS)
    lab_img = np.full(inside.shape, -1, np.int32)
    lab_img[inside] = labels.ravel()
    regions = []
    for k in range(K):
        m = (lab_img == k).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((2, 2), np.uint8))
        if not m.any():
            continue
        mean_bgr = smooth[lab_img == k].mean(axis=0)
        fill = tone(tuple(int(v) for v in mean_bgr[::-1]))
        cs, _ = cv2.findContours(m, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
        d = path_of(cs, sx, ox, oy)
        if d:
            regions.append({"fill": hexc(fill), "lum": sum(fill), "d": d})
    regions.sort(key=lambda r: r["lum"])       # darkest first, highlights on top

    # engraved detail: strong luminance edges inside the figure (hair strands, seams)
    g = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (3, 3), 0)
    edges = cv2.Canny(g, 60, 140)
    edges[cv2.erode(inside.astype(np.uint8), np.ones((5, 5), np.uint8)) == 0] = 0
    cs, _ = cv2.findContours(edges, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    lines = []
    for c in cs:
        if cv2.arcLength(c, False) < 26:
            continue
        c = cv2.approxPolyDP(c, EPS, False)
        lines.append("M" + " ".join(f"{p[0][0] * sx + ox:.1f},{p[0][1] * sx + oy:.1f}" for p in c))

    out = {"width": round((xs.max() - xs.min()) * sx, 1), "height": OUT_H,
           "silhouette": silhouette, "regions": [{"fill": r["fill"], "d": r["d"]} for r in regions],
           "lines": "".join(lines)}
    path = os.path.join(ROOT, "assets", "nyx-trace.json")
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(out, f, separators=(",", ":"))
    print(f"wrote assets/nyx-trace.json: {os.path.getsize(path) // 1024} KB, "
          f"{len(regions)} regions, {len(lines)} lines")


if __name__ == "__main__":
    main(*sys.argv[1:3])
