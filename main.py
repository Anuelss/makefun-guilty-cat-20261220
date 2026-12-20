#!/usr/bin/env python3
"""Caught Red-Handed: The Guilty Cat.

Pure standard library renderer. It draws a bold cartoon scene at twice the
final size, downsamples it for smooth edges, and writes a 1024x1024 PNG.
The cat sits beside a tipped coffee mug, one coffee-stained paw raised in
denial, while a trail of paw prints leads out of the spill straight to it.
"""

import math
import os
import struct
import zlib

SIZE = 1024
SCALE = 2
W = SIZE * SCALE
H = SIZE * SCALE

# Palette: warm wall, wooden counter, orange tabby, red mug, dark coffee.
INK = (43, 30, 24)
WALL_TOP = (250, 228, 178)
WALL_LOW = (244, 205, 142)
WALL_DOT = (238, 192, 126)
COUNTER = (176, 106, 53)
COUNTER_DARK = (140, 78, 38)
COUNTER_LINE = (122, 64, 30)
CAT = (242, 145, 52)
CAT_DARK = (205, 102, 30)
CAT_STRIPE = (184, 82, 24)
CREAM = (255, 238, 205)
PINK = (244, 130, 145)
PINK_DARK = (219, 92, 112)
WHITE = (255, 252, 245)
MUG = (210, 48, 49)
MUG_DARK = (158, 30, 36)
MUG_LIGHT = (240, 96, 88)
COFFEE = (74, 42, 22)
COFFEE_DARK = (52, 29, 15)
COFFEE_LIGHT = (122, 76, 42)
SWEAT = (96, 178, 230)
YELLOW = (255, 199, 44)

pixels = bytearray(W * H * 3)


