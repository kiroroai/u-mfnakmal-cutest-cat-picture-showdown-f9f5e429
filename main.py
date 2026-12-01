#!/usr/bin/env python3
"""Cutest Cat Picture Showdown entry: a ginger kitten mid-yawn, wedged in a box.

v3 (LAST revision): attacks the v2 duel's deciding reason (medium) harder —
individual fur clumps with tone variation and shadowed undersides (not just
thin strokes), a stronger key light with VISIBLE falloff across the face,
and one genuinely textured prop: a knitted blanket edge draped over the box
front. Same mid-yawn concept. v2 halved the peak margin (35.0 -> 18.5);
v3 pushes the same direction further.

Pure stdlib (zlib, struct, math, os). Deterministic: no randomness, no clock.
Renders 1024x1024 with a row-span rasterizer and writes /output/entry.png.
"""
import math
import os
import struct
import zlib

W = H = 1024
OUT = os.environ.get("ENTRY_OUT", "/output/entry.png")

# Palette: 3 cores + 1 accent (warm cream wall, ginger fur, kraft box, pink).
CREAM_TOP = (251, 238, 214)
CREAM_BOT = (242, 214, 180)
BEAM = (255, 247, 224)
BOX = (192, 138, 78)
BOX_DARK = (150, 102, 50)
BOX_LIGHT = (210, 162, 102)
FUR = (232, 149, 90)
FUR_LIGHT = (248, 198, 140)
FUR_DARK = (196, 108, 50)
CREAM_FUR = (250, 224, 182)
PINK = (232, 138, 154)
PINK_DARK = (206, 104, 122)
MOUTH = (118, 44, 44)
TONGUE = (235, 132, 142)
DARK = (72, 46, 30)
WHISKER = (250, 236, 214)
# v2: directed warm light + depth (attack the duel's deciding reason: medium).
GLOW = (255, 222, 170)        # warm light wash from the upper right
RIM = (255, 232, 190)         # rim light on the lit edge
VIG = (216, 172, 128)         # vignette edge tone
FLOOR_TOP = (228, 198, 160)
FLOOR_BOT = (206, 170, 130)
SHADOW = (120, 82, 48)
# v3: push the medium further toward realism (peak judges' converged fix).
HOT = (255, 240, 208)         # hot core of the key light, upper right
COOL = (196, 118, 66)         # cool shadow side of the face, lower left
KNIT = (238, 214, 178)        # knitted blanket band (cream, echoes the wall)
KNIT_DARK = (204, 164, 118)   # knit stitch shadow tone
KNIT_LIGHT = (250, 232, 200)  # knit stitch highlight tone


def h1(i):
    """Deterministic jitter in [0, 1): sin-hash, no random module, no clock."""
    x = math.sin(i * 12.9898 + 78.233) * 43758.5453
    return x - math.floor(x)

rows = [bytearray(W * 3) for _ in range(H)]
_pat = {}


def pat(rgb):
    p = _pat.get(rgb)
    if p is None:
        p = bytes(rgb)
        _pat[rgb] = p
    return p


def span(y, x0, x1, rgb):
    if y < 0 or y >= H:
        return
    x0 = max(0, int(x0))
    x1 = min(W, int(x1))
    if x1 <= x0:
        return
    row = rows[y]
    row[x0 * 3:x1 * 3] = pat(rgb) * (x1 - x0)


def span_a(y, x0, x1, rgb, a):
    """Alpha blend a horizontal run; use sparingly (per-pixel)."""
    if y < 0 or y >= H or a <= 0:
        return
    if a >= 255:
        span(y, x0, x1, rgb)
        return
    x0 = max(0, int(x0))
    x1 = min(W, int(x1))
    if x1 <= x0:
        return
    row = rows[y]
    r, g, b = rgb
    ia = 255 - a
    for x in range(x0, x1):
        i = x * 3
        row[i] = (r * a + row[i] * ia) >> 8
        row[i + 1] = (g * a + row[i + 1] * ia) >> 8
        row[i + 2] = (b * a + row[i + 2] * ia) >> 8


def lerp(c0, c1, t):
    return (int(c0[0] + (c1[0] - c0[0]) * t),
            int(c0[1] + (c1[1] - c0[1]) * t),
            int(c0[2] + (c1[2] - c0[2]) * t))


