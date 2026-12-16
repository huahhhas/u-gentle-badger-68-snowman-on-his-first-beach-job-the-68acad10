#!/usr/bin/env python3
"""Snowman on His First Beach Job: The Melting Ice Cream Seller.

A stdlib-only procedural illustration rendered at 2x and downsampled to a
1024x1024 PNG at /output/entry.png. The gag: a proud snowman in a straw
hat and bow tie sells ice cream under a blazing beach sun, tray held high,
sweat flying and puddle spreading, still grinning like business is great.
"""
import math
import os
import struct
import zlib

S = 2                      # supersampling factor
W = H = 1024 * S


def C(hexs):
    return tuple(int(hexs[i:i + 2], 16) for i in (1, 3, 5))


SKY_TOP, SKY_BOT = C("#4FC3F7"), C("#D8F6FF")
SEA_TOP, SEA_BOT = C("#17A2B8"), C("#4FD1C5")
SAND_TOP, SAND_BOT = C("#FFE3A3"), C("#FFC978")
WHITE, SNOW_SHADE, SNOW_LINE = C("#FFFFFF"), C("#DCEEFF"), C("#9CC8E8")
INK, CARROT, CHEEK = C("#263238"), C("#FF7B1C"), C("#FF9E9E")
PINK, PINK_D, MINT, CREAM = C("#FF6B9D"), C("#E64980"), C("#7FE7C4"), C("#FFF3D6")
BROWN, STRAW, RED = C("#8D5A2B"), C("#FFD166"), C("#EF476F")
SUN, SUN_CORE, DROP = C("#FFD93D"), C("#FFF3B0"), C("#38BDF8")


class Canvas:
    def __init__(self):
        self.px = bytearray(W * H * 3)

    def blend(self, x, y, col, a=1.0):
        if 0 <= x < W and 0 <= y < H:
            i = (y * W + x) * 3
            if a >= 1.0:
                self.px[i:i + 3] = bytes(col)
            else:
                for k in range(3):
                    self.px[i + k] = int(self.px[i + k] * (1 - a) + col[k] * a)

    def vgrad(self, y0, y1, top, bot):
        y0, y1 = int(y0 * S), int(y1 * S)
        for y in range(max(0, y0), min(H, y1)):
            t = (y - y0) / max(1, y1 - y0)
            col = bytes(int(top[k] + (bot[k] - top[k]) * t) for k in range(3))
            row = col * W
            self.px[y * W * 3:(y + 1) * W * 3] = row

    def ellipse(self, cx, cy, rx, ry, col, a=1.0):
        cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
        for y in range(int(cy - ry), int(cy + ry) + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            x0, x1 = int(cx - dx), int(cx + dx)
            if a >= 1.0:
                x0c, x1c = max(0, x0), min(W - 1, x1)
                if x1c < x0c:
                    continue
                i = (y * W + x0c) * 3
                self.px[i:i + (x1c - x0c + 1) * 3] = bytes(col) * (x1c - x0c + 1)
            else:
                for x in range(x0, x1 + 1):
                    self.blend(x, y, col, a)

    def circle(self, cx, cy, r, col, a=1.0):
        self.ellipse(cx, cy, r, r, col, a)

    def rect(self, x0, y0, x1, y1, col, a=1.0):
        for y in range(int(y0 * S), int(y1 * S)):
            if a >= 1.0:
                xa, xb = max(0, int(x0 * S)), min(W, int(x1 * S))
                i = (y * W + xa) * 3
                self.px[i:i + (xb - xa) * 3] = bytes(col) * (xb - xa)
            else:
                for x in range(int(x0 * S), int(x1 * S)):
                    self.blend(x, y, col, a)

    def rrect(self, x0, y0, x1, y1, r, col, a=1.0):
        self.rect(x0 + r, y0, x1 - r, y1, col, a)
        self.rect(x0, y0 + r, x1, y1 - r, col, a)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, col, a)

    def poly(self, pts, col, a=1.0):
        pts = [(x * S, y * S) for x, y in pts]
        ys = [p[1] for p in pts]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            for i in range(len(pts)):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % len(pts)]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                for x in range(int(xs[j]), int(xs[j + 1]) + 1):
                    self.blend(x, y, col, a)

    def line(self, x1, y1, x2, y2, w, col, a=1.0):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(2, int(dist * S))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, w / 2, col, a)

    def arc(self, cx, cy, r, a0, a1, w, col, a=1.0, ry=None):
        steps = max(8, int(abs(a1 - a0) * r * S / 4))
        for i in range(steps + 1):
            t = a0 + (a1 - a0) * i / steps
            self.circle(cx + r * math.cos(t), cy + (ry or r) * math.sin(t),
                        w / 2, col, a)

    def ellipse_outline(self, cx, cy, rx, ry, w, col, a=1.0):
        steps = int(2 * math.pi * max(rx, ry) * S / 3)
        for i in range(steps + 1):
            t = 2 * math.pi * i / steps
            self.circle(cx + rx * math.cos(t), cy + ry * math.sin(t),
                        w / 2, col, a)


