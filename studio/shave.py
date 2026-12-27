"""Repaint a Rocketbox head texture as a freshly shaved scalp. usage: shave.py TEXTURE_BASE OUT_BASE
Region coordinates are for the shared head UV layout, on a 1000 px grid."""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter as G, distance_transform_edt as edt, binary_erosion
src, out = sys.argv[1:3]
im = np.asarray(Image.open(src + '_color.tga').convert('RGB')).astype(np.float32) / 255
N = im.shape[0]; k = N / 1000
m = Image.new('L', (N, N), 0); d = ImageDraw.Draw(m)
P = lambda pts: [(x * k, y * k) for x, y in pts]
face = [(500, 142), (440, 156), (385, 182), (350, 225), (336, 280), (325, 340), (310, 400), (285, 432), (200, 455), (0, 470), (0, 1000), (1000, 1000), (1000, 470), (815, 455),
        (720, 432), (692, 400), (678, 340), (664, 280), (650, 225), (615, 182), (560, 156)]
d.polygon(P(face), fill=255)
for cx, s in ((238, 1), (766, -1)):
    e = Image.new('L', (N, N), 0); ImageDraw.Draw(e).ellipse(P([(cx - 42, 288), (cx + 40, 418)])[0] + P([(cx - 42, 288), (cx + 40, 418)])[1], fill=255)
    m.paste(255, mask=e.rotate(12 * s, center=(cx * k, 353 * k)))
keep = np.asarray(m) > 127
rng = np.random.default_rng(3)
box = lambda a, x0, y0, x1, y1: a[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)].reshape(-1, 3).mean(0)
fore = box(im, 430, 170, 570, 225)
# colour bleeding in from the kept skin, fading to one flat tone so the back seam matches
good = binary_erosion(keep, iterations=int(9 * k)) & (im.mean(2) > .30)
yy, xx = np.mgrid[0:N, 0:N] / k
good &= ~((yy > 275) & (yy < 430) & ((xx < 300) | (xx > 700)))      # ears are too red to bleed from
w = np.zeros((N, N), np.float32); acc = np.zeros_like(im)
for sg in (8, 20, 45):
    ww = G(good.astype(np.float32), sg * k)
    c = np.stack([G(im[..., i] * good, sg * k) for i in range(3)], -1) / np.maximum(ww, 1e-5)[..., None]
    t = np.clip(ww * 6, 0, 1) * (1 - w)
    acc += c * t[..., None]; w += t
fill = acc + fore * (1 - w)[..., None]
dist = edt(~keep) / k
far = np.clip((dist - 8) / 75, 0, 1)[..., None]; far = far * far * (3 - 2 * far)
fill = fill * (1 - far) + fore * .97 * far
# skin mottling, pores and a very light shaved shadow
mott = G(rng.standard_normal((N, N)), 14 * k); mott /= mott.std()
pore = G(rng.standard_normal((N, N)), .8); pore /= pore.std()
stub = np.clip((dist - 10) / 40, 0, 1)
fill *= (1 + .012 * mott + .016 * pore)[..., None]
hairs = G(rng.standard_normal((N, N)), 1.0); hairs /= hairs.std(); patch = np.ones((N, N))      # even tone: the two UV halves meet at the top of the skull
dots = np.clip(hairs - .75, 0, 1.4) * stub * patch
fill = fill * (1 - .05 * dots)[..., None] * (1 - (stub * patch)[..., None] * np.array([.30, .24, .17]))
a = G(keep.astype(np.float32), 7 * k)[..., None]
a = np.where(keep[..., None], np.clip(a * 2 - 1, 0, 1) ** .6, 0)
res = im * a + fill * (1 - a)
# lighten the beard shadow for a younger face
b = np.exp(-(((xx - 500) / 170) ** 2 + ((yy - 500) / 62) ** 2) ** 1.5)
low = np.stack([G(res[..., i], 22 * k) for i in range(3)], -1)
target = box(im, 340, 330, 400, 400)
res *= 1 + (np.clip(target / np.maximum(low, .05), .8, 1.7) - 1) * .75 * b[..., None]
# fuller, darker eyebrows
br = np.exp(-(((yy - 255) / 24) ** 4 + ((np.abs(xx - 500) - 62) / 62) ** 4))
lm = res.mean(2); base = G(lm, 9 * k)
sock = np.exp(-(((yy - 279) / 17) ** 4 + ((np.abs(xx - 500) - 52) / 52) ** 4)); lowf = np.stack([G(res[..., i], 6 * k) for i in range(3)], -1)      # even out the dark hollow under the brows
bright = lm > .16
res *= 1 + (np.clip(target * .86 / np.maximum(lowf, .05), 1, 1.9) - 1) * .85 * (sock * bright)[..., None]
hair = np.clip((base - lm) / base * 5, 0, 1) * br
res *= (1 - .55 * G(hair, 1.2 * k))[..., None]
Image.fromarray((np.clip(res, 0, 1) * 255).astype(np.uint8)).save(out + '_color.png')
nm = np.asarray(Image.open(src + '_normal.tga').convert('RGB')).astype(np.float32)
flat = np.array([128, 128, 255], np.float32)
Image.fromarray((nm * a + flat * (1 - a)).astype(np.uint8)).save(out + '_normal.png')
sp = np.asarray(Image.open(src + '_specular.tga').convert('RGB')).astype(np.float32)
Image.fromarray((sp * a + box(sp, 430, 170, 570, 225) * 1.1 * (1 - a)).clip(0, 255).astype(np.uint8)).save(out + '_specular.png')
