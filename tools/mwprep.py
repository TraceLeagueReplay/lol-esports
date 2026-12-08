# Builds the game's sheets from MiniWorld Sprites (CC0, Shade): rows = idle, run, attack, all facing right.
import sys, os, colorsys, json
from PIL import Image, ImageOps, ImageDraw
SRC, OUT = sys.argv[1], sys.argv[2]
def L(p): return Image.open(os.path.join(SRC, p)).convert('RGBA')
def cell(im, c, r, w, h=None): h = h or w; return im.crop((c*w, r*h, c*w+w, r*h+h))
RAMP = {0: [(22,40,84),(40,82,160),(66,132,222),(122,184,255),(196,226,255)],
        1: [(84,22,26),(150,40,40),(200,60,52),(240,104,90),(255,190,175)]}
def lum(p): return .3*p[0]+.59*p[1]+.11*p[2]
def ramp(t, l):   # l 0..255 -> team colour
    R = RAMP[t]; f = max(0, min(.999, (l-40)/215)) * (len(R)-1); i = int(f); k = f-i
    a, b = R[i], R[min(i+1, len(R)-1)]; return tuple(int(a[j]+(b[j]-a[j])*k) for j in range(3))
def recolor(im, t, pred):
    im = im.copy(); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[3] and pred(p): c = ramp(t, lum(p)); px[x, y] = c + (p[3],)
    return im
SAIL = {(255, 249, 228): 3, (232, 212, 178): 2}
def sailc(im, t):   # the cream cloth of the sails takes the team colour
    im = im.copy(); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[3] and p[:3] in SAIL: px[x, y] = RAMP[t][SAIL[p[:3]]] + (p[3],)
    return im
def body(p): return lum(p) > 70
def sheet(rows, fw):
    n = max(len(r) for r in rows); out = Image.new('RGBA', (n*fw, len(rows)*fw))
    for j, r in enumerate(rows):
        for i, f in enumerate(r):
            out.alpha_composite(f, (i*fw + (fw-f.width)//2, j*fw + (fw-f.height)))
    return out
def foot(sh, fw):   # bottom of the visible pixels in the first frame, as a fraction of the frame
    f = sh.crop((0, 0, fw, fw)); b = f.getbbox(); return round(b[3]/fw, 3), round(b[1]/fw, 3)
def flagged(f, t):  # a little pennant in the team colour above a 16 px machine
    c = Image.new('RGBA', (20, 20)); c.alpha_composite(f, (2, 4)); d = ImageDraw.Draw(c)
    col = RAMP[t][2]; dark = (40, 26, 16, 255)
    d.line([(4, 0), (4, 7)], fill=dark); d.rectangle([5, 0, 8, 2], fill=col + (255,)); d.point((9, 1), fill=col + (255,))
    return c
meta = {}
for t, name in ((0, 'Cyan'), (1, 'Red')):
    o = os.path.join(OUT, 'u%d' % t); os.makedirs(o, exist_ok=True)
    k = L('Characters/Soldiers/Mounted/%sKnight.png' % name)
    sh = sheet([[cell(k, i, 3, 32) for i in range(4)], [cell(k, i, 4, 32) for i in range(4)], [cell(k, i, 5, 32) for i in range(4)]], 32); sh.save(o + '/knight.png'); meta['knight'] = foot(sh, 32)
    dr = L('Characters/Monsters/Dragons/%sDragon.png' % ('Blue' if t == 0 else 'Red'))
    m = lambda im: ImageOps.mirror(im)
    sh = sheet([[m(cell(dr, i, 2, 32)) for i in range(4)], [m(cell(dr, i, 3, 32)) for i in range(4)], [m(cell(dr, i, 6, 32)) for i in range(2)] * 2], 32); sh.save(o + '/dragon.png'); meta['dragon'] = foot(sh, 32)
    wd = L('Characters/Monsters/Dragons/WhiteDragon.png')
    sh = sheet([[m(recolor(cell(wd, i, 2, 32), t, body)) for i in range(4)], [m(recolor(cell(wd, i, 3, 32), t, body)) for i in range(4)], [m(recolor(cell(wd, i, 6, 32), t, body)) for i in range(2)] * 2], 32); sh.save(o + '/wyvern.png'); meta['wyvern'] = foot(sh, 32)
    b = L('Characters/Soldiers/Ranged/Ballista.png'); F = lambda c: flagged(cell(b, c, 2, 16), t)
    sh = sheet([[F(0)], [F(0), F(1), F(2)], [F(0), F(1), F(2), F(1)]], 20); sh.save(o + '/ballista.png'); meta['ballista'] = foot(sh, 20)
    ws = L('Miscellaneous/WarShip.png'); S2 = lambda c, r: sailc(cell(ws, c, r, 32), t)
    sh = sheet([[S2(3, 0), S2(3, 1)], [S2(3, 0), S2(3, 1)], [S2(3, 1), S2(3, 0), S2(3, 1), S2(3, 0)]], 32); sh.save(o + '/warship.png'); meta['warship'] = foot(sh, 32)
    ts = L('Miscellaneous/TransportShip.png'); S3 = lambda c: m(sailc(cell(ts, c, 0, 32), t))
    sh = sheet([[S3(0), S3(1), S3(2)], [S3(0), S3(1), S3(2)], [S3(2), S3(1), S3(0)]], 32); sh.save(o + '/galley.png'); meta['galley'] = foot(sh, 32)
# buildings: 0 blue (cyan roofs), 1 red, 2 neutral (wood)
ob = os.path.join(OUT, 'b'); os.makedirs(ob, exist_ok=True)
PICK = {'keep': ('Keep', 0, 0, 32, 32), 'bar': ('Barracks', 16, 0, 16, 16), 'house': ('Houses', 16, 16, 16, 16),
        'mine': ('Resources', 0, 64, 16, 16), 'port': ('Workshops', 0, 0, 16, 16), 'aerie': ('Tower', 0, 16, 16, 32)}
for own, (col, pre) in enumerate((('Cyan', 'Cyan'), ('Red', 'Red'), ('Wood', ''))):
    for n, (f, x, y, w, h) in PICK.items():
        im = L('Buildings/%s/%s%s.png' % (col, pre, f)).crop((x, y, x+w, y+h)); im.save('%s/%s%d.png' % (ob, n, own))
        if n == 'keep' and own < 2:
            g = ImageOps.grayscale(im).point(lambda v: int(v*.55)); r = Image.merge('RGBA', (g, g, g, im.split()[3])); r.save('%s/keep_x.png' % ob)
print(json.dumps(meta))