cv = Canvas()


def cloud(cx, cy, s=1.0):
    for dx, dy, r in ((-55, 8, 34), (-18, -12, 44), (28, -6, 38), (62, 10, 28)):
        cv.circle(cx + dx * s, cy + dy * s, r * s, WHITE, 0.95)
    cv.ellipse(cx, cy + 16 * s, 82 * s, 24 * s, WHITE, 0.95)


def gull(cx, cy, s=1.0):
    cv.arc(cx - 22 * s, cy, 24 * s, math.pi * 1.08, math.pi * 1.92, 6 * s, INK)
    cv.arc(cx + 22 * s, cy, 24 * s, math.pi * 1.08, math.pi * 1.92, 6 * s, INK)


def droplet(cx, cy, s, ang=0.0):
    dx, dy = math.sin(ang), -math.cos(ang)
    cv.poly([(cx + dx * 26 * s, cy + dy * 26 * s),
             (cx - 13 * s, cy + 6 * s), (cx + 13 * s, cy + 6 * s)], DROP)
    cv.circle(cx, cy + 8 * s, 14 * s, DROP)
    cv.circle(cx - 5 * s, cy + 4 * s, 4.5 * s, WHITE, 0.85)


def cone(cx, cy, s, scoop, scoop2=None):
    """Ice-cream cone; (cx, cy) is the top centre of the waffle."""
    w, h = 34 * s, 78 * s
    cv.poly([(cx - w, cy), (cx + w, cy), (cx, cy + h)], C("#E8A24A"))
    for i in range(-2, 3):
        cv.line(cx + i * 13 * s - 10 * s, cy + 4 * s,
                cx + i * 5 * s + 6 * s, cy + h - 16 * s, 4 * s, C("#C47A28"))
        cv.line(cx + i * 13 * s + 10 * s, cy + 4 * s,
                cx + i * 5 * s - 6 * s, cy + h - 16 * s, 4 * s, C("#C47A28"))
    cv.ellipse(cx, cy, w + 3 * s, 10 * s, C("#F2B45C"))
    cv.circle(cx - 20 * s, cy - 16 * s, 24 * s, scoop)
    cv.circle(cx + 20 * s, cy - 16 * s, 24 * s, scoop2 or scoop)
    cv.circle(cx, cy - 38 * s, 27 * s, scoop)
    cv.circle(cx - 9 * s, cy - 48 * s, 8 * s, WHITE, 0.55)
    cv.circle(cx + 4 * s, cy - 68 * s, 9 * s, RED)
    cv.arc(cx + 10 * s, cy - 80 * s, 10 * s, math.pi * 0.9, math.pi * 1.7,
           4 * s, C("#2E7D32"))
    # a heroic drip running down the scoop
    cv.ellipse(cx + 26 * s, cy - 2 * s, 6 * s, 15 * s, scoop)


def background():
    cv.vgrad(0, 470, SKY_TOP, SKY_BOT)
    # blazing sun, top right, with wavy heat rays
    for i in range(12):
        a = 2 * math.pi * i / 12
        x1, y1 = 868 + 108 * math.cos(a), 138 + 108 * math.sin(a)
        x2, y2 = 868 + 148 * math.cos(a + 0.10), 138 + 148 * math.sin(a + 0.10)
        cv.line(x1, y1, x2, y2, 17, SUN)
    cv.circle(868, 138, 96, SUN)
    cv.circle(868, 138, 78, SUN_CORE)
    cv.circle(840, 128, 9, INK)
    cv.circle(896, 128, 9, INK)
    cv.arc(868, 146, 34, math.pi * 0.15, math.pi * 0.85, 8, C("#E8A100"))
    cv.circle(818, 156, 13, CHEEK, 0.8)
    cv.circle(918, 156, 13, CHEEK, 0.8)
    cloud(180, 120, 1.05)
    cloud(520, 82, 0.72)
    cloud(700, 210, 0.55)
    gull(330, 200, 1.0)
    gull(452, 150, 0.7)
    gull(120, 268, 0.8)
    # sea
    cv.vgrad(448, 655, SEA_TOP, SEA_BOT)
    cv.rect(0, 448, 1024, 456, WHITE, 0.75)
    for row, yy in enumerate((492, 540, 592)):
        for xx in range(30 + row * 55, 1024, 150):
            cv.arc(xx, yy, 34, math.pi * 1.12, math.pi * 1.88, 7, WHITE, 0.65)
    # sand
    cv.vgrad(632, 1024, SAND_TOP, SAND_BOT)
    cv.ellipse(512, 640, 620, 42, C("#FFF0C2"))
    for i in range(90):  # deterministic speckles
        x = (i * 173 + 41) % 1000 + 12
        y = 700 + (i * 97) % 300
        cv.circle(x, y, 3 + i % 3, C("#E8A94E"), 0.55)