def ellipse(cx, cy, rx, ry, c_top, c_bot=None, y_lo=None, y_hi=None):
    """Filled ellipse; optional vertical gradient from c_top to c_bot."""
    if c_bot is None:
        c_bot = c_top
    y0 = max(0, cy - ry) if y_lo is None else max(0, y_lo)
    y1 = min(H - 1, cy + ry) if y_hi is None else min(H - 1, y_hi)
    for y in range(y0, y1 + 1):
        dy = (y - cy) / ry
        d = 1.0 - dy * dy
        if d <= 0:
            continue
        dx = rx * math.sqrt(d)
        t = (y - (cy - ry)) / (2.0 * ry)
        span(y, cx - dx, cx + dx + 1, lerp(c_top, c_bot, t))


def ellipse_a(cx, cy, rx, ry, rgb, a):
    for y in range(max(0, cy - ry), min(H, cy + ry + 1)):
        dy = (y - cy) / ry
        d = 1.0 - dy * dy
        if d <= 0:
            continue
        dx = rx * math.sqrt(d)
        span_a(y, cx - dx, cx + dx + 1, rgb, a)


def triangle(ax, ay, bx, by, cx, cy, rgb):
    """Filled triangle, rows scanned top to bottom."""
    pts = sorted([(ax, ay), (bx, by), (cx, cy)], key=lambda p: p[1])
    (x0, y0), (x1, y1), (x2, y2) = pts
    if y2 == y0:
        return
    for y in range(max(0, y0), min(H, y2 + 1)):
        if y < y1:
            t0 = (y - y0) / (y1 - y0) if y1 != y0 else 0.0
            xa = x0 + (x1 - x0) * t0
        else:
            t0 = (y - y1) / (y2 - y1) if y2 != y1 else 0.0
            xa = x1 + (x2 - x1) * t0
        t1 = (y - y0) / (y2 - y0)
        xb = x0 + (x2 - x0) * t1
        span(y, min(xa, xb), max(xa, xb) + 1, rgb)


def disc(cx, cy, r, rgb):
    ellipse(int(cx), int(cy), int(r), int(r), rgb)


def line(x0, y0, x1, y1, rgb, thick=1):
    """Thin line with slight alpha, for whiskers and toe grooves."""
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 2) + 1
    for i in range(n + 1):
        t = i / n
        x = x0 + (x1 - x0) * t
        y = y0 + (y1 - y0) * t
        r = thick
        for yy in range(int(y - r), int(y + r) + 1):
            if 0 <= yy < H:
                span_a(yy, int(x - r), int(x + r) + 1, rgb, 200)


def arc(cx, cy, rx, ry, a0, a1, rgb, thick):
    """Arc drawn as small discs along the parametric curve."""
    steps = int(abs(a1 - a0) * max(rx, ry) / 6) + 8
    for i in range(steps + 1):
        a = a0 + (a1 - a0) * i / steps
        disc(cx + rx * math.cos(a), cy + ry * math.sin(a), thick, rgb)


def fur_fringe(cx, cy, rx, ry, a0, a1, n, seed):
    """Jagged fur edge: small deterministic spikes along an ellipse arc.

    Purpose: the v1 head is a perfectly smooth ellipse (reads as flat vector);
    a ragged fur edge is the cheapest cue that this is fur, not plastic.
    Kept SHORT and close to the fur tones: long dark spikes read as a
    mohawk, not fur. Angles are screen coords: a in (0, pi) is the lower half.
    """
    cols = (FUR, FUR_LIGHT)
    for i in range(n):
        a = a0 + (a1 - a0) * i / max(1, n - 1)
        j = h1(seed + i * 3)
        ln = 5 + 6 * j
        # base points on the ellipse, tip pushed outward
        bx0 = cx + (rx - 2) * math.cos(a - 0.035)
        by0 = cy + (ry - 2) * math.sin(a - 0.035)
        bx1 = cx + (rx - 2) * math.cos(a + 0.035)
        by1 = cy + (ry - 2) * math.sin(a + 0.035)
        tx = cx + (rx + ln) * math.cos(a)
        ty = cy + (ry + ln) * math.sin(a)
        triangle(int(bx0), int(by0), int(bx1), int(by1), int(tx), int(ty),
                 cols[int(h1(seed + i * 7) * 2) % 2])


def strands(cx, cy, r0, r1, a0, a1, n, rgb, seed):
    """Short thin fur strokes radiating between two radii.

    Purpose: strand detail on cheeks/forehead/ears, so the fur reads as
    strands at a glance instead of one flat fill.
    """
    for i in range(n):
        a = a0 + (a1 - a0) * (i + 0.5) / n + (h1(seed + i) - 0.5) * 0.06
        rr = r0 + (r1 - r0) * (0.35 + 0.65 * h1(seed + i + 50))
        line(cx + r0 * math.cos(a), cy + r0 * math.sin(a),
             cx + rr * math.cos(a), cy + rr * math.sin(a), rgb, 1)


