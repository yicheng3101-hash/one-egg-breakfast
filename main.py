#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast -- make.fun entry (v2: the real one).

A pure-stdlib (no third-party packages, no network) painterly renderer.
It paints a 1024x1024 kopitiam breakfast at 6:40 in the morning: one
sunny-side-up egg, its yolk broken into a glossy river, over a heap of
yesterday's rice fried with garlic and kecap manis, with a dollop of
sambal and cucumber on the plate and a glass of kopi-o on the side. The
caption band at the bottom names the time, the place and what the kitchen
already held -- a breakfast someone actually ate, not an advert.

Run:  python3 main.py [output-path]      (default: /output/entry.png)
"""

import math
import os
import random
import sys
import zlib
from binascii import crc32

W = 1024
H = 1024
CAPTION_TOP = 948

rng = random.Random(20261206)

buf = bytearray(W * H * 3)


# ---------------------------------------------------------------- helpers

def span(y, x0, x1, rgb):
    """Opaque horizontal run on row y."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    n = x1 - x0 + 1
    i = (y * W + x0) * 3
    buf[i:i + n * 3] = bytes(rgb) * n


def span_blend(y, x0, x1, rgb, a):
    """Horizontal run blended with alpha a (0..1)."""
    if y < 0 or y >= H or a <= 0:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    r, g, b = rgb
    if a >= 1.0:
        span(y, x0, x1, rgb)
        return
    for x in range(x0, x1 + 1):
        i = (y * W + x) * 3
        buf[i] = int(buf[i] + (r - buf[i]) * a)
        buf[i + 1] = int(buf[i + 1] + (g - buf[i + 1]) * a)
        buf[i + 2] = int(buf[i + 2] + (b - buf[i + 2]) * a)


def blend(x, y, r, g, b, a):
    if 0 <= x < W and 0 <= y < H and a > 0:
        i = (y * W + x) * 3
        if a >= 1.0:
            buf[i] = r
            buf[i + 1] = g
            buf[i + 2] = b
        else:
            buf[i] = int(buf[i] + (r - buf[i]) * a)
            buf[i + 1] = int(buf[i + 1] + (g - buf[i + 1]) * a)
            buf[i + 2] = int(buf[i + 2] + (b - buf[i + 2]) * a)


def fill_rect(x, y, w, h, rgb):
    for yy in range(max(0, y), min(H, y + h)):
        span(yy, x, x + w - 1, rgb)


def disc(cx, cy, r, rgb, alpha=1.0):
    if r <= 0:
        return
    for y in range(max(0, cy - r), min(H - 1, cy + r) + 1):
        dy = y - cy
        hw = int(math.sqrt(r * r - dy * dy))
        if alpha >= 1.0:
            span(y, cx - hw, cx + hw, rgb)
        else:
            span_blend(y, cx - hw, cx + hw, rgb, alpha)


def soft_disc(cx, cy, rad, rgb, peak):
    """Feathered disc: alpha falls off quadratically to zero at rad."""
    r0 = int(rad)
    x0 = max(0, cx - r0)
    x1 = min(W - 1, cx + r0)
    y0 = max(0, cy - r0)
    y1 = min(H - 1, cy + r0)
    rr = float(rad * rad)
    for y in range(y0, y1 + 1):
        dy = y - cy
        for x in range(x0, x1 + 1):
            dx = x - cx
            d2 = (dx * dx + dy * dy) / rr
            if d2 < 1.0:
                f = 1.0 - d2
                blend(x, y, rgb[0], rgb[1], rgb[2], peak * f * f)


def vgrad_ellipse(cx, cy, rx, ry, c_top, c_bot):
    y0 = max(0, cy - ry)
    y1 = min(H - 1, cy + ry)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        rem = 1.0 - dy * dy
        if rem <= 0:
            continue
        hw = int(rx * math.sqrt(rem))
        t = (y - (cy - ry)) / (2.0 * ry)
        r = int(c_top[0] + (c_bot[0] - c_top[0]) * t)
        g = int(c_top[1] + (c_bot[1] - c_top[1]) * t)
        b = int(c_top[2] + (c_bot[2] - c_top[2]) * t)
        span(y, cx - hw, cx + hw, (r, g, b))