def cart():
    # shadow, body, counter
    cv.ellipse(812, 918, 185, 30, C("#D98E3B"), 0.55)
    cv.rrect(668, 640, 962, 856, 26, MINT)
    cv.rrect(668, 640, 962, 712, 26, WHITE)
    cv.rect(668, 700, 962, 714, PINK)
    cv.rrect(690, 736, 940, 828, 18, CREAM)
    # big ice-cream emblem on the cart side (no text, no logo)
    cone(815, 792, 0.62, PINK, C("#8CE8FF"))
    # display cones on the counter
    cone(712, 632, 0.52, C("#8CE8FF"))
    cone(918, 632, 0.52, C("#B8F1CC"), PINK)
    # awning poles + striped scalloped canopy
    cv.line(686, 640, 686, 486, 11, BROWN)
    cv.line(944, 640, 944, 486, 11, BROWN)
    for i in range(8):
        x0 = 646 + i * 42
        col = PINK if i % 2 == 0 else WHITE
        cv.poly([(x0, 540), (x0 + 42, 540), (x0 + 34, 462), (x0 + 8, 462)], col)
        cv.circle(x0 + 21, 542, 21, col)
    cv.rrect(660, 448, 970, 472, 12, PINK_D)
    # wheels + handle
    for wx in (724, 906):
        cv.circle(wx, 884, 40, INK)
        cv.circle(wx, 884, 17, C("#CFD8DC"))
        cv.circle(wx, 884, 6, INK)
    cv.line(668, 800, 612, 838, 12, BROWN)


def snowball(cx, cy, rx, ry):
    cv.ellipse(cx + 12, cy + 14, rx, ry, SNOW_SHADE)
    cv.ellipse(cx, cy, rx, ry, WHITE)
    cv.ellipse_outline(cx, cy, rx, ry, 5, SNOW_LINE, 0.8)
    cv.ellipse(cx - rx * 0.38, cy - ry * 0.42, rx * 0.34, ry * 0.24,
               SNOW_SHADE, 0.65)


