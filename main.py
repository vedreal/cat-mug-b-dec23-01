#!/usr/bin/env python3
"""The Cat Clearly Did Not Knock Over That Mug.

Draws one square 1024x1024 picture: a wide-eyed orange tabby sitting
very calmly beside a toppled red coffee mug, with a spreading coffee
spill and a trail of paw prints leading straight back to the cat.

Rendering uses Pillow when available (supersampled for clean edges)
and falls back to a small pure-stdlib rasteriser + PNG encoder, so
the program runs in a bare sandbox either way.
"""
import math
import os
import struct
import sys
import zlib

try:
    from PIL import Image, ImageDraw
    HAVE_PIL = True
except Exception:  # pragma: no cover - exercised by hiding PIL
    HAVE_PIL = False

SIZE = 1024
SS = 2  # supersampling factor on the Pillow path

# palette
INK = (74, 44, 32)
WALL_TOP = (253, 238, 205)
WALL_BOT = (247, 205, 155)
GLOW = (255, 247, 218)  # warm halo behind the very innocent cat
TABLE = (166, 106, 62)
TABLE_DARK = (140, 86, 47)
TABLE_LINE = (120, 70, 38)
FUR = (242, 151, 63)
FUR_DARK = (205, 106, 38)
FUR_LIGHT = (252, 183, 106)
CREAM = (255, 240, 214)
PINK = (244, 141, 150)
PINK_DARK = (214, 96, 110)
EYE_WHITE = (255, 253, 247)
PUPIL = (38, 28, 24)
IRIS = (64, 138, 92)
MUG = (204, 48, 49)
MUG_DARK = (158, 32, 38)
MUG_LIGHT = (232, 92, 84)
COFFEE = (74, 40, 20)
COFFEE_LIGHT = (122, 74, 38)
COFFEE_SHINE = (202, 144, 88)  # sheen on the evidence (the spill)


