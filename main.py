#!/usr/bin/env python3
"""Eight Arms, One Ramen Pot: an octopus chef runs a busy ramen counter.

Deterministic, standard-library-only raster painter. Draws the focused
headband-wearing octopus doing eight jobs at once (stirring, lifting
noodles, serving, seasoning, pouring, plating, fanning, ringing) in a
warm lantern-lit ramen kitchen, supersampled 2x to a 1024x1024 PNG.
No text or lettering anywhere in the picture.
"""
import math
import os
import random
import struct
import zlib

W = 1024
SS = 2
S = W * SS
buf = bytearray(S * S * 3)
rng = random.Random(918097)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def row_fill(y, x0, x1, c, a=255):
    if y < 0 or y >= S:
        return
    x0 = max(0, x0)
    x1 = min(S - 1, x1)
    if x1 < x0:
        return
    if a >= 255:
        base = (y * S + x0) * 3
        buf[base:base + (x1 - x0 + 1) * 3] = bytes(c) * (x1 - x0 + 1)
    else:
        ia = 255 - a
        for x in range(x0, x1 + 1):
            i = (y * S + x) * 3
            buf[i] = (c[0] * a + buf[i] * ia) // 255
            buf[i + 1] = (c[1] * a + buf[i + 1] * ia) // 255
            buf[i + 2] = (c[2] * a + buf[i + 2] * ia) // 255


def rect(x, y, w, h, c, a=255):
    for yy in range(int(y * SS), int((y + h) * SS)):
        row_fill(yy, int(x * SS), int((x + w) * SS) - 1, c, a)


def vgrad(x, y, w, h, top, bot):
    for yy in range(int(y * SS), int((y + h) * SS)):
        t = (yy - y * SS) / max(1.0, h * SS)
        row_fill(yy, int(x * SS), int((x + w) * SS) - 1, lerp(top, bot, t))


def ellipse(cx, cy, rx, ry, c, a=255):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        row_fill(yy, int(cx - dx), int(cx + dx), c, a)


def circle(cx, cy, r, c, a=255):
    ellipse(cx, cy, r, r, c, a)


def poly(pts, c, a=255):
    P = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in P]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(P)):
            x1, y1 = P[i]
            x2, y2 = P[(i + 1) % len(P)]
            if (y1 <= yy < y2) or (y2 <= yy < y1):
                nodes.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            row_fill(yy, int(nodes[i]), int(nodes[i + 1]), c, a)


def stamp(cx, cy, r, c, a=255):
    circle(cx, cy, r, c, a)


def line(x1, y1, x2, y2, w, c, a=255):
    d = math.hypot(x2 - x1, y2 - y1)
    steps = max(2, int(d / max(1.0, w * 0.32)))
    for i in range(steps + 1):
        t = i / steps
        stamp(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, c, a)


def bez(pts, t):
    if len(pts) == 3:
        (x1, y1), (x2, y2), (x3, y3) = pts
        return ((1 - t) ** 2 * x1 + 2 * (1 - t) * t * x2 + t * t * x3,
                (1 - t) ** 2 * y1 + 2 * (1 - t) * t * y2 + t * t * y3)
    (x1, y1), (x2, y2), (x3, y3), (x4, y4) = pts
    return ((1 - t) ** 3 * x1 + 3 * (1 - t) ** 2 * t * x2
            + 3 * (1 - t) * t * t * x3 + t ** 3 * x4,
            (1 - t) ** 3 * y1 + 3 * (1 - t) ** 2 * t * y2
            + 3 * (1 - t) * t * t * y3 + t ** 3 * y4)


def curve(pts, w0, w1, c, a=255):
    n = 90
    for i in range(n + 1):
        t = i / n
        x, y = bez(pts, t)
        stamp(x, y, (w0 + (w1 - w0) * t) / 2, c, a)


