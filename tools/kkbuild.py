# Builds Escarmouche's buildings and machines from KayKit Medieval Hexagon (CC0, Kay Lousberg) through kkrender.
import sys, os, colorsys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kkrender import load, render
from PIL import Image, ImageDraw, ImageFilter, ImageChops
import numpy as np
M, OUT = sys.argv[1], sys.argv[2]
YAW, PITCH = 25, 33
COL = {0: 'blue', 1: 'red'}
def neutral(im):
    """team blue -> weathered canvas / slate, for buildings nobody holds"""
    a = np.asarray(im).astype(float); rgb = a[..., :3] / 255
    h, s, v = np.vectorize(colorsys.rgb_to_hsv)(rgb[..., 0], rgb[..., 1], rgb[..., 2])
    m = (a[..., 3] > 0) & (h > .52) & (h < .70) & (s > .35)
    nr, ng, nb = np.vectorize(colorsys.hsv_to_rgb)(np.full(h.shape, .08), np.full(h.shape, .16), v * .95 + .03)
    out = a.copy(); out[..., 0][m] = nr[m] * 255; out[..., 1][m] = ng[m] * 255; out[..., 2][m] = nb[m] * 255
    return Image.fromarray(out.astype(np.uint8), 'RGBA')
def bld(name, width, yaw=YAW):
    r = {t: render([load('%s/buildings/%s/building_%s_%s.gltf' % (M, COL[t], name, COL[t]))], width, yaw, PITCH) for t in (0, 1)}
    r[2] = neutral(r[0]); return r
STRAW = [(120, 84, 52), (168, 120, 66), (210, 166, 92), (238, 210, 140)]
OUTL = (22, 28, 46)
def nest(im, cx, cy, w):
    """a big straw nest with three eggs, for the aerie"""
    n = Image.new('RGBA', im.size); d = ImageDraw.Draw(n); h = w * .42
    d.ellipse([cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2 + 4], fill=STRAW[0] + (255,))
    d.ellipse([cx - w / 2 + 1, cy - h / 2 - 2, cx + w / 2 - 1, cy + h / 2], fill=STRAW[1] + (255,))
    for k in range(16):
        a = k / 16 * math.pi * 2; x, y = cx + w * .44 * math.cos(a), cy + h * .4 * math.sin(a)
        d.line([(x - 4, y - 1), (x + 4, y + 1)], fill=STRAW[2 + k % 2] + (255,), width=2)
    d.ellipse([cx - w * .3, cy - h * .32, cx + w * .3, cy + h * .2], fill=(92, 62, 46, 255))
    for ex, ey in ((-.13, -.08), (.02, -.16), (.13, -.04)):
        x, y = cx + ex * w, cy + ey * w; r = w * .085
        d.ellipse([x - r, y - r * 1.25, x + r, y + r], fill=(238, 232, 206, 255)); d.ellipse([x - r * .6, y - r, x + r * .2, y - r * .1], fill=(255, 252, 236, 255))
    a = n.split()[3]; edge = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(5)), a)
    o = Image.new('RGBA', n.size, OUTL + (255,)); o.putalpha(edge)
    im = im.copy(); im.alpha_composite(o); im.alpha_composite(n); return im
os.makedirs(OUT + '/b', exist_ok=True)
for key, name, w in (('bar', 'barracks', 156), ('port', 'shipyard', 160)):
    for t, im in bld(name, w).items(): im.save('%s/b/%s%d.png' % (OUT, key, t))
for t, im in bld('watchtower', 120).items():
    bb = im.getbbox(); top = None
    nest(im, im.width * .55, 27, 64).save('%s/b/aerie%d.png' % (OUT, t))
# machines and ships: one render, facing right; a sheet with idle (1), run (2, bobbing), attack (3, recoil)
def sheet(img, fw, recoil=3):
    fr = lambda dx, dy: (img, dx, dy)
    rows = [[fr(0, 0)], [fr(0, 0), fr(0, -2)], [fr(-recoil, 0), fr(-recoil // 2, 0), fr(0, 0)]]
    out = Image.new('RGBA', (fw * 3, fw * 3))
    for j, row in enumerate(rows):
        for i, (im, dx, dy) in enumerate(row):
            out.alpha_composite(im, (i * fw + (fw - im.width) // 2 + dx, j * fw + fw - im.height - 2 + dy))
    return out
def unit(t, parts, width, yaw):
    return render([load(p) for p in parts], width, yaw, PITCH)
meta = {}
for t in (0, 1):
    c = COL[t]; o = '%s/u%d' % (OUT, t); os.makedirs(o, exist_ok=True)
    U = lambda n: '%s/units/%s/%s_%s_accent.gltf' % (M, c, n, c)
    for key, parts, width, yaw, fw in (('catapult', [U('catapult')], 76, 60, 96), ('cannon', [U('cannon')], 80, 60, 96),
                                      ('galleon', [U('ship')], 96, 60, 112), ('cart', [U('cart')], 76, 60, 96)):
        im = unit(t, parts, width, yaw); s = sheet(im, fw); s.save('%s/%s.png' % (o, key)); meta[key] = (fw, im.size)
    # rowboat carrying the team flag
    boat = load('%s/props/boat.gltf' % M); flag = load('%s/props/flag_%s.gltf' % (M, c))
    P, N, C = flag; P = P * 1.9 + np.array([0, .02, 0])
    im = render([boat, (P, N, C)], 70, 60, PITCH); s = sheet(im, 88); s.save('%s/boat.png' % o); meta['boat'] = (88, im.size)
print(meta)