def radial_disc(cx, cy, rx, ry, c_in, c_out, alpha=1.0):
    for y in range(max(0, cy - ry), min(H - 1, cy + ry) + 1):
        ny = (y - cy) / ry
        for x in range(max(0, cx - rx), min(W - 1, cx + rx) + 1):
            nx = (x - cx) / rx
            d = math.sqrt(nx * nx + ny * ny)
            if d <= 1.0:
                r = int(c_in[0] + (c_out[0] - c_in[0]) * d)
                g = int(c_in[1] + (c_out[1] - c_in[1]) * d)
                b = int(c_in[2] + (c_out[2] - c_in[2]) * d)
                blend(x, y, r, g, b, alpha)


def ring(cx, cy, rx, ry, rgb, alpha, w=3):
    steps = 720
    for k in range(steps):
        th = 2.0 * math.pi * k / steps
        disc(int(cx + rx * math.cos(th)), int(cy + ry * math.sin(th)),
             w, rgb, alpha)


def poly(pts, rgb, alpha=1.0):
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                t = (y - y1p) / (y2p - y1p)
                xs.append(x1 + t * (x2 - x1))
        xs.sort()
        for k in range(0, len(xs) - 1, 2):
            if alpha >= 1.0:
                span(y, int(xs[k]), int(xs[k + 1]), rgb)
            else:
                span_blend(y, int(xs[k]), int(xs[k + 1]), rgb, alpha)


def fill_poly_vgrad(pts, c_top, c_bot):
    """Fill a polygon with a vertical gradient (top colour -> bottom)."""
    ys = [p[1] for p in pts]
    y0 = max(0, int(min(ys)))
    y1 = min(H - 1, int(max(ys)))
    n = len(pts)
    for y in range(y0, y1 + 1):
        xs = []
        for i in range(n):
            x1, y1p = pts[i]
            x2, y2p = pts[(i + 1) % n]
            if (y1p <= y < y2p) or (y2p <= y < y1p):
                xs.append(x1 + (y - y1p) / (y2p - y1p) * (x2 - x1))
        xs.sort()
        t = (y - y0) / max(1, (y1 - y0))
        r = int(c_top[0] + (c_bot[0] - c_top[0]) * t)
        g = int(c_top[1] + (c_bot[1] - c_top[1]) * t)
        b = int(c_top[2] + (c_bot[2] - c_top[2]) * t)
        for k in range(0, len(xs) - 1, 2):
            span(y, int(xs[k]), int(xs[k + 1]), (r, g, b))


def blob_pts(cx, cy, rx, ry, seed, wob=0.10):
    r2 = random.Random(seed)
    ph1, ph2, ph3 = r2.uniform(0, 6.28), r2.uniform(0, 6.28), r2.uniform(0, 6.28)
    pts = []
    for k in range(72):
        th = 2.0 * math.pi * k / 72
        m = (1.0 + wob * math.sin(3 * th + ph1)
             + wob * 0.6 * math.sin(5 * th + ph2)
             + wob * 0.4 * math.sin(8 * th + ph3))
        pts.append((cx + rx * m * math.cos(th), cy + ry * m * math.sin(th)))
    return pts


def rot_rect(cx, cy, w, h, angle_deg):
    a = math.radians(angle_deg)
    ca, sa = math.cos(a), math.sin(a)
    hw, hh = w / 2.0, h / 2.0
    pts = []
    for sx, sy in ((-hw, -hh), (hw, -hh), (hw, hh), (-hw, hh)):
        pts.append((cx + sx * ca - sy * sa, cy + sx * sa + sy * ca))
    return pts


