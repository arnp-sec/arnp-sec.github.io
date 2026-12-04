#!/usr/bin/env python3
"""Animated teal flame-bar divider for the retro skin (pure Python + ImageMagick).

Usage: tools/retro/make-flame-divider.py <out.gif> <workdir>

Scrolling fractal value noise, shaped by a height falloff and quantised to the
site palette. Noise is periodic in x (the tile width, so CSS repeat-x is
seamless) and scrolls exactly one period over the loop (so the animation loops
without a jump). Transparent background; flames rise from a white-hot base.
"""
import math
import os
import random
import subprocess
import sys

W, H = 96, 24          # tile size (px); hr.retro-hr height must match H
FRAMES = 20            # loop length
DELAY = 6              # 1/100 s per frame  -> 1.2 s loop
PERIOD_Y = 48          # noise period along the scroll axis
SEED = 1337

# (threshold, RGB). Below the first threshold = transparent.
PALETTE = [
    (0.22, (0x06, 0x30, 0x2D)),  # smoke edge
    (0.34, (0x0E, 0x8F, 0x84)),  # --accent-dim
    (0.50, (0x19, 0xD9, 0xC7)),  # --accent
    (0.68, (0x27, 0xFF, 0xF0)),  # --accent-hot
    (0.90, (0xC8, 0xFF, 0xF9)),  # white-hot core
]

rng = random.Random(SEED)


def lattice(cx, cy):
    return [[rng.random() for _ in range(cx)] for _ in range(cy)]


# octaves: (cells across W, cells along PERIOD_Y, weight). Many more cells
# across than along -> tall, narrow features (tongues, not waves).
OCTAVES = [(12, 2, 0.55), (24, 4, 0.28), (48, 8, 0.17)]
GRIDS = [lattice(cx, cy) for cx, cy, _ in OCTAVES]
# separate noise for a sideways wobble (domain warp)
WARP_OCT = [(6, 2, 0.7), (12, 4, 0.3)]
WARP_GRIDS = [lattice(cx, cy) for cx, cy, _ in WARP_OCT]


def smooth(t):
    return t * t * (3 - 2 * t)


def value_noise(grid, cx, cy, x, y):
    gx = (x / W) * cx
    gy = (y / PERIOD_Y) * cy
    x0, y0 = math.floor(gx), math.floor(gy)
    tx, ty = smooth(gx - x0), smooth(gy - y0)
    x0 %= cx; y0 %= cy
    x1, y1 = (x0 + 1) % cx, (y0 + 1) % cy
    a = grid[y0][x0] + (grid[y0][x1] - grid[y0][x0]) * tx
    b = grid[y1][x0] + (grid[y1][x1] - grid[y1][x0]) * tx
    return a + (b - a) * ty


def fbm(x, y, grids=GRIDS, octaves=OCTAVES):
    return sum(w * value_noise(g, cx, cy, x, y)
               for g, (cx, cy, w) in zip(grids, octaves))


def colour(v):
    out = None
    for thr, rgb in PALETTE:
        if v >= thr:
            out = rgb
    return out


def main():
    out_gif, work = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    frames = []
    for f in range(FRAMES):
        scroll = PERIOD_Y * f / FRAMES          # exactly one period per loop
        px = bytearray()
        for y in range(H):
            h = (H - 1 - y) / (H - 1)           # 0 at the base, 1 at the top
            for x in range(W):
                wob = (fbm(x, y + scroll, WARP_GRIDS, WARP_OCT) - 0.5) * 6
                n = fbm((x + wob) % W, y + scroll)
                v = (n - 0.5) * 2.2 + 1.05 - 1.55 * h ** 0.9
                rgb = colour(v)
                px += bytes((*rgb, 255)) if rgb else b"\0\0\0\0"
        path = os.path.join(work, f"flame_{f:02d}.pam")
        with open(path, "wb") as fh:
            fh.write(f"P7\nWIDTH {W}\nHEIGHT {H}\nDEPTH 4\nMAXVAL 255\n"
                     f"TUPLTYPE RGB_ALPHA\nENDHDR\n".encode())
            fh.write(px)
        frames.append(path)

    subprocess.run(["magick", "-dispose", "Background", "-delay", str(DELAY),
                    *frames, "-loop", "0", "-layers", "optimize", out_gif],
                   check=True)


if __name__ == "__main__":
    main()