# ---------------------------------------------------------------- canvas
class Canvas:
    """Tiny shared drawing surface: polygons, ellipses, thick lines."""

    def __init__(self):
        self.use_pil = HAVE_PIL and not os.environ.get("CAT_MUG_NO_PIL")
        if self.use_pil:
            self.img = Image.new("RGBA", (SIZE * SS, SIZE * SS), (255, 255, 255, 255))
            self.draw = ImageDraw.Draw(self.img)
        else:
            self.px = bytearray(SIZE * SIZE * 3)

    # -- low level -----------------------------------------------------
    def _blend_px(self, x, y, color):
        if not (0 <= x < SIZE and 0 <= y < SIZE):
            return
        a = color[3] / 255.0 if len(color) > 3 else 1.0
        i = (y * SIZE + x) * 3
        if a >= 1.0:
            self.px[i:i + 3] = bytes(color[:3])
        else:
            for c in range(3):
                self.px[i + c] = int(self.px[i + c] * (1 - a) + color[c] * a)

    def _fill_poly_stdlib(self, pts, color):
        ys = [p[1] for p in pts]
        y0, y1 = max(0, int(min(ys))), min(SIZE - 1, int(max(ys)) + 1)
        n = len(pts)
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            nodes = []
            for i in range(n):
                x1, y1e = pts[i]
                x2, y2e = pts[(i + 1) % n]
                if (y1e <= yc < y2e) or (y2e <= yc < y1e):
                    nodes.append(x1 + (yc - y1e) / (y2e - y1e) * (x2 - x1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                xa, xb = int(nodes[i]), int(nodes[i + 1])
                for x in range(max(0, xa), min(SIZE - 1, xb) + 1):
                    self._blend_px(x, y, color)

    def poly(self, pts, fill=None, outline=None, width=4):
        if self.use_pil:
            scaled = [(x * SS, y * SS) for x, y in pts]
            if fill is not None and len(fill) > 3 and fill[3] < 255:
                overlay = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
                ImageDraw.Draw(overlay).polygon(scaled, fill=fill)
                self.img.alpha_composite(overlay)
                self.draw = ImageDraw.Draw(self.img)
            elif fill is not None:
                self.draw.polygon(scaled, fill=fill)
            if outline is not None:
                self.draw.line(scaled + [scaled[0]], fill=outline,
                               width=int(width * SS), joint="curve")
        else:
            if fill is not None:
                self._fill_poly_stdlib(pts, fill)
            if outline is not None:
                self.line(pts + [pts[0]], outline, width)

    def ellipse(self, cx, cy, rx, ry, fill=None, outline=None, width=4, rot=0.0):
        self.poly(ellipse_pts(cx, cy, rx, ry, rot), fill, outline, width)

    def line(self, pts, color, width=4):
        if self.use_pil:
            scaled = [(x * SS, y * SS) for x, y in pts]
            self.draw.line(scaled, fill=color, width=int(width * SS), joint="curve")
            r = width * SS / 2
            for x, y in (scaled[0], scaled[-1]):
                self.draw.ellipse([x - r, y - r, x + r, y + r], fill=color)
        else:
            r = width / 2
            for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
                steps = max(1, int(math.hypot(x2 - x1, y2 - y1) / max(1.0, r * 0.7)))
                for s in range(steps + 1):
                    t = s / steps
                    self._fill_poly_stdlib(
                        ellipse_pts(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, r, steps=14),
                        color)

    def save(self, path):
        if self.use_pil:
            out = self.img.convert("RGB").resize((SIZE, SIZE), Image.LANCZOS)
            out.save(path, "PNG", optimize=True)
        else:
            raw = b"".join(b"\x00" + bytes(self.px[y * SIZE * 3:(y + 1) * SIZE * 3])
                           for y in range(SIZE))

            def chunk(tag, data):
                c = struct.pack(">I", len(data)) + tag + data
                return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

            png = (b"\x89PNG\r\n\x1a\n"
                   + chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
                   + chunk(b"IDAT", zlib.compress(raw, 9))
                   + chunk(b"IEND", b""))
            with open(path, "wb") as fh:
                fh.write(png)


# ---------------------------------------------------------------- shapes
def ellipse_pts(cx, cy, rx, ry, rot=0.0, steps=64):
    ca, sa = math.cos(rot), math.sin(rot)
    pts = []
    for i in range(steps):
        t = 2 * math.pi * i / steps
        x, y = rx * math.cos(t), ry * math.sin(t)
        pts.append((cx + x * ca - y * sa, cy + x * sa + y * ca))
    return pts


def bezier(p0, p1, p2, p3, steps=28):
    pts = []
    for i in range(steps + 1):
        t = i / steps
        u = 1 - t
        pts.append((u**3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t**3 * p3[0],
                    u**3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t**3 * p3[1]))
    return pts


def blob(cx, cy, radii, squash=1.0):
    """Organic closed blob from per-angle radii."""
    pts = []
    n = len(radii)
    for i in range(n * 6):
        t = 2 * math.pi * i / (n * 6)
        f = i / 6
        a, b = radii[int(f) % n], radii[(int(f) + 1) % n]
        r = a + (b - a) * (0.5 - 0.5 * math.cos(math.pi * (f - int(f))))
        pts.append((cx + r * math.cos(t), cy + r * squash * math.sin(t)))
    return pts


def paw_print(cv, cx, cy, scale, rot, color):
    ca, sa = math.cos(rot), math.sin(rot)

    def place(dx, dy, rx, ry):
        cv.ellipse(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca,
                   rx * scale, ry * scale, fill=color, rot=rot)

    place(0, 8, 17, 14)
    for dx, dy in ((-20, -8), (-7, -15), (7, -15), (20, -8)):
        place(dx, dy, 7, 9)


# ---------------------------------------------------------------- scene
def draw_scene(cv):
    # wall: warm vertical gradient + soft glow behind the cat
    strips = 64
    for i in range(strips):
        t = i / (strips - 1)
        col = tuple(int(WALL_TOP[c] + (WALL_BOT[c] - WALL_TOP[c]) * t) for c in range(3))
        y0, y1 = i * SIZE / strips, (i + 1) * SIZE / strips + 1
        cv.poly([(0, y0), (SIZE, y0), (SIZE, y1), (0, y1)], fill=col)
    cv.ellipse(380, 400, 345, 345, fill=GLOW + (110,))
    cv.ellipse(380, 400, 268, 268, fill=GLOW + (90,))
    # one quiet picture frame, upper right, so the wall reads as a home
    cv.poly([(742, 92), (946, 92), (946, 252), (742, 252)], fill=(255, 248, 228), outline=(150, 96, 58), width=10)
    cv.ellipse(844, 158, 34, 34, fill=(247, 190, 90))
    cv.poly([(758, 236), (828, 168), (884, 216), (918, 186), (930, 236)], fill=(140, 178, 132))

    # tabletop
    cv.poly([(0, 700), (SIZE, 700), (SIZE, SIZE), (0, SIZE)], fill=TABLE)
    cv.poly([(0, 700), (SIZE, 700), (SIZE, 728), (0, 728)], fill=TABLE_DARK)
    for y, w in ((790, 4), (880, 5), (968, 6)):
        cv.line([(0, y), (SIZE, y - 14)], TABLE_LINE, w)
    for x in (150, 470, 830):
        cv.line([(x, 728), (x - 60, SIZE)], TABLE_LINE, 4)
    cv.line([(0, 700), (SIZE, 700)], INK, 5)

    # soft shadows
    cv.ellipse(375, 925, 265, 52, fill=(90, 48, 22, 95))
    cv.ellipse(795, 905, 215, 44, fill=(90, 48, 22, 95))

    # ---- coffee spill first, so the mug can sit in it with its mouth
    # fully visible; the puddle spreads toward the viewer and the cat ----
    spill = blob(682, 934, [330, 282, 224, 178, 208, 262, 318, 300, 238, 252, 306, 336],
                 squash=0.36)
    cv.poly(spill, fill=COFFEE, outline=(52, 28, 14), width=5)
    inner = blob(664, 924, [268, 228, 178, 140, 164, 212, 258, 242, 188, 202, 250, 272],
                 squash=0.34)
    cv.poly(inner, fill=COFFEE_LIGHT)
    cv.line(bezier((492, 952), (612, 898), (756, 900), (888, 934)), COFFEE_SHINE, 10)
    cv.line(bezier((548, 986), (664, 950), (780, 954), (862, 980)), COFFEE_SHINE, 6)
    for cx, cy, r in ((352, 962, 12), (962, 908, 10), (452, 892, 9), (930, 978, 12)):
        cv.ellipse(cx, cy, r, r * 0.62, fill=COFFEE)

    # ---- toppled mug, mouth facing the spill ----
    # handle first, arcing above the body
    handle = bezier((790, 712), (800, 618), (905, 600), (918, 700), steps=36)
    cv.line(handle, MUG_DARK, 40)
    cv.line(handle, MUG, 28)
    cv.line(bezier((792, 706), (806, 628), (898, 612), (910, 694), steps=36),
            MUG_LIGHT, 8)
    # body: from mouth (left) to base (right)
    body = (bezier((688, 700), (790, 682), (862, 690), (892, 716))
            + bezier((892, 716), (918, 790), (918, 838), (892, 888))[1:]
            + bezier((892, 888), (800, 910), (735, 905), (688, 892))[1:])
    cv.poly(body, fill=MUG, outline=INK, width=7)
    # cream stripe + shading + highlight along the body
    cv.poly([(742, 700), (792, 694), (792, 902), (742, 900)], fill=CREAM)
    cv.poly([(742, 700), (792, 694), (792, 902), (742, 900)], fill=(0, 0, 0, 0))
    shade = (bezier((688, 848), (790, 884), (862, 880), (892, 852))
             + bezier((892, 852), (900, 880), (896, 888), (892, 888))[1:]
             + bezier((892, 888), (800, 910), (735, 905), (688, 892))[1:])
    cv.poly(shade, fill=MUG_DARK + (120,))
    cv.line(bezier((712, 728), (800, 706), (858, 714), (884, 742)), MUG_LIGHT, 14)
    # mouth: rim, dark interior, coffee still inside, drip escaping
    cv.ellipse(688, 796, 58, 100, fill=CREAM, outline=INK, width=7)
    cv.ellipse(686, 796, 44, 86, fill=COFFEE)
    cv.ellipse(678, 752, 26, 34, fill=COFFEE_LIGHT)
    cv.line(bezier((672, 862), (650, 892), (628, 902), (596, 908)), COFFEE, 16)
    cv.ellipse(700, 888, 10, 15, fill=COFFEE)

    draw_cat(cv)

    # paw prints in the spill, trailing back to the suspect
    paw_print(cv, 648, 938, 1.05, -0.6, (228, 186, 134))
    paw_print(cv, 772, 968, 0.95, -0.25, (228, 186, 134))

    # steam still rising: it *just* happened
    for x0, sway in ((706, -22), (782, 20)):
        steam = bezier((x0, 656), (x0 + sway, 592), (x0 - sway, 540), (x0 + sway // 2, 474),
                       steps=36)
        cv.line(steam, (255, 252, 244), 15)
        cv.line(steam, (232, 218, 196), 5)


def draw_cat(cv):
    # tail curling around the right side, tip suspiciously near the spill
    tail = bezier((520, 860), (640, 905), (640, 800), (548, 742), steps=40)
    cv.line(tail, INK, 62)
    cv.line(tail, FUR, 48)
    for t in (0.18, 0.42, 0.66):
        i = int(t * (len(tail) - 1))
        x, y = tail[i]
        cv.line([(x - 16, y - 18), (x + 18, y + 16)], FUR_DARK, 13)
    cv.ellipse(548, 738, 30, 30, fill=CREAM, outline=INK, width=5)

    # haunches + pear-shaped sitting body
    cv.ellipse(232, 812, 108, 122, fill=FUR, outline=INK, width=7)
    cv.ellipse(512, 812, 104, 118, fill=FUR, outline=INK, width=7)
    body = (bezier((372, 520), (500, 540), (548, 680), (540, 830))
            + bezier((540, 830), (532, 918), (452, 946), (372, 946))[1:]
            + bezier((372, 946), (292, 946), (212, 918), (204, 830))[1:]
            + bezier((204, 830), (196, 680), (244, 540), (372, 520))[1:])
    cv.poly(body, fill=FUR, outline=INK, width=7)
    # cream chest
    chest = (bezier((372, 585), (438, 610), (458, 720), (446, 838))
             + bezier((446, 838), (436, 912), (308, 912), (298, 838))[1:]
             + bezier((298, 838), (286, 720), (306, 610), (372, 585))[1:])
    cv.poly(chest, fill=CREAM)
    # flank stripes
    for x, y, dx in ((238, 640, -8), (232, 716, -10), (508, 640, 8), (514, 716, 10)):
        cv.line([(x, y), (x + dx, y + 58)], FUR_DARK, 15)

    # hind paws peeking out, front legs planted neatly together
    for cx in (216, 530):
        cv.ellipse(cx, 936, 58, 28, fill=FUR_LIGHT, outline=INK, width=6)
        for dx in (-18, 6):
            cv.line([(cx + dx, 920), (cx + dx, 940)], INK, 5)
    for cx in (326, 412):
        leg = (bezier((cx - 33, 905), (cx - 36, 800), (cx - 30, 752), (cx, 748))
               + bezier((cx, 748), (cx + 30, 752), (cx + 36, 800), (cx + 33, 905))[1:])
        cv.poly(leg, fill=FUR_LIGHT, outline=INK, width=6)
        cv.ellipse(cx, 920, 42, 27, fill=CREAM, outline=INK, width=6)
        for dx in (-14, 14):
            cv.line([(cx + dx, 906), (cx + dx, 926)], INK, 5)

    # raised right paw: the "who, me?" gesture, coffee on the pads
    arm = bezier((486, 646), (574, 624), (612, 556), (606, 490), steps=32)
    cv.line(arm, INK, 72)
    cv.line(arm, FUR, 56)
    cv.ellipse(606, 462, 52, 58, fill=CREAM, outline=INK, width=7)
    cv.ellipse(606, 480, 24, 19, fill=PINK)
    for dx, dy in ((-30, 446), (-10, 434), (12, 434), (32, 448)):
        cv.ellipse(606 + dx, dy - 6, 11, 14, fill=PINK)
    cv.ellipse(628, 498, 9, 13, fill=COFFEE)  # the drip that gives it away

    # ears
    for side in (-1, 1):
        bx = 372 + side * 128
        ear = [(bx - side * 66, 300), (bx + side * 26, 128), (bx + side * 96, 268)]
        cv.poly(ear, fill=FUR, outline=INK, width=7)
        inner = [(bx - side * 30, 282), (bx + side * 24, 178), (bx + side * 62, 262)]
        cv.poly(inner, fill=PINK)

    # head
    cv.ellipse(372, 392, 196, 178, fill=FUR, outline=INK, width=8)
    cv.ellipse(300, 300, 118, 82, fill=FUR_LIGHT + (120,))
    # forehead + cheek stripes
    for dx in (-58, 0, 58):
        cv.line([(372 + dx, 232), (372 + dx, 288)], FUR_DARK, 16)
    for side in (-1, 1):
        for dy in (0, 42):
            cv.line([(372 + side * 168, 420 + dy), (372 + side * 118, 434 + dy)],
                    FUR_DARK, 13)
    # muzzle
    cv.ellipse(372, 492, 104, 68, fill=CREAM)
    cv.ellipse(322, 478, 52, 40, fill=CREAM)
    cv.ellipse(422, 478, 52, 40, fill=CREAM)

    # wide innocent eyes, glancing up and away from the mug
    for cx in (292, 452):
        cv.ellipse(cx, 392, 58, 68, fill=EYE_WHITE, outline=INK, width=7)
        cv.ellipse(cx - 20, 366, 30, 36, fill=IRIS)
        cv.ellipse(cx - 22, 364, 19, 26, fill=PUPIL)
        cv.ellipse(cx - 30, 348, 10, 12, fill=(255, 255, 255))
        cv.ellipse(cx - 10, 384, 5, 6, fill=(255, 255, 255))
        # raised brow: pure, unbothered innocence
        brow = bezier((cx - 52, 308), (cx - 20, 284), (cx + 28, 284), (cx + 54, 306),
                      steps=20)
        cv.line(brow, INK, 10)

    # nose + tiny flat "I saw nothing" mouth
    nose = [(348, 462), (396, 462), (372, 490)]
    cv.poly(nose, fill=PINK_DARK, outline=INK, width=5)
    cv.line([(372, 490), (372, 508)], INK, 6)
    cv.line(bezier((372, 508), (356, 524), (338, 524), (326, 512), steps=16), INK, 6)
    cv.line(bezier((372, 508), (388, 524), (406, 524), (418, 512), steps=16), INK, 6)
    # whiskers
    for side in (-1, 1):
        for dy, tilt in ((-16, -22), (4, 0), (24, 22)):
            reach = 228 if side < 0 else 182  # keep clear of the raised paw
            cv.line([(372 + side * 84, 486 + dy),
                     (372 + side * reach, 486 + dy + tilt)], (120, 84, 60), 5)
    # blush: caught, but make it cute
    cv.ellipse(238, 478, 34, 18, fill=PINK + (110,))
    cv.ellipse(506, 478, 34, 18, fill=PINK + (110,))


def main(argv):
    if len(argv) > 1:
        out = argv[1]
    elif os.path.isdir("/output"):
        out = "/output/entry.png"
    else:
        out = "entry.png"
    parent = os.path.dirname(os.path.abspath(out))
    os.makedirs(parent, exist_ok=True)
    cv = Canvas()
    draw_scene(cv)
    cv.save(out)
    print(f"wrote {out} ({os.path.getsize(out)} bytes, "
          f"{'Pillow' if cv.use_pil else 'stdlib fallback'})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