def stroke(x0, y0, x1, y1, w, rgb, alpha=1.0):
    dx = x1 - x0
    dy = y1 - y0
    n = int(max(abs(dx), abs(dy))) + 1
    r = max(1, w // 2)
    for k in range(n + 1):
        t = k / n if n else 0.0
        disc(int(x0 + dx * t), int(y0 + dy * t), r, rgb, alpha)


def in_ellipse(x, y, cx, cy, rx, ry):
    nx = (x - cx) / rx
    ny = (y - cy) / ry
    return nx * nx + ny * ny <= 1.0


# ---------------------------------------------------------------- 5x7 font

FONT = {
    'A': ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    'B': ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    'C': ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    'D': ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    'E': ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    'F': ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    'G': ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    'H': ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    'I': ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    'K': ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    'L': ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    'M': ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    'N': ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    'O': ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    'P': ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    'R': ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    'S': ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    'T': ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    'U': ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    'Y': ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    '0': ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    '1': ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    '2': ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    '3': ("01110", "10001", "00001", "00110", "00001", "10001", "01110"),
    '4': ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    '5': ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    '6': ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    '7': ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    '8': ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    '9': ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ':': ("00000", "00100", "00000", "00000", "00000", "00100", "00000"),
    ',': ("00000", "00000", "00000", "00000", "00100", "00100", "01000"),
    '.': ("00000", "00000", "00000", "00000", "00000", "00100", "00100"),
    ' ': ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def text_width(s, scale):
    return len(s) * 6 * scale - scale


def draw_text(cx, y, s, scale, rgb):
    x = cx - text_width(s, scale) // 2
    for ch in s:
        glyph = FONT.get(ch)
        if glyph:
            for ri, row in enumerate(glyph):
                for ci, c in enumerate(row):
                    if c == '1':
                        fill_rect(x + ci * scale, y + ri * scale,
                                  scale, scale, rgb)
        x += 6 * scale


# ---------------------------------------------------------------- PNG writer

def write_png(path, w, h, data):
    raw = bytearray()
    stride = w * 3
    for y in range(h):
        raw.append(0)
        raw += data[y * stride:(y + 1) * stride]
    comp = zlib.compress(bytes(raw), 9)

    def chunk(tag, payload):
        return (len(payload).to_bytes(4, 'big') + tag + payload
                + (crc32(tag + payload) & 0xffffffff).to_bytes(4, 'big'))

    ihdr = (w.to_bytes(4, 'big') + h.to_bytes(4, 'big')
            + bytes([8, 2, 0, 0, 0]))
    png = (b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', ihdr)
           + chunk(b'IDAT', comp) + chunk(b'IEND', b''))
    with open(path, 'wb') as f:
        f.write(png)


# ---------------------------------------------------------------- the painting

def paint():
    # ---- kopitiam wall: cream tiles above, wooden table below (y 150)
    fill_rect(0, 0, W, 150, (233, 227, 205))
    for tx in range(0, W, 86):
        fill_rect(tx, 0, 2, 150, (196, 204, 182))
    fill_rect(0, 74, W, 2, (196, 204, 182))
    fill_rect(0, 138, W, 12, (148, 168, 138))  # sage dado band
    # warm early-morning light from the left
    soft_disc(260, 110, 620, (255, 216, 150), 0.09)
    soft_disc(820, 60, 420, (255, 224, 172), 0.06)

    # ---- wooden table: warm vertical gradient + planks + grain
    for y in range(150, CAPTION_TOP):
        t = (y - 150) / (CAPTION_TOP - 150)
        r = int(104 + (70 - 104) * t)
        g = int(72 + (46 - 72) * t)
        b = int(44 + (28 - 44) * t)
        span(y, 0, W - 1, (r, g, b))
    for sy in (330, 580, 820):
        for x in range(0, W, 4):
            wob = int(2.0 * math.sin(x / 160.0 + sy))
            span(sy + wob, x, x + 3, (52, 34, 20))
    for _ in range(200):
        gx = rng.randrange(0, W)
        gy = rng.randrange(150, CAPTION_TOP)
        gl = rng.randrange(40, 180)
        stroke(gx, gy, gx + gl, gy + rng.randrange(-3, 4), 2,
               (116, 84, 52), 0.20)
    soft_disc(300, 200, 500, (255, 214, 150), 0.07)

    # ---- linen napkin, bottom left, under the plate
    poly(rot_rect(150, 830, 430, 300, -18), (233, 224, 200))
    poly(rot_rect(120, 735, 380, 26, -18), (244, 236, 214))
    soft_disc(150, 700, 180, (255, 246, 226), 0.10)

    # ---- fork, left of the plate
    poly(rot_rect(78, 660, 26, 300, 4), (168, 172, 178))
    poly(rot_rect(78, 660, 12, 300, 4), (188, 192, 198))
    for k in range(4):
        tx = 58 + k * 13
        poly(rot_rect(tx, 500, 8, 78, 4), (176, 180, 186))
    disc(78, 536, 16, (160, 164, 170))

    # ---- kopi-o glass, top right, on a saucer
    vgrad_ellipse(855, 336, 96, 22, (240, 232, 210), (208, 196, 170))
    ring(855, 336, 92, 20, (180, 168, 140), 0.45, 2)
    # glass body: squat, wider at the top, sitting on the saucer
    fill_poly_vgrad([(806, 186), (904, 186), (890, 332), (820, 332)],
                    (82, 50, 22), (56, 30, 11))
    # coffee surface seen from above
    vgrad_ellipse(855, 188, 47, 10, (96, 58, 26), (70, 40, 16))
    # condensed-milk layer, wavy top edge, inside the glass
    milk_top = []
    milk_bot = []
    for k in range(13):
        t = k / 12.0
        x = 824 + t * 62
        y = 292 + 6 * math.sin(t * 6.0)
        milk_top.append((x, y))
        milk_bot.append((x, 330))
    fill_poly_vgrad(milk_top + milk_bot[::-1], (214, 172, 118),
                    (178, 132, 82))
    soft_disc(855, 310, 22, (232, 192, 138), 0.4)
    # glass rim + highlight streak
    stroke(806, 186, 904, 186, 3, (235, 228, 210), 0.85)
    poly([(818, 196), (830, 196), (836, 326), (824, 326)],
         (255, 240, 210), 0.16)
    # steam off the kopi
    for base_x, phase in ((842, 0.0), (866, 1.6)):
        for k in range(8):
            y = 176 - k * 11
            x = int(base_x + 10 * math.sin(k * 0.7 + phase))
            soft_disc(x, y, 10 + k, (255, 255, 255), 0.10)

    # ---- plate shadow + speckled stoneware plate
    soft_disc(512, 612, 420, (30, 18, 8), 0.32)
    vgrad_ellipse(512, 580, 405, 285, (222, 210, 186), (200, 186, 160))
    vgrad_ellipse(512, 580, 372, 258, (248, 243, 229), (228, 219, 198))
    ring(512, 580, 388, 272, (178, 164, 138), 0.55, 3)
    ring(512, 580, 352, 244, (196, 184, 158), 0.40, 2)
    for _ in range(600):
        sx = rng.randrange(140, 885)
        sy = rng.randrange(320, 840)
        if in_ellipse(sx, sy, 512, 580, 400, 280):
            disc(sx, sy, 1, (150, 128, 96), 0.35)
    soft_disc(330, 360, 200, (255, 255, 255), 0.10)
    soft_disc(512, 590, 300, (60, 40, 18), 0.16)  # shadow under the food

    # ---- fried-rice mound: yesterday's rice, garlic, kecap manis
    vgrad_ellipse(512, 565, 295, 150, (206, 158, 88), (168, 118, 52))
    vgrad_ellipse(512, 520, 250, 115, (216, 168, 96), (172, 122, 54))
    # soy-glazed patches where the kecap pooled
    soft_disc(420, 560, 70, (96, 58, 26), 0.28)
    soft_disc(610, 600, 80, (104, 64, 28), 0.26)
    soft_disc(512, 470, 60, (120, 78, 36), 0.20)
    rice_palette = [(238, 214, 160), (238, 214, 160), (226, 182, 96),
                    (226, 182, 96), (214, 166, 82), (160, 110, 52),
                    (160, 110, 52), (96, 62, 28), (240, 200, 90),
                    (244, 206, 130), (120, 74, 30)]
    for _ in range(3400):
        ang = rng.uniform(-0.55, 0.55)
        ln = rng.randrange(5, 11)
        cx = rng.randrange(225, 800)
        cy = rng.randrange(390, 720)
        if not in_ellipse(cx, cy, 512, 545, 300, 168):
            continue
        dx = int(ln * math.cos(ang))
        dy = int(ln * math.sin(ang))
        stroke(cx - dx // 2, cy - dy // 2, cx + dx // 2, cy + dy // 2,
               rng.choice((3, 3, 4)), rng.choice(rice_palette))
    # grains clump: a few tight triplets so the rice reads piled, not flat
    for _ in range(140):
        cx = rng.randrange(280, 745)
        cy = rng.randrange(400, 700)
        if not in_ellipse(cx, cy, 512, 545, 295, 160):
            continue
        c = rng.choice(rice_palette)
        for (ox, oy) in ((0, 0), (5, 3), (-4, 4)):
            stroke(cx + ox - 3, cy + oy, cx + ox + 3, cy + oy + 1, 3, c)
    # spring onion + chilli flecks in the rice
    for _ in range(70):
        cx = rng.randrange(280, 745)
        cy = rng.randrange(400, 700)
        if in_ellipse(cx, cy, 512, 545, 295, 160):
            if rng.random() < 0.6:
                poly(rot_rect(cx, cy, 12, 4, rng.uniform(-40, 40)),
                     (74, 150, 66))
            else:
                disc(cx, cy, rng.choice((2, 3)), (178, 52, 28))
    # fried-shallot curls on top
    for _ in range(60):
        cx = rng.randrange(300, 725)
        cy = rng.randrange(410, 620)
        if in_ellipse(cx, cy, 512, 540, 280, 145):
            ang = rng.uniform(0, 6.28)
            stroke(cx, cy, cx + int(9 * math.cos(ang)),
                   cy + int(9 * math.sin(ang)), 3,
                   rng.choice([(150, 92, 36), (126, 72, 26), (176, 116, 52)]))
    # kecap manis drizzle: two short dark glossy waves across the mound
    for (y0, ph, x0, x1) in ((500, 0.0, 360, 560), (600, 2.2, 470, 680)):
        prev = None
        for x in range(x0, x1, 8):
            y = int(y0 + 20 * math.sin(x / 55.0 + ph))
            if prev is not None:
                stroke(prev[0], prev[1], x, y, 3, (58, 32, 14), 0.6)
                stroke(prev[0], prev[1] + 2, x, y + 2, 2,
                       (150, 96, 44), 0.3)
            prev = (x, y)

    # ---- the mound's back wall rises behind the egg, so the egg sits IN it
    vgrad_ellipse(512, 425, 195, 76, (222, 172, 96), (176, 122, 52))
    for _ in range(700):
        ang = rng.uniform(-0.55, 0.55)
        ln = rng.randrange(5, 10)
        cx = rng.randrange(330, 695)
        cy = rng.randrange(350, 500)
        if not in_ellipse(cx, cy, 512, 425, 195, 76):
            continue
        dx = int(ln * math.cos(ang))
        dy = int(ln * math.sin(ang))
        stroke(cx - dx // 2, cy - dy // 2, cx + dx // 2, cy + dy // 2,
               rng.choice((3, 4)), rng.choice(rice_palette))

    # ---- fried egg white: glossy irregular blob nestled in the rice
    white = blob_pts(512, 470, 168, 96, seed=11, wob=0.11)
    fill_poly_vgrad(white, (252, 244, 228), (230, 216, 188))
    # lace-crisped brown edge + gloss
    for k in range(72):
        x, y = white[k]
        if rng.random() < 0.75:
            disc(int(x), int(y), rng.choice((2, 3, 3)),
                 (150, 96, 44), 0.55)
    soft_disc(448, 432, 62, (255, 255, 255), 0.18)
    soft_disc(592, 505, 52, (214, 180, 130), 0.20)

    # ---- the yolk: glossy dome, sunk into the white
    soft_disc(508, 462, 58, (180, 140, 80), 0.18)  # yolk's soft shadow
    radial_disc(506, 446, 82, 54, (255, 204, 66), (226, 126, 14))
    soft_disc(494, 434, 48, (255, 222, 112), 0.45)
    soft_disc(474, 414, 18, (255, 255, 255), 0.85)
    soft_disc(478, 418, 8, (255, 255, 255), 0.95)
    soft_disc(538, 464, 8, (255, 244, 180), 0.45)
    # bright liquid rim along the yolk's lower edge
    for k in range(9):
        th = math.pi * (0.15 + 0.7 * k / 8.0)
        disc(int(506 + 76 * math.cos(th)), int(446 + 48 * math.sin(th)),
             3, (255, 226, 130), 0.5)
    ring(506, 446, 79, 51, (198, 102, 12), 0.28, 3)

    # ---- fried-shallot flakes around the yolk
    for k in range(18):
        th = rng.uniform(0, 6.28)
        ex = int(506 + 94 * math.cos(th))
        ey = int(446 + 62 * math.sin(th))
        disc(ex, ey, rng.choice((3, 4)), (150, 92, 36), 0.85)
        disc(ex + 2, ey - 1, 2, (206, 150, 70), 0.9)

    # ---- yolk river: one wavy tapered ribbon down the rice, then a pool
    left = []
    right = []
    for k in range(25):
        t = k / 24.0
        y = 492 + t * 196
        xc = 512 + 22 * math.sin(t * 4.6) - 6 * t
        half = 18 + 12 * t + 6 * math.sin(t * 8.0 + 1.0)
        left.append((xc - half, y))
        right.append((xc + half, y))
    fill_poly_vgrad(left + right[::-1], (250, 182, 32), (232, 138, 14))
    # soft sheen along the ribbon + a bright edge on its left side
    soft_disc(505, 540, 13, (255, 226, 130), 0.30)
    soft_disc(514, 610, 13, (255, 226, 130), 0.30)
    soft_disc(506, 660, 13, (255, 226, 130), 0.30)
    for k in range(20):
        t = k / 19.0
        y = int(494 + t * 192)
        x = int(512 + 22 * math.sin(t * 4.6) - 6 * t
                - (18 + 12 * t + 6 * math.sin(t * 8.0 + 1.0)) + 3)
        disc(x, y, 2, (255, 236, 150), 0.55)
    # the pool on the plate
    radial_disc(510, 712, 84, 24, (252, 190, 40), (228, 128, 12))
    soft_disc(488, 704, 26, (255, 240, 150), 0.70)
    soft_disc(498, 706, 12, (255, 255, 255), 0.80)

    # ---- grains tucked over the white's rim, so the egg sits IN the rice
    for _ in range(90):
        th = rng.uniform(0, 6.28)
        ex = int(512 + 166 * math.cos(th))
        ey = int(470 + 94 * math.sin(th))
        ang = rng.uniform(-0.55, 0.55)
        ln = rng.randrange(8, 12)
        dx = int(ln * math.cos(ang))
        dy = int(ln * math.sin(ang))
        stroke(ex - dx // 2, ey - dy // 2, ex + dx // 2, ey + dy // 2,
               rng.choice((3, 4)), rng.choice(rice_palette))

    # grains spilled at the mound's base edge, onto the plate
    for _ in range(120):
        th = rng.uniform(0, 6.28)
        ex = int(512 + rng.uniform(292, 330) * math.cos(th))
        ey = int(565 + rng.uniform(146, 168) * math.sin(th))
        if 300 < ey < 760:
            stroke(ex - 4, ey, ex + 4, ey + 1, 3,
                   rng.choice(rice_palette))

    # warm morning light falling on the mound's upper slope
    soft_disc(400, 470, 130, (255, 220, 150), 0.10)

    # ---- sambal dollop on the plate, right: irregular blob, glossy
    sambal = blob_pts(795, 655, 56, 32, seed=23, wob=0.16)
    fill_poly_vgrad(sambal, (222, 66, 36), (140, 24, 12))
    soft_disc(795, 655, 66, (255, 170, 80), 0.14)  # chilli-oil halo
    soft_disc(778, 642, 16, (255, 140, 90), 0.55)
    soft_disc(782, 645, 7, (255, 255, 255), 0.60)
    for _ in range(10):
        bx = 795 + rng.randrange(-34, 35)
        by = 655 + rng.randrange(-18, 19)
        disc(bx, by, 2, (96, 16, 8), 0.7)

    # ---- cucumber slices on the plate, left
    for (ccx, ccy, cr) in ((245, 668, 36), (300, 698, 32)):
        disc(ccx, ccy, cr, (46, 110, 52))
        disc(ccx, ccy, cr - 5, (190, 222, 170))
        disc(ccx, ccy, cr - 12, (222, 240, 202))
        for k in range(6):
            th = 2.0 * math.pi * k / 6
            disc(int(ccx + (cr - 18) * math.cos(th)),
                 int(ccy + (cr - 18) * math.sin(th)), 2,
                 (246, 250, 230), 0.9)
        soft_disc(ccx - cr // 3, ccy - cr // 3, cr // 2,
                  (255, 255, 255), 0.30)

    # ---- spring onion scattered over egg, rice and plate
    for _ in range(28):
        if rng.random() < 0.5:
            cx = rng.randrange(380, 645)
            cy = rng.randrange(395, 540)
            ok = in_ellipse(cx, cy, 512, 470, 150, 80)
        elif rng.random() < 0.6:
            cx = rng.randrange(330, 695)
            cy = rng.randrange(400, 600)
            ok = in_ellipse(cx, cy, 512, 545, 290, 150)
        else:
            cx = rng.randrange(320, 705)
            cy = rng.randrange(600, 730)
            ok = in_ellipse(cx, cy, 512, 580, 380, 260)
        if ok:
            poly(rot_rect(cx, cy, 15, 5, rng.uniform(-40, 40)),
                 (52, 124, 58))
            poly(rot_rect(cx, cy - 1, 9, 2, rng.uniform(-40, 40)),
                 (96, 160, 80))

    # ---- steam rising off the hot rice: three thin wisps
    for base_x, phase in ((470, 0.0), (525, 1.8), (580, 3.6)):
        for k in range(12):
            y = 380 - k * 15
            x = int(base_x + 14 * math.sin(k * 0.6 + phase) + k * 1.5)
            soft_disc(x, y, 11 + k * 1.6, (255, 255, 255),
                      0.10 + 0.06 * math.sin(k * 0.5 + 0.4))

    # ---- caption band: the time, the place, and what the kitchen held
    fill_rect(0, CAPTION_TOP, W, H - CAPTION_TOP, (243, 236, 220))
    fill_rect(0, CAPTION_TOP, W, 2, (120, 88, 52))
    draw_text(512, 960, "6:40 AM, KOPITIAM TABLE 3", 3, (74, 48, 26))
    draw_text(512, 988,
              "ONE EGG, COLD RICE, KECAP MANIS.",
              2, (112, 82, 52))

    # ---- grain + vignette
    for _ in range(40000):
        gx = rng.randrange(0, W)
        gy = rng.randrange(0, CAPTION_TOP)
        d = rng.randrange(-8, 9)
        i = (gy * W + gx) * 3
        for c in range(3):
            v = buf[i + c] + d
            buf[i + c] = 0 if v < 0 else (255 if v > 255 else v)
    for (vx, vy) in ((-40, -40), (1064, -40), (-40, 1064), (1064, 1064)):
        soft_disc(vx, vy, 480, (20, 12, 6), 0.14)


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else "/output/entry.png"
    paint()
    write_png(out, W, H, buf)
    print("wrote %s (%d bytes)" % (out, os.path.getsize(out)))


if __name__ == "__main__":
    main()