def snowman():
    cx = 392
    # spreading melt puddle he is bravely ignoring
    cv.ellipse(cx, 942, 268, 52, DROP, 0.55)
    cv.ellipse(cx - 150, 928, 110, 30, DROP, 0.5)
    cv.ellipse(cx + 185, 934, 92, 26, DROP, 0.5)
    cv.ellipse(cx - 60, 936, 90, 15, WHITE, 0.55)
    # stick arms behind the body: left arm lifts the serving tray,
    # right arm waves customers in
    cv.line(cx - 120, 640, 168, 566, 17, BROWN)
    cv.line(168, 566, 128, 522, 11, BROWN)
    cv.line(168, 566, 196, 518, 11, BROWN)
    cv.line(cx + 128, 622, 596, 478, 17, BROWN)
    cv.line(596, 478, 566, 424, 11, BROWN)
    cv.line(596, 478, 622, 420, 11, BROWN)
    cv.line(596, 478, 646, 452, 11, BROWN)
    # three melting tiers, bottom one slumping wide
    snowball(cx, 828, 218, 128)
    snowball(cx, 648, 162, 142)
    snowball(cx, 452, 128, 120)
    # melt drips sliding off every tier
    for dx, dy, s in ((-196, 856, 1.1), (188, 848, 0.95), (-148, 676, 0.9),
                      (146, 664, 1.0), (-116, 492, 0.85), (112, 500, 0.8)):
        cv.ellipse(cx + dx, dy, 13 * s, 30 * s, WHITE)
        cv.ellipse_outline(cx + dx, dy, 13 * s, 30 * s, 3, SNOW_LINE, 0.7)
    # coal buttons
    for by in (612, 676, 742, 812):
        cv.circle(cx, by, 13, INK)
        cv.circle(cx - 4, by - 4, 4, WHITE, 0.7)
    # bow tie: dressed for his first day
    cv.poly([(cx, 566), (cx - 58, 536), (cx - 58, 596)], RED)
    cv.poly([(cx, 566), (cx + 58, 536), (cx + 58, 596)], RED)
    cv.circle(cx, 566, 17, PINK_D)
    # face: brave grin, determined brows, carrot nose
    cv.circle(cx - 46, 436, 13, INK)
    cv.circle(cx + 46, 436, 13, INK)
    cv.circle(cx - 41, 431, 4.5, WHITE)
    cv.circle(cx + 51, 431, 4.5, WHITE)
    # brows raised in cheerful determination, not anger: he loves this job
    cv.arc(cx - 46, 420, 30, math.pi * 1.15, math.pi * 1.85, 9, INK)
    cv.arc(cx + 46, 420, 30, math.pi * 1.15, math.pi * 1.85, 9, INK)
    cv.poly([(cx - 6, 452), (cx + 118, 474), (cx - 2, 486)], CARROT)
    cv.line(cx + 34, 460, cx + 30, 478, 5, C("#D95D00"))
    cv.line(cx + 68, 466, cx + 64, 480, 5, C("#D95D00"))
    cv.arc(cx - 14, 486, 52, math.pi * 0.18, math.pi * 0.82, 9, INK)
    for i in range(5):  # coal smile dots under the grin
        a = math.pi * (0.28 + 0.11 * i)
        cv.circle(cx - 14 + 66 * math.cos(a), 486 + 66 * math.sin(a), 6, INK)
    cv.circle(cx - 84, 486, 20, CHEEK, 0.85)
    cv.circle(cx + 88, 492, 18, CHEEK, 0.85)
    # straw boater hat, tilted with confidence
    cv.ellipse(cx - 6, 348, 148, 34, STRAW)
    cv.ellipse_outline(cx - 6, 348, 148, 34, 5, C("#E0A93E"))
    cv.poly([(cx - 88, 346), (cx - 70, 272), (cx + 74, 272), (cx + 86, 346)],
            STRAW)
    cv.poly([(cx - 84, 330), (cx + 84, 330), (cx + 86, 346), (cx - 88, 346)],
            PINK)
    cv.ellipse(cx + 2, 272, 72, 16, C("#FFE29A"))
    # meltwater dripping off the hat brim onto his cheek
    cv.ellipse(cx - 128, 384, 9, 24, DROP, 0.9)
    cv.circle(cx - 128, 410, 8, DROP, 0.9)
    cv.ellipse(cx + 122, 378, 8, 19, DROP, 0.9)
    # sweat drops flying: he insists he is fine
    droplet(cx - 168, 392, 1.15, -0.7)
    droplet(cx + 172, 368, 1.0, 0.75)
    droplet(cx - 150, 300, 0.8, -0.9)
    droplet(cx + 150, 282, 0.85, 0.9)
    droplet(cx + 196, 470, 0.75, 1.0)
    # serving tray held high with three cones
    cv.ellipse(162, 512, 118, 20, C("#B0BEC5"))
    cv.ellipse(162, 506, 118, 20, C("#ECEFF1"))
    cone(96, 452, 0.78, PINK, C("#FFF3D6"))
    cone(168, 438, 0.86, C("#8CE8FF"), PINK)
    cone(238, 452, 0.78, C("#B8F1CC"), C("#FFD166"))


def foreground():
    # beach ball, bottom left
    cv.ellipse(112, 952, 74, 16, C("#D98E3B"), 0.5)
    cv.circle(112, 884, 66, WHITE)
    cv.poly([(112, 818), (66, 858), (76, 934), (112, 950)], RED)
    cv.poly([(112, 818), (158, 858), (148, 934), (112, 950)], DROP)
    cv.circle(112, 884, 66, WHITE, 0.0)
    cv.ellipse_outline(112, 884, 66, 66, 5, C("#90A4AE"), 0.8)
    cv.circle(112, 826, 12, STRAW)
    # bucket and spade near the puddle
    cv.poly([(548, 902), (626, 902), (612, 972), (562, 972)], PINK)
    cv.ellipse(587, 902, 39, 11, PINK_D)
    cv.arc(587, 900, 40, math.pi, 2 * math.pi, 7, PINK_D)
    cv.line(632, 958, 668, 912, 10, STRAW)
    cv.ellipse(676, 900, 17, 24, DROP)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            o = (y * 1024 + x) * 3
            for k in range(3):
                total = 0
                for dy in range(S):
                    base = ((y * S + dy) * W + x * S) * 3 + k
                    for dx in range(S):
                        total += cv.px[base + dx * 3]
                out[o + k] = total // (S * S)
    return bytes(out)


def write_png(path, rgb):
    raw = b"".join(b"\x00" + rgb[y * 3072:(y + 1) * 3072] for y in range(1024))

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    cart()
    snowman()
    foreground()
    path = os.environ.get("ENTRY_OUTPUT", "/output/entry.png")
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    size = write_png(path, downsample())
    print(f"wrote {path}: 1024x1024, {size} bytes")


if __name__ == "__main__":
    main()