def arc(cx, cy, rx, ry, a0, a1, w, c, alpha=255):
    n = max(12, int(abs(a1 - a0) * 44))
    for i in range(n + 1):
        t = a0 + (a1 - a0) * i / n
        stamp(cx + rx * math.cos(t), cy + ry * math.sin(t), w / 2, c, alpha)


def glow(cx, cy, r, c, strength=80):
    for rr in range(int(r), 10, -12):
        a = int(strength * (1 - rr / r) ** 1.7) + 3
        ellipse(cx, cy, rr, rr * 0.85, c, min(110, a))


def steam(cx, cy, scale=1.0, alpha=64):
    for k in range(2):
        ox = (k - 0.5) * 44 * scale
        pts = [(cx + ox, cy), (cx + ox - 20 * scale, cy - 44 * scale),
               (cx + ox + 18 * scale, cy - 88 * scale),
               (cx + ox - 6 * scale, cy - 128 * scale)]
        curve(pts, 9 * scale, 15 * scale, (252, 246, 238),
              max(26, alpha - k * 16))


SKIN = (238, 112, 92)
SKIN_D = (206, 82, 70)
SKIN_L = (252, 150, 124)
SUCKER = (252, 214, 196)


def tentacle(pts, w0=52):
    """One octopus arm: tapered curve, highlight, sucker dots near tip."""
    curve(pts, w0 + 10, 20, SKIN_D)
    curve(pts, w0, 15, SKIN)
    # glossy top light, offset toward the light
    hi = [(x - 7, y - 10) for x, y in pts]
    curve(hi, w0 * 0.42, 6, SKIN_L, 190)
    for t in (0.55, 0.68, 0.8, 0.9, 0.97):
        x, y = bez(pts, t)
        r = 8.5 - t * 3.5
        circle(x + 6, y + 9, r, SUCKER)
        circle(x + 6, y + 9, r * 0.45, (238, 178, 158))