def put_span(y, x0, x1, color):
    """Fill one horizontal span, clipped to the canvas."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    start = (y * W + x0) * 3
    count = x1 - x0 + 1
    pixels[start:start + count * 3] = bytes(color) * count


def fill_rect(x, y, w, h, color):
    x0, y0 = int(x * SCALE), int(y * SCALE)
    x1, y1 = int((x + w) * SCALE) - 1, int((y + h) * SCALE) - 1
    for yy in range(y0, y1 + 1):
        put_span(yy, x0, x1, color)


def ellipse(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SCALE, cy * SCALE, rx * SCALE, ry * SCALE
    y0, y1 = int(cy - ry), int(cy + ry)
    for yy in range(y0, y1 + 1):
        t = (yy - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        put_span(yy, int(cx - dx), int(cx + dx), color)


def circle(cx, cy, r, color):
    ellipse(cx, cy, r, r, color)


def polygon(points, color):
    """Scanline polygon fill. Points are in final-image coordinates."""
    pts = [(x * SCALE, y * SCALE) for x, y in points]
    y0 = int(min(p[1] for p in pts))
    y1 = int(max(p[1] for p in pts))
    n = len(pts)
    for yy in range(y0, y1 + 1):
        nodes = []
        for i in range(n):
            x_a, y_a = pts[i]
            x_b, y_b = pts[(i + 1) % n]
            if y_a == y_b:
                continue
            if min(y_a, y_b) <= yy < max(y_a, y_b):
                nodes.append(x_a + (yy - y_a) * (x_b - x_a) / (y_b - y_a))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            put_span(yy, int(nodes[i]), int(nodes[i + 1]), color)


def capsule(x0, y0, x1, y1, width, color):
    """Thick line segment with round ends."""
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * width / 2, dx / length * width / 2
    polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
             (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
    circle(x0, y0, width / 2, color)
    circle(x1, y1, width / 2, color)


def polyline(points, width, color):
    for a, b in zip(points, points[1:]):
        capsule(a[0], a[1], b[0], b[1], width, color)


def rounded_rect(x, y, w, h, radius, color):
    fill_rect(x + radius, y, w - 2 * radius, h, color)
    fill_rect(x, y + radius, w, h - 2 * radius, color)
    for cx, cy in ((x + radius, y + radius), (x + w - radius, y + radius),
                   (x + radius, y + h - radius), (x + w - radius, y + h - radius)):
        circle(cx, cy, radius, color)


def ring(cx, cy, rx, ry, width, color):
    """Ellipse outline, drawn as an outer ellipse with the middle refilled
    by the caller when needed; here we plot short capsules along the path."""
    steps = 72
    prev = None
    for i in range(steps + 1):
        a = 2 * math.pi * i / steps
        point = (cx + rx * math.cos(a), cy + ry * math.sin(a))
        if prev is not None:
            capsule(prev[0], prev[1], point[0], point[1], width, color)
        prev = point


def arc(points, width, color):
    polyline(points, width, color)


# A compact 5x7 bitmap font, defined here so no font files are needed.
FONT = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01110", "10001", "10000", "10000", "10000", "10001", "01110"),
    "D": ("11100", "10010", "10001", "10001", "10001", "10010", "11100"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01110", "10001", "10000", "10111", "10001", "10001", "01111"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "!": ("00100", "00100", "00100", "00100", "00100", "00000", "00100"),
    " ": ("00000",) * 7,
}


def text_width(text, cell):
    return len(text) * 6 * cell - cell


def draw_text(text, cx, y, cell, color):
    """Draw text centered on cx, with its top at y. Each font pixel becomes
    a solid block, slightly overdrawn so strokes merge into bold letters."""
    x = cx - text_width(text, cell) / 2
    for ch in text:
        glyph = FONT[ch]
        for row, line in enumerate(glyph):
            for col, bit in enumerate(line):
                if bit == "1":
                    fill_rect(x + col * cell - 1, y + row * cell - 1,
                              cell + 2, cell + 2, color)
        x += 6 * cell


def paw_print(cx, cy, size, angle, color):
    """One paw print: a main pad plus four toes, rotated by angle degrees."""
    rad = math.radians(angle)
    ca, sa = math.cos(rad), math.sin(rad)

    def place(dx, dy, rx, ry):
        ellipse(cx + dx * ca - dy * sa, cy + dx * sa + dy * ca,
                rx, ry, color)

    place(0, size * 0.28, size * 0.52, size * 0.42)
    for dx, dy in ((-0.62, -0.30), (-0.22, -0.52), (0.22, -0.52), (0.62, -0.30)):
        place(dx * size, dy * size, size * 0.20, size * 0.26)


def sweat_drop(cx, cy, size):
    polygon([(cx, cy - size), (cx - size * 0.55, cy + size * 0.35),
             (cx + size * 0.55, cy + size * 0.35)], SWEAT)
    circle(cx, cy + size * 0.35, size * 0.55, SWEAT)
    circle(cx - size * 0.18, cy + size * 0.25, size * 0.16, WHITE)


def star(cx, cy, size, color):
    points = []
    for i in range(8):
        r = size if i % 2 == 0 else size * 0.38
        a = math.pi * i / 4 - math.pi / 2
        points.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    polygon(points, color)


def draw_scene():
    # Wall with a gentle two-tone split and a few soft dots.
    fill_rect(0, 0, SIZE, 470, WALL_TOP)
    fill_rect(0, 470, SIZE, 290, WALL_LOW)
    for cx, cy in ((80, 90), (150, 300), (70, 540), (950, 330), (905, 520),
                   (620, 300), (180, 640)):
        circle(cx, cy, 16, WALL_DOT)

    # A crooked picture frame, knocked askew by the same mysterious force.
    polygon([(52, 66), (238, 42), (258, 218), (74, 244)], INK)
    polygon([(68, 82), (224, 60), (242, 202), (88, 226)], (168, 216, 232))
    circle(128, 116, 26, YELLOW)
    polygon([(88, 226), (150, 150), (196, 196), (222, 168), (242, 202)],
            (110, 178, 120))

    # Counter top and its front edge.
    fill_rect(0, 742, SIZE, 282, COUNTER)
    fill_rect(0, 742, SIZE, 16, COUNTER_DARK)
    for y in (822, 902, 972):
        fill_rect(0, y, SIZE, 7, COUNTER_LINE)
    for x, y in ((120, 790), (470, 862), (880, 940), (250, 940)):
        ellipse(x, y, 42, 9, COUNTER_DARK)

    # Soft shadow under the cat.
    ellipse(395, 918, 285, 52, COUNTER_DARK)

    # Tail first, so it slips behind the body and ends pointing at the mug.
    tail = [(560, 860), (660, 902), (742, 884), (782, 824), (768, 770)]
    polyline(tail, 58, INK)
    polyline(tail, 44, CAT)
    for point in ((648, 898), (724, 886), (772, 826)):
        capsule(point[0] - 8, point[1] - 20, point[0] + 8, point[1] + 20,
                15, CAT_STRIPE)
    circle(768, 762, 25, CREAM)

    # Body: a big sitting pear shape with haunches and a cream belly.
    ellipse(392, 690, 238, 252, INK)
    ellipse(392, 688, 224, 238, CAT)
    ellipse(218, 842, 108, 92, INK)
    ellipse(218, 840, 95, 80, CAT)
    ellipse(566, 842, 108, 92, INK)
    ellipse(566, 840, 95, 80, CAT)
    ellipse(392, 742, 132, 168, CREAM)
    for x, y, tilt in ((238, 640, -1), (232, 716, -1), (548, 640, 1),
                       (554, 716, 1)):
        capsule(x, y, x + 52 * tilt, y + 16, 17, CAT_STRIPE)

    # Front legs on the counter. The left paw is clean and placed with
    # exaggerated care; coffee will tell a different story below.
    capsule(322, 790, 310, 902, 74, INK)
    capsule(322, 790, 310, 902, 58, CAT)
    ellipse(308, 912, 58, 34, INK)
    ellipse(308, 910, 48, 26, CREAM)
    for dx in (-26, 0, 26):
        capsule(308 + dx, 894, 308 + dx, 914, 6, INK)

    # Flattened airplane ears: the classic posture of a cat who knows.
    polygon([(252, 238), (96, 300), (118, 392), (258, 352)], INK)
    polygon([(246, 256), (124, 306), (140, 372), (252, 338)], CAT)
    polygon([(232, 282), (156, 312), (166, 352), (236, 330)], PINK)
    polygon([(532, 238), (688, 300), (666, 392), (526, 352)], INK)
    polygon([(538, 256), (660, 306), (644, 372), (532, 338)], CAT)
    polygon([(552, 282), (628, 312), (618, 352), (548, 330)], PINK)

    # Head.
    circle(392, 392, 218, INK)
    circle(392, 390, 204, CAT)
    ellipse(392, 492, 118, 82, CREAM)
    # Forehead stripes.
    for x in (322, 392, 462):
        capsule(x, 202, x, 262, 19, CAT_STRIPE)
    capsule(252, 238, 286, 284, 16, CAT_STRIPE)
    capsule(532, 238, 498, 284, 16, CAT_STRIPE)
    # Cheek stripes.
    capsule(196, 452, 262, 466, 14, CAT_STRIPE)
    capsule(588, 452, 522, 466, 14, CAT_STRIPE)

    # Worried raised eyebrows, slanted like two tiny roofs.
    capsule(238, 286, 330, 252, 17, INK)
    capsule(546, 286, 454, 252, 17, INK)

    # Huge wide eyes. Both pupils are darted hard to the left, away from
    # the mug on the right: nothing to see here, officer.
    for cx in (306, 478):
        ellipse(cx, 372, 70, 84, INK)
        ellipse(cx, 370, 60, 74, WHITE)
    for cx in (306, 478):
        circle(cx - 34, 344, 23, INK)
        circle(cx - 42, 336, 8, WHITE)
    # Heavy upper lids press down on the panic.
    arc([(240, 330), (306, 292), (372, 330)], 13, INK)
    arc([(412, 330), (478, 292), (544, 330)], 13, INK)

    # Nose and a small, tight, wobbly mouth shifted to one side.
    polygon([(366, 462), (418, 462), (392, 492)], PINK_DARK)
    capsule(392, 492, 392, 510, 7, INK)
    polyline([(340, 524), (368, 512), (392, 526), (418, 512), (446, 524)],
             9, INK)
    # Blush.
    ellipse(238, 492, 42, 24, PINK)
    ellipse(546, 492, 42, 24, PINK)
    # Whiskers, slightly drooping.
    for y0, y1 in ((462, 446), (492, 492), (522, 544)):
        capsule(272, y0, 118, y1, 7, INK)
        capsule(512, y0, 666, y1, 7, INK)

    # Sweat drops of pure innocence.
    sweat_drop(618, 252, 34)
    sweat_drop(102, 420, 28)
    sweat_drop(652, 344, 24)

    # Raised right paw in a firm "stop, was not me" gesture. The pad is
    # stained with coffee, which rather spoils the defence.
    capsule(540, 690, 648, 548, 82, INK)
    capsule(540, 690, 648, 548, 64, CAT)
    ellipse(662, 508, 66, 78, INK)
    ellipse(662, 506, 55, 67, CREAM)
    ellipse(662, 530, 30, 26, PINK)
    for dx, dy in ((-38, 468), (-13, 450), (13, 450), (38, 468)):
        ellipse(662 + dx, dy, 14, 18, PINK)
    # Coffee splat across the raised pad: Exhibit A.
    ellipse(638, 550, 34, 21, COFFEE)
    circle(608, 530, 14, COFFEE)
    circle(672, 564, 11, COFFEE)
    circle(626, 570, 9, COFFEE)
    circle(656, 528, 8, COFFEE)

    # The spill: a glossy dark puddle spreading from the mug mouth,
    # with lobes, splashes and bright highlights.
    ellipse(812, 902, 238, 82, COFFEE_DARK)
    ellipse(812, 896, 226, 74, COFFEE)
    ellipse(640, 918, 118, 48, COFFEE)
    ellipse(942, 846, 84, 40, COFFEE)
    ellipse(724, 842, 96, 36, COFFEE)
    for cx, cy, r in ((560, 884, 17), (592, 946, 13), (986, 922, 15),
                      (908, 970, 12), (668, 972, 10), (1010, 852, 11)):
        circle(cx, cy, r, COFFEE)
    capsule(742, 876, 884, 864, 12, COFFEE_LIGHT)
    capsule(846, 930, 930, 922, 11, WHITE)
    capsule(664, 946, 716, 940, 9, WHITE)

    # Paw prints leading in a neat trail from the spill back across the
    # counter to the cat. The prosecution rests.
    paw_print(660, 892, 40, -65, COFFEE_LIGHT)
    paw_print(548, 922, 42, -80, COFFEE_DARK)
    paw_print(448, 948, 40, -90, COFFEE_DARK)

    # The mug, flat on its side, mouth facing the viewer-left so the
    # coffee pours toward the cat. Handle arcs over the top.
    ring(938, 706, 52, 72, 32, INK)
    ring(938, 706, 52, 72, 19, MUG)
    polygon([(700, 648), (928, 624), (944, 782), (716, 806)], INK)
    polygon([(712, 660), (918, 638), (932, 770), (726, 792)], MUG)
    polygon([(712, 660), (918, 638), (924, 692), (718, 714)], MUG_LIGHT)
    # White band and a coffee-bean badge on the mug body.
    polygon([(792, 650), (856, 644), (862, 780), (798, 786)], WHITE)
    ellipse(827, 714, 24, 32, COFFEE)
    arc([(827, 688), (814, 714), (827, 740)], 7, CREAM)
    # Rim and the dark coffee still inside the mouth.
    ellipse(714, 727, 34, 82, INK)
    ellipse(714, 727, 26, 72, WHITE)
    ellipse(712, 727, 19, 60, COFFEE_DARK)
    ellipse(708, 700, 8, 24, COFFEE_LIGHT)
    # A last ribbon of coffee escaping the rim into the puddle.
    polygon([(700, 772), (736, 776), (760, 852), (700, 852)], COFFEE)
    # Impact stars where the mug landed.
    star(958, 612, 30, YELLOW)
    star(676, 606, 24, YELLOW)
    star(976, 726, 20, YELLOW)
    # Scattered coffee beans.
    for cx, cy in ((586, 838), (964, 806), (640, 806)):
        ellipse(cx, cy, 17, 12, COFFEE_DARK)
        capsule(cx - 10, cy, cx + 10, cy, 5, COFFEE_LIGHT)
    # Speech bubble: the official statement.
    polygon([(612, 186), (540, 268), (668, 214)], INK)
    polygon([(618, 180), (562, 248), (660, 206)], WHITE)
    rounded_rect(556, 28, 444, 186, 42, INK)
    rounded_rect(568, 40, 420, 162, 34, WHITE)
    draw_text("I WAS", 778, 58, 9, INK)
    draw_text("FRAMED.", 778, 130, 9, MUG_DARK)


def downsample():
    """Average each 2x2 block of the supersampled canvas."""
    out = bytearray(SIZE * SIZE * 3)
    row_bytes = W * 3
    for y in range(SIZE):
        top = (2 * y) * row_bytes
        low = top + row_bytes
        dst = y * SIZE * 3
        for x in range(SIZE):
            src = top + x * 6
            below = low + x * 6
            for c in range(3):
                total = (pixels[src + c] + pixels[src + 3 + c] +
                         pixels[below + c] + pixels[below + 3 + c])
                out[dst + c] = total // 4
            dst += 3
    return bytes(out)


def png_bytes(rgb):
    def chunk(kind, data):
        body = kind + data
        return (struct.pack(">I", len(data)) + body +
                struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF))

    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw.extend(rgb[y * stride:(y + 1) * stride])
    header = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) +
            chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
            chunk(b"IEND", b""))


def main():
    draw_scene()
    data = png_bytes(downsample())
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as handle:
        handle.write(data)
    # Read the file back and verify the PNG signature, dimensions and the
    # one-mebibyte cap before reporting success.
    with open(path, "rb") as handle:
        head = handle.read(24)
    if head[:8] != b"\x89PNG\r\n\x1a\n":
        raise SystemExit("entry.png is not a PNG")
    width, height = struct.unpack(">II", head[16:24])
    if (width, height) != (SIZE, SIZE) or len(data) > 1024 * 1024:
        raise SystemExit("entry.png breaks the size gate")
    print("wrote %s (%d bytes, %dx%d)" % (path, len(data), width, height))


if __name__ == "__main__":
    main()
