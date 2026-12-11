#!/usr/bin/env python3
"""All In at 3 A.M. -- the pickles' secret poker night inside the fridge.

Pure standard library: the scene is rasterised into a pixel buffer at 2x
supersampling, box-downsampled to 1024x1024, and encoded as a PNG by hand
with zlib/struct. No Pillow, no randomness: every run is byte-identical.
"""

import math
import os
import struct
import zlib

SS = 2            # supersampling factor
W = H = 1024      # final image size

# ---------------------------------------------------------------- palette
INK = (24, 32, 48)          # outlines
BG_TOP = (10, 14, 34)
BG_BOT = (26, 34, 64)
SHELL = (150, 172, 196)     # fridge outer shell
WALL = (216, 240, 244)      # fridge interior wall
WALL_SIDE = (188, 222, 232)
BEAM = (240, 244, 206)      # bulb light cone
BULB = (255, 238, 160)
SHELF = (146, 190, 206)
SHELF_EDGE = (196, 228, 238)
PICKLE = (86, 168, 64)
PICKLE_DARK = (52, 122, 44)
PICKLE_LIGHT = (140, 206, 96)
CHEESE = (255, 205, 66)
CHEESE_DARK = (232, 168, 40)
CAKE = (246, 150, 178)
CAKE_TOP = (255, 196, 214)
CAKE_DARK = (214, 104, 142)
RED = (220, 52, 64)
BLUE = (52, 96, 196)
WHITE = (252, 252, 250)
CREAM = (255, 246, 220)
SWEAT = (110, 196, 240)
PEA = (70, 190, 90)


