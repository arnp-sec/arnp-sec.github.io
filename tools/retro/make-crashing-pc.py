#!/usr/bin/env python3
"""Animated 32x32 "crashing mini PC" sprite (pure Python + ImageMagick).

Usage: tools/retro/make-crashing-pc.py <out.gif> <workdir>

Original XP-icon-style pixel art: a beige CRT with a face that idles, blinks,
looks around, gets an error dialog, sweats and shakes, blue-screens, then
reboots with a progress bar. Transparent background. Each frame is drawn on a
32x32 grid; edit the scene functions / SEQUENCE below to change the story.
"""
import os
import subprocess
import sys

N = 32
C = {  # palette
    'K':  (0x10, 0x14, 0x14),  # outline
    'B':  (0xD9, 0xD2, 0xBB),  # beige body
    'BH': (0xF2, 0xEC, 0xD9),  # body highlight
    'BS': (0x9C, 0x95, 0x80),  # body shadow
    'BD': (0x6F, 0x6A, 0x5A),  # vents / dark detail
    'S0': (0x05, 0x22, 0x20),  # screen (idle)
    'F':  (0x19, 0xD9, 0xC7),  # face (--accent)
    'FH': (0x27, 0xFF, 0xF0),  # face highlight (--accent-hot)
    'SW': (0x8F, 0xDD, 0xFF),  # sweat drop
    'BL': (0x12, 0x38, 0xB0),  # blue screen
    'W':  (0xF4, 0xF4, 0xF4),  # white
    'TX': (0x9F, 0xB3, 0xFF),  # BSOD text
    'TB': (0x24, 0x59, 0xD6),  # dialog title bar
    'DB': (0xEC, 0xE9, 0xD8),  # dialog body
    'DG': (0x8C, 0x8A, 0x80),  # dialog grey text
    'RX': (0xD8, 0x31, 0x2A),  # red error icon
    'BK': (0x00, 0x00, 0x00),  # black screen
    'PG': (0x7A, 0x7A, 0x7A),  # progress trough
    'LG': (0x3C, 0xFF, 0x6A),  # LED green
    'LA': (0xFF, 0xB0, 0x00),  # LED amber
    'LO': (0x3A, 0x3A, 0x3A),  # LED off
}

SX, SY, SW_, SH_ = 7, 6, 18, 13   # screen interior origin + size


class Canvas:
    def __init__(self, dx=0):
        self.g = [[None] * N for _ in range(N)]
        self.dx = dx

    def px(self, x, y, c):
        x += self.dx
        if 0 <= x < N and 0 <= y < N:
            self.g[y][x] = C[c]

    def rect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.px(x, y, c)

    # screen-relative helpers
    def spx(self, x, y, c):
        if 0 <= x < SW_ and 0 <= y < SH_:
            self.px(SX + x, SY + y, c)

    def srect(self, x0, y0, x1, y1, c):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.spx(x, y, c)

    def pam(self):
        out = bytearray()
        for row in self.g:
            for p in row:
                out += bytes((*p, 255)) if p else b"\0\0\0\0"
        return out


def monitor(cv, led):
    # body
    cv.rect(3, 2, 28, 23, 'K')
    cv.rect(4, 3, 27, 22, 'B')
    cv.rect(4, 3, 26, 3, 'BH')
    cv.rect(4, 3, 4, 21, 'BH')
    cv.rect(27, 4, 27, 22, 'BS')
    cv.rect(5, 22, 27, 22, 'BS')
    # screen bezel
    cv.rect(6, 5, 25, 19, 'K')
    # vents + LED
    for x in (7, 9, 11):
        cv.px(x, 21, 'BD')
    cv.rect(23, 21, 24, 21, led)
    # neck + base
    cv.rect(13, 23, 18, 25, 'K')
    cv.rect(14, 24, 17, 25, 'BS')
    cv.rect(8, 26, 23, 29, 'K')
    cv.rect(9, 27, 22, 28, 'B')
    cv.rect(9, 27, 21, 27, 'BH')


# ---- screen scenes ---------------------------------------------------------
def idle_bg(cv):
    cv.srect(0, 0, SW_ - 1, SH_ - 1, 'S0')


def eyes(cv, mode='open', look=0):
    if mode == 'open':
        for ex in (4, 12):
            cv.srect(ex + look, 3, ex + look + 1, 4, 'F')
            cv.spx(ex + look, 3, 'FH')
    else:  # blink
        for ex in (4, 12):
            cv.srect(ex, 4, ex + 1, 4, 'F')


def smile(cv):
    cv.spx(3, 8, 'F'); cv.spx(14, 8, 'F')
    cv.srect(4, 9, 13, 9, 'F')


