#!/usr/bin/env python3
"""
WORLD PULSE 2026 — make.fun news-image-20261203 entry.

A fully self-contained, deterministic program (Python 3.13 standard library
only, no network, no external assets) that renders one 1024x1024 PNG summing
up Thursday 3 December 2026 world news and writes it to
$MAKEFUN_OUTPUT_DIR/entry.png (default /output/entry.png).

Rendering is done with a hand-written pure-stdlib PNG encoder and an
embedded 5x7 bitmap font. The world map is drawn from hand-authored
continent polygons. All news copy in this file was verified against real
reporting on 3-4 December 2026 (see research.md in the goal workspace).
"""

import os
import struct
import sys
import zlib

W, H = 1024, 1024

# ---------------------------------------------------------------- palette
NAVY = (10, 30, 58)        # deep navy background
NAVY2 = (14, 37, 71)       # panel background
NAVY3 = (18, 46, 86)       # lighter panel / map land shadow
IVORY = (242, 234, 216)    # main text
IVORY_DIM = (203, 210, 198)
GOLD = (212, 175, 55)      # gold accents
GOLD_DIM = (160, 134, 52)
GOLD_FAINT = (120, 102, 48)
RED = (214, 69, 69)        # urgent stories
RED_SOFT = (190, 80, 80)
LAND = (29, 58, 92)        # map land fill
LAND_LINE = (74, 107, 150) # map coastline
OCEAN_LABEL = (74, 107, 150)
TEAL = (96, 165, 160)

# ---------------------------------------------------------------- PNG out
def _chunk(typ, data):
    c = struct.pack(">I", len(data)) + typ + data
    c += struct.pack(">I", zlib.crc32(typ + data) & 0xFFFFFFFF)
    return c