# ---------------------------------------------------------------- scene
def kitchen():
    vgrad(0, 0, W, 700, (84, 48, 40), (112, 64, 46))
    # back wall tiles, warm cream with grout
    for ty in range(150, 640, 62):
        for tx in range(0, 1024, 86):
            off = 43 if (ty // 62) % 2 else 0
            rect(tx + off - 40, ty, 80, 56, (150, 104, 74))
            rect(tx + off - 40, ty, 80, 8, (172, 126, 90))
    vgrad(0, 130, W, 540, (60, 34, 30), (40, 24, 22))  # deepen, alpha-free
    # redo tiles dimmer over the deepened wall for a moody backdrop
    for ty in range(150, 640, 62):
        for tx in range(0, 1024, 86):
            off = 43 if (ty // 62) % 2 else 0
            rect(tx + off - 40, ty, 80, 56, (104, 66, 50))
            rect(tx + off - 40, ty, 80, 7, (128, 86, 62))
    # noren curtain across the top: plain indigo panels, circle motif
    rect(0, 0, W, 26, (52, 34, 28))
    for i in range(6):
        x = i * 172
        vgrad(x + 4, 24, 164, 150, (52, 76, 110), (40, 60, 92))
        rect(x + 4, 158, 164, 16, (34, 50, 78))
        circle(x + 86, 96, 34, (238, 232, 216))
        circle(x + 86, 96, 24, (52, 76, 110))
        circle(x + 86, 96, 13, (238, 232, 216))
    # hanging paper lanterns, plain warm globes (no lettering)
    for lx, ly, lr in [(120, 268, 52), (904, 258, 56), (512, 226, 40)]:
        line(lx, 174, lx, ly - lr, 5, (40, 28, 24))
        glow(lx, ly, lr * 2.5, (255, 186, 96), 74)
        ellipse(lx, ly, lr, lr * 0.86, (250, 196, 110))
        ellipse(lx, ly, lr * 0.86, lr * 0.72, (252, 214, 140))
        for f in (-0.62, -0.3, 0.0, 0.3, 0.62):
            arc(lx, ly, lr * math.sqrt(max(0.05, 1 - f * f)) * 0.98,
                lr * 0.84, math.pi * (0.5 + f * 0.42),
                math.pi * (1.5 - f * 0.42), 3, (226, 158, 84), 160)
        rect(lx - 16, ly - lr - 8, 32, 12, (70, 46, 34))
        rect(lx - 16, ly + lr - 4, 32, 12, (70, 46, 34))
        line(lx, ly + lr + 8, lx, ly + lr + 44, 5, (206, 74, 62))
        circle(lx, ly + lr + 50, 7, (206, 74, 62))
    # shelves with jars, bottles, stacked bowls (left and right)
    for sx, sy in [(28, 420), (770, 410)]:
        rect(sx, sy + 64, 226, 14, (86, 54, 36))
        rect(sx, sy + 64, 226, 5, (116, 76, 48))
        for j in range(4):
            jx = sx + 16 + j * 54
            body = [(196, 96, 62), (120, 150, 96), (222, 170, 84),
                    (150, 110, 150)][j]
            rect(jx, sy + 6, 38, 58, body)
            rect(jx, sy + 6, 38, 12, (240, 226, 200))
            rect(jx + 4, sy - 6, 30, 13, (70, 46, 34))
            ellipse(jx + 19, sy + 40, 12, 15, (250, 240, 220), 150)
    # hanging utensils, right wall
    for i, ux in enumerate((806, 856, 906, 952)):
        line(ux, 486, ux, 522, 5, (60, 40, 30))
        if i % 2 == 0:
            ellipse(ux, 556, 20, 30, (196, 202, 206))
            ellipse(ux, 556, 13, 22, (164, 172, 178))
        else:
            rect(ux - 5, 522, 10, 66, (150, 104, 62))
            ellipse(ux, 600, 17, 13, (196, 202, 206))


def counter():
    # counter top and front
    poly([(0, 700), (1024, 700), (1024, 752), (0, 752)], (146, 92, 54))
    poly([(0, 700), (1024, 700), (1024, 716), (0, 716)], (186, 128, 76))
    for i in range(12):
        line(i * 92 + 10, 704, i * 92 - 30, 750, 4, (120, 72, 42), 150)
    vgrad(0, 752, W, 272, (96, 58, 38), (66, 38, 28))
    for i in range(6):  # front panels
        rect(28 + i * 168, 782, 136, 196, (82, 48, 32))
        rect(40 + i * 168, 794, 112, 172, (92, 56, 38))
    rect(0, 752, W, 10, (222, 164, 96))  # warm light strip under the top
    for i in range(3):  # plain cloth banners on the counter front
        bx = 300 + i * 168
        vgrad(bx, 800, 118, 150, (52, 76, 110), (40, 60, 92))
        circle(bx + 59, 868, 30, (238, 232, 216))
        circle(bx + 59, 868, 20, (52, 76, 110))
        circle(bx + 59, 868, 10, (238, 232, 216))
    # stools in front, silhouettes at the edges
    for sx in (118, 906):
        ellipse(sx, 918, 76, 24, (176, 74, 58))
        ellipse(sx, 910, 76, 24, (206, 96, 74))
        line(sx - 44, 934, sx - 56, 1024, 13, (60, 38, 28))
        line(sx + 44, 934, sx + 56, 1024, 13, (60, 38, 28))
        line(sx - 52, 986, sx + 52, 986, 9, (60, 38, 28))
    # cat customer, back view, far left stool: ears + tail tell the story
    ellipse(118, 852, 58, 62, (70, 62, 74))
    circle(118, 782, 42, (70, 62, 74))
    poly([(84, 762), (78, 714), (112, 744)], (70, 62, 74))
    poly([(152, 762), (158, 714), (124, 744)], (70, 62, 74))
    poly([(88, 752), (85, 728), (104, 744)], (226, 150, 150))
    poly([(148, 752), (151, 728), (132, 744)], (226, 150, 150))
    curve([(168, 892), (226, 900), (238, 844)], 20, 12, (70, 62, 74))
    curve([(168, 892), (226, 900), (238, 844)], 8, 5, (226, 190, 160))
    # rabbit customer, far right
    ellipse(906, 878, 56, 56, (226, 216, 206))
    circle(906, 814, 40, (226, 216, 206))
    ellipse(884, 750, 15, 42, (226, 216, 206))
    ellipse(928, 750, 15, 42, (226, 216, 206))
    ellipse(884, 754, 7, 30, (244, 180, 188))
    ellipse(928, 754, 7, 30, (244, 180, 188))
    circle(906, 930, 20, (250, 246, 240))


def bowl(cx, cy, r, broth=(246, 196, 110), pattern=(52, 76, 110)):
    """Steaming ramen bowl with toppings, seen slightly from above."""
    ellipse(cx, cy + r * 0.52, r * 0.92, r * 0.2, (60, 34, 26), 110)
    poly([(cx - r, cy), (cx + r, cy), (cx + r * 0.62, cy + r * 0.78),
          (cx - r * 0.62, cy + r * 0.78)], (240, 236, 226))
    poly([(cx - r, cy), (cx + r, cy), (cx + r * 0.86, cy + r * 0.34),
          (cx - r * 0.86, cy + r * 0.34)], pattern)
    for i in range(5):
        x = cx - r * 0.66 + i * r * 0.33
        circle(x, cy + r * 0.17, r * 0.07, (240, 236, 226))
    ellipse(cx, cy, r, r * 0.3, (250, 246, 236))
    ellipse(cx, cy, r * 0.88, r * 0.24, broth)
    ellipse(cx - r * 0.2, cy - r * 0.03, r * 0.5, r * 0.13,
            (252, 220, 150), 200)
    # noodle swirls
    for ox, oy, rr in [(-0.34, 0.0, 0.3), (0.05, 0.05, 0.34),
                       (0.42, -0.02, 0.26)]:
        arc(cx + ox * r, cy + oy * r, rr * r, rr * r * 0.42, 0, 5.6,
            max(3, r * 0.055), (250, 226, 150))
    # egg half
    ellipse(cx - r * 0.52, cy - r * 0.1, r * 0.2, r * 0.13, (252, 248, 238))
    ellipse(cx - r * 0.52, cy - r * 0.1, r * 0.11, r * 0.075, (246, 164, 60))
    # narutomaki spiral slice
    circle(cx + r * 0.55, cy - r * 0.08, r * 0.15, (252, 248, 240))
    arc(cx + r * 0.55, cy - r * 0.08, r * 0.09, r * 0.09, 0, 5.2,
        max(3, r * 0.045), (240, 130, 160))
    # nori sheet + green onions
    poly([(cx + r * 0.18, cy - r * 0.42), (cx + r * 0.52, cy - r * 0.5),
          (cx + r * 0.56, cy - r * 0.08), (cx + r * 0.22, cy)],
         (38, 66, 52))
    for _ in range(16):
        x = cx + rng.uniform(-0.7, 0.7) * r
        y = cy + rng.uniform(-0.14, 0.14) * r
        circle(x, y, max(2.2, r * 0.035), (110, 190, 96))


def big_pot():
    cx, cy = 232, 640
    ellipse(cx, cy + 96, 150, 26, (50, 28, 22), 120)
    # burner flames
    for i in range(9):
        fx = cx - 96 + i * 24
        poly([(fx - 11, cy + 92), (fx, cy + 52 + (i % 3) * 8),
              (fx + 11, cy + 92)], (246, 140, 60))
        poly([(fx - 6, cy + 92), (fx, cy + 66 + (i % 3) * 6),
              (fx + 6, cy + 92)], (252, 204, 96))
    rect(cx - 128, cy + 88, 256, 16, (52, 44, 48))
    # pot body
    poly([(cx - 138, cy - 58), (cx + 138, cy - 58), (cx + 118, cy + 88),
          (cx - 118, cy + 88)], (168, 176, 182))
    poly([(cx - 138, cy - 58), (cx - 60, cy - 58), (cx - 52, cy + 88),
          (cx - 118, cy + 88)], (206, 214, 218))
    poly([(cx + 70, cy - 58), (cx + 138, cy - 58), (cx + 118, cy + 88),
          (cx + 62, cy + 88)], (132, 140, 148))
    arc(cx - 142, cy - 6, 26, 34, 1.2, 4.4, 13, (90, 98, 104))
    arc(cx + 142, cy - 6, 26, 34, -1.3, 1.9, 13, (90, 98, 104))
    for i in range(7):
        circle(cx - 96 + i * 32, cy + 58, 5, (110, 118, 124))
    # broth surface, bubbles, floating toppings
    ellipse(cx, cy - 58, 138, 40, (120, 128, 134))
    ellipse(cx, cy - 60, 126, 34, (240, 178, 92))
    ellipse(cx - 30, cy - 68, 76, 18, (250, 206, 128), 210)
    for _ in range(26):
        x = cx + rng.uniform(-108, 108)
        y = cy - 60 + rng.uniform(-24, 24) * (1 - abs(x - cx) / 150)
        circle(x, y, rng.uniform(3, 8), (252, 226, 160), 200)
    for ox, oy in [(-70, -52), (24, -76), (84, -48)]:
        circle(cx + ox, cy + oy, 13, (252, 248, 240))
        arc(cx + ox, cy + oy, 8, 8, 0, 5.2, 4, (240, 130, 160))
    steam(cx - 40, cy - 96, 1.1, 72)
    steam(cx + 62, cy - 92, 0.85, 60)


def octopus():
    cx, cy = 540, 428
    # --- arms behind the head first (fan out to eight jobs) ---
    # arm 1 (far left, high): fanning the flames with a hand fan
    tentacle([(cx - 96, cy - 30), (330, 300), (206, 356), (150, 452)], 46)
    # arm 2 (left): stirring the big pot with a long ladle
    tentacle([(cx - 118, cy + 40), (392, 470), (330, 540), (292, 596)], 50)
    # arm 3 (left-low): lifting noodles with chopsticks over the pot
    tentacle([(cx - 104, cy + 108), (420, 620), (372, 560), (356, 486)], 48)
    # arm 4 (right, high): ringing the service bell
    tentacle([(cx + 100, cy - 36), (726, 292), (830, 330), (872, 416)], 46)
    # arm 5 (right): serving a steaming bowl to the counter
    tentacle([(cx + 122, cy + 44), (730, 486), (800, 536), (812, 600)], 50)
    # arm 6 (right-low): pouring from a teapot
    tentacle([(cx + 108, cy + 116), (696, 630), (656, 588), (672, 536)], 48)
    # arm 7 (low left): sprinkling green onions over a bowl
    tentacle([(cx - 62, cy + 168), (420, 700), (452, 646), (496, 618)], 46)
    # arm 8 (low right): holding a tray with two bowls
    tentacle([(cx + 66, cy + 170), (640, 712), (700, 700), (716, 656)], 46)

    # --- head ---
    ellipse(cx, cy + 196, 190, 34, (50, 28, 22), 90)  # soft shadow base
    ellipse(cx, cy + 44, 172, 168, SKIN_D)
    ellipse(cx, cy + 30, 166, 164, SKIN)
    ellipse(cx - 44, cy - 52, 104, 92, SKIN_L, 205)
    ellipse(cx - 74, cy - 88, 52, 38, (254, 190, 164), 210)
    # speckles on the dome
    for _ in range(30):
        ang = rng.uniform(-2.9, -0.2)
        rr = rng.uniform(70, 150)
        x = cx + rr * math.cos(ang) * 0.96
        y = cy + 26 + rr * math.sin(ang) * 0.92
        circle(x, y, rng.uniform(3, 7), SKIN_D, 130)
    # chef headband: white band, red disc, knot tails flying
    arc(cx, cy + 34, 154, 158, math.pi * 1.06, math.pi * 1.94, 54,
        (250, 246, 238))
    arc(cx, cy + 34, 154, 158, math.pi * 1.06, math.pi * 1.94, 54,
        (250, 246, 238))
    arc(cx, cy + 34, 166, 170, math.pi * 1.1, math.pi * 1.9, 10,
        (232, 222, 206))
    circle(cx, cy - 122, 25, (206, 60, 52))
    circle(cx - 8, cy - 130, 8, (238, 120, 104))
    curve([(cx + 152, cy - 92), (cx + 214, cy - 118), (cx + 248, cy - 78)],
          24, 11, (250, 246, 238))
    curve([(cx + 150, cy - 72), (cx + 204, cy - 60), (cx + 228, cy - 14)],
          20, 9, (240, 232, 216))
    circle(cx + 154, cy - 84, 16, (244, 238, 226))
    # focused face: eyes glancing left at the pot, brows down
    for ex in (cx - 62, cx + 58):
        ellipse(ex, cy + 6, 30, 34, (255, 252, 246))
        circle(ex - 10, cy + 10, 15, (44, 32, 30))
        circle(ex - 15, cy + 3, 5.5, (255, 255, 255))
        circle(ex - 4, cy + 17, 3, (255, 255, 255))
    line(cx - 96, cy - 44, cx - 34, cy - 30, 13, (150, 58, 48))
    line(cx + 92, cy - 44, cx + 30, cy - 30, 13, (150, 58, 48))
    # determined little mouth, tongue of concentration at the corner
    curve([(cx - 26, cy + 78), (cx, cy + 66), (cx + 28, cy + 78)],
          9, 9, (146, 60, 50))
    ellipse(cx + 34, cy + 82, 13, 9, (244, 130, 140))
    ellipse(cx - 116, cy + 58, 26, 15, (248, 140, 122), 180)
    ellipse(cx + 114, cy + 58, 26, 15, (248, 140, 122), 180)
    # sweat drops of a busy chef
    for sx, sy, r in [(cx - 196, cy - 66, 12), (cx + 206, cy - 30, 10),
                      (cx - 178, cy + 30, 9)]:
        poly([(sx, sy - r * 1.7), (sx + r, sy + r * 0.4),
              (sx - r, sy + r * 0.4)], (160, 216, 244))
        circle(sx, sy + r * 0.4, r, (160, 216, 244))
        circle(sx - r * 0.35, sy, r * 0.36, (232, 248, 255))
    # apron front with pocket (plain, no lettering)
    poly([(cx - 104, cy + 128), (cx + 104, cy + 128), (cx + 128, cy + 252),
          (cx - 128, cy + 252)], (250, 246, 238))
    poly([(cx - 104, cy + 128), (cx + 104, cy + 128), (cx + 108, cy + 152),
          (cx - 108, cy + 152)], (232, 222, 206))
    rect(cx - 42, cy + 196, 84, 44, (240, 232, 216))
    rect(cx - 42, cy + 196, 84, 10, (206, 60, 52))
    circle(cx, cy + 172, 12, (206, 60, 52))


def arm_props():
    # foreground arm segments over apron/counter so all eight jobs read
    tentacle([(430, 548), (362, 572), (304, 594)], 44)   # stirring arm
    tentacle([(566, 646), (524, 626), (498, 616)], 42)   # sprinkling arm
    tentacle([(618, 706), (656, 696), (692, 686)], 42)   # tray arm
    tentacle([(716, 548), (768, 572), (806, 598)], 44)   # serving arm
    # arm 1: paper hand fan
    fx, fy = 150, 452
    for i in range(7):
        ang = -2.35 + i * 0.24
        ex, ey = fx + 96 * math.cos(ang), fy + 96 * math.sin(ang)
        poly([(fx, fy), (ex, ey),
              (fx + 96 * math.cos(ang + 0.24), fy + 96 * math.sin(ang + 0.24))],
             (250, 238, 214) if i % 2 else (244, 222, 184))
    circle(fx + 8, fy - 52, 17, (206, 60, 52))
    line(fx, fy, fx + 26, fy + 52, 11, (120, 80, 48))
    for r in (116, 138):  # fan breeze arcs toward the pot
        arc(fx + 40, fy - 10, r, r * 0.8, -0.7, 0.5, 6, (252, 240, 214), 130)
    # arm 2: ladle in the pot
    line(292, 596, 252, 560, 13, (150, 104, 62))
    ellipse(240, 552, 30, 17, (196, 202, 206))
    ellipse(240, 548, 22, 11, (240, 178, 92))
    # arm 3: chopsticks lifting a noodle bundle from the pot
    line(356, 486, 300, 566, 8, (120, 80, 48))
    line(368, 494, 322, 570, 8, (146, 98, 58))
    for i in range(9):
        x = 296 + i * 6.5
        curve([(x + 26, 540), (x + rng.uniform(-8, 8), 592),
               (x, 634 + rng.uniform(-8, 10))], 6, 5, (250, 226, 150))
    ellipse(322, 536, 40, 17, (250, 232, 168))
    steam(322, 520, 0.5, 58)
    # arm 4: service bell on a small stand
    rect(828, 452, 92, 12, (86, 54, 36))
    ellipse(874, 452, 42, 14, (150, 118, 66))
    poly([(838, 452), (846, 408), (902, 408), (910, 452)], (246, 204, 110))
    ellipse(874, 410, 28, 12, (252, 226, 150))
    circle(874, 396, 10, (206, 60, 52))
    for r in (58, 78):  # ding arcs
        arc(874, 424, r, r * 0.8, -2.5, -0.65, 6, (252, 236, 190), 170)
    # arm 5: bowl being served (drawn at the tentacle tip)
    bowl(812, 604, 68)
    steam(812, 560, 0.75, 70)
    # arm 6: teapot pouring a thin stream into a cup
    tx, ty = 672, 522
    ellipse(tx, ty, 52, 42, (52, 76, 110))
    ellipse(tx - 14, ty - 14, 30, 20, (84, 116, 152), 210)
    poly([(tx - 48, ty - 8), (tx - 88, ty - 34), (tx - 80, ty + 2),
          (tx - 44, ty + 14)], (52, 76, 110))
    arc(tx + 52, ty - 2, 24, 30, -1.4, 1.5, 11, (40, 60, 92))
    ellipse(tx, ty - 42, 24, 10, (40, 60, 92))
    circle(tx, ty - 52, 9, (206, 60, 52))
    curve([(tx - 84, ty - 26), (tx - 104, ty + 40), (tx - 96, ty + 118)],
          7, 5, (190, 220, 238), 200)
    ellipse(tx - 96, ty + 140, 34, 12, (240, 236, 226))
    poly([(tx - 128, ty + 140), (tx - 64, ty + 140), (tx - 74, ty + 178),
          (tx - 118, ty + 178)], (240, 236, 226))
    ellipse(tx - 96, ty + 140, 28, 9, (196, 140, 84))
    # arm 7: green-onion sprinkle over the counter bowl
    for _ in range(26):
        x = 496 + rng.uniform(-34, 34)
        y = 618 + rng.uniform(0, 66)
        circle(x, y, rng.uniform(2.6, 4.6), (110, 190, 96))
    # arm 8: tray with two mini bowls
    ellipse(694, 684, 92, 19, (86, 54, 36))
    ellipse(694, 678, 92, 18, (116, 76, 48))
    bowl(646, 656, 42, pattern=(206, 60, 52))
    bowl(742, 656, 42, pattern=(120, 150, 96))
    steam(694, 622, 0.55, 60)


def counter_food():
    # finished bowls lined up on the counter
    bowl(452, 682, 82)
    steam(452, 630, 0.8, 68)
    # ingredient crates + eggs + chili peppers, left of the pot
    for ex, ey in [(56, 634), (92, 624), (126, 636), (74, 646), (110, 648)]:
        ellipse(ex, ey, 16, 20, (252, 240, 222))
        ellipse(ex - 5, ey - 7, 6, 8, (255, 252, 242))
    rect(28, 654, 120, 48, (120, 80, 48))
    for i in range(3):
        line(32, 666 + i * 14, 144, 666 + i * 14, 4, (96, 62, 36))
    for px, py, ang in [(884, 688, 0.4), (922, 700, -0.3), (856, 706, 0.9)]:
        curve([(px, py), (px + 30 * math.cos(ang), py + 16 * math.sin(ang)),
               (px + 58 * math.cos(ang + 0.5), py + 30 * math.sin(ang + 0.5))],
              15, 4, (206, 52, 44))
        circle(px, py, 8, (96, 150, 80))
    # soy bottle + chili oil jar near the served bowl
    rect(884, 620, 30, 74, (66, 44, 40))
    rect(891, 602, 16, 20, (66, 44, 40))
    rect(889, 594, 20, 12, (206, 60, 52))
    rect(884, 642, 30, 28, (240, 232, 216))
    circle(899, 656, 8, (206, 60, 52))
    rect(920, 640, 36, 54, (214, 92, 52))
    rect(917, 629, 42, 13, (70, 46, 34))
    ellipse(938, 664, 12, 16, (250, 220, 190), 170)
    # stacked empty bowls, right end of counter
    for i in range(4):
        by = 690 - i * 26
        poly([(952, by), (1018, by), (1004, by + 24), (966, by + 24)],
             (240, 236, 226) if i % 2 else (206, 216, 226))
        ellipse(985, by, 33, 9, (250, 246, 236))
    # scattered green onions + steam wisps over everything
    for _ in range(40):
        circle(rng.uniform(60, 970), rng.uniform(706, 742),
               rng.uniform(2, 4), (110, 190, 96), 200)
    steam(560, 330, 0.7, 34)


def vignette():
    for i in range(24):
        a = int(3.4 * i)
        rect(0, 0, W, 6, (36, 18, 14), a)
        rect(0, W - 6 - i * 2, W, 6, (36, 18, 14), a)
        rect(0, 0, 6, W, (36, 18, 14), a)
        rect(W - 6 - i * 2, 0, 6, W, (36, 18, 14), a)


def save_png(path):
    raw = bytearray()
    for y in range(W):
        raw.append(0)
        r0 = (2 * y) * S * 3
        r1 = (2 * y + 1) * S * 3
        for x in range(W):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            raw.append((buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2)
            raw.append((buf[i0 + 1] + buf[i0 + 4] + buf[i1 + 1]
                        + buf[i1 + 4]) >> 2)
            raw.append((buf[i0 + 2] + buf[i0 + 5] + buf[i1 + 2]
                        + buf[i1 + 5]) >> 2)

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, W, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    if len(png) > 1048576:
        raise SystemExit("PNG exceeds 1 MiB gate: %d bytes" % len(png))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    kitchen()
    octopus()
    big_pot()
    counter()
    arm_props()
    counter_food()
    vignette()
    out = os.environ.get("ENTRY_OUT", "/output/entry.png")
    print("wrote", out, save_png(out), "bytes")


if __name__ == "__main__":
    main()
