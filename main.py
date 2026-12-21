#!/usr/bin/env python3
"""A snowman patiently queues for hot coffee.

Pure-stdlib renderer: shapes are rasterised into an RGB buffer at 2x and
box-downsampled for smooth edges, then written as a PNG with zlib/struct.
No third-party packages, so it runs anywhere Python 3 does.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
CW, CH = W * SS, H * SS
buf = bytearray(CW * CH * 3)

# ---------------------------------------------------------------- palette
INK    = (38, 48, 74)       # soft navy outline
SKY_T  = (24, 42, 82)
SKY_B  = (74, 116, 160)
PINE   = (28, 74, 84)
PINE_D = (20, 56, 68)
SNOW   = (238, 246, 252)
SNOW_S = (196, 218, 238)    # snow shadow
WHITE  = (252, 253, 255)
CREAM  = (255, 240, 214)
WARM   = (255, 196, 92)
WARM_D = (240, 150, 60)
WOOD   = (122, 76, 48)
WOOD_D = (92, 54, 34)
RED    = (214, 64, 64)
RED_D  = (168, 42, 48)
CARROT = (244, 124, 36)
TEAL   = (38, 150, 150)
MUSTARD= (232, 168, 52)
PURPLE = (122, 92, 178)
SKIN1  = (244, 194, 152)
SKIN2  = (168, 108, 74)
COFFEE = (96, 56, 32)
PUDDLE = (140, 196, 232)
CHEEK  = (248, 160, 160)

# ---------------------------------------------------------------- raster
def _span(y, x0, x1, col):
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0); x1 = min(CW - 1, x1)
    if x1 < x0:
        return
    i = (y * CW + x0) * 3
    buf[i:i + (x1 - x0 + 1) * 3] = bytes(col) * (x1 - x0 + 1)

def rect(x, y, w, h, col):
    x0, y0 = int(x * SS), int(y * SS)
    x1, y1 = int((x + w) * SS) - 1, int((y + h) * SS) - 1
    for yy in range(y0, y1 + 1):
        _span(yy, x0, x1, col)

def ellipse(cx, cy, rx, ry, col):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    for yy in range(int(cy - ry), int(cy + ry) + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(yy, int(cx - dx), int(cx + dx), col)

def circle(cx, cy, r, col):
    ellipse(cx, cy, r, r, col)

def polygon(points, col):
    pts = [(x * SS, y * SS) for x, y in points]
    ys = [p[1] for p in pts]
    for yy in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        n = len(pts)
        for i in range(n):
            x0, y0 = pts[i]; x1, y1 = pts[(i + 1) % n]
            if (y0 <= yy < y1) or (y1 <= yy < y0):
                xs.append(x0 + (yy - y0) * (x1 - x0) / (y1 - y0))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _span(yy, int(xs[i]), int(xs[i + 1]), col)

def line(x0, y0, x1, y1, width, col):
    dist = math.hypot(x1 - x0, y1 - y0)
    steps = max(1, int(dist * SS / 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, width / 2, col)

def polyline(points, width, col):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, col)

def arc(cx, cy, rx, ry, a0, a1, width, col):
    steps = 48
    prev = None
    for i in range(steps + 1):
        a = math.radians(a0 + (a1 - a0) * i / steps)
        p = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev:
            line(prev[0], prev[1], p[0], p[1], width, col)
        prev = p

def rrect(x, y, w, h, r, col):
    rect(x + r, y, w - 2 * r, h, col)
    rect(x, y + r, w, h - 2 * r, col)
    for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)):
        circle(cx, cy, r, col)

def outlined_ellipse(cx, cy, rx, ry, col, ow=5):
    ellipse(cx, cy, rx + ow, ry + ow, INK)
    ellipse(cx, cy, rx, ry, col)

def outlined_rrect(x, y, w, h, r, col, ow=5):
    rrect(x - ow, y - ow, w + 2 * ow, h + 2 * ow, r + ow, INK)
    rrect(x, y, w, h, r, col)

# ---------------------------------------------------------------- tiny font
FONT = {
    'H': ["#...#", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    'O': [".###.", "#...#", "#...#", "#...#", "#...#", "#...#", ".###."],
    'T': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
    'C': [".####", "#....", "#....", "#....", "#....", "#....", ".####"],
    'F': ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    'E': ["#####", "#....", "#....", "####.", "#....", "#....", "#####"],
    'W': ["#...#", "#...#", "#...#", "#.#.#", "#.#.#", "##.##", "#...#"],
    'R': ["####.", "#...#", "#...#", "####.", "#.#..", "#..#.", "#...#"],
    'I': ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "#####"],
    '.': [".....", ".....", ".....", ".....", ".....", ".##..", ".##.."],
    ' ': ["....."] * 7,
}

def text(s, cx, y, scale, col):
    s = s.upper()
    tw = len(s) * 6 * scale - scale
    x = cx - tw / 2
    for ch in s:
        glyph = FONT.get(ch, FONT[' '])
        for row, line_s in enumerate(glyph):
            for c, px in enumerate(line_s):
                if px == '#':
                    rect(x + c * scale, y + row * scale, scale, scale, col)
        x += 6 * scale
    return tw

# ---------------------------------------------------------------- pieces
def steam(cx, cy, size, col):
    """Two wavy steam curls rising from (cx, cy)."""
    for off in (-size * 0.45, size * 0.45):
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((cx + off + math.sin(t * math.pi * 2.2) * size * 0.28,
                        cy - t * size * 1.7))
        polyline(pts, size * 0.30, col)

def coffee_cup(cx, cy, w, cup_col=WHITE, sleeve=RED):
    """Takeaway cup centred at (cx, cy); w = top width."""
    h = w * 1.25
    polygon([(cx - w/2, cy - h/2), (cx + w/2, cy - h/2),
             (cx + w*0.36, cy + h/2), (cx - w*0.36, cy + h/2)], INK)
    iw = w - 10
    polygon([(cx - iw/2, cy - h/2 + 5), (cx + iw/2, cy - h/2 + 5),
             (cx + iw*0.36, cy + h/2 - 5), (cx - iw*0.36, cy + h/2 - 5)], cup_col)
    # sleeve
    sy0, sy1 = cy - h * 0.08, cy + h * 0.30
    polygon([(cx - w*0.46, sy0), (cx + w*0.46, sy0),
             (cx + w*0.42, sy1), (cx - w*0.42, sy1)], sleeve)
    circle(cx, (sy0 + sy1) / 2, w * 0.13, CREAM)          # logo dot
    rrect(cx - w/2 - 4, cy - h/2 - w*0.16, w + 8, w*0.20, w*0.08, INK)
    rrect(cx - w/2, cy - h/2 - w*0.16 + 4, w, w*0.20 - 8, w*0.06, COFFEE)

def heart(cx, cy, s, col):
    circle(cx - s * 0.42, cy - s * 0.25, s * 0.48, col)
    circle(cx + s * 0.42, cy - s * 0.25, s * 0.48, col)
    polygon([(cx - s * 0.86, cy - s * 0.05), (cx + s * 0.86, cy - s * 0.05),
             (cx, cy + s * 0.95)], col)

def pine(x, base, h, col):
    rect(x - 7, base - h * 0.16, 14, h * 0.16, WOOD_D)
    for i, (wf, yf) in enumerate(((0.46, 0.10), (0.36, 0.38), (0.25, 0.64))):
        w = h * wf
        top = base - h * (yf + 0.42)
        polygon([(x - w/2, base - h * yf), (x + w/2, base - h * yf),
                  (x, top)], col)
        ellipse(x, top + h * 0.05, w * 0.16, h * 0.035, SNOW)   # snow cap

def person(cx, ground, coat, hat, skin, scarf, flip=1):
    """Bundled-up queuer, feet at ground, facing right (flip=1)."""
    # legs + boots
    for dx in (-20, 16):
        rrect(cx + dx - 13, ground - 92, 26, 84, 10, INK)
        rrect(cx + dx - 9, ground - 88, 18, 76, 8, (52, 62, 92))
        rrect(cx + dx - 14, ground - 20, 40, 20, 8, INK)
        rrect(cx + dx - 10, ground - 17, 34, 14, 6, WOOD_D)
    # coat
    polygon([(cx - 52, ground - 78), (cx + 52, ground - 78),
             (cx + 40, ground - 238), (cx - 40, ground - 238)], INK)
    polygon([(cx - 46, ground - 82), (cx + 46, ground - 82),
             (cx + 35, ground - 233), (cx - 35, ground - 233)], coat)
    line(cx, ground - 225, cx, ground - 92, 6, INK)          # zip
    # arm reaching forward-down, mitten
    line(cx + 30 * flip, ground - 215, cx + 66 * flip, ground - 150, 30, INK)
    line(cx + 30 * flip, ground - 215, cx + 66 * flip, ground - 150, 21, coat)
    circle(cx + 70 * flip, ground - 146, 17, INK)
    circle(cx + 70 * flip, ground - 146, 13, scarf)
    # head
    outlined_ellipse(cx + 4 * flip, ground - 282, 40, 44, skin)
    circle(cx + 22 * flip, ground - 278, 5, INK)             # eye, looking ahead
    circle(cx + 30 * flip, ground - 262, 9, CHEEK)
    arc(cx + 16 * flip, ground - 268, 13, 10, 15, 95, 5, INK)  # smile
    # scarf
    rrect(cx - 42, ground - 248, 88, 30, 14, INK)
    rrect(cx - 38, ground - 244, 80, 22, 11, scarf)
    polygon([(cx - 34, ground - 222), (cx - 8, ground - 222),
             (cx - 12, ground - 168), (cx - 38, ground - 172)], scarf)
    # knit hat: dome sitting high so the eyes stay clear of the brim
    ellipse(cx + 2 * flip, ground - 318, 46, 34, INK)
    ellipse(cx + 2 * flip, ground - 320, 41, 30, hat)
    rect(cx - 48, ground - 322, 100, 16, skin)               # trim dome bottom
    outlined_ellipse(cx + 4 * flip, ground - 282, 40, 44, skin)
    circle(cx + 22 * flip, ground - 278, 5, INK)
    circle(cx + 30 * flip, ground - 262, 9, CHEEK)
    arc(cx + 16 * flip, ground - 268, 13, 10, 15, 95, 5, INK)
    rrect(cx - 46, ground - 330, 96, 22, 10, INK)
    rrect(cx - 42, ground - 326, 88, 14, 7, hat)
    circle(cx + 2 * flip, ground - 360, 15, INK)
    circle(cx + 2 * flip, ground - 360, 11, CREAM)           # pom-pom

# ---------------------------------------------------------------- scene
def draw():
    # sky gradient
    for y in range(0, 800, 4):
        t = y / 800
        col = tuple(int(SKY_T[i] + (SKY_B[i] - SKY_T[i]) * t) for i in range(3))
        rect(0, y, W, 4, col)
    # moon + halo, top-left corner
    circle(86, 92, 58, (110, 142, 184))
    circle(86, 92, 44, CREAM)
    circle(72, 80, 9, (238, 220, 186))
    circle(98, 104, 7, (238, 220, 186))
    circle(102, 74, 5, (238, 220, 186))
    # distant pines
    for x, h in ((40, 300), (120, 210)):
        pine(x, 800, h, PINE_D)

    # ---- ground (before the shop so the building sits on the snow) ----
    rect(0, 796, W, H - 796, SNOW)
    ellipse(180, 806, 300, 44, SNOW)
    ellipse(560, 812, 320, 40, SNOW)
    ellipse(900, 806, 280, 44, SNOW)

    # ---- coffee shop (right) ----
    # warm glow spilling from the window onto the snow
    ellipse(690, 884, 150, 34, (246, 232, 204))
    # building
    outlined_rrect(668, 300, 340, 560, 18, (250, 226, 188))
    rect(668, 300, 340, 560, (250, 226, 188))
    for yy in range(360, 850, 62):                            # siding lines
        line(680, yy, 996, yy, 4, (232, 198, 152))
    # roof
    polygon([(636, 316), (1024, 316), (1024, 238), (700, 238)], INK)
    polygon([(648, 308), (1024, 308), (1024, 248), (706, 248)], RED_D)
    polygon([(700, 252), (1024, 252), (1024, 232), (724, 232)], SNOW)  # roof snow
    # sign board: the words the whole queue is here for
    outlined_rrect(688, 330, 300, 104, 16, WOOD_D)
    rrect(700, 342, 276, 80, 12, WOOD)
    text("HOT COFFEE", 838, 356, 5, CREAM)
    steam(838, 420, 13, (255, 214, 150))
    # string lights under the sign, hanging clear of the window frame
    for i in range(9):
        lx = 712 + i * 32
        ly = 446 + (8 if i % 2 else 0)
        line(lx, 438, lx, ly, 3, INK)
        circle(lx, ly + 8, 9, INK)
        circle(lx, ly + 8, 7, WARM)
        circle(lx, ly + 8, 3, CREAM)
    # serving window (warm)
    outlined_rrect(700, 468, 272, 212, 14, WARM)
    rect(712, 480, 248, 188, (255, 214, 130))
    # shelves + jars inside
    line(724, 540, 948, 540, 8, WOOD)
    for jx, jc in ((748, RED), (792, TEAL), (836, MUSTARD)):
        rrect(jx, 496, 32, 44, 7, jc)
        rect(jx + 3, 488, 26, 10, WOOD_D)
    # barista: head, cap, apron, waving arm
    outlined_ellipse(896, 596, 38, 42, SKIN2)
    arc(896, 578, 42, 34, 180, 360, 30, TEAL)
    rrect(852, 566, 88, 18, 9, TEAL)
    circle(884, 594, 5, INK); circle(908, 594, 5, INK)
    arc(896, 606, 14, 11, 15, 165, 5, INK)
    circle(872, 612, 9, CHEEK); circle(920, 612, 9, CHEEK)
    polygon([(856, 680), (936, 680), (924, 634), (868, 634)], TEAL)   # apron
    line(862, 648, 822, 600, 24, TEAL)                        # raised arm
    circle(818, 594, 14, SKIN2)
    # counter
    outlined_rrect(636, 676, 372, 44, 12, WOOD)
    rect(648, 684, 348, 12, (160, 104, 64))
    rect(668, 720, 340, 140, WOOD_D)
    for xx in range(700, 990, 58):
        line(xx, 728, xx, 852, 5, (74, 42, 26))
    # hero steaming cup on the counter
    steam(716, 596, 30, WHITE)
    coffee_cup(716, 640, 66)
    # footprints trailing in from the left
    for i, (fx, fy) in enumerate(((28, 918), (74, 944), (118, 916), (158, 946))):
        ellipse(fx, fy, 20, 9, SNOW_S)

    # shadows
    ellipse(238, 884, 150, 26, SNOW_S)
    ellipse(452, 866, 84, 18, SNOW_S)
    ellipse(578, 882, 84, 18, SNOW_S)

    # ---- the queue: two people ahead of the snowman, stepping toward
    #      the counter so the line reads on a diagonal ----
    person(452, 864, MUSTARD, PURPLE, SKIN1, RED)
    person(578, 880, TEAL, RED, SKIN2, MUSTARD)
    # front person holds a phone up toward the menu
    rrect(636, 700, 30, 48, 7, INK)
    rrect(641, 706, 20, 36, 4, (170, 220, 240))

    # ---- snowman (hero, back of the line) ----
    sx, ground = 238, 884
    # melt puddle first
    ellipse(sx + 6, ground + 8, 148, 27, PUDDLE)
    ellipse(sx + 6, ground + 4, 120, 20, (172, 216, 244))
    # stick arms behind body: left arm droops, right reaches hopefully
    line(sx - 78, 668, sx - 168, 606, 13, WOOD_D)
    line(sx - 150, 620, sx - 182, 574, 9, WOOD_D)
    line(sx - 142, 628, sx - 120, 584, 9, WOOD_D)
    line(sx + 78, 660, sx + 148, 600, 13, WOOD_D)
    line(sx + 132, 612, sx + 162, 572, 9, WOOD_D)
    line(sx + 126, 620, sx + 132, 574, 9, WOOD_D)
    # body: three balls, bottom one slumping a touch
    outlined_ellipse(sx, 782, 128, 104, WHITE)
    outlined_ellipse(sx, 650, 96, 88, WHITE)
    outlined_ellipse(sx + 4, 502, 84, 80, WHITE)
    ellipse(sx - 34, 470, 30, 20, (255, 255, 255))            # head highlight
    # coal buttons
    for by in (612, 656, 700):
        circle(sx + 6, by, 11, INK)
    # scarf
    rrect(sx - 66, 556, 140, 38, 18, INK)
    rrect(sx - 60, 562, 128, 26, 13, RED)
    polygon([(sx + 34, 588), (sx + 76, 588), (sx + 84, 690), (sx + 44, 696)], INK)
    polygon([(sx + 40, 592), (sx + 70, 592), (sx + 77, 682), (sx + 49, 688)], RED)
    for fy in (690, 702):
        line(sx + 50, fy, sx + 80, fy - 4, 6, RED_D)          # fringe
    # earmuffs, kept clear of the cheeks
    arc(sx + 4, 492, 88, 80, 195, 345, 12, RED_D)
    circle(sx - 82, 504, 25, INK); circle(sx - 82, 504, 19, RED)
    circle(sx + 90, 504, 25, INK); circle(sx + 90, 504, 19, RED)
    # face: eyes gazing right toward the coffee, hopeful brows
    circle(sx + 18, 486, 10, INK)
    circle(sx + 56, 486, 10, INK)
    circle(sx + 22, 482, 3.5, WHITE)
    circle(sx + 60, 482, 3.5, WHITE)
    arc(sx + 18, 470, 16, 12, 200, 320, 6, INK)               # brows
    arc(sx + 56, 470, 16, 12, 220, 340, 6, INK)
    # carrot nose pointing at the shop
    polygon([(sx + 32, 496), (sx + 140, 518), (sx + 28, 526)], INK)
    polygon([(sx + 34, 500), (sx + 130, 517), (sx + 32, 522)], CARROT)
    line(sx + 64, 505, sx + 66, 519, 5, (204, 92, 24))
    line(sx + 92, 510, sx + 93, 520, 4, (204, 92, 24))
    # rosy cheeks + patient little smile
    circle(sx - 34, 528, 16, CHEEK)
    circle(sx + 66, 532, 14, CHEEK)
    arc(sx + 22, 526, 26, 20, 25, 130, 7, INK)
    # a hopeful coin held out in the right twig hand, clear of the queue
    circle(sx + 152, 564, 22, INK)
    circle(sx + 152, 564, 17, (250, 204, 72))
    circle(sx + 152, 564, 8, (232, 176, 44))
    # melt drip from chin + from left hand
    ellipse(sx + 40, 588, 7, 13, PUDDLE)
    ellipse(sx - 176, 640, 6, 11, PUDDLE)

    # ---- thought bubble: coffee + heart ----
    for bx, by, br in ((330, 420, 13), (366, 382, 19), (408, 342, 27)):
        outlined_ellipse(bx, by, br, br * 0.85, WHITE, ow=4)
    outlined_ellipse(492, 262, 118, 92, WHITE, ow=5)
    steam(468, 232, 22, (150, 180, 210))
    coffee_cup(468, 282, 62)
    heart(548, 268, 30, RED)

    # ---- queue rope in front ----
    posts = [96, 330, 540]
    for px in posts:
        line(px, 876, px, 946, 12, INK)
        circle(px, 868, 15, INK)
        circle(px, 868, 10, (250, 204, 72))
        ellipse(px, 950, 30, 9, INK)
    for a, b in zip(posts, posts[1:]):
        pts = []
        for i in range(25):
            t = i / 24
            pts.append((a + (b - a) * t, 878 + math.sin(t * math.pi) * 34))
        polyline(pts, 13, INK)
        polyline(pts, 8, RED)

    # falling snow (deterministic scatter)
    seed = 1234567
    for _ in range(150):
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        fx = seed % 1024
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        fy = seed % 780
        seed = (seed * 1103515245 + 12345) % (2 ** 31)
        r = 2.5 + (seed % 40) / 10
        circle(fx, fy, r, (255, 255, 255))

    # caption, small and dry
    text("WORTH IT.", 252, 966, 5, (70, 96, 130))

# ---------------------------------------------------------------- png out
def write_png(path):
    # box-downsample SS x SS -> 1
    raw = bytearray()
    for y in range(H):
        raw.append(0)                                          # filter: none
        row = bytearray(W * 3)
        for x in range(W):
            r = g = b = 0
            for dy in range(SS):
                base = ((y * SS + dy) * CW + x * SS) * 3
                for dx in range(SS):
                    i = base + dx * 3
                    r += buf[i]; g += buf[i + 1]; b += buf[i + 2]
            n = SS * SS
            row[x * 3] = r // n; row[x * 3 + 1] = g // n; row[x * 3 + 2] = b // n
        raw += row

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(bytes(raw), 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)

def main():
    draw()
    try:
        os.makedirs("/output", exist_ok=True)
        out = "/output/entry.png"
        size = write_png(out)
    except OSError:
        os.makedirs("output", exist_ok=True)
        out = os.path.join("output", "entry.png")
        size = write_png(out)
    print(f"wrote {out} ({size} bytes, {W}x{H})")

if __name__ == "__main__":
    main()
