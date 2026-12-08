# Draws an original "nexus" (a floating crystal on a stone dais), pixel art, team coloured, a few frames.
import sys, math
from PIL import Image, ImageDraw, ImageFilter, ImageChops
OUT = sys.argv[1]
W, H = 192, 232
OUTL = (31, 30, 44, 255)
STONE = [(52, 55, 72), (76, 81, 102), (106, 113, 138), (146, 154, 178), (190, 197, 216)]
TEAM = {0: [(18, 36, 92), (32, 78, 186), (60, 140, 255), (140, 200, 255), (226, 246, 255)],
        1: [(86, 16, 30), (176, 34, 46), (246, 82, 70), (255, 160, 136), (255, 234, 222)]}
def poly(d, pts, c): d.polygon([(round(x), round(y)) for x, y in pts], fill=c + (255,) if len(c) == 3 else c)
def outline(im, w=2):
    a = im.split()[3].point(lambda v: 255 if v > 0 else 0)
    big = a.filter(ImageFilter.MaxFilter(2 * w + 1))
    edge = ImageChops.subtract(big, a)
    o = Image.new('RGBA', im.size, OUTL); o.putalpha(edge); out = Image.new('RGBA', im.size); out.alpha_composite(o); out.alpha_composite(im); return out
def layer(): im = Image.new('RGBA', (W, H)); return im, ImageDraw.Draw(im)
def octo(cx, cy, rx, ry):
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in range(0, 360, 45)]
def dais():
    im, d = layer()
    cx = W / 2
    # lower tier: front wall then top
    top = octo(cx, 186, 84, 26)
    poly(d, [(cx - 84, 186), (cx - 84, 204)] + [(cx + 84 * math.cos(math.radians(a)), 204 + 26 * math.sin(math.radians(a))) for a in range(180, -1, -45)][::-1][::-1] + [(cx + 84, 186)], STONE[1])
    for a0 in range(0, 180, 45):   # wall facets with alternating shade
        a1 = a0 + 45; x0, x1 = cx + 84 * math.cos(math.radians(a0)), cx + 84 * math.cos(math.radians(a1))
        y0, y1 = 186 + 26 * math.sin(math.radians(a0)), 186 + 26 * math.sin(math.radians(a1))
        poly(d, [(x0, y0), (x1, y1), (x1, y1 + 18), (x0, y0 + 18)], STONE[1] if a0 in (0, 90) else STONE[0])
    poly(d, top, STONE[2])
    # upper tier
    poly(d, octo(cx, 172, 60, 18), STONE[3])
    for a0 in range(0, 180, 45):
        a1 = a0 + 45; x0, x1 = cx + 60 * math.cos(math.radians(a0)), cx + 60 * math.cos(math.radians(a1))
        y0, y1 = 172 + 18 * math.sin(math.radians(a0)), 172 + 18 * math.sin(math.radians(a1))
        poly(d, [(x0, y0), (x1, y1), (x1, y1 + 12), (x0, y0 + 12)], STONE[2] if a0 in (0, 90) else STONE[1])
    poly(d, octo(cx, 172, 60, 18), STONE[3])
    poly(d, octo(cx, 170, 44, 12), STONE[4])
    return outline(im)
def runes(t, glow):
    im, d = layer(); cx = W / 2; c = TEAM[t][2 + glow]
    for a in range(22, 180, 45):
        x, y = cx + 84 * math.cos(math.radians(a)) * .99, 186 + 26 * math.sin(math.radians(a)) + 9
        d.rectangle([x - 3, y - 2, x + 2, y + 2], fill=c + (255,)); d.point((x, y - 4), fill=c + (255,))
    poly(d, octo(cx, 170, 30, 7), TEAM[t][1 + glow])
    return im
def spike(side, front):
    # a curved stone claw rising from the dais and bending toward the crystal
    im, d = layer(); cx = W / 2; s = side
    base = 36 if not front else 64; by = 164 if not front else 186
    k = .72 if not front else 1
    pts = [(cx + s * (base + 12), by), (cx + s * (base + 16), by - 40 * k), (cx + s * (base + 6), by - 86 * k), (cx + s * (base - 14), by - 112 * k),
           (cx + s * (base - 8), by - 84 * k), (cx + s * (base - 4), by - 42 * k), (cx + s * (base - 6), by)]
    if not front: poly(d, pts, STONE[1] if s < 0 else STONE[0]); return outline(im)
    poly(d, pts, STONE[2] if s < 0 else STONE[1])
    hl = [(cx + s * (base + 6), by - 2), (cx + s * (base + 9), by - 40), (cx + s * (base + 1), by - 82), (cx + s * (base - 6), by - 96), (cx + s * (base - 4), by - 80), (cx + s * (base), by - 40), (cx + s * (base - 1), by - 2)]
    poly(d, hl, STONE[3] if s < 0 else STONE[2])
    return outline(im)