def clump(cx, cy, s, seed):
    """One fur clump: a small tuft with tone variation and a shadowed base.

    Purpose (v3, the peak judges' converged fix): v2's thin strand strokes
    were too fine to read as fur at a glance — the face still looked like
    one smooth disc. A clump is a visible lump of fur: a dark soft shadow
    underneath, a mid-tone body, and 2 light tuft tips on top, so each
    clump has its own light and shade. Kept SMALL (s ~ 10-20) and in fur
    tones only: big dark clumps would read as dirt or spots, not fur.
    """
    j0 = h1(seed)
    j1 = h1(seed + 1)
    # Shadowed underside first (soft, so the clump sits ON the fur).
    ellipse_a(cx, int(cy + s * 0.35), int(s * 0.9), max(1, int(s * 0.45)),
              FUR_DARK, 60)
    # Body: mid fur tone, slightly squashed.
    ellipse(cx, cy, s, max(1, int(s * 0.75)),
            lerp(FUR, FUR_DARK, 0.15 + 0.25 * j0))
    # Two light tips, offset up-left toward the key light.
    ellipse(int(cx - s * 0.35), int(cy - s * 0.35), max(1, int(s * 0.45)),
            max(1, int(s * 0.35)), FUR_LIGHT)
    ellipse(int(cx + s * 0.25), int(cy - s * 0.45), max(1, int(s * 0.35)),
            max(1, int(s * 0.3)), lerp(FUR_LIGHT, FUR, 0.5 * j1))
    # One darker root line at the base so the tuft separates from the fur.
    line(int(cx - s * 0.5), int(cy + s * 0.3), int(cx + s * 0.5),
         int(cy + s * 0.3), lerp(FUR, FUR_DARK, 0.55), 1)


def knit_band(x0, x1, y0, y1):
    """A knitted blanket edge draped over the box front.

    Purpose (v3, the peak judges' converged fix): the peak photo's thick
    cream knit blanket is the one thing in the frame with REAL texture.
    Nothing in our picture had any: every surface was a flat fill. A knit
    band gives the eye one honestly textured object — two staggered rows of
    chevron stitches in alternating light/dark cream, with a scalloped top
    edge — so the picture stops reading as all-flat-vector. Drawn as a
    blanket folded over the box front, so the paws drape over it.
    """
    # Band fill: cream, clearly lighter than the kraft box behind it.
    for y in range(y0, y1):
        span(y, x0, x1, KNIT)
    # Scalloped top edge: small discs along the fold.
    for x in range(x0 + 8, x1 - 8, 16):
        disc(x, y0 + 2, 6, KNIT_LIGHT)
    # Two staggered rows of chevron (V) stitches, alternating tones.
    for row, yy in enumerate((y0 + 14, y0 + 30)):
        off = 8 if row == 0 else 0
        for k, x in enumerate(range(x0 + 10 + off, x1 - 14, 16)):
            c = KNIT_DARK if (k % 2 == 0) else KNIT_LIGHT
            line(x, yy, x + 7, yy + 9, c, 2)
            line(x + 7, yy + 9, x + 14, yy, c, 2)
    # Bottom fold shadow: a thin darker line so the band has an edge.
    span(y1 - 2, x0, x1, KNIT_DARK)
    span(y1 - 1, x0, x1, KNIT_DARK)


def background():
    # Vertical gradient with a SMOOTH horizontal vignette: edges fall toward
    # a warmer, darker tone so the wall has depth instead of reading flat.
    # Purpose: depth (criterion 4). Bands step by ~0.06 in blend factor so
    # no band edge is visible (7 coarse bands showed as stripes).
    edges = (0, 40, 80, 130, 190, 260, 340, 684, 764, 834, 894, 944, 984, 1024)
    facs = (0.42, 0.36, 0.29, 0.21, 0.13, 0.06, 0.0,
            0.06, 0.13, 0.21, 0.29, 0.36, 0.42)
    for y in range(H):
        t = y / (H - 1)
        base = lerp(CREAM_TOP, CREAM_BOT, t)
        for k in range(len(edges) - 1):
            f = facs[k]
            span(y, edges[k], edges[k + 1],
                 base if f == 0.0 else lerp(base, VIG, f))
    # Warm light from the upper right (the peak's window light): one large,
    # faint wash over the corner, leading the eye toward the face.
    ellipse_a(880, 110, 460, 340, GLOW, 22)
    # Two faint diagonal sunbeams from the upper left: warm light only,
    # they lead the eye toward the face and nowhere else.
    for y in range(0, 760):
        t = y / 760.0
        bx = 60 + y * 0.55
        span_a(y, bx, bx + 150, BEAM, int(26 * (1 - t)))
        bx2 = 300 + y * 0.55
        span_a(y, bx2, bx2 + 90, BEAM, int(18 * (1 - t)))


