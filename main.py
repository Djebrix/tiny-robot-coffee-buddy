#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — pure Python stdlib only.

Draws the cutest tiny robot buddy holding a cup of coffee as one complete
square picture and writes it to /output/entry.png (1024x1024, <= 1 MiB).

Every shape is drawn onto a pixel buffer with a 1px anti-aliased edge
(signed-distance coverage), so the picture holds up as a game icon at
small size. The output is fully deterministic: two runs produce
byte-identical PNGs (fixed zlib level, no timestamps, no randomness).
"""

import math
import os
import struct
import zlib

W = H = 1024
OUT = "/output/entry.png"


def clamp(v, lo=0.0, hi=1.0):
    return lo if v < lo else hi if v > hi else v


def lerp(a, b, t):
    return a + (b - a) * t


class Canvas:
    """RGB pixel buffer with alpha blending."""

    def __init__(self):
        self.px = bytearray(W * H * 3)

    def blend(self, x, y, col, a):
        if a <= 0.0:
            return
        if x < 0 or x >= W or y < 0 or y >= H:
            return
        if a > 1.0:
            a = 1.0
        i = (y * W + x) * 3
        ia = 1.0 - a
        px = self.px
        px[i] = int(px[i] * ia + col[0] * a + 0.5)
        px[i + 1] = int(px[i + 1] * ia + col[1] * a + 0.5)
        px[i + 2] = int(px[i + 2] * ia + col[2] * a + 0.5)

    def fill_gradient(self, top, bottom):
        """Vertical gradient, row by row."""
        for y in range(H):
            t = y / (H - 1)
            r = int(lerp(top[0], bottom[0], t) + 0.5)
            g = int(lerp(top[1], bottom[1], t) + 0.5)
            b = int(lerp(top[2], bottom[2], t) + 0.5)
            row = bytes((r, g, b)) * W
            self.px[y * W * 3:(y + 1) * W * 3] = row

    def radial_glow(self, cx, cy, radius, col, strength):
        """Soft warm glow, strongest at the centre."""
        x0 = max(0, int(cx - radius))
        x1 = min(W - 1, int(cx + radius))
        y0 = max(0, int(cy - radius))
        y1 = min(H - 1, int(cy + radius))
        for y in range(y0, y1 + 1):
            dy = (y - cy) / radius
            for x in range(x0, x1 + 1):
                dx = (x - cx) / radius
                d = dx * dx + dy * dy
                if d < 1.0:
                    a = strength * (1.0 - d) * (1.0 - d)
                    self.blend(x, y, col, a)


# ---------------------------------------------------------------- shapes

def _sd_rrect(x, y, cx, cy, hx, hy, r):
    qx = abs(x - cx) - (hx - r)
    qy = abs(y - cy) - (hy - r)
    ax = qx if qx > 0.0 else 0.0
    ay = qy if qy > 0.0 else 0.0
    return math.hypot(ax, ay) + min(max(qx, qy), 0.0) - r


def rrect(c, x0, y0, x1, y1, r, col, border=0, bcol=None):
    """Rounded rectangle; optional outline drawn first, slightly larger."""
    if border and bcol is not None:
        _rrect_fill(c, x0 - border, y0 - border, x1 + border, y1 + border,
                    r + border, bcol)
    _rrect_fill(c, x0, y0, x1, y1, r, col)


def _rrect_fill(c, x0, y0, x1, y1, r, col):
    cx = (x0 + x1) / 2.0
    cy = (y0 + y1) / 2.0
    hx = (x1 - x0) / 2.0
    hy = (y1 - y0) / 2.0
    xa = max(0, int(x0) - 1)
    xb = min(W - 1, int(x1) + 1)
    ya = max(0, int(y0) - 1)
    yb = min(H - 1, int(y1) + 1)
    for y in range(ya, yb + 1):
        for x in range(xa, xb + 1):
            a = clamp(0.5 - _sd_rrect(x + 0.5, y + 0.5, cx, cy, hx, hy, r))
            if a > 0.0:
                c.blend(x, y, col, a)


def circle(c, cx, cy, r, col, border=0, bcol=None, alpha=1.0):
    if border and bcol is not None:
        _circle_fill(c, cx, cy, r + border, bcol, alpha)
    _circle_fill(c, cx, cy, r, col, alpha)


def _circle_fill(c, cx, cy, r, col, alpha=1.0):
    xa = max(0, int(cx - r) - 1)
    xb = min(W - 1, int(cx + r) + 1)
    ya = max(0, int(cy - r) - 1)
    yb = min(H - 1, int(cy + r) + 1)
    for y in range(ya, yb + 1):
        for x in range(xa, xb + 1):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy) - r
            a = clamp(0.5 - d) * alpha
            if a > 0.0:
                c.blend(x, y, col, a)


def ellipse(c, cx, cy, rx, ry, col, alpha=1.0):
    xa = max(0, int(cx - rx) - 1)
    xb = min(W - 1, int(cx + rx) + 1)
    ya = max(0, int(cy - ry) - 1)
    yb = min(H - 1, int(cy + ry) + 1)
    m = min(rx, ry)
    for y in range(ya, yb + 1):
        for x in range(xa, xb + 1):
            d = math.hypot((x + 0.5 - cx) / rx, (y + 0.5 - cy) / ry) - 1.0
            a = clamp(0.5 - d * m) * alpha
            if a > 0.0:
                c.blend(x, y, col, a)


def _seg_dist(px, py, x0, y0, x1, y1):
    dx = x1 - x0
    dy = y1 - y0
    L2 = dx * dx + dy * dy
    if L2 == 0.0:
        return math.hypot(px - x0, py - y0)
    t = clamp(((px - x0) * dx + (py - y0) * dy) / L2)
    return math.hypot(px - (x0 + t * dx), py - (y0 + t * dy))


def line(c, x0, y0, x1, y1, width, col, alpha=1.0):
    xa = max(0, int(min(x0, x1) - width) - 1)
    xb = min(W - 1, int(max(x0, x1) + width) + 1)
    ya = max(0, int(min(y0, y1) - width) - 1)
    yb = min(H - 1, int(max(y0, y1) + width) + 1)
    half = width / 2.0
    for y in range(ya, yb + 1):
        for x in range(xa, xb + 1):
            d = _seg_dist(x + 0.5, y + 0.5, x0, y0, x1, y1) - half
            a = clamp(0.5 - d) * alpha
            if a > 0.0:
                c.blend(x, y, col, a)


def polyline(c, pts, width, col, alpha=1.0):
    for i in range(len(pts) - 1):
        line(c, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
             width, col, alpha)


def _point_in_poly(px, py, pts):
    inside = False
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        if (y0 > py) != (y1 > py):
            xin = (x1 - x0) * (py - y0) / (y1 - y0) + x0
            if px < xin:
                inside = not inside
    return inside


def poly(c, pts, col, alpha=1.0):
    """Filled polygon with a 1px anti-aliased edge."""
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    xa = max(0, int(min(xs)) - 1)
    xb = min(W - 1, int(max(xs)) + 1)
    ya = max(0, int(min(ys)) - 1)
    yb = min(H - 1, int(max(ys)) + 1)
    n = len(pts)
    for y in range(ya, yb + 1):
        for x in range(xa, xb + 1):
            px = x + 0.5
            py = y + 0.5
            dmin = 1e9
            for i in range(n):
                d = _seg_dist(px, py, pts[i][0], pts[i][1],
                              pts[(i + 1) % n][0], pts[(i + 1) % n][1])
                if d < dmin:
                    dmin = d
            inside = _point_in_poly(px, py, pts)
            sd = dmin if inside else -dmin
            a = clamp(0.5 + sd) * alpha
            if a > 0.0:
                c.blend(x, y, col, a)


def arc_line(c, cx, cy, r, a0, a1, width, col, alpha=1.0, steps=48):
    pts = []
    for i in range(steps + 1):
        t = a0 + (a1 - a0) * i / steps
        pts.append((cx + r * math.cos(t), cy + r * math.sin(t)))
    polyline(c, pts, width, col, alpha)


# ---------------------------------------------------------------- PNG

def _chunk(typ, data):
    out = struct.pack(">I", len(data)) + typ + data
    out += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return out


def write_png(c, path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)  # filter: none
        raw += c.px[y * stride:(y + 1) * stride]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + _chunk(b"IHDR", ihdr)
           + _chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + _chunk(b"IEND", b""))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ---------------------------------------------------------------- palette

CREAM = (255, 239, 214)
CREAM_DEEP = (246, 207, 158)
GLOW = (255, 248, 231)
SKY = (191, 230, 234)
SKY_DEEP = (158, 210, 216)
FRAME = (255, 246, 227)
FRAME_LINE = (232, 196, 143)
WOOD = (176, 122, 69)
WOOD_DARK = (150, 100, 52)
LEAF = (127, 174, 122)
LEAF_DARK = (94, 143, 102)
POT = (217, 123, 79)
FLOOR = (220, 164, 104)
FLOOR_LINE = (201, 143, 82)
RUG = (242, 184, 128)
RUG_LINE = (226, 158, 96)
TEAL = (87, 168, 160)
TEAL_DARK = (47, 122, 114)
TEAL_LIGHT = (216, 240, 236)
HEAD = (255, 249, 238)
HEAD_LINE = (62, 138, 130)
DARK = (46, 58, 58)
BLUSH = (246, 168, 160)
CUP = (201, 123, 61)
CUP_DARK = (168, 100, 47)
COFFEE = (91, 58, 36)
ORANGE = (255, 158, 79)
HEART = (255, 122, 107)
WHITE = (255, 255, 255)
STEAM = (255, 255, 255)


def draw_background(c):
    c.fill_gradient(CREAM, CREAM_DEEP)
    c.radial_glow(512, 480, 520, GLOW, 0.55)

    # Window with soft morning light, top left.
    rrect(c, 66, 76, 356, 344, 26, FRAME, border=8, bcol=FRAME_LINE)
    rrect(c, 84, 94, 338, 326, 18, SKY)
    # sun and clouds inside the window
    circle(c, 150, 150, 34, (255, 214, 130))
    circle(c, 150, 150, 34, (255, 214, 130), border=0)
    ellipse(c, 250, 150, 46, 16, WHITE, alpha=0.9)
    ellipse(c, 225, 190, 38, 14, WHITE, alpha=0.8)
    ellipse(c, 165, 250, 52, 16, SKY_DEEP, alpha=0.7)
    # window cross bars
    line(c, 211, 94, 211, 326, 10, FRAME)
    line(c, 84, 210, 338, 210, 10, FRAME)
    # sill
    rrect(c, 56, 344, 366, 362, 8, FRAME, border=4, bcol=FRAME_LINE)

    # Shelf with plants and books, top right.
    rrect(c, 648, 128, 962, 152, 8, WOOD, border=4, bcol=WOOD_DARK)
    # potted plant 1
    poly(c, [(706, 128), (748, 128), (742, 100), (712, 100)], POT)
    ellipse(c, 727, 84, 26, 30, LEAF)
    ellipse(c, 706, 92, 18, 22, LEAF_DARK)
    ellipse(c, 748, 92, 18, 22, LEAF)
    # potted plant 2
    poly(c, [(856, 128), (898, 128), (892, 96), (862, 96)], POT)
    ellipse(c, 877, 78, 30, 32, LEAF_DARK)
    ellipse(c, 854, 88, 18, 22, LEAF)
    ellipse(c, 900, 88, 18, 22, LEAF)
    # little stack of books
    rrect(c, 780, 104, 830, 128, 4, (214, 120, 90))
    rrect(c, 784, 84, 826, 104, 4, (110, 160, 150))

    # Wooden floor and a soft rug.
    rrect(c, 0, 830, 1024, 1024, 0, FLOOR)
    line(c, 0, 884, 1024, 884, 5, FLOOR_LINE)
    line(c, 0, 938, 1024, 938, 5, FLOOR_LINE)
    line(c, 0, 992, 1024, 992, 5, FLOOR_LINE)
    ellipse(c, 512, 918, 268, 56, RUG)
    ellipse(c, 512, 918, 232, 42, RUG_LINE, alpha=0.55)


def draw_robot(c):
    # soft ground shadow
    ellipse(c, 512, 906, 190, 26, (120, 70, 30), alpha=0.18)

    # little feet
    rrect(c, 396, 846, 482, 902, 22, TEAL_DARK)
    rrect(c, 542, 846, 628, 902, 22, TEAL_DARK)
    rrect(c, 404, 852, 474, 894, 16, TEAL)

    # body
    rrect(c, 372, 556, 652, 862, 64, TEAL, border=8, bcol=TEAL_DARK)
    # light belly panel
    rrect(c, 412, 596, 612, 838, 44, TEAL_LIGHT)
    # three little rivet dots down the belly
    circle(c, 512, 812, 7, TEAL_DARK)
    circle(c, 512, 782, 7, TEAL_DARK)

    # arms reaching forward to hold the cup (drawn before the cup)
    line(c, 388, 640, 428, 716, 36, TEAL)
    line(c, 636, 640, 596, 716, 36, TEAL)
    circle(c, 424, 722, 28, TEAL, border=6, bcol=TEAL_DARK)
    circle(c, 600, 722, 28, TEAL, border=6, bcol=TEAL_DARK)

    # coffee cup, held out front and centre
    poly(c, [(424, 648), (600, 648), (584, 800), (440, 800)], CUP)
    # cup rim and coffee surface
    ellipse(c, 512, 652, 88, 20, CUP_DARK)
    ellipse(c, 512, 652, 76, 15, COFFEE)
    # cream band around the cup with a little heart on it
    poly(c, [(430, 706), (594, 706), (590, 752), (434, 752)], (255, 244, 220))
    circle(c, 500, 726, 13, HEART)
    circle(c, 524, 726, 13, HEART)
    poly(c, [(490, 732), (534, 732), (512, 756)], HEART)
    # handle on the right
    arc_line(c, 606, 724, 40, -1.25, 1.25, 20, CUP_DARK)

    # steam: three soft wavy curls rising from the coffee
    for x0, phase in ((468, 0.0), (512, 1.4), (556, 2.8)):
        pts = []
        for i in range(25):
            t = i / 24.0
            y = 640 - t * 96
            x = x0 + 14 * math.sin(phase + t * 5.2) * (0.4 + 0.6 * t)
            pts.append((x, y))
        polyline(c, pts, 15, STEAM, alpha=0.9)

    # head
    circle(c, 352, 432, 28, TEAL, border=6, bcol=TEAL_DARK)
    circle(c, 672, 432, 28, TEAL, border=6, bcol=TEAL_DARK)
    rrect(c, 352, 300, 672, 566, 78, HEAD, border=8, bcol=HEAD_LINE)

    # antenna with a glowing tip
    line(c, 512, 302, 512, 244, 12, TEAL_DARK)
    circle(c, 512, 226, 30, ORANGE, border=6, bcol=(230, 120, 50))
    circle(c, 503, 217, 9, WHITE, alpha=0.9)

    # big happy eyes
    ellipse(c, 440, 424, 42, 54, WHITE)
    ellipse(c, 584, 424, 42, 54, WHITE)
    circle(c, 446, 432, 21, DARK)
    circle(c, 578, 432, 21, DARK)
    circle(c, 453, 424, 7, WHITE)
    circle(c, 585, 424, 7, WHITE)
    # raised happy eyebrows
    arc_line(c, 440, 372, 34, math.pi * 1.15, math.pi * 1.85, 9, DARK)
    arc_line(c, 584, 372, 34, math.pi * 1.15, math.pi * 1.85, 9, DARK)

    # blush cheeks
    ellipse(c, 404, 500, 34, 20, BLUSH, alpha=0.9)
    ellipse(c, 620, 500, 34, 20, BLUSH, alpha=0.9)

    # open smile
    arc_line(c, 512, 462, 56, math.pi * 0.18, math.pi * 0.82, 11, DARK)

    # sparkles around the buddy
    for sx, sy, s in ((296, 250, 16), (742, 288, 13), (726, 636, 12),
                      (292, 640, 12)):
        poly(c, [(sx, sy - s), (sx + s * 0.32, sy - s * 0.32),
                 (sx + s, sy), (sx + s * 0.32, sy + s * 0.32),
                 (sx, sy + s), (sx - s * 0.32, sy + s * 0.32),
                 (sx - s, sy), (sx - s * 0.32, sy - s * 0.32)],
             (255, 196, 110))


def main():
    c = Canvas()
    draw_background(c)
    draw_robot(c)
    size = write_png(c, OUT)
    print("wrote %s (%d bytes)" % (OUT, size))


if __name__ == "__main__":
    main()