def worried(cv):
    # brows, inner ends raised
    for x, y in ((3, 2), (4, 1), (5, 1), (12, 1), (13, 1), (14, 2)):
        cv.spx(x, y, 'F')
    # wobbly mouth
    for i, x in enumerate(range(4, 14)):
        cv.spx(x, 9 if (i // 2) % 2 else 10, 'F')


def sweat(cv, y):
    cv.spx(16, y, 'SW')
    cv.spx(16, y + 1, 'SW')
    cv.spx(15, y + 1, 'SW')


def scene_happy(cv, mode='open', look=0):
    idle_bg(cv); eyes(cv, mode, look); smile(cv)


def scene_error(cv):
    idle_bg(cv); eyes(cv, 'open'); smile(cv)
    # XP-style dialog
    cv.srect(2, 2, 15, 11, 'K')
    cv.srect(3, 3, 14, 4, 'TB')
    cv.spx(13, 3, 'RX'); cv.spx(13, 4, 'RX')
    cv.srect(3, 5, 14, 10, 'DB')
    # red X icon
    cv.srect(4, 6, 7, 9, 'RX')
    for i in range(4):
        cv.spx(4 + i, 6 + i, 'W'); cv.spx(7 - i, 6 + i, 'W')
    # "text" + OK button
    cv.srect(9, 6, 13, 6, 'DG')
    cv.srect(9, 8, 12, 8, 'DG')
    cv.srect(10, 10, 13, 10, 'DG')


def scene_worried(cv, drop=None):
    idle_bg(cv); eyes(cv, 'open'); worried(cv)
    if drop is not None:
        sweat(cv, drop)


def scene_bsod(cv):
    cv.srect(0, 0, SW_ - 1, SH_ - 1, 'BL')
    # ":("
    cv.srect(3, 2, 4, 3, 'W'); cv.srect(3, 6, 4, 7, 'W')
    for x, y in ((9, 1), (8, 2), (7, 3), (7, 4), (7, 5), (7, 6), (8, 7), (9, 8)):
        cv.spx(x, y, 'W'); cv.spx(x + 1, y, 'W')
    # "text"
    for y, pat in ((10, '1110110111011'), (12, '1101110110')):
        for i, ch in enumerate(pat):
            if ch == '1':
                cv.spx(2 + i, y, 'TX')


def scene_black(cv):
    cv.srect(0, 0, SW_ - 1, SH_ - 1, 'BK')


def scene_boot(cv, p):
    scene_black(cv)
    # teal "logo" box
    cv.srect(7, 2, 10, 5, 'F'); cv.srect(7, 2, 9, 2, 'FH')
    # trough + three marching blocks
    cv.srect(3, 8, 14, 10, 'PG')
    cv.srect(4, 9, 13, 9, 'BK')
    for b in range(3):
        x = 4 + p + b * 3
        for xx in (x, x + 1):
            if 4 <= xx <= 13:
                cv.spx(xx, 9, 'F')


# (scene, args, led, shake dx, delay in 1/100 s)
SEQUENCE = [
    (scene_happy, (), 'LG', 0, 90),
    (scene_happy, ('blink',), 'LG', 0, 10),
    (scene_happy, (), 'LG', 0, 60),
    (scene_happy, ('open', -1), 'LG', 0, 35),
    (scene_happy, ('open', 1), 'LG', 0, 35),
    (scene_happy, (), 'LG', 0, 25),
    (scene_error, (), 'LG', 0, 70),
    (scene_worried, (0,), 'LG', 0, 22),
    (scene_worried, (3,), 'LG', 0, 22),
    (scene_worried, (6,), 'LG', -1, 6),
    (scene_worried, (7,), 'LG', 1, 6),
    (scene_worried, (8,), 'LG', -1, 6),
    (scene_worried, (9,), 'LG', 1, 6),
    (scene_worried, (10,), 'LG', 0, 12),
    (scene_bsod, (), 'LO', 0, 140),
    (scene_black, (), 'LA', 0, 35),
] + [(scene_boot, (p,), 'LA', 0, 11) for p in range(-6, 11, 2)] + [
    (scene_black, (), 'LA', 0, 20),
    (scene_happy, ('blink',), 'LG', 0, 15),
]


def main():
    out_gif, work = sys.argv[1], sys.argv[2]
    os.makedirs(work, exist_ok=True)
    args = []
    for i, (scene, sargs, led, dx, delay) in enumerate(SEQUENCE):
        cv = Canvas(dx)
        monitor(cv, led)
        scene(cv, *sargs)
        path = os.path.join(work, f"pc_{i:02d}.pam")
        with open(path, "wb") as fh:
            fh.write(f"P7\nWIDTH {N}\nHEIGHT {N}\nDEPTH 4\nMAXVAL 255\n"
                     f"TUPLTYPE RGB_ALPHA\nENDHDR\n".encode())
            fh.write(cv.pam())
        args += ["-delay", str(delay), path]
    subprocess.run(["magick", "-dispose", "Background", *args,
                    "-loop", "0", "-layers", "optimize", out_gif], check=True)


if __name__ == "__main__":
    main()