def write_png(path, rgb, w, h):
    """rgb: bytes, w*h*3. Deterministic: filter 0, fixed zlib level."""
    raw = b"".join(b"\x00" + rgb[y * w * 3:(y + 1) * w * 3] for y in range(h))
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
    png += _chunk(b"IDAT", zlib.compress(raw, 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)

# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h, bg):
        self.w, self.h = w, h
        self.px = bytearray(bg * (w * h))

    def set(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(color)

    def rect(self, x, y, w, h, color):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(self.w, x + w), min(self.h, y + h)
        for yy in range(y0, y1):
            i = (yy * self.w + x0) * 3
            self.px[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)

    def hline(self, x, y, w, color, t=1):
        self.rect(x, y, w, t, color)

    def vline(self, x, y, h, color, t=1):
        self.rect(x, y, t, h, color)

    def line(self, x0, y0, x1, y1, color):
        dx, dy = abs(x1 - x0), abs(y1 - y0)
        sx = 1 if x0 < x1 else -1
        sy = 1 if y0 < y1 else -1
        err = dx - dy
        while True:
            self.set(x0, y0, color)
            if x0 == x1 and y0 == y1:
                break
            e2 = 2 * err
            if e2 > -dy:
                err -= dy
                x0 += sx
            if e2 < dx:
                err += dx
                y0 += sy

    def circle(self, cx, cy, r, color, fill=True):
        if fill:
            for yy in range(-r, r + 1):
                dx = int((r * r - yy * yy) ** 0.5)
                self.hline(cx - dx, cy + yy, 2 * dx + 1, color)
        else:
            x, y, d = r, 0, 1 - r
            while x >= y:
                for sx, sy in ((x, y), (y, x), (-x, y), (-y, x),
                               (x, -y), (y, -x), (-x, -y), (-y, -x)):
                    self.set(cx + sx, cy + sy, color)
                y += 1
                if d <= 0:
                    d += 2 * y + 1
                else:
                    x -= 1
                    d += 2 * (y - x) + 1

    def polygon(self, pts, fill, outline=None):
        """Scanline fill of a simple polygon (pts: list of (x, y))."""
        if not pts:
            return
        ys = [p[1] for p in pts]
        ymin, ymax = max(0, min(ys)), min(self.h - 1, max(ys))
        n = len(pts)
        for y in range(ymin, ymax + 1):
            xs = []
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for j in range(0, len(xs) - 1, 2):
                self.hline(int(xs[j]), y, max(1, int(xs[j + 1]) - int(xs[j])), fill)
        if outline:
            for i in range(n):
                self.line(pts[i][0], pts[i][1],
                          pts[(i + 1) % n][0], pts[(i + 1) % n][1], outline)

    def frame(self, x, y, w, h, color, t=1):
        self.hline(x, y, w, color, t)
        self.hline(x, y + h - t, w, color, t)
        self.vline(x, y, h, color, t)
        self.vline(x + w - t, y, h, color, t)

# ---------------------------------------------------------------- 5x7 font
# Each glyph: 7 rows of 5 cells, '#' = ink. Monospace: advance = 6*scale.
FONT = {}
def _g(ch, rows):
    FONT[ch] = rows

_g("A", ["01110","10001","10001","11111","10001","10001","10001"])
_g("B", ["11110","10001","10001","11110","10001","10001","11110"])
_g("C", ["01110","10001","10000","10000","10000","10001","01110"])
_g("D", ["11110","10001","10001","10001","10001","10001","11110"])
_g("E", ["11111","10000","10000","11110","10000","10000","11111"])
_g("F", ["11111","10000","10000","11110","10000","10000","10000"])
_g("G", ["01110","10001","10000","10111","10001","10001","01111"])
_g("H", ["10001","10001","10001","11111","10001","10001","10001"])
_g("I", ["01110","00100","00100","00100","00100","00100","01110"])
_g("J", ["00111","00010","00010","00010","00010","10010","01100"])
_g("K", ["10001","10010","10100","11000","10100","10010","10001"])
_g("L", ["10000","10000","10000","10000","10000","10000","11111"])
_g("M", ["10001","11011","10101","10101","10001","10001","10001"])
_g("N", ["10001","11001","10101","10011","10001","10001","10001"])
_g("O", ["01110","10001","10001","10001","10001","10001","01110"])
_g("P", ["11110","10001","10001","11110","10000","10000","10000"])
_g("Q", ["01110","10001","10001","10001","10101","10010","01101"])
_g("R", ["11110","10001","10001","11110","10100","10010","10001"])
_g("S", ["01111","10000","10000","01110","00001","00001","11110"])
_g("T", ["11111","00100","00100","00100","00100","00100","00100"])
_g("U", ["10001","10001","10001","10001","10001","10001","01110"])
_g("V", ["10001","10001","10001","10001","10001","01010","00100"])
_g("W", ["10001","10001","10001","10101","10101","11011","10001"])
_g("X", ["10001","10001","01010","00100","01010","10001","10001"])
_g("Y", ["10001","10001","01010","00100","00100","00100","00100"])
_g("Z", ["11111","00001","00010","00100","01000","10000","11111"])
_g("0", ["01110","10001","10011","10101","11001","10001","01110"])
_g("1", ["00100","01100","00100","00100","00100","00100","01110"])
_g("2", ["01110","10001","00001","00110","01000","10000","11111"])
_g("3", ["11111","00010","00100","00010","00001","10001","01110"])
_g("4", ["00010","00110","01010","10010","11111","00010","00010"])
_g("5", ["11111","10000","11110","00001","00001","10001","01110"])
_g("6", ["00110","01000","10000","11110","10001","10001","01110"])
_g("7", ["11111","00001","00010","00100","01000","01000","01000"])
_g("8", ["01110","10001","10001","01110","10001","10001","01110"])
_g("9", ["01110","10001","10001","01111","00001","00010","01100"])
_g(" ", ["00000","00000","00000","00000","00000","00000","00000"])
_g(".", ["00000","00000","00000","00000","00000","01100","01100"])
_g(",", ["00000","00000","00000","00000","01100","00100","01000"])
_g(":", ["00000","01100","01100","00000","01100","01100","00000"])
_g(";", ["00000","01100","01100","00000","01100","00100","01000"])
_g("!", ["00100","00100","00100","00100","00100","00000","00100"])
_g("?", ["01110","10001","00001","00110","00100","00000","00100"])
_g("'", ["00100","00100","01000","00000","00000","00000","00000"])
_g('"', ["01010","01010","00000","00000","00000","00000","00000"])
_g("-", ["00000","00000","00000","01110","00000","00000","00000"])
_g("\u2014", ["00000","00000","00000","11111","00000","00000","00000"])
_g("(", ["00010","00100","01000","01000","01000","00100","00010"])
_g(")", ["01000","00100","00010","00010","00010","00100","01000"])
_g("/", ["00001","00010","00010","00100","01000","01000","10000"])
_g("%", ["11001","11010","00010","00100","01000","01011","10011"])
_g("&", ["01100","10010","10100","01000","10101","10010","01101"])
_g("+", ["00000","00100","00100","11111","00100","00100","00000"])
_g("=", ["00000","00000","11111","00000","11111","00000","00000"])
_g("*", ["00000","10101","01110","11111","01110","10101","00000"])
_g("#", ["01010","01010","11111","01010","11111","01010","01010"])
_g("@", ["01110","10001","10111","10101","10110","10000","01110"])
_g("$", ["00100","01111","10100","01110","00101","11110","00100"])
_g("<", ["00010","00100","01000","10000","01000","00100","00010"])
_g(">", ["01000","00100","00010","00001","00010","00100","01000"])
_g("[", ["01110","01000","01000","01000","01000","01000","01110"])
_g("]", ["01110","00010","00010","00010","00010","00010","01110"])
_g("_", ["00000","00000","00000","00000","00000","00000","11111"])
_g("\u00b0", ["00100","01010","00100","00000","00000","00000","00000"])
_g("\u2022", ["00000","00000","01110","01110","01110","00000","00000"])
_g("\u2192", ["00000","00100","00010","11111","00010","00100","00000"])
_g("\u00b7", ["00000","00000","00000","01100","01100","00000","00000"])
_g("a", ["00000","00000","01110","00001","01111","10001","01111"])
_g("b", ["10000","10000","11110","10001","10001","10001","11110"])
_g("c", ["00000","00000","01110","10000","10000","10001","01110"])
_g("d", ["00001","00001","01111","10001","10001","10001","01111"])
_g("e", ["00000","00000","01110","10001","11111","10000","01110"])
_g("f", ["00110","01001","01000","11110","01000","01000","01000"])
_g("g", ["00000","01111","10001","10001","01111","00001","01110"])
_g("h", ["10000","10000","11110","10001","10001","10001","10001"])
_g("i", ["00100","00000","01100","00100","00100","00100","01110"])
_g("j", ["00010","00000","00110","00010","00010","00010","01100"])
_g("k", ["10000","10000","10010","10100","11000","10100","10010"])
_g("l", ["01100","00100","00100","00100","00100","00100","01110"])
_g("m", ["00000","00000","11010","10101","10101","10101","10101"])
_g("n", ["00000","00000","11110","10001","10001","10001","10001"])
_g("o", ["00000","00000","01110","10001","10001","10001","01110"])
_g("p", ["00000","00000","11110","10001","10001","11110","10000"])
_g("q", ["00000","00000","01111","10001","10001","01111","00001"])
_g("r", ["00000","00000","10110","11001","10000","10000","10000"])
_g("s", ["00000","00000","01111","10000","01110","00001","11110"])
_g("t", ["01000","01000","11100","01000","01000","01000","00110"])
_g("u", ["00000","00000","10001","10001","10001","10011","01101"])
_g("v", ["00000","00000","10001","10001","10001","01010","00100"])
_g("w", ["00000","00000","10001","10101","10101","10101","01010"])
_g("x", ["00000","00000","10001","01010","00100","01010","10001"])
_g("y", ["00000","00000","10001","10001","01111","00001","01110"])
_g("z", ["00000","00000","11111","00010","00100","01000","11111"])

def text_w(s, scale):
    return len(s) * 6 * scale - scale

def draw_text(cv, x, y, s, scale, color, bold=False, align="left"):
    """Draw string s at (x, y). align: left/center/right (x = anchor)."""
    w = text_w(s, scale)
    if align == "center":
        x -= w // 2
    elif align == "right":
        x -= w
    for ci, ch in enumerate(s):
        g = FONT.get(ch)
        if g is None:
            continue
        cx = x + ci * 6 * scale
        for r, row in enumerate(g):
            for c, bit in enumerate(row):
                if bit == "1":
                    cv.rect(cx + c * scale, y + r * scale, scale, scale, color)
                    if bold:
                        cv.rect(cx + c * scale + 1, y + r * scale, scale, scale, color)
    return w

def wrap(s, max_chars):
    """Greedy word wrap to a list of lines, each <= max_chars."""
    lines, cur = [], ""
    for word in s.split(" "):
        if cur and len(cur) + 1 + len(word) > max_chars:
            lines.append(cur)
            cur = word
        else:
            cur = (cur + " " + word) if cur else word
    if cur:
        lines.append(cur)
    return lines

def draw_block(cv, x, y, lines, scale, color, leading=None, bold=False):
    """Draw wrapped lines; returns y after the last line."""
    lh = leading if leading is not None else 7 * scale + 3
    for ln in lines:
        draw_text(cv, x, y, ln, scale, color, bold=bold)
        y += lh
    return y

# ---------------------------------------------------------------- symbols
# Small original pictograms drawn with canvas primitives, ~30x30 px.
def sym_flag(cv, x, y, s, c):
    cv.vline(x + 3, y + 2, 24, c, 2)
    cv.polygon([(x + 5, y + 3), (x + 24, y + 8), (x + 5, y + 14)], c)

def sym_thermo(cv, x, y, s, c):
    cv.rect(x + 11, y + 2, 8, 16, c)
    cv.circle(x + 15, y + 22, 7, c)
    cv.rect(x + 13, y + 10, 4, 9, NAVY2)
    cv.circle(x + 15, y + 22, 3, NAVY2)

def sym_boat(cv, x, y, s, c):
    cv.polygon([(x + 4, y + 18), (x + 26, y + 18), (x + 22, y + 26), (x + 8, y + 26)], c)
    cv.line(x + 15, y + 4, x + 15, y + 17, c)
    cv.polygon([(x + 17, y + 5), (x + 17, y + 16), (x + 26, y + 16)], c)
    cv.line(x + 2, y + 28, x + 28, y + 28, c)

def sym_rocket(cv, x, y, s, c):
    cv.polygon([(x + 15, y + 1), (x + 21, y + 12), (x + 15, y + 17), (x + 9, y + 12)], c)
    cv.polygon([(x + 9, y + 12), (x + 5, y + 20), (x + 10, y + 16)], c)
    cv.polygon([(x + 21, y + 12), (x + 25, y + 20), (x + 20, y + 16)], c)
    cv.polygon([(x + 12, y + 18), (x + 18, y + 18), (x + 15, y + 27)], RED)

def sym_chip(cv, x, y, s, c):
    cv.rect(x + 8, y + 8, 14, 14, c)
    cv.rect(x + 12, y + 12, 6, 6, NAVY2)
    for px in (10, 15, 20):
        cv.vline(x + px, y + 2, 5, c, 2)
        cv.vline(x + px, y + 23, 5, c, 2)
        cv.hline(x + 2, y + px, 5, c, 2)
        cv.hline(x + 23, y + px, 5, c, 2)

def sym_waves(cv, x, y, s, c):
    for yy in (8, 15, 22):
        cv.line(x + 3, y + yy, x + 9, y + yy - 3, c)
        cv.line(x + 9, y + yy - 3, x + 15, y + yy, c)
        cv.line(x + 15, y + yy, x + 21, y + yy - 3, c)
        cv.line(x + 21, y + yy - 3, x + 27, y + yy, c)

def sym_burst(cv, x, y, s, c):
    cx, cy = x + 15, y + 15
    for ang in range(0, 360, 30):
        import math
        r1, r2 = 5, 13
        a = math.radians(ang)
        cv.line(int(cx + r1 * math.cos(a)), int(cy + r1 * math.sin(a)),
                int(cx + r2 * math.cos(a)), int(cy + r2 * math.sin(a)), c)
    cv.circle(cx, cy, 4, c)

def sym_ballot(cv, x, y, s, c):
    cv.rect(x + 5, y + 6, 20, 16, c)
    cv.rect(x + 8, y + 9, 14, 10, NAVY2)
    cv.line(x + 11, y + 15, x + 14, y + 18, GOLD)
    cv.line(x + 14, y + 18, x + 20, y + 10, GOLD)

def sym_bars(cv, x, y, s, c):
    cv.rect(x + 4, y + 18, 5, 9, c)
    cv.rect(x + 12, y + 12, 5, 15, c)
    cv.rect(x + 20, y + 5, 5, 22, c)
    cv.line(x + 2, y + 28, x + 28, y + 28, c)

def sym_note(cv, x, y, s, c):
    cv.circle(x + 10, y + 21, 5, c)
    cv.vline(x + 15, y + 5, 17, c, 2)
    cv.line(x + 15, y + 5, x + 24, y + 9, c)
    cv.line(x + 24, y + 9, x + 24, y + 16, c)

def sym_globe(cv, x, y, s, c):
    cv.circle(x + 15, y + 15, 12, c, fill=False)
    cv.line(x + 3, y + 15, x + 27, y + 15, c)
    cv.line(x + 15, y + 3, x + 15, y + 27, c)
    cv.line(x + 6, y + 8, x + 24, y + 8, c)
    cv.line(x + 6, y + 22, x + 24, y + 22, c)

def sym_mountain(cv, x, y, s, c):
    cv.polygon([(x + 2, y + 26), (x + 12, y + 8), (x + 20, y + 26)], c)
    cv.polygon([(x + 12, y + 20), (x + 20, y + 6), (x + 28, y + 26)], c)

SYMBOLS = {"flag": sym_flag, "thermo": sym_thermo, "boat": sym_boat,
           "rocket": sym_rocket, "chip": sym_chip, "waves": sym_waves,
           "burst": sym_burst, "ballot": sym_ballot, "bars": sym_bars,
           "note": sym_note, "globe": sym_globe, "mountain": sym_mountain}

# ---------------------------------------------------------------- world map
# Hand-authored simplified continent outlines, (lon, lat) degrees.
# Equirectangular projection inside the map frame; iterated visually.
NORTH_AMERICA = [(-168,66),(-165,60),(-158,58),(-152,60),(-140,60),(-135,58),
 (-130,54),(-125,49),(-124,42),(-120,34),(-114,29),(-110,24),(-105,20),
 (-97,16),(-94,17),(-90,14),(-86,12),(-83,9),(-79,9),(-81,13),(-84,16),
 (-87,21),(-90,21),(-91,19),(-97,26),(-93,30),(-89,30),(-84,30),(-81,25),
 (-80,32),(-76,35),(-74,40),(-70,42),(-68,45),(-65,44),(-60,47),(-55,47),
 (-53,50),(-55,52),(-60,55),(-65,60),(-68,58),(-78,62),(-85,66),(-92,66),
 (-95,69),(-110,68),(-125,70),(-140,70),(-155,71),(-165,68)]
GREENLAND = [(-45,60),(-40,64),(-32,68),(-22,70),(-20,74),(-25,78),(-40,80),
 (-58,76),(-55,72),(-52,66),(-48,62)]
SOUTH_AMERICA = [(-79,9),(-77,4),(-80,-3),(-81,-6),(-77,-12),(-72,-18),
 (-70,-23),(-70,-30),(-72,-37),(-73,-44),(-74,-50),(-70,-54),(-66,-55),
 (-68,-50),(-65,-45),(-62,-41),(-58,-35),(-52,-32),(-48,-28),(-41,-23),
 (-39,-17),(-35,-9),(-35,-6),(-40,-3),(-44,-2),(-50,0),(-53,4),(-58,6),
 (-62,9),(-68,11),(-72,12),(-77,8)]
AFRICA = [(-17,15),(-17,21),(-15,27),(-10,31),(-6,35),(0,36),(10,37),(11,34),
 (15,32),(20,32),(25,32),(30,31),(32,31),(34,27),(37,22),(39,18),(43,12),
 (48,11),(51,12),(51,10),(46,5),(42,0),(40,-5),(40,-10),(39,-15),(36,-20),
 (33,-26),(28,-33),(20,-35),(17,-32),(15,-27),(13,-20),(12,-15),(13,-10),
 (9,-4),(9,4),(6,4),(-8,4),(-13,8),(-17,12)]
EURASIA = [(-10,36),(-9,43),(-2,44),(-4,48),(0,51),(5,53),(8,57),(12,58),
 (18,56),(21,55),(24,58),(28,60),(30,62),(35,64),(40,66),(45,68),(55,68),
 (65,69),(70,72),(75,73),(80,73),(90,75),(100,77),(110,74),(120,73),
 (130,72),(140,72),(150,70),(158,69),(162,66),(170,66),(178,65),(180,66),
 (180,60),(170,60),(162,58),(158,53),(156,51),(150,59),(142,55),(140,50),
 (135,43),(130,42),(127,40),(122,38),(120,32),(122,28),(118,25),(112,22),
 (108,18),(105,10),(103,7),(100,7),(98,10),(94,16),(92,21),(89,22),
 (86,20),(80,15),(77,8),(75,12),(72,20),(68,23),(66,25),(61,25),(57,26),
 (54,27),(52,28),(50,29),(48,30),(44,29),(40,31),(36,36),(33,36),(30,36),
 (27,37),(23,36),(20,39),(19,42),(15,44),(12,44),(8,44),(3,43),(0,40),
 (-2,37),(-6,36),(-9,37)]
AUSTRALIA = [(113,-22),(114,-30),(115,-35),(118,-35),(124,-33),(129,-32),
 (132,-32),(135,-35),(138,-35),(140,-38),(145,-38),(150,-37),(153,-32),
 (153,-27),(150,-22),(146,-19),(142,-11),(142,-15),(136,-12),(132,-12),
 (130,-13),(126,-14),(122,-17),(118,-20),(114,-22)]
SUMATRA = [(95,5),(100,0),(104,-4),(106,-6),(101,-2),(97,3)]
BORNEO = [(109,1),(114,4),(118,2),(117,-3),(112,-4),(109,-1)]
JAVA = [(105,-6),(110,-7),(114,-8),(114,-7),(106,-6)]
NEW_GUINEA = [(131,-1),(136,-2),(141,-3),(146,-6),(150,-8),(147,-9),
 (142,-8),(138,-8),(132,-4)]
JAPAN = [(130,31),(132,33),(135,34),(137,35),(139,35),(141,38),(141,41),
 (143,42),(145,44),(142,44),(140,40),(139,37),(136,34),(133,34),(130,33)]
UK = [(-5,50),(-3,53),(-5,56),(-3,58),(-1,57),(0,53),(1,51),(-2,50)]
MADAGASCAR = [(44,-16),(47,-15),(50,-16),(48,-20),(45,-25),(43,-22),(43,-18)]
NEW_ZEALAND = [(167,-45),(170,-43),(173,-41),(175,-38),(178,-38),(176,-40),
 (174,-42),(170,-44),(167,-46)]
ICELAND = [(-22,64),(-18,63),(-14,64),(-15,66),(-20,66),(-24,65)]
CONTINENTS = [NORTH_AMERICA, GREENLAND, SOUTH_AMERICA, AFRICA, EURASIA,
              AUSTRALIA, SUMATRA, BORNEO, JAVA, NEW_GUINEA, JAPAN, UK,
              MADAGASCAR, NEW_ZEALAND, ICELAND]

# Inland seas / bays cut back into the landmass (drawn in ocean colour).
MEDITERRANEAN = [(-5,36),(3,38),(10,38),(12,37),(16,39),(19,40),(22,37),
 (26,36),(30,36),(34,36),(36,36),(36,33),(33,31),(30,31),(27,32),
 (22,33),(19,32),(15,32),(11,33),(8,34),(3,37),(-1,36),(-5,35)]
BLACK_SEA = [(28,41),(33,41),(36,42),(39,41),(41,42),(39,44),(35,45),
 (31,44),(28,43)]
CASPIAN = [(47,37),(50,37),(52,39),(53,42),(51,45),(50,47),(49,44),
 (47,42),(47,39)]
RED_SEA = [(32,31),(35,29),(38,24),(40,20),(42,16),(43,13),(39,15),
 (37,20),(35,25),(33,28)]
PERSIAN_GULF = [(48,30),(52,29),(55,27),(56,26),(52,26),(50,28),(48,29)]
HUDSON_BAY = [(-78,55),(-82,58),(-85,60),(-88,62),(-92,62),(-94,60),
 (-92,57),(-88,55),(-84,54),(-80,54)]
SEAS = [MEDITERRANEAN, BLACK_SEA, CASPIAN, RED_SEA, PERSIAN_GULF, HUDSON_BAY]

def draw_map(cv, x0, y0, w, h):
    """Equirectangular world map, lon -180..180, lat 84..-60."""
    def px(lon, lat):
        return (x0 + int((lon + 180) / 360 * w),
                y0 + int((84 - lat) / 144 * h))
    # graticule
    for lon in range(-150, 181, 30):
        gx, _ = px(lon, 0)
        cv.vline(gx, y0, h, (16, 40, 70), 1)
    for lat in range(-60, 85, 30):
        _, gy = px(0, lat)
        cv.hline(x0, gy, w, (16, 40, 70), 1)
    # land
    for poly in CONTINENTS:
        cv.polygon([px(lon, lat) for lon, lat in poly], LAND, LAND_LINE)
    # seas cut back into the land
    for sea in SEAS:
        cv.polygon([px(lon, lat) for lon, lat in sea], NAVY, LAND_LINE)
    # ocean labels
    draw_text(cv, x0 + 130, y0 + 150, "PACIFIC", 2, OCEAN_LABEL)
    draw_text(cv, x0 + 400, y0 + 150, "ATLANTIC", 2, OCEAN_LABEL)
    draw_text(cv, x0 + 560, y0 + 198, "INDIAN", 2, OCEAN_LABEL)
    return px

# Numbered story markers: (number, lon, lat, urgent?)
MARKERS = [
    (1, 30.5, 50.4, True),    # Kyiv
    (2, 116.4, 39.9, False),  # Beijing
    (3, -15.0, 20.9, True),   # Nouadhibou, Mauritania
    (4, 85.3, 27.7, False),   # Nepal
    (5, 151.0, -32.7, False), # Hunter Valley, Australia
    (6, 46.7, 24.6, True),    # Riyadh
    (7, -72.3, 18.5, False),  # Port-au-Prince, Haiti
    (8, 127.0, 37.5, False),  # Seoul
    (9, -77.0, 38.9, False),  # Washington DC
    (10, 4.4, 50.8, False),   # Brussels
    (11, 34.5, 31.5, True),   # Gaza
    (12, -117.0, 32.5, False),# Tijuana / Baja
]

def draw_markers(cv, px):
    for num, lon, lat, urgent in MARKERS:
        mx, my = px(lon, lat)
        col = RED if urgent else GOLD
        cv.circle(mx, my, 11, col)
        cv.circle(mx, my, 11, NAVY, fill=False)
        draw_text(cv, mx, my - 7, str(num), 2, NAVY, bold=True, align="center")

# ---------------------------------------------------------------- content
# All copy verified against real reporting on 3-4 Dec 2026 (research.md).
PANELS = [
    dict(num=2, tag="EAST ASIA", symbol="flag",
         headline="KIM ENDS FIRST CHINA STATE VISIT SINCE 1982",
         body="Three days of talks with Xi in Beijing and Tianjin.",
         foot="DIPLOMACY · DEC 1-3"),
    dict(num=None, tag="GLOBAL · CLIMATE", symbol="thermo",
         headline="NOVEMBER: FIRST MONTH EVER PAST 2°C",
         body="Copernicus: November averaged +2.05°C over pre-industrial times.",
         foot="CLIMATE · NOVEMBER 2026"),
    dict(num=3, tag="WEST AFRICA", symbol="boat",
         headline="224 FEARED DEAD AS MIGRANT BOAT SINKS",
         body="Boat left Senegal on Nov 19; 171 survived off Mauritania.",
         foot="MIGRATION · DEC 1"),
    dict(num=None, tag="GLOBAL · SCIENCE", symbol="rocket",
         headline="EUROPA CLIPPER SWINGS PAST EARTH",
         body="NASA probe passes 3,200 km off Africa's west coast.",
         foot="SCIENCE · DEC 3"),
    dict(num=9, tag="WASHINGTON", symbol="chip",
         headline="NVIDIA CHIEF GRILLED ON CHINA CHIPS",
         body="Huang concedes chips were smuggled to China in a Senate hearing.",
         foot="TECHNOLOGY · DEC 3"),
    dict(num=4, tag="SOUTH ASIA", symbol="waves",
         headline="NEPAL: 5,366 DEAD IN AUGUST FLOOD",
         body="Government declares 3,915 missing dead; 623 were foreigners.",
         foot="DISASTER · DEC 3"),
]

# Timeline cells: (marker number or None, place, text)
TIMELINE = [
    (5, "SYDNEY", "Biggest NSW coal extension OK'd"),
    (6, "RIYADH", "Missile debris hits tower; 4 hurt"),
    (7, "PORT-AU-PRINCE", "Forces retake Carrefour from gangs"),
    (8, "SEOUL", "Ex-first lady's 5-year term upheld"),
    (9, "WASHINGTON", "Epstein files bill heads to Trump"),
    (10, "BRUSSELS", "EU adopts first fusion strategy"),
    (11, "GAZA", "Winter storm floods 20,000 tents"),
    (12, "TIJUANA", "Baja floods: 649 emergencies"),
    (None, "PHNOM PENH", "Cambodia seizes 3 N. Korean ships"),
    (None, "KAMPALA", "State burial for Jose Chameleon"),
    (None, "SUVA", "Fiji drought leaves 92 villages dry"),
    (None, "EUROPA LEAGUE", "Bournemouth stay perfect in Europe"),
]

TOP_HEADLINE = "RUSSIAN MISSILE HITS KYIV MALL: 4 KILLED"
TOP_BODY = ("Second day of strikes on the capital: 24 killed on Dec 2, "
            "the German embassy damaged, and Berlin summons Moscow's envoy.")

# ---------------------------------------------------------------- layout
MX = 24            # left/right margin
CW = 976           # content width

def draw_panel(cv, x, y, w, h, p):
    cv.rect(x, y, w, h, NAVY2)
    cv.hline(x, y, w, GOLD, 2)
    tag_x = x + 10
    if p["num"] is not None:
        cv.circle(x + 15, y + 21, 10, GOLD)
        draw_text(cv, x + 15, y + 14, str(p["num"]), 2, NAVY, bold=True,
                  align="center")
        tag_x = x + 32
    draw_text(cv, tag_x, y + 14, p["tag"], 2, GOLD, bold=True)
    SYMBOLS[p["symbol"]](cv, x + w - 36, y + 8, 1, GOLD)
    hl = wrap(p["headline"], 24)
    yy = draw_block(cv, x + 10, y + 38, hl, 2, IVORY, leading=17, bold=True)
    body = wrap(p["body"], 24)
    draw_block(cv, x + 10, yy + 6, body, 2, IVORY_DIM, leading=17)
    cv.hline(x + 10, y + h - 28, w - 20, GOLD_FAINT, 1)
    draw_text(cv, x + 10, y + h - 22, p["foot"], 2, GOLD_DIM)

def draw_timeline_cell(cv, x, y, w, num, place, text):
    if num is not None:
        r = 11 if num >= 10 else 8
        cx = x + r + 1
        cv.circle(cx, y + 7, r, GOLD)
        draw_text(cv, cx, y, str(num), 2, NAVY, bold=True, align="center")
        draw_text(cv, cx + r + 5, y, place, 2, GOLD, bold=True)
    else:
        cv.circle(x + 9, y + 7, 3, GOLD)
        draw_text(cv, x + 20, y, place, 2, GOLD, bold=True)
    lines = wrap(text, max(10, (w - 4) // 12))
    draw_block(cv, x + 2, y + 17, lines[:2], 2, IVORY_DIM, leading=15)

def render():
    cv = Canvas(W, H, NAVY)
    # masthead
    cv.hline(MX, 12, CW, GOLD, 2)
    draw_text(cv, 512, 20, "WORLD PULSE 2026", 7, IVORY, bold=True, align="center")
    draw_text(cv, 512, 76, "THE WORLD IN ONE DAY — THURSDAY, DECEMBER 03, 2026",
              2, GOLD, align="center")
    cv.hline(MX, 98, CW, GOLD, 1)
    # map
    cv.frame(MX, 108, CW, 260, GOLD, 1)
    px = draw_map(cv, MX + 2, 110, CW - 4, 256)
    draw_markers(cv, px)
    cv.rect(MX + 6, 114, 238, 20, NAVY2)
    draw_text(cv, MX + 12, 119, "THE DAY ON THE MAP", 2, GOLD, bold=True)
    note = "NUMBERS MATCH THE STORIES BELOW"
    cv.rect(1000 - 12 - text_w(note, 2), 342, text_w(note, 2) + 12, 20, NAVY2)
    draw_text(cv, 994, 347, note, 2, GOLD_DIM, align="right")
    # top story
    cv.circle(36, 385, 11, RED)
    draw_text(cv, 36, 378, "1", 2, IVORY, bold=True, align="center")
    draw_text(cv, 54, 378, "TOP STORY — KYIV, UKRAINE", 2, RED, bold=True)
    draw_text(cv, MX, 396, TOP_HEADLINE, 3, IVORY, bold=True)
    body = wrap(TOP_BODY, 81)
    draw_block(cv, MX, 422, body, 2, IVORY_DIM, leading=17)
    cv.hline(MX, 462, CW, GOLD, 1)
    # panels: 3 cols x 2 rows
    pw = (CW - 24) // 3
    ph = 168
    for i, p in enumerate(PANELS):
        col, row = i % 3, i // 3
        draw_panel(cv, MX + col * (pw + 12), 472 + row * (ph + 8),
                   pw, ph, p)
    # timeline
    draw_text(cv, MX, 824, "ALSO TODAY", 2, GOLD, bold=True)
    cv.hline(MX + 110, 830, CW - 110, GOLD_FAINT, 1)
    tw = (CW - 36) // 4
    for i, (num, place, text) in enumerate(TIMELINE):
        col, row = i % 4, i // 4
        draw_timeline_cell(cv, MX + col * (tw + 12), 844 + row * 52,
                           tw, num, place, text)
    # footer
    cv.hline(MX, 1000, CW, GOLD, 1)
    draw_text(cv, 512, 1006,
              "GLOBAL NEWS ROUNDUP — THURSDAY, DECEMBER 03, 2026",
              2, GOLD, align="center")
    return cv

def main():
    outdir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(outdir, exist_ok=True)
    cv = render()
    path = os.path.join(outdir, "entry.png")
    write_png(path, bytes(cv.px), W, H)
    size = os.path.getsize(path)
    print(f"wrote {path} {W}x{H} {size} bytes")
    return 0

if __name__ == "__main__":
    sys.exit(main())
