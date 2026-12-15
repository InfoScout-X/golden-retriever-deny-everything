#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

Writes a deterministic 1024x1024 PNG to /output/entry.png (or argv[1]).
Pure standard library (supersampled rasteriser + hand-rolled PNG
encoder): no Pillow, no fonts, no network, no input. Two runs write
byte-identical output.

The gag: a golden retriever sits bolt upright and proud in the middle
of a sofa cushion that has exploded, white stuffing everywhere, wearing
the flat, sideways-looking calm of a dog who is certain nothing
happened. One piece of fluff is stuck to its nose.
"""

import math
import os
import struct
import sys
import zlib

S = 1024
SS = 2
W = S * SS


def mix(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    def __init__(self):
        self.px = bytearray(W * W * 3)
        self._tables = {}

    def span(self, x0, x1, y, color, alpha=255):
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W - 1, x1)
        if x1 < x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0 + 1
        if alpha >= 255:
            self.px[base:base + n * 3] = bytes(color) * n
            return
        key = (color, alpha)
        tables = self._tables.get(key)
        if tables is None:
            a = alpha / 255.0
            tables = tuple(bytes(int(v * (1 - a) + c * a)
                                 for v in range(256)) for c in color)
            self._tables[key] = tables
        px = self.px
        end = base + n * 3
        for ch in range(3):
            px[base + ch:end:3] = bytes(px[base + ch:end:3]).translate(
                tables[ch])

    def rect(self, x0, y0, x1, y1, color, alpha=255):
        for y in range(int(y0 * SS), int(y1 * SS)):
            self.span(int(x0 * SS), int(x1 * SS) - 1, y, color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=255):
        for dy in range(-int(ry * SS), int(ry * SS) + 1):
            t = dy / (ry * SS)
            if abs(t) > 1:
                continue
            half = rx * SS * math.sqrt(1 - t * t)
            self.span(int(cx * SS - half), int(cx * SS + half),
                      int(cy * SS) + dy, color, alpha)

    def circle(self, cx, cy, r, color, alpha=255):
        self.ellipse(cx, cy, r, r, color, alpha)

    def ring(self, cx, cy, rx, ry, width, color, alpha=255,
             a0=0.0, a1=360.0):
        steps = max(24, int(abs(a1 - a0) * 2))
        for i in range(steps + 1):
            ang = math.radians(a0 + (a1 - a0) * i / steps)
            self.circle(cx + rx * math.cos(ang), cy + ry * math.sin(ang),
                        width / 2, color, alpha)

    def polygon(self, pts, color, alpha=255):
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys) * SS), int(max(ys) * SS) + 1):
            y = yy / SS
            nodes = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self.span(int(nodes[i] * SS), int(nodes[i + 1] * SS),
                          yy, color, alpha)

    def line(self, x0, y0, x1, y1, width, color, alpha=255):
        dist = math.hypot(x1 - x0, y1 - y0)
        steps = max(2, int(dist / max(1.5, width / 3)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t,
                        width / 2, color, alpha)

    def rrect(self, x0, y0, x1, y1, r, color, alpha=255):
        self.rect(x0 + r, y0, x1 - r, y1, color, alpha)
        self.rect(x0, y0 + r, x1, y1 - r, color, alpha)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                        (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color, alpha)

    def blob(self, cx, cy, rx, ry, color, alpha=255, wobble=0.0, phase=0.0):
        pts = []
        for i in range(72):
            ang = 2 * math.pi * i / 72
            rmod = 1 + wobble * math.sin(3 * ang + phase)
            pts.append((cx + rx * math.cos(ang) * rmod,
                        cy + ry * math.sin(ang) * rmod))
        self.polygon(pts, color, alpha)
        return pts

    def save(self, path):
        raw = bytearray()
        px = self.px
        for y in range(S):
            raw.append(0)
            row0 = (2 * y) * W * 3
            row1 = (2 * y + 1) * W * 3
            for x in range(S):
                i0 = row0 + 6 * x
                i1 = row1 + 6 * x
                for ch in range(3):
                    raw.append((px[i0 + ch] + px[i0 + ch + 3] +
                                px[i1 + ch] + px[i1 + ch + 3]) // 4)

        def chunk(tag, data):
            return (struct.pack(">I", len(data)) + tag + data +
                    struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

        png = (b"\x89PNG\r\n\x1a\n" +
               chunk(b"IHDR", struct.pack(">IIBBBBB", S, S, 8, 2, 0, 0, 0)) +
               chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
               chunk(b"IEND", b""))
        with open(path, "wb") as fh:
            fh.write(png)


INK = (66, 42, 30)
WALL_T = (168, 205, 198)
WALL_B = (118, 170, 162)
FLOOR = (176, 122, 78)
FLOOR_D = (146, 96, 58)
RUG = (196, 84, 70)
RUG_D = (164, 62, 52)
SOFA = (88, 116, 168)
SOFA_D = (62, 86, 132)
SOFA_L = (122, 150, 196)
SOFA_IN = (52, 70, 108)
FLUFF = (255, 253, 248)
FLUFF_S = (222, 226, 234)
GOLD = (232, 172, 84)
GOLD_D = (196, 132, 54)
GOLD_L = (248, 204, 128)
CREAM = (252, 236, 198)
NOSE = (52, 38, 36)
RED = (200, 62, 58)
PINK = (240, 150, 140)


def puff(cv, cx, cy, r, alpha=255):
    """One clump of cushion stuffing: shaded overlapping lobes."""
    cv.circle(cx, cy + r * 0.18, r * 0.92, FLUFF_S, alpha)
    cv.circle(cx - r * 0.45, cy + r * 0.1, r * 0.62, FLUFF, alpha)
    cv.circle(cx + r * 0.45, cy + r * 0.08, r * 0.66, FLUFF, alpha)
    cv.circle(cx, cy - r * 0.28, r * 0.72, FLUFF, alpha)
    cv.circle(cx - r * 0.18, cy - r * 0.42, r * 0.34, (255, 255, 255), alpha)


def scatter(cv, cx, cy, rx, ry, count, seed, rmin=6, rmax=20):
    state = seed
    for _ in range(count):
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        a = (state % 6283) / 1000.0
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        rr = math.sqrt((state % 1000) / 1000.0)
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        r = rmin + (state % 1000) / 1000.0 * (rmax - rmin)
        puff(cv, cx + rx * rr * math.cos(a), cy + ry * rr * math.sin(a), r)


def draw():
    cv = Canvas()

    # --- room: teal wall, picture frames, floor, rug
    for y in range(S):
        cv.rect(0, y, S, y + 1, mix(WALL_T, WALL_B, y / S))
    # crooked picture frames (the blast reached the wall)
    for (x, y, w, h, tilt, col) in ((92, 96, 150, 190, -7, (244, 214, 150)),
                                    (790, 82, 150, 190, 6, (250, 228, 190))):
        cx, cy = x + w / 2, y + h / 2
        for shrink, c in ((0, INK), (10, col)):
            pts = []
            for px, py in ((x + shrink, y + shrink), (x + w - shrink, y + shrink),
                           (x + w - shrink, y + h - shrink),
                           (x + shrink, y + h - shrink)):
                a = math.radians(tilt)
                pts.append((cx + (px - cx) * math.cos(a) - (py - cy) * math.sin(a),
                            cy + (px - cx) * math.sin(a) + (py - cy) * math.cos(a)))
            cv.polygon(pts, c)
    cv.circle(167, 160, 34, GOLD)          # portrait of a very good boy
    cv.ellipse(140, 176, 15, 30, GOLD_D)
    cv.ellipse(194, 176, 15, 30, GOLD_D)
    cv.ellipse(167, 182, 20, 14, CREAM)
    cv.circle(155, 156, 5, INK)
    cv.circle(179, 156, 5, INK)
    cv.ellipse(167, 176, 8, 6, NOSE)
    cv.line(820, 230, 900, 150, 12, SOFA)  # abstract art, also crooked
    cv.circle(852, 168, 26, RED)
    cv.circle(896, 216, 17, GOLD)
    cv.rect(0, 800, S, S, FLOOR)
    cv.rect(0, 800, S, 812, FLOOR_D)
    for x in range(30, S, 170):
        cv.line(x, 812, x - 70, S, 5, FLOOR_D, 130)
    cv.ellipse(512, 934, 470, 86, INK)
    cv.ellipse(512, 930, 462, 80, RUG)
    cv.ellipse(512, 930, 392, 62, RUG_D)
    cv.ellipse(512, 930, 330, 48, RUG)

    # --- sofa shell: back, arms, base, legs
    cv.ellipse(512, 856, 440, 46, (90, 58, 40), 110)
    cv.rrect(96, 330, 928, 700, 56, INK)
    cv.rrect(106, 340, 918, 692, 50, SOFA_D)
    # back cushions (middle one sagging behind the dog)
    for x0, x1, sag in ((140, 392, 0), (402, 622, 26), (632, 884, 0)):
        cv.rrect(x0, 356 + sag, x1, 610 + sag, 42, INK)
        cv.rrect(x0 + 9, 365 + sag, x1 - 9, 602 + sag, 36, SOFA)
        cv.rrect(x0 + 26, 382 + sag, x1 - 26, 470 + sag, 28, SOFA_L, 120)
        for bx in (x0 + 62, (x0 + x1) // 2, x1 - 62):
            cv.circle(bx, 540 + sag, 8, SOFA_D)
    # seat cushions left/right intact-ish, centre one is the crime scene
    cv.rrect(150, 596, 398, 716, 34, INK)
    cv.rrect(159, 605, 389, 708, 28, SOFA_L)
    cv.rrect(626, 596, 874, 716, 34, INK)
    cv.rrect(635, 605, 865, 708, 28, SOFA_L)
    puff(cv, 300, 612, 30)   # a little stuffing already escaping sideways
    puff(cv, 742, 606, 26)
    # exploded centre cushion: dark cavity, torn fabric flaps, burst seam
    cv.rrect(398, 596, 626, 724, 34, INK)
    cv.rrect(407, 605, 617, 716, 28, SOFA_IN)
    for pts in (
            [(404, 700), (452, 612), (492, 668), (462, 716), (420, 722)],
            [(620, 700), (576, 610), (534, 666), (562, 716), (604, 722)],
            [(470, 716), (512, 650), (556, 716), (512, 730)]):
        cv.polygon([(x, y + 6) for x, y in pts], INK)
        cv.polygon(pts, SOFA_L)
    for x in range(430, 610, 26):  # popped stitching along the burst seam
        cv.line(x, 700, x + 13, 688, 5, CREAM)
    # arms over everything at the sides
    for x0, x1 in ((70, 196), (828, 954)):
        cv.rrect(x0, 470, x1, 790, 48, INK)
        cv.rrect(x0 + 10, 480, x1 - 10, 782, 42, SOFA)
        cv.ellipse((x0 + x1) / 2, 512, (x1 - x0) / 2 - 14, 40, SOFA_L)
    cv.rrect(120, 700, 904, 806, 30, INK)
    cv.rrect(130, 708, 894, 798, 24, SOFA_D)
    for x in (170, 820):
        cv.polygon([(x, 800), (x + 44, 800), (x + 36, 856), (x + 8, 856)], INK)

    # fluff mound the dog is planted in (behind the dog)
    for cx, cy, r in ((392, 660, 74), (512, 628, 96), (634, 660, 74),
                      (448, 600, 62), (580, 600, 62)):
        puff(cv, cx, cy, r)
    # torn fabric flaps and exposed springs either side of the dog:
    # the cushion did not just deflate, it burst
    for pts in ([(352, 690), (318, 560), (386, 612), (404, 520), (430, 640), (420, 700)],
                [(672, 690), (706, 560), (638, 612), (620, 520), (594, 640), (604, 700)]):
        cv.polygon([(x, y + 7) for x, y in pts], INK)
        cv.polygon(pts, SOFA_L)
        cv.polygon([pts[1], pts[2], pts[3]], SOFA)
    for sx in (336, 688):
        pts = [(sx + (14 if i % 2 else -14), 640 - i * 22) for i in range(5)]
        for a, b in zip(pts, pts[1:]):
            cv.line(a[0], a[1], b[0], b[1], 7, (150, 158, 168))
    # airborne fluff, still settling
    for cx, cy, r in ((238, 300, 30), (330, 208, 22), (716, 238, 28),
                      (806, 348, 24), (176, 470, 26), (862, 520, 22),
                      (428, 132, 18), (624, 120, 20), (282, 560, 20),
                      (756, 560, 20)):
        puff(cv, cx, cy, r)
    scatter(cv, 512, 420, 430, 300, 26, 4242, 7, 16)

    # ================= the dog, sitting proudly =================
    # tail: a big feathered plume curled round the right side
    cv.blob(706, 694, 96, 52, INK, wobble=0.10, phase=0.6)
    cv.blob(704, 690, 88, 45, GOLD, wobble=0.10, phase=0.6)
    cv.blob(736, 676, 62, 34, GOLD_L, wobble=0.10, phase=1.4)
    cv.blob(766, 662, 38, 24, CREAM, wobble=0.10, phase=2.2)
    # haunches spread in the fluff
    cv.ellipse(414, 690, 86, 92, INK)
    cv.ellipse(610, 690, 86, 92, INK)
    cv.ellipse(416, 686, 76, 82, GOLD)
    cv.ellipse(608, 686, 76, 82, GOLD)
    cv.ellipse(392, 742, 62, 30, INK)   # hind paws poking out
    cv.ellipse(632, 742, 62, 30, INK)
    cv.ellipse(392, 738, 54, 24, GOLD_L)
    cv.ellipse(632, 738, 54, 24, GOLD_L)
    for px in (366, 392, 418, 606, 632, 658):
        cv.line(px, 726, px, 746, 5, GOLD_D)
    # upright torso and cream chest
    cv.ellipse(512, 606, 132, 158, INK)
    cv.ellipse(512, 600, 122, 148, GOLD)
    cv.blob(512, 618, 76, 118, CREAM, wobble=0.05, phase=1.2)
    cv.blob(512, 560, 58, 76, (255, 246, 222), wobble=0.05, phase=0.4)
    # front legs ramrod straight, paws together: a dog at attention
    for lx in (452, 572):
        cv.rrect(lx - 30, 596, lx + 30, 756, 26, INK)
        cv.rrect(lx - 22, 604, lx + 22, 748, 20, GOLD)
        cv.ellipse(lx, 754, 40, 22, INK)
        cv.ellipse(lx, 750, 34, 17, GOLD_L)
        for dx in (-14, 0, 14):
            cv.line(lx + dx, 740, lx + dx, 758, 5, GOLD_D)
    # red collar with a tag (an owned dog, an innocent dog)
    cv.ring(512, 452, 104, 62, 30, INK, a0=18, a1=162)
    cv.ring(512, 452, 104, 62, 21, RED, a0=18, a1=162)
    cv.circle(512, 522, 17, INK)
    cv.circle(512, 522, 13, (244, 196, 84))
    cv.circle(512, 522, 5, (214, 160, 52))

    # head: big, golden, unshakeable
    cv.ellipse(512, 338, 148, 132, INK)
    cv.ellipse(512, 332, 138, 122, GOLD)
    cv.ellipse(462, 268, 78, 46, GOLD_L, 150)
    # floppy ears, darker gold, one with fluff stuck to it
    for ex, lean in ((386, -1), (638, 1)):
        cv.blob(ex, 368, 56, 112, INK, wobble=0.07, phase=lean)
        cv.blob(ex, 364, 47, 102, GOLD_D, wobble=0.07, phase=lean)
        cv.blob(ex + lean * 6, 384, 30, 74, (214, 154, 72), wobble=0.07)
    puff(cv, 652, 300, 24)
    # forehead tuft, still ruffled from the explosion it denies
    for tx, ty, r in ((478, 222, 26), (516, 208, 30), (552, 224, 24)):
        cv.circle(tx, ty, r, GOLD)
    puff(cv, 452, 238, 20)
    # muzzle: cream, broad, nose up
    cv.ellipse(512, 402, 88, 64, INK)
    cv.ellipse(512, 398, 80, 56, CREAM)
    cv.ellipse(512, 368, 42, 30, NOSE)
    cv.ellipse(498, 358, 15, 9, (120, 104, 100))
    cv.line(512, 394, 512, 420, 7, INK)
    # the mouth: one flat line, the tiniest smirk at the corner
    cv.line(462, 428, 556, 424, 8, INK)
    cv.line(556, 424, 574, 414, 8, INK)
    cv.ellipse(430, 420, 24, 14, PINK, 130)
    cv.ellipse(596, 420, 24, 14, PINK, 130)
    # eyes: half-lidded, looking hard to the side at nothing at all
    for ex in (450, 574):
        cv.ellipse(ex, 322, 30, 26, (255, 252, 244))
        cv.circle(ex + 15, 326, 13, INK)          # pupils averted
        cv.circle(ex + 19, 321, 4, (255, 255, 255))
        cv.polygon([(ex - 32, 292), (ex + 32, 292), (ex + 32, 314),
                    (ex - 32, 318)], GOLD)         # heavy lids
        cv.line(ex - 31, 316, ex + 31, 312, 7, INK)
    # brows: one raised in innocence, one flat in defiance
    cv.ring(450, 292, 34, 20, 9, GOLD_D, a0=200, a1=330)
    cv.line(542, 282, 608, 288, 10, GOLD_D)
    # evidence: one piece of fluff stuck right on the nose
    puff(cv, 548, 350, 19)

    # fluff in front of the dog, burying the paws a little
    for cx, cy, r in ((372, 742, 52), (512, 768, 66), (656, 742, 52),
                      (446, 782, 44), (586, 782, 44)):
        puff(cv, cx, cy, r)
    # drifts on the rug and floor, a trail of the crime
    for cx, cy, r in ((196, 884, 56), (330, 922, 64), (512, 946, 72),
                      (700, 922, 64), (838, 884, 56), (120, 806, 40),
                      (910, 806, 40), (256, 966, 48), (768, 966, 48)):
        puff(cv, cx, cy, r)
    scatter(cv, 512, 912, 470, 92, 34, 777, 8, 20)
    scatter(cv, 512, 700, 430, 190, 20, 31337, 7, 15)
    # one whole cushion on the floor, also innocent
    cv.polygon([(820, 880), (958, 852), (984, 928), (846, 958)], INK)
    cv.polygon([(830, 882), (954, 856), (976, 924), (852, 950)], SOFA_L)
    cv.line(852, 896, 952, 872, 6, SOFA_D)
    puff(cv, 900, 874, 26)
    # a chewed tennis ball, unrelated, surely
    cv.circle(138, 918, 34, INK)
    cv.circle(138, 918, 29, (168, 204, 84))
    cv.ring(138, 918, 29, 29, 6, (240, 246, 220), a0=110, a1=250)
    cv.ring(138, 918, 29, 29, 6, (240, 246, 220), a0=290, a1=70)

    return cv


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")
    folder = os.path.dirname(out)
    if folder:
        os.makedirs(folder, exist_ok=True)
    draw().save(out)


if __name__ == "__main__":
    main()