class Canvas:
    """Tiny rasteriser over an RGB bytearray, coordinates in final pixels."""

    def __init__(self):
        self.w = W * SS
        self.h = H * SS
        self.buf = bytearray(self.w * self.h * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w, x1)
        if x1 <= x0:
            return
        i = (y * self.w + x0) * 3
        self.buf[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def rect(self, x, y, w, h, color):
        x0, y0 = int(x * SS), int(y * SS)
        x1, y1 = int((x + w) * SS), int((y + h) * SS)
        for yy in range(y0, y1):
            self._span(yy, x0, x1, color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def poly(self, points, color):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        n = len(pts)
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, int(xs[i]), int(xs[i + 1]), color)

    def line(self, x1, y1, x2, y2, width, color):
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.poly([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                   (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color)
        self.circle(x1, y1, width / 2, color)
        self.circle(x2, y2, width / 2, color)

    def rrect(self, x, y, w, h, r, color):
        self.rect(x + r, y, w - 2 * r, h, color)
        self.rect(x, y + r, w, h - 2 * r, color)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, color)

    def arc(self, cx, cy, r, a0, a1, width, color):
        steps = 24
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, color)
            prev = p


def rot_ellipse_pts(cx, cy, rx, ry, deg, n=48):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        ex, ey = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return pts


def rot_rect_pts(cx, cy, w, h, deg):
    a = math.radians(deg)
    ca, sa = math.cos(a), math.sin(a)
    pts = []
    for ex, ey in ((-w / 2, -h / 2), (w / 2, -h / 2),
                   (w / 2, h / 2), (-w / 2, h / 2)):
        pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
    return pts


def outlined_poly(c, points, color, width=7):
    c.poly(points, color)
    n = len(points)
    for i in range(n):
        x1, y1 = points[i]
        x2, y2 = points[(i + 1) % n]
        c.line(x1, y1, x2, y2, width, INK)


def eye(c, cx, cy, r, look_x=0, look_y=0):
    c.circle(cx, cy, r, INK)
    c.circle(cx, cy, r - 4, WHITE)
    c.circle(cx + look_x, cy + look_y, r * 0.45, INK)
    c.circle(cx + look_x - r * 0.15, cy + look_y - r * 0.15, r * 0.16, WHITE)


def pickle_body(c, cx, cy, rx, ry, deg):
    c.poly(rot_ellipse_pts(cx, cy, rx + 7, ry + 7, deg), INK)
    c.poly(rot_ellipse_pts(cx, cy, rx, ry, deg), PICKLE)
    # lighter belly stripe + bumps, kept inside by using smaller ellipses
    c.poly(rot_ellipse_pts(cx - rx * 0.34, cy, rx * 0.34, ry * 0.82, deg),
           PICKLE_LIGHT)
    a = math.radians(deg)
    for fx, fy in ((0.45, -0.55), (0.6, -0.1), (0.4, 0.4), (-0.55, 0.55),
                   (0.55, 0.72), (-0.62, -0.35)):
        ex, ey = fx * rx, fy * ry
        bx = cx + ex * math.cos(a) - ey * math.sin(a)
        by = cy + ex * math.sin(a) + ey * math.cos(a)
        c.circle(bx, by, 7, PICKLE_DARK)


def arm(c, x1, y1, x2, y2):
    c.line(x1, y1, x2, y2, 36, INK)
    c.line(x1, y1, x2, y2, 25, PICKLE)
    c.circle(x2, y2, 19, INK)
    c.circle(x2, y2, 14, PICKLE)


def card(c, cx, cy, deg, suit_color, diamond=False):
    outlined_poly(c, rot_rect_pts(cx, cy, 74, 104, deg), WHITE, 6)
    if diamond:
        c.poly([(cx, cy - 20), (cx + 15, cy), (cx, cy + 20), (cx - 15, cy)],
               suit_color)
    else:
        c.circle(cx - 10, cy - 6, 12, suit_color)
        c.circle(cx + 10, cy - 6, 12, suit_color)
        c.poly([(cx - 20, cy - 2), (cx + 20, cy - 2), (cx, cy + 24)],
               suit_color)


def chip_stack(c, cx, base_y, color, count):
    for i in range(count):
        y = base_y - i * 13
        c.ellipse(cx, y, 34, 12, INK)
        c.ellipse(cx, y - 3, 31, 10, color)
        for dx in (-20, 0, 20):
            c.rect(cx + dx - 4, y - 11, 8, 7, WHITE)


def draw_z(c, x, y, size, color):
    w = max(5, size // 6)
    c.line(x, y, x + size, y, w, color)
    c.line(x + size, y, x, y + size, w, color)
    c.line(x, y + size, x + size, y + size, w, color)


def draw_scene(c):
    # night kitchen backdrop, vertical gradient
    for y in range(H):
        t = y / H
        col = tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * t)
                    for i in range(3))
        c.rect(0, y, W, 1, col)
    # stars + crescent moon peeking at the edges
    for sx, sy, sr in ((44, 200, 5), (60, 420, 4), (38, 640, 5),
                       (976, 300, 5), (962, 560, 4), (982, 780, 5),
                       (52, 880, 4), (970, 120, 4)):
        c.circle(sx, sy, sr, CREAM)
    c.circle(52, 96, 34, CREAM)
    c.circle(70, 84, 30, BG_TOP)

    # fridge shell and glowing interior
    c.rrect(92, 32, 840, 960, 40, INK)
    c.rrect(100, 40, 824, 944, 36, SHELL)
    c.rrect(128, 68, 768, 888, 28, INK)
    c.rrect(136, 76, 752, 872, 24, WALL)
    c.rect(136, 76, 42, 872, WALL_SIDE)
    c.rect(846, 76, 42, 872, WALL_SIDE)
    # door handle on the right edge
    c.rrect(936, 300, 20, 240, 10, INK)
    c.rrect(940, 306, 12, 228, 6, (210, 224, 236))

    # bulb and its light cone
    c.poly([(512, 128), (216, 884), (808, 884)], BEAM)
    c.circle(512, 132, 66, (250, 246, 196))
    c.circle(512, 132, 46, (255, 248, 205))
    c.rect(494, 76, 36, 26, INK)
    c.circle(512, 132, 32, INK)
    c.circle(512, 132, 27, BULB)
    c.circle(502, 122, 9, WHITE)

    # wall clock: exactly 3:00
    c.circle(798, 176, 56, INK)
    c.circle(798, 176, 49, WHITE)
    for ang in range(0, 360, 30):
        a = math.radians(ang)
        c.circle(798 + 40 * math.sin(a), 176 - 40 * math.cos(a), 4, INK)
    c.line(798, 176, 798, 140, 8, INK)      # minute hand up
    c.line(798, 176, 830, 176, 10, INK)     # hour hand at 3
    c.circle(798, 176, 7, RED)

    # ---- top shelf ------------------------------------------------------
    # sleeping milk carton, guard off duty
    mx, my = 196, 332          # shelf surface y
    outlined_poly(c, [(mx, my - 150), (mx + 52, my - 196),
                      (mx + 104, my - 150)], (120, 170, 220), 6)
    c.rrect(mx, my - 152, 104, 152, 8, INK)
    c.rrect(mx + 6, my - 146, 92, 140, 6, WHITE)
    c.rect(mx + 6, my - 92, 92, 34, BLUE)
    c.ellipse(mx + 84, my - 130, 12, 9, INK)
    c.ellipse(mx + 24, my - 34, 15, 10, INK)
    c.ellipse(mx + 76, my - 22, 18, 12, INK)
    c.arc(mx + 34, my - 116, 11, 15, 165, 6, INK)   # closed eye
    c.arc(mx + 70, my - 116, 11, 15, 165, 6, INK)   # closed eye
    c.ellipse(mx + 52, my - 100, 7, 9, INK)          # snoring mouth
    draw_z(c, 316, 196, 26, BLUE)
    draw_z(c, 348, 158, 36, BLUE)
    draw_z(c, 392, 108, 48, BLUE)

    # the pickles' empty jar, lid off: they have escaped
    jx, jy = 716, 332
    c.rrect(jx, jy - 138, 108, 138, 14, INK)
    c.rrect(jx + 7, jy - 131, 94, 124, 10, (226, 244, 238))
    c.rect(jx + 7, jy - 52, 94, 45, (196, 228, 200))     # leftover brine
    c.rect(jx + 7, jy - 96, 94, 30, CREAM)               # label
    c.ellipse(jx + 54, jy - 81, 20, 10, PICKLE)          # pickle on label
    c.ellipse(jx + 128, jy - 8, 30, 12, INK)             # lid, cast aside
    c.ellipse(jx + 128, jy - 12, 27, 10, RED)

    # a wedge of cheese keeping quiet in the middle
    outlined_poly(c, [(428, 332), (556, 332), (556, 268)], CHEESE, 6)
    c.circle(516, 306, 13, CHEESE_DARK)
    c.circle(478, 320, 9, CHEESE_DARK)
    c.circle(540, 282, 8, CHEESE_DARK)

    c.rect(150, 332, 724, 14, SHELF)
    c.rect(150, 332, 724, 5, SHELF_EDGE)

    # ---- dealer pickle behind the table ---------------------------------
    pickle_body(c, 512, 486, 80, 146, 0)
    eye(c, 480, 420, 17, 0, 6)
    eye(c, 544, 420, 17, 0, 6)
    c.arc(512, 452, 26, 25, 155, 8, INK)                 # grin
    # red bow tie
    c.poly([(512, 540), (462, 516), (462, 564)], RED)
    c.poly([(512, 540), (562, 516), (562, 564)], RED)
    c.circle(512, 540, 12, INK)
    c.circle(512, 540, 8, (170, 30, 44))
    arm(c, 448, 560, 356, 652)
    arm(c, 576, 560, 668, 652)

    # ---- the two players --------------------------------------------------
    # left: sunglasses, bluffing cool
    pickle_body(c, 262, 580, 90, 196, -11)
    for gx in (222, 292):
        c.rrect(gx - 34, 442, 68, 46, 14, INK)
        c.line(gx - 20, 478, gx + 6, 450, 8, (120, 160, 190))
    c.line(256, 458, 258, 458, 10, INK)
    c.arc(268, 512, 24, 20, 140, 8, INK)                 # smirk
    # right: sweating, holding terrible cards
    pickle_body(c, 762, 580, 90, 196, 11)
    eye(c, 726, 462, 19, -7, 2)
    eye(c, 792, 462, 19, -7, 2)
    c.line(706, 428, 742, 440, 9, INK)                   # worried brows
    c.line(812, 428, 778, 440, 9, INK)
    c.ellipse(758, 522, 15, 20, INK)                     # O mouth
    c.ellipse(758, 526, 9, 13, (120, 40, 50))
    for sx, sy in ((846, 430), (866, 492), (676, 414)):  # sweat drops
        c.poly([(sx, sy - 26), (sx + 13, sy + 8), (sx - 13, sy + 8)], SWEAT)
        c.circle(sx, sy + 8, 13, SWEAT)

    # ---- cheese-wheel poker table -----------------------------------------
    c.ellipse(512, 884, 348, 40, (170, 208, 216))        # shadow on shelf
    c.ellipse(512, 762, 336, 122, INK)
    c.ellipse(512, 754, 336, 122, CHEESE_DARK)
    c.ellipse(512, 738, 336, 122, INK)
    c.ellipse(512, 732, 328, 116, CHEESE)
    for hx, hy, hr in ((300, 724, 26), (700, 716, 30), (610, 792, 22),
                       (392, 800, 20), (512, 822, 18)):
        c.ellipse(hx, hy, hr, hr * 0.45, CHEESE_DARK)

    # the pot: the last cake, cherry and all
    c.ellipse(512, 722, 116, 28, INK)
    c.ellipse(512, 718, 110, 25, WHITE)
    c.rect(430, 630, 164, 82, CAKE_DARK)
    c.rect(430, 668, 164, 14, CAKE)                      # cream layer
    c.ellipse(512, 712, 82, 20, CAKE_DARK)
    c.ellipse(512, 630, 82, 25, INK)
    c.ellipse(512, 626, 76, 22, CAKE_TOP)
    for dx in (-58, -29, 0, 29, 58):                     # frosting drips
        c.circle(512 + dx, 642, 11, CAKE_TOP)
    c.line(512, 596, 530, 568, 6, PICKLE_DARK)           # cherry stem
    c.circle(512, 604, 21, INK)
    c.circle(512, 604, 17, RED)
    c.circle(505, 597, 5, WHITE)

    # chips and pea stakes
    chip_stack(c, 356, 756, RED, 5)
    chip_stack(c, 668, 756, BLUE, 3)
    chip_stack(c, 430, 800, BLUE, 2)
    chip_stack(c, 596, 800, RED, 4)
    for px, py in ((452, 736), (476, 748), (548, 748), (574, 734),
                   (512, 762), (486, 766), (540, 766)):
        c.circle(px, py, 13, INK)
        c.circle(px, py, 10, PEA)
        c.circle(px - 3, py - 3, 3, WHITE)

    # players' arms reaching in, hands behind their cards
    arm(c, 332, 624, 388, 702)
    arm(c, 692, 624, 636, 702)

    # cards in hand, fanned wide so the cake pot stays in view
    card(c, 354, 678, -20, RED)
    card(c, 406, 690, 10, INK, diamond=True)
    card(c, 670, 678, 20, INK)
    card(c, 618, 690, -10, RED, diamond=True)

    # ---- bottom shelf + crisper -------------------------------------------
    c.rect(150, 884, 724, 14, SHELF)
    c.rect(150, 884, 724, 5, SHELF_EDGE)
    c.rrect(196, 906, 632, 40, 12, INK)
    c.rrect(202, 911, 620, 30, 9, (196, 228, 234))
    c.rrect(452, 918, 120, 12, 6, SHELF)


def downsample(c):
    """Box-average the supersampled buffer down to W x H RGB rows."""
    rows = []
    buf, w = c.buf, c.w
    for y in range(H):
        r0 = (2 * y) * w * 3
        r1 = (2 * y + 1) * w * 3
        row = bytearray(W * 3)
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            j = 3 * x
            row[j] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            row[j + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            row[j + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
        rows.append(bytes(row))
    return rows


def write_png(path, rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    canvas = Canvas()
    draw_scene(canvas)
    os.makedirs("/output", exist_ok=True)
    write_png("/output/entry.png", downsample(canvas))


if __name__ == "__main__":
    main()