def box():
    # Side flaps peeking out behind the cat, slightly darker than the front.
    triangle(150, 700, 330, 636, 360, 700, BOX_DARK)
    triangle(874, 700, 694, 636, 664, 700, BOX_DARK)
    # Floor band: the box now ends above the frame edge, so it sits ON
    # something instead of floating on a flat field (depth, criterion 4).
    for y in range(950, H):
        t = (y - 950) / (H - 950)
        span(y, 0, W, lerp(FLOOR_TOP, FLOOR_BOT, t))
    # Front face, lighter at the top where the light hits it.
    for y in range(700, 950):
        t = (y - 700) / (950 - 700)
        span(y, 150, 874, lerp(BOX_LIGHT, BOX, t))
    # Top edge highlight and tape strip down the middle.
    span(700, 150, 874, BOX_LIGHT)
    span(701, 150, 874, BOX_LIGHT)
    for y in range(702, 950):
        span(y, 494, 530, (222, 178, 118))
    # v3: knitted blanket edge draped over the box front (the textured
    # prop). Drawn after the tape so the blanket folds over it; the paws
    # (drawn later) drape over the blanket in turn.
    knit_band(150, 874, 706, 748)
    # Soft drop shadow on the floor just below the box: grounds it.
    ellipse_a(512, 964, 400, 20, SHADOW, 70)


