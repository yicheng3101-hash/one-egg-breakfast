#!/usr/bin/env python3
"""One Egg, One Legendary Breakfast -- make.fun entry.

A pure-stdlib (no third-party packages, no network) painterly renderer.
It paints a 1024x1024 breakfast plate in warm morning window light: one
lace-edged fried egg crowning a tall crispy potato-hash nest, its yolk
broken into a glossy river that runs down the nest and pools on the plate,
with buttered toast soldiers, blistered cherry tomatoes, chives and chilli
crisp, steam rising, a linen napkin and a fork at the side. A small caption
band at the bottom names the dish and what the kitchen already held.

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
    # ---- wooden table: warm vertical gradient + planks + grain
    for y in range(CAPTION_TOP):
        t = y / CAPTION_TOP
        r = int(98 + (70 - 98) * t)
        g = int(68 + (46 - 68) * t)
        b = int(42 + (28 - 42) * t)
        span(y, 0, W - 1, (r, g, b))
    # plank seams
    for sy in (168, 418, 698):
        for x in range(0, W, 4):
            wob = int(2.0 * math.sin(x / 160.0 + sy))
            span(sy + wob, x, x + 3, (52, 34, 20))
    # wood grain streaks
    for _ in range(220):
        gx = rng.randrange(0, W)
        gy = rng.randrange(0, CAPTION_TOP)
        gl = rng.randrange(40, 180)
        stroke(gx, gy, gx + gl, gy + rng.randrange(-3, 4), 2,
               (112, 80, 50), 0.20)
    # warm window light, upper left
    soft_disc(300, 150, 650, (255, 214, 150), 0.10)
    soft_disc(770, 90, 420, (255, 222, 170), 0.07)

    # ---- linen napkin, bottom left, under the plate
    poly(rot_rect(150, 830, 430, 300, -18), (233, 224, 200))
    # folded edge: a lighter band across the napkin
    poly(rot_rect(120, 735, 380, 26, -18), (244, 236, 214))
    soft_disc(150, 700, 180, (255, 246, 226), 0.10)

    # ---- fork, left of the plate (plate overlaps its right side)
    poly(rot_rect(78, 640, 26, 300, 4), (168, 172, 178))
    poly(rot_rect(78, 640, 12, 300, 4), (188, 192, 198))
    for k in range(4):
        tx = 58 + k * 13
        poly(rot_rect(tx, 480, 8, 78, 4), (176, 180, 186))
    disc(78, 516, 16, (160, 164, 170))

    # ---- plate shadow + speckled stoneware plate
    soft_disc(512, 592, 420, (30, 18, 8), 0.30)
    vgrad_ellipse(512, 545, 405, 295, (220, 208, 184), (198, 184, 158))
    vgrad_ellipse(512, 545, 372, 268, (248, 243, 229), (228, 219, 198))
    ring(512, 545, 388, 281, (178, 164, 138), 0.55, 3)
    ring(512, 545, 352, 252, (196, 184, 158), 0.40, 2)
    for _ in range(600):
        sx = rng.randrange(140, 885)
        sy = rng.randrange(280, 810)
        if in_ellipse(sx, sy, 512, 545, 400, 290):
            disc(sx, sy, 1, (150, 128, 96), 0.35)
    soft_disc(330, 330, 200, (255, 255, 255), 0.10)
    soft_disc(512, 560, 300, (60, 40, 18), 0.16)  # shadow under the food

    # ---- toast soldiers leaning behind the nest
    for (tcx, tcy, ang) in ((372, 315, -12), (448, 300, 3), (524, 312, 14)):
        poly(rot_rect(tcx, tcy, 78, 226, ang), (150, 92, 32))
        poly(rot_rect(tcx, tcy - 4, 64, 212, ang), (226, 178, 96))
        for _ in range(9):
            ox = rng.randrange(-24, 25)
            oy = rng.randrange(-90, 80)
            soft_disc(tcx + ox, tcy + oy, rng.randrange(6, 14),
                      (150, 90, 40), 0.35)
    soft_disc(448, 238, 26, (250, 228, 140), 0.55)  # melting butter

    # ---- crispy potato-hash nest: stacked mound + shredded texture
    vgrad_ellipse(512, 545, 300, 145, (204, 146, 64), (168, 112, 46))
    vgrad_ellipse(512, 500, 270, 130, (212, 154, 70), (160, 104, 40))
    vgrad_ellipse(512, 455, 215, 100, (220, 162, 76), (168, 110, 42))
    palette = [(226, 178, 92), (210, 158, 70), (238, 196, 116),
               (186, 128, 52), (160, 104, 40), (244, 206, 130),
               (120, 74, 30), (140, 88, 36), (196, 140, 62)]
    for _ in range(3200):
        ang = rng.uniform(-0.6, 0.6)
        ln = rng.randrange(5, 17)
        cx = rng.randrange(230, 795)
        cy = rng.randrange(360, 700)
        if not in_ellipse(cx, cy, 512, 520, 300, 170):
            continue
        dx = int(ln * math.cos(ang))
        dy = int(ln * math.sin(ang))
        stroke(cx - dx // 2, cy - dy // 2, cx + dx // 2, cy + dy // 2,
               rng.choice((3, 4, 4, 5)), rng.choice(palette))
    # pale onion slivers
    for _ in range(26):
        cx = rng.randrange(300, 725)
        cy = rng.randrange(380, 620)
        if in_ellipse(cx, cy, 512, 500, 295, 160):
            stroke(cx, cy, cx + rng.randrange(14, 30),
                   cy + rng.randrange(-4, 5), 3, (240, 226, 190))
    # dark crispy tips near the top rim
    for _ in range(240):
        cx = rng.randrange(320, 705)
        cy = rng.randrange(340, 430)
        if in_ellipse(cx, cy, 512, 440, 235, 115):
            disc(cx, cy, rng.choice((2, 2, 3)), (96, 58, 22))

    # ---- the nest's back wall rises behind the egg, so the egg sits IN it
    vgrad_ellipse(512, 395, 195, 78, (226, 168, 80), (178, 118, 48))
    for _ in range(350):
        ang = rng.uniform(-0.6, 0.6)
        ln = rng.randrange(5, 15)
        cx = rng.randrange(330, 695)
        cy = rng.randrange(330, 470)
        if not in_ellipse(cx, cy, 512, 395, 195, 78):
            continue
        dx = int(ln * math.cos(ang))
        dy = int(ln * math.sin(ang))
        stroke(cx - dx // 2, cy - dy // 2, cx + dx // 2, cy + dy // 2,
               rng.choice((3, 4)), rng.choice(palette))

    # ---- fried egg white: glossy irregular blob nestled in the nest
    white = blob_pts(512, 415, 150, 84, seed=11, wob=0.11)
    fill_poly_vgrad(white, (252, 244, 228), (232, 218, 190))
    # lace-crisped brown edge + gloss
    for k in range(72):
        x, y = white[k]
        if rng.random() < 0.75:
            disc(int(x), int(y), rng.choice((2, 3, 3)),
                 (150, 96, 44), 0.55)
    soft_disc(455, 382, 60, (255, 255, 255), 0.18)
    soft_disc(585, 450, 50, (214, 180, 130), 0.20)

    # ---- the yolk: glossy dome, sunk into the white
    soft_disc(512, 410, 62, (180, 140, 80), 0.18)  # yolk's soft shadow
    radial_disc(512, 392, 92, 60, (255, 198, 60), (230, 130, 18))
    soft_disc(502, 382, 42, (255, 218, 105), 0.40)
    soft_disc(480, 360, 20, (255, 255, 255), 0.80)
    soft_disc(484, 364, 9, (255, 255, 255), 0.90)
    soft_disc(544, 410, 9, (255, 244, 180), 0.45)
    ring(512, 392, 89, 57, (198, 102, 12), 0.28, 3)

    # ---- chilli-crisp oil sheen around the yolk
    for k in range(26):
        th = rng.uniform(0, 6.28)
        ex = int(512 + 104 * math.cos(th))
        ey = int(392 + 68 * math.sin(th))
        disc(ex, ey, rng.choice((3, 4, 5)), (122, 28, 12), 0.85)
        disc(ex + 2, ey - 1, 2, (206, 96, 32), 0.9)

    # ---- yolk river: one wavy tapered ribbon down the nest, then a pool
    left = []
    right = []
    for k in range(21):
        t = k / 20.0
        y = 448 + t * 200
        xc = 512 + 7 * math.sin(t * 5.2) - 4 * t
        half = 24 + 6 * t + 3 * math.sin(t * 9.0 + 1.0)
        left.append((xc - half, y))
        right.append((xc + half, y))
    fill_poly_vgrad(left + right[::-1], (250, 182, 32), (232, 138, 14))
    # one soft sheen along the ribbon, not beads
    soft_disc(505, 490, 13, (255, 226, 130), 0.30)
    soft_disc(514, 560, 13, (255, 226, 130), 0.30)
    soft_disc(506, 620, 13, (255, 226, 130), 0.30)
    # the pool on the plate
    radial_disc(510, 672, 84, 24, (252, 190, 40), (228, 128, 12))
    soft_disc(488, 664, 26, (255, 240, 150), 0.70)
    soft_disc(498, 666, 12, (255, 255, 255), 0.80)

    # ---- shreds tucked over the white's rim, so the egg sits IN the nest
    for _ in range(90):
        th = rng.uniform(0, 6.28)
        ex = int(512 + 148 * math.cos(th))
        ey = int(415 + 82 * math.sin(th))
        ang = rng.uniform(-0.6, 0.6)
        ln = rng.randrange(8, 17)
        dx = int(ln * math.cos(ang))
        dy = int(ln * math.sin(ang))
        stroke(ex - dx // 2, ey - dy // 2, ex + dx // 2, ey + dy // 2,
               rng.choice((3, 4)), rng.choice(palette))

    # warm morning light falling on the mound's upper slope
    soft_disc(400, 430, 130, (255, 220, 150), 0.10)

    # ---- blistered cherry tomatoes on the plate
    for (tcx, tcy, tr) in ((798, 585, 54), (228, 610, 46)):
        radial_disc(tcx, tcy, tr, tr, (238, 84, 52), (158, 26, 14))
        soft_disc(tcx - tr // 3, tcy - tr // 3, tr // 2,
                  (255, 150, 110), 0.45)
        soft_disc(tcx - tr // 3, tcy - tr // 3, tr // 5,
                  (255, 255, 255), 0.85)
        for _ in range(6):
            bx = tcx + rng.randrange(-tr // 2, tr // 2)
            by = tcy + rng.randrange(-tr // 2, tr // 2)
            disc(bx, by, rng.choice((3, 4)), (96, 20, 10), 0.7)
        disc(tcx, tcy - tr + 6, 5, (70, 40, 16))

    # ---- chives scattered over egg, nest and plate
    for _ in range(28):
        if rng.random() < 0.5:
            cx = rng.randrange(380, 645)
            cy = rng.randrange(345, 485)
            ok = in_ellipse(cx, cy, 512, 415, 135, 72)
        elif rng.random() < 0.6:
            cx = rng.randrange(330, 695)
            cy = rng.randrange(360, 560)
            ok = in_ellipse(cx, cy, 512, 500, 290, 150)
        else:
            cx = rng.randrange(320, 705)
            cy = rng.randrange(560, 700)
            ok = in_ellipse(cx, cy, 512, 545, 380, 270)
        if ok:
            poly(rot_rect(cx, cy, 15, 5, rng.uniform(-40, 40)),
                 (52, 124, 58))
            poly(rot_rect(cx, cy - 1, 9, 2, rng.uniform(-40, 40)),
                 (96, 160, 80))

    # ---- salt flakes
    for _ in range(36):
        cx = rng.randrange(380, 645)
        cy = rng.randrange(345, 485)
        if in_ellipse(cx, cy, 512, 415, 135, 72):
            disc(cx, cy, 2, (255, 255, 255), 0.75)

    # ---- steam rising off the hot plate
    for base_x, phase in ((440, 0.0), (490, 1.3), (535, 2.6),
                          (585, 4.0), (625, 5.2)):
        for k in range(15):
            y = 285 - k * 14
            x = int(base_x + 18 * math.sin(k * 0.55 + phase) + k * 1.5)
            soft_disc(x, y, 16 + k * 2.0, (255, 255, 255),
                      0.14 + 0.09 * math.sin(k * 0.5 + 0.4))

    # ---- caption band: the dish, and what the kitchen already held
    fill_rect(0, CAPTION_TOP, W, H - CAPTION_TOP, (243, 236, 220))
    fill_rect(0, CAPTION_TOP, W, 2, (120, 88, 52))
    draw_text(512, 960, "ONE EGG, ONE LEGENDARY BREAKFAST", 3, (74, 48, 26))
    draw_text(512, 988,
              "ONE POTATO, HALF AN ONION, STALE BREAD. THE YOLK DOES THE REST.",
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
