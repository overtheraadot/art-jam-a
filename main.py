#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — Account A (overtheraa).

A deterministic pure-stdlib (zlib + struct only) PNG writer that draws a
round cream-coloured little robot holding a steaming mug of coffee with
both hands, in a warm morning-kitchen scene. Output: 1024x1024 PNG,
byte-identical across runs (no randomness, no timestamps in the PNG).
Writes to $MAKEFUN_OUTPUT_DIR/entry.png if set, else /output/entry.png.
"""
import os
import struct
import zlib

W = H = 1024


# ---------------------------------------------------------------- PNG writer
def _chunk(ctype, data):
    out = ctype + data
    out += struct.pack(">I", zlib.crc32(out) & 0xFFFFFFFF)
    return struct.pack(">I", len(data)) + out


def write_png(path, pixels):
    """pixels: list of H rows, each a bytes of W*3 RGB bytes."""
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    raw = b"".join(b"\x00" + row for row in pixels)
    png = (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", ihdr)
        + _chunk(b"IDAT", zlib.compress(raw, 9))
        + _chunk(b"IEND", b"")
    )
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "wb") as f:
        f.write(png)
    return png


# ---------------------------------------------------------------- canvas
class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.px = bytearray(w * h * 3)

    def set(self, x, y, rgb):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.px[i:i + 3] = bytes(rgb)

    def fill(self, rgb):
        for i in range(0, len(self.px), 3):
            self.px[i:i + 3] = bytes(rgb)

    def rect(self, x0, y0, x1, y1, rgb):
        for y in range(max(0, y0), min(self.h, y1)):
            for x in range(max(0, x0), min(self.w, x1)):
                self.set(x, y, rgb)

    def rrect(self, x0, y0, x1, y1, r, rgb):
        """Filled rounded rectangle."""
        r = min(r, (x1 - x0) // 2, (y1 - y0) // 2)
        self.rect(x0 + r, y0, x1 - r, y1, rgb)
        self.rect(x0, y0 + r, x1, y1 - r, rgb)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.disc(cx, cy, r, rgb)

    def disc(self, cx, cy, r, rgb):
        r2 = r * r
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int((r2 - dy * dy) ** 0.5) if r2 - dy * dy >= 0 else 0
            for x in range(cx - dx, cx + dx + 1):
                self.set(x, y, rgb)

    def ellipse(self, cx, cy, rx, ry, rgb):
        for y in range(cy - ry, cy + ry + 1):
            dy = (y - cy) / ry
            t = 1.0 - dy * dy
            if t < 0:
                continue
            dx = int(rx * t ** 0.5)
            for x in range(cx - dx, cx + dx + 1):
                self.set(x, y, rgb)

    def ring(self, cx, cy, r_out, r_in, rgb):
        for y in range(cy - r_out, cy + r_out + 1):
            for x in range(cx - r_out, cx + r_out + 1):
                d2 = (x - cx) ** 2 + (y - cy) ** 2
                if r_in * r_in <= d2 <= r_out * r_out:
                    self.set(x, y, rgb)

    def line(self, x0, y0, x1, y1, wdt, rgb):
        """Thick line via stepped discs."""
        steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
        for i in range(steps + 1):
            t = i / steps
            x = int(x0 + (x1 - x0) * t)
            y = int(y0 + (y1 - y0) * t)
            self.disc(x, y, wdt // 2, rgb)

    def rows(self):
        return [bytes(self.px[y * self.w * 3:(y + 1) * self.w * 3])
                for y in range(self.h)]


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


# Palette — soft peach / cream morning kitchen
CREAM = (255, 244, 224)
PEACH = (255, 214, 178)
PEACH_DK = (244, 180, 130)
WARM_BG_TOP = (255, 226, 190)
WARM_BG_BOT = (255, 196, 150)
SUN = (255, 214, 120)
ROBOT = (250, 238, 214)      # cream body
ROBOT_SHADE = (232, 210, 178)
ROBOT_EDGE = (176, 138, 96)
TEAL = (94, 168, 158)        # accent: mug + ear caps
TEAL_DK = (62, 128, 118)
BROWN = (122, 74, 40)        # coffee
BROWN_DK = (90, 52, 26)
EYE = (52, 44, 38)
EYE_HI = (255, 255, 255)
BLUSH = (255, 150, 130)
MUG = (255, 122, 89)         # coral mug
MUG_DK = (224, 92, 62)
STEAM = (255, 255, 255)
TABLE = (214, 158, 104)
TABLE_DK = (188, 128, 76)


# ---------------------------------------------------------------- scene
def draw_scene(c):
    # --- warm vertical-gradient background, few steps for compressibility
    for y in range(H):
        t = y / (H - 1)
        col = lerp(WARM_BG_TOP, WARM_BG_BOT, t * t)
        c.rect(0, y, W, y + 1, col)

    # --- small sun, top-left corner (kept clear of the wall frames)
    for r, col in ((110, (255, 232, 170)), (78, (255, 226, 150))):
        c.disc(150, 140, r, col)
    c.disc(150, 140, 58, SUN)
    for ang in range(0, 360, 45):
        import math
        a = math.radians(ang)
        c.line(int(150 + 76 * math.cos(a)), int(140 + 76 * math.sin(a)),
               int(150 + 100 * math.cos(a)), int(140 + 100 * math.sin(a)),
               12, SUN)

    # --- two small framed pictures on the wall
    c.rrect(700, 120, 900, 260, 18, CREAM)
    c.rrect(712, 132, 888, 248, 12, PEACH)
    c.disc(800, 190, 34, MUG)
    c.disc(800, 190, 20, BROWN)
    c.rrect(80, 330, 240, 470, 18, CREAM)
    c.rrect(92, 342, 228, 458, 12, PEACH)
    c.disc(160, 400, 30, TEAL)
    c.disc(160, 400, 16, CREAM)

    # --- table the robot sits behind
    c.rect(0, 800, W, H, TABLE)
    c.rect(0, 800, W, 818, TABLE_DK)
    # table cloth stripes (flat, few colours)
    for x0 in range(0, W, 128):
        c.rect(x0, 818, x0 + 8, H, TABLE_DK)

    # --- robot body: big round cream body, centred, large in frame
    bx, by = 512, 560          # body centre
    # soft ground shadow
    c.ellipse(bx, 830, 300, 42, (196, 138, 84))
    # little feet peeking under the table edge? No — body sits on table.
    # antenna
    c.line(bx, 300, bx, 218, 16, ROBOT_EDGE)
    c.disc(bx, 200, 34, TEAL)
    c.disc(bx, 200, 18, SUN)
    # ears / side caps
    c.disc(bx - 268, by - 20, 44, TEAL)
    c.disc(bx + 268, by - 20, 44, TEAL)
    c.disc(bx - 268, by - 20, 22, TEAL_DK)
    c.disc(bx + 268, by - 20, 22, TEAL_DK)
    # body
    c.disc(bx, by, 268, ROBOT_EDGE)          # outline
    c.disc(bx, by, 252, ROBOT)
    # belly shading (crescent at bottom)
    c.ellipse(bx, by + 150, 190, 110, ROBOT_SHADE)
    c.ellipse(bx, by + 118, 190, 110, ROBOT)
    # chest panel: little heart + gauge
    c.disc(bx, by + 150, 52, TEAL)
    c.disc(bx, by + 150, 40, CREAM)
    # heart
    c.disc(bx - 14, by + 142, 14, MUG)
    c.disc(bx + 14, by + 142, 14, MUG)
    c.rrect(bx - 26, by + 146, bx + 26, by + 176, 8, MUG)
    # face: big glossy eyes
    for ex in (bx - 108, bx + 108):
        c.ellipse(ex, by - 62, 62, 78, EYE)
        c.disc(ex - 18, by - 88, 20, EYE_HI)
        c.disc(ex + 22, by - 40, 9, EYE_HI)
    # rosy cheeks
    c.ellipse(bx - 178, by + 22, 44, 28, BLUSH)
    c.ellipse(bx + 178, by + 22, 44, 28, BLUSH)
    # happy smile: a simple dark arc, high enough to stay clear of the mug
    import math as _m2
    for _a in range(25, 156, 5):
        _r = _m2.radians(_a)
        c.disc(int(bx + 42 * _m2.cos(_r)), int(by + 18 + 30 * _m2.sin(_r)),
               7, BROWN_DK)
    # little nose dot
    c.disc(bx, by - 6, 10, ROBOT_EDGE)

    # --- steaming mug held with BOTH hands, front and centre
    mx, my = bx, 718            # mug centre
    # steam: three thin wavy wisps rising between the eyes, above the mug
    import math as _m
    for sx, ph in ((mx - 48, 0.0), (mx, 1.1), (mx + 48, 2.2)):
        for i in range(16):
            yy = my - 86 - i * 8
            xx = sx + int(10 * _m.sin(i * 0.55 + ph))
            c.disc(xx, yy, 7, STEAM)
    # mug body (coral, rounded) with coffee surface
    c.rrect(mx - 105, my - 78, mx + 105, my + 82, 34, MUG_DK)
    c.rrect(mx - 96, my - 70, mx + 96, my + 74, 28, MUG)
    c.ellipse(mx, my - 62, 88, 26, BROWN)
    c.ellipse(mx, my - 62, 70, 18, (150, 92, 50))
    # handle on the right
    c.ring(mx + 128, my, 46, 24, MUG_DK)
    c.ring(mx + 128, my, 38, 24, MUG)
    # mug stripe + tiny heart
    c.rect(mx - 96, my + 8, mx + 96, my + 26, CREAM)
    c.disc(mx - 9, my + 44, 9, CREAM)
    c.disc(mx + 9, my + 44, 9, CREAM)
    c.rrect(mx - 17, my + 46, mx + 17, my + 62, 5, CREAM)

    # --- robot arms wrapping the mug from both sides
    # left arm
    c.line(bx - 236, by + 96, mx - 108, my + 30, 46, ROBOT_EDGE)
    c.line(bx - 236, by + 96, mx - 108, my + 30, 34, ROBOT)
    # right arm
    c.line(bx + 236, by + 96, mx + 108, my + 30, 46, ROBOT_EDGE)
    c.line(bx + 236, by + 96, mx + 108, my + 30, 34, ROBOT)
    # little mitten hands gripping the mug sides
    c.disc(mx - 104, my + 34, 34, ROBOT_EDGE)
    c.disc(mx - 104, my + 34, 26, ROBOT)
    c.disc(mx + 104, my + 34, 34, ROBOT_EDGE)
    c.disc(mx + 104, my + 34, 26, ROBOT)
    # fingers (three short lines each)
    for fy in (my + 18, my + 34, my + 50):
        c.line(mx - 128, fy, mx - 104, fy, 8, ROBOT_EDGE)
        c.line(mx + 104, fy, mx + 128, fy, 8, ROBOT_EDGE)

    # --- coffee beans scattered on the table (flat, cute)
    for bx2, by2, ang in ((150, 880, 30), (880, 890, -20), (250, 940, 10)):
        c.ellipse(bx2, by2, 26, 18, BROWN)
        c.line(bx2 - 14, by2 - 6, bx2 + 14, by2 + 6, 5, BROWN_DK)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    path = os.path.join(out_dir, "entry.png")
    c = Canvas(W, H)
    draw_scene(c)
    png = write_png(path, c.rows())
    print(f"wrote {path} {len(png)} bytes")


if __name__ == "__main__":
    main()