def cat():
    # Ears (behind the head), then inner ears: short and wide, inner pink
    # kept low so the ear reads as one soft shape, not two triangles.
    triangle(300, 168, 216, 336, 404, 348, FUR)
    triangle(724, 168, 620, 348, 808, 336, FUR)
    triangle(304, 238, 262, 322, 366, 330, PINK)
    triangle(720, 238, 658, 330, 762, 322, PINK)
    # Head: big, round, warm ginger with a vertical light gradient.
    ellipse(512, 470, 296, 278, (240, 164, 102), (226, 140, 82))
    # v3: key light with VISIBLE falloff (the peak judges' fix): a hot core
    # in the upper right, a stronger wash over the lit half, and a deeper
    # cool shadow on the lower left, so the face reads lit-from-one-side
    # instead of evenly washed. Drawn right after the head, before any
    # feature, so eyes/muzzle stay crisp on top.
    ellipse_a(800, 200, 260, 200, HOT, 55)
    ellipse_a(660, 320, 230, 170, GLOW, 62)
    ellipse_a(350, 580, 220, 230, COOL, 42)
    # v2: jagged fur fringe along the cheeks and chin only — short, in fur
    # tones. (No crown fringe: long spikes on top read as a mohawk.)
    fur_fringe(512, 470, 296, 278, 0.35, 2.79, 44, 11)
    # v2: strand strokes on the cheeks only, few and soft — dense dark
    # strokes read as scratches, not fur. Forehead keeps stripes alone.
    soft_dark = lerp(FUR, FUR_DARK, 0.35)
    strands(512, 470, 262, 288, 0.30, 0.80, 9, soft_dark, 21)
    strands(512, 470, 262, 288, 2.34, 2.84, 9, soft_dark, 31)
    strands(512, 470, 262, 288, 0.30, 0.80, 6, FUR_LIGHT, 41)
    strands(512, 470, 262, 288, 2.34, 2.84, 6, FUR_LIGHT, 51)
    # Forehead stripes: five short soft bands, low contrast, following the
    # curve of the crown (outer ones sit a little lower than the middle).
    stripe = lerp(FUR, FUR_DARK, 0.62)
    for cx, cy in ((380, 282), (436, 262), (512, 246), (588, 262), (644, 282)):
        ellipse(cx, cy, 10, 28, stripe)
    # v2: tabby cheek stripes, short and soft, following the cheek curve.
    cheek = lerp(FUR, FUR_DARK, 0.42)
    for (x0, y0, x1, y1) in ((318, 520, 356, 536), (322, 566, 360, 578),
                             (330, 612, 366, 620), (706, 520, 668, 536),
                             (702, 566, 664, 578), (694, 612, 658, 620)):
        line(x0, y0, x1, y1, cheek, 2)
    # v3: fur clumps (the peak judges' fix): individual tufts with tone
    # variation and shadowed undersides, placed to break the smooth head
    # outline (cheeks) and add interior texture (forehead, ear bases).
    # Cheek clumps straddle the jawline so the silhouette itself gets ragged.
    # Interior clumps stay SMALL (s=9): at s=12 their light tips read as
    # isolated pale spots on the flat forehead, not as fur.
    for (cx, cy, s, seed) in (
            (252, 560, 16, 101), (268, 620, 14, 102),
            (772, 560, 16, 103), (756, 620, 14, 104),
            (470, 250, 9, 105), (554, 250, 9, 106),
            (300, 330, 9, 107), (724, 330, 9, 108)):
        clump(cx, cy, s, seed)
    # Muzzle: a soft halo first so the cream patch has no hard cut edge,
    # then the patch itself around nose and mouth.
    ellipse_a(512, 596, 185, 118, (252, 232, 196), 60)
    ellipse(512, 596, 172, 108, CREAM_FUR, (246, 210, 160))
    # Nose: small rounded pink triangle.
    triangle(486, 518, 538, 518, 512, 550, PINK_DARK)
    disc(512, 522, 13, PINK_DARK)
    # Closed happy eyes: upward arcs, squeezed shut in delight.
    arc(388, 486, 56, 30, math.pi, 2 * math.pi, DARK, 9)
    arc(636, 486, 56, 30, math.pi, 2 * math.pi, DARK, 9)
    # Tiny eyelash flicks at the outer ends of each eye.
    line(338, 470, 322, 452, DARK, 2)
    line(686, 470, 702, 452, DARK, 2)
    # The yawn: a wide dark oval, pink tongue rising from its lower half.
    ellipse(512, 648, 106, 80, MOUTH)
    ellipse(512, 672, 62, 44, TONGUE)
    line(512, 636, 512, 700, (190, 90, 100), 2)
    # Whiskers fanning from the muzzle: short, pale, each with a slight bend
    # so they read as whiskers, not ruled lines, and they stay on the fur.
    for (x0, y0, xm, ym, x1, y1) in (
        (396, 578, 330, 566, 268, 546), (396, 600, 330, 598, 268, 594),
        (396, 622, 332, 630, 272, 646),
        (628, 578, 694, 566, 756, 546), (628, 600, 694, 598, 756, 594),
        (628, 622, 692, 630, 752, 646),
    ):
        line(x0, y0, xm, ym, WHISKER, 1)
        line(xm, ym, x1, y1, WHISKER, 1)
    # Paws draped over the box's front edge.
    ellipse(398, 742, 88, 56, FUR, FUR_DARK)
    ellipse(626, 742, 88, 56, FUR, FUR_DARK)
    for cx in (398, 626):
        for dx in (-34, 0, 34):
            arc(cx + dx, 758, 12, 16, 0, math.pi, lerp(FUR, FUR_DARK, 0.6), 3)
    # v2: rim light — a thin warm edge on the lit (right) side of the head
    # and the right ear, the single strongest "directed light" cue.
    # v3: thickened, so the lit edge reads at a glance, not only on zoom.
    arc(512, 470, 294, 276, -1.02, 1.02, RIM, 4)
    line(724, 168, 808, 336, RIM, 3)
    # v2: soft contact shadow where each paw meets the box front.
    ellipse_a(398, 772, 70, 14, SHADOW, 36)
    ellipse_a(626, 772, 70, 14, SHADOW, 36)


def write_png():
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += rows[y]
    data0 = zlib.compress(bytes(raw), 9)
    # Sub filter (predict each byte from the one 3 bytes back in the same row):
    # gradients become long runs of near-zero bytes, so the file shrinks.
    raw1 = bytearray()
    for y in range(H):
        row = rows[y]
        raw1.append(1)
        sub = bytearray(len(row))
        sub[0:3] = row[0:3]
        for i in range(3, len(row)):
            sub[i] = (row[i] - row[i - 3]) & 0xFF
        raw1 += sub
    data1 = zlib.compress(bytes(raw1), 9)
    data = data0 if len(data0) <= len(data1) else data1

    def chunk(typ, payload):
        return (struct.pack(">I", len(payload)) + typ + payload +
                struct.pack(">I", zlib.crc32(typ + payload) & 0xFFFFFFFF))

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", data)
    png += chunk(b"IEND", b"")
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "wb") as f:
        f.write(png)
    return len(png)


def main():
    background()
    box()
    cat()
    n = write_png()
    print(f"wrote {OUT} {n} bytes")


if __name__ == "__main__":
    main()