def crystal(t, bob, glow):
    im, d = layer(); cx = W / 2; T = TEAM[t]; cy = 92 + bob
    top, bot, l, r = (cx, cy - 62), (cx, cy + 54), (cx - 33, cy - 4), (cx + 33, cy - 4)
    poly(d, [top, r, bot, l], T[2])
    poly(d, [top, (cx - 12, cy - 6), bot, l], T[3])        # lit left face
    poly(d, [top, r, bot, (cx + 10, cy - 2)], T[1])         # shaded right face
    poly(d, [top, (cx - 12, cy - 6), (cx - 4, cy + 4), (cx + 10, cy - 2)], T[2])
    poly(d, [(cx - 20, cy - 8), (cx - 12, cy - 26), (cx - 9, cy - 22), (cx - 16, cy - 6)], T[4])   # glint
    d.line([(cx - 2, cy - 44), (cx - 6, cy - 30)], fill=T[4] + (255,), width=2)
    im = outline(im)
    # small shards orbiting
    sh, sd = layer()
    for k in range(3):
        a = math.radians(k * 120 + bob * 25)
        x, y = cx + 46 * math.cos(a), cy + 10 + 16 * math.sin(a)
        poly(sd, [(x, y - 13), (x + 7, y), (x, y + 12), (x - 7, y)], T[3])
        poly(sd, [(x, y - 13), (x + 7, y), (x, y + 12)], T[1])
    sh = outline(sh, 1)
    return im, sh
def halo(t, glow, bob):
    im = Image.new('RGBA', (W, H)); d = ImageDraw.Draw(im); cx = W / 2; cy = 92 + bob; c = TEAM[t][3]
    for r, a in ((70, 30), (54, 46), (40, 64)):
        d.ellipse([cx - r, cy - r * 1.1, cx + r, cy + r * 1.1], fill=c + (a + 12 * glow,))
    # dither the halo edge so it stays pixel art
    px = im.load()
    for y in range(H):
        for x in range(W):
            p = px[x, y]
            if p[3] and p[3] < 40 and (x + y) % 2: px[x, y] = (0, 0, 0, 0)
    return im
def frame(t, i):
    bob = [0, -2, -4, -5, -4, -2][i]; glow = 1 if i in (2, 3) else 0
    im = Image.new('RGBA', (W, H))
    # light beam down to the dais
    b, bd = layer(); poly(bd, [(W / 2 - 14, 100 + bob), (W / 2 + 14, 100 + bob), (W / 2 + 26, 172), (W / 2 - 26, 172)], TEAM[t][3] + (70,))
    im.alpha_composite(dais()); im.alpha_composite(runes(t, glow))
    im.alpha_composite(spike(-1, False)); im.alpha_composite(spike(1, False))
    im.alpha_composite(halo(t, glow, bob)); im.alpha_composite(b)
    c, sh = crystal(t, bob, glow)
    back = sh.crop((0, 0, W, 92 + 6 + bob)); im.alpha_composite(back)
    im.alpha_composite(c)
    front = Image.new('RGBA', (W, H)); front.alpha_composite(sh.crop((0, 92 + 6 + bob, W, H)), (0, 92 + 6 + bob)); im.alpha_composite(front)
    im.alpha_composite(spike(-1, True)); im.alpha_composite(spike(1, True))
    return im
def ruined():
    im = Image.new('RGBA', (W, H)); im.alpha_composite(dais())
    for sd in (-1, 1): im.alpha_composite(spike(sd, True).crop((0, 150, W, H)), (0, 150))
    s, d = layer(); cx = W / 2
    for (x, y, h, k) in ((-24, 168, 26, 0), (8, 172, 34, 1), (30, 166, 18, 0), (-6, 176, 14, 1)):
        poly(d, [(cx + x, y - h), (cx + x + 8, y), (cx + x - 8, y)], (88, 92, 108) if k else (120, 124, 140))
    im.alpha_composite(outline(s))
    g = im.convert('LA').convert('RGBA'); return g
for t in (0, 1):
    sheet = Image.new('RGBA', (W * 6, H))
    for i in range(6): sheet.alpha_composite(frame(t, i), (W * i, 0))
    sheet.save('%s/nexus%d.png' % (OUT, t))
ruined().save('%s/nexus_x.png' % OUT)
