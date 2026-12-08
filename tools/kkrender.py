# Renders KayKit (CC0) glTF models to pixel-art sprites: orthographic 3/4 view, toon shading,
# hard pixels, dark outline in the Tiny Swords ink colour.  usage: kkrender.py model.gltf out.png width [yaw pitch]
import sys, json, math, struct, os
import numpy as np
from PIL import Image, ImageFilter, ImageChops
OUTL = np.array([22, 28, 46], float)
def quat_mat(q):
    x, y, z, w = q
    return np.array([[1-2*(y*y+z*z), 2*(x*y-z*w), 2*(x*z+y*w), 0], [2*(x*y+z*w), 1-2*(x*x+z*z), 2*(y*z-x*w), 0],
                     [2*(x*z-y*w), 2*(y*z+x*w), 1-2*(x*x+y*y), 0], [0, 0, 0, 1]])
def node_mat(n):
    if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
    T = np.eye(4); R = np.eye(4); S = np.eye(4)
    if 'translation' in n: T[:3, 3] = n['translation']
    if 'rotation' in n: R = quat_mat(n['rotation'])
    if 'scale' in n: S[0, 0], S[1, 1], S[2, 2] = n['scale']
    return T @ R @ S
def load(path):
    g = json.load(open(path)); d = os.path.dirname(path)
    bufs = [open(os.path.join(d, b['uri']), 'rb').read() for b in g['buffers']]
    def acc(i):
        a = g['accessors'][i]; bv = g['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4}[a['type']]; dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a['componentType']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0); cnt = a['count']
        stride = bv.get('byteStride', 0); size = np.dtype(dt).itemsize * n
        raw = bufs[bv['buffer']]
        if stride and stride != size:
            arr = np.stack([np.frombuffer(raw, dt, n, off + k * stride) for k in range(cnt)])
        else: arr = np.frombuffer(raw, dt, cnt * n, off).reshape(cnt, n)
        return arr.astype(np.float64) if dt == np.float32 else arr.astype(np.int64)
    tex = {}
    def texture(mi):
        m = g['materials'][mi]; pbr = m.get('pbrMetallicRoughness', {})
        if 'baseColorTexture' in pbr:
            src = g['textures'][pbr['baseColorTexture']['index']]['source']; uri = g['images'][src]['uri']
            if uri not in tex: tex[uri] = np.asarray(Image.open(os.path.join(d, uri)).convert('RGB'), float)
            return tex[uri], None
        return None, np.array(pbr.get('baseColorFactor', [1, 1, 1, 1])[:3]) * 255
    P, N, C = [], [], []
    def walk(ni, M):
        n = g['nodes'][ni]; M2 = M @ node_mat(n)
        if 'mesh' in n:
            for pr in g['meshes'][n['mesh']]['primitives']:
                pos = acc(pr['attributes']['POSITION']); nor = acc(pr['attributes']['NORMAL'])
                idx = acc(pr['indices']).reshape(-1, 3) if 'indices' in pr else np.arange(len(pos)).reshape(-1, 3)
                pw = (M2 @ np.c_[pos, np.ones(len(pos))].T).T[:, :3]
                nw = (M2[:3, :3] @ nor.T).T
                img, col = texture(pr.get('material', 0)) if 'material' in pr else (None, np.array([200, 200, 200.]))
                tri = pw[idx]; P.append(tri); N.append(nw[idx].mean(1))
                if img is not None:
                    uv = acc(pr['attributes']['TEXCOORD_0'])[idx].mean(1)
                    h, w = img.shape[:2]; u = np.clip((uv[:, 0] % 1) * w, 0, w - 1).astype(int); v = np.clip((uv[:, 1] % 1) * h, 0, h - 1).astype(int)
                    C.append(img[v, u])
                else: C.append(np.tile(col, (len(tri), 1)))
        for c in n.get('children', []): walk(c, M2)
    for ni in g['scenes'][g.get('scene', 0)]['nodes']: walk(ni, np.eye(4))
    return np.concatenate(P), np.concatenate(N), np.concatenate(C)
def render(models, width, yaw=0, pitch=38, light=(-.5, .8, .6), pad=4, out_h=None, levels=(.62, .8, .93, 1.06), ink=True):
    P, N, C = [np.concatenate(z) for z in zip(*models)]
    cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw)); cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]); Rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    R = Rx @ Ry
    V = P.reshape(-1, 3) @ R.T; V = V.reshape(-1, 3, 3)
    Nn = N / (np.linalg.norm(N, axis=1, keepdims=True) + 1e-9)
    L = np.array(light, float); L /= np.linalg.norm(L)
    lam = np.clip(Nn @ L, 0, 1)
    shade = np.where(lam > .75, levels[3], np.where(lam > .45, levels[2], np.where(lam > .2, levels[1], levels[0])))
    col = np.clip(C * shade[:, None], 0, 255)
    xs, ys = V[:, :, 0], -V[:, :, 1]; zs = V[:, :, 2]
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    s = (width - 2 * pad) / (x1 - x0); Wd = width; Hd = int(math.ceil((y1 - y0) * s)) + 2 * pad
    X = (xs - x0) * s + pad; Y = (ys - y0) * s + pad
    zb = np.full((Hd, Wd), -1e9); img = np.zeros((Hd, Wd, 3)); tid = np.full((Hd, Wd), -1)
    for i in range(len(X)):
        ax, bx, cx = X[i]; ay, by, cyy = Y[i]
        mnx, mxx = int(max(0, math.floor(min(ax, bx, cx)))), int(min(Wd - 1, math.ceil(max(ax, bx, cx))))
        mny, mxy = int(max(0, math.floor(min(ay, by, cyy)))), int(min(Hd - 1, math.ceil(max(ay, by, cyy))))
        if mnx > mxx or mny > mxy: continue
        den = (by - cyy) * (ax - cx) + (cx - bx) * (ay - cyy)
        if abs(den) < 1e-12: continue
        gx, gy = np.meshgrid(np.arange(mnx, mxx + 1) + .5, np.arange(mny, mxy + 1) + .5)
        w0 = ((by - cyy) * (gx - cx) + (cx - bx) * (gy - cyy)) / den
        w1 = ((cyy - ay) * (gx - cx) + (ax - cx) * (gy - cyy)) / den
        w2 = 1 - w0 - w1
        m = (w0 >= -1e-6) & (w1 >= -1e-6) & (w2 >= -1e-6)
        if not m.any(): continue
        z = w0 * zs[i, 0] + w1 * zs[i, 1] + w2 * zs[i, 2]
        sub = zb[mny:mxy + 1, mnx:mxx + 1]; upd = m & (z > sub)
        sub[upd] = z[upd]; img[mny:mxy + 1, mnx:mxx + 1][upd] = col[i]; tid[mny:mxy + 1, mnx:mxx + 1][upd] = i
    alpha = (tid >= 0)
    rgb = img.copy()
    if ink:   # inner ink lines where depth jumps (parts in front of others)
        dz = np.zeros_like(zb); zz = np.where(alpha, zb, -1e9)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            sh = np.roll(np.roll(zz, dy, 0), dx, 1)
            jump = alpha & (np.roll(np.roll(alpha, dy, 0), dx, 1)) & ((sh - zz) > (y1 - y0) * s * .0 + 6 / s * s * .02 * (x1 - x0) * s / width * 8)
            dz = np.maximum(dz, jump)
        rgb[dz > 0] = rgb[dz > 0] * .35 + OUTL * .65
    im = Image.fromarray(np.dstack([rgb, alpha * 255]).astype(np.uint8), 'RGBA')
    a = im.split()[3]; edge = ImageChops.subtract(a.filter(ImageFilter.MaxFilter(5)), a)
    o = Image.new('RGBA', im.size, tuple(OUTL.astype(int)) + (255,)); o.putalpha(edge)
    big = Image.new('RGBA', (im.width + 4, im.height + 4)); big.alpha_composite(o.resize(im.size), (2, 2))
    res = Image.new('RGBA', (im.width + 4, im.height + 4))
    a2 = Image.new('L', res.size); a2.paste(a, (2, 2)); edge2 = ImageChops.subtract(a2.filter(ImageFilter.MaxFilter(5)), a2)
    o2 = Image.new('RGBA', res.size, tuple(OUTL.astype(int)) + (255,)); o2.putalpha(edge2); res.alpha_composite(o2); res.alpha_composite(im, (2, 2))
    return res
if __name__ == '__main__':
    path, out, width = sys.argv[1], sys.argv[2], int(sys.argv[3])
    yaw = float(sys.argv[4]) if len(sys.argv) > 4 else 0; pitch = float(sys.argv[5]) if len(sys.argv) > 5 else 38
    render([load(path)], width, yaw, pitch).save(out)
