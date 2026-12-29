"""Fill missing odd frames by two-way optical flow inside each shot; hold the previous frame where the motion is too fast.
usage: smooth.py FRAMES_DIR OUT_DIR [s12,s16 = only these shots]   (needs opencv-python-headless)"""
import sys, os, re, shutil
import cv2, numpy as np
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True); only = sys.argv[3].split(',') if len(sys.argv) > 3 else None; cv2.setNumThreads(1); LIMIT = 62
film = open(os.environ.get('FILM') or os.path.join(os.path.dirname(os.path.abspath(__file__)), 'film.py')).read()
shots = [(n, round(float(a) * 24), round(float(b) * 24)) for n, a, b in re.findall(r"(s\d\d)=\(([\d.]+), ([\d.]+)\)", film) if not only or n in only]
P = lambda d, f: f'{d}/{f:05d}.jpg'


def middle(a, b):
    """Halfway frame, and a score: how much the two warped halves disagree."""
    g = [cv2.createCLAHE(2.0, (8, 8)).apply(cv2.cvtColor(x, cv2.COLOR_BGR2GRAY)) for x in (a, b)]
    d = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM); d.setFinestScale(1); d.setPatchSize(12); d.setPatchStride(4); d.setGradientDescentIterations(30); d.setVariationalRefinementIterations(8)
    f, r = d.calc(g[0], g[1], None), d.calc(g[1], g[0], None); h, w = g[0].shape; X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    warp = lambda im, fl, t: cv2.remap(im, X + fl[..., 0] * t, Y + fl[..., 1] * t, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    fm = cv2.GaussianBlur((warp(f, f, -.5) - warp(r, r, -.5)) / 2, (0, 0), 1.5); A, B = warp(a, fm, -.5).astype(np.float32), warp(b, fm, .5).astype(np.float32)
    df = cv2.GaussianBlur(np.abs(A - B).mean(2), (0, 0), 3); score = np.sort(cv2.resize(df, (90, 160), interpolation=cv2.INTER_AREA).ravel())[-300:].mean()
    return ((A + B) / 2).clip(0, 255).astype(np.uint8), score


for n, a, b in shots:
    real = mix = held = 0
    for f in range(a, b):
        s, p, q = P(src, f), P(src, f - 1), P(src, f + 1)
        if os.path.exists(s): shutil.copy(s, P(out, f)); real += 1; continue
        pe, qe = os.path.exists(p) and f - 1 >= a, os.path.exists(q) and f + 1 < b
        if pe and qe:
            m, sc = middle(cv2.imread(p), cv2.imread(q))
            if sc < LIMIT: cv2.imwrite(P(out, f), m, [cv2.IMWRITE_JPEG_QUALITY, 96]); mix += 1; continue
        if pe or qe: shutil.copy(p if pe else q, P(out, f)); held += 1; print('HELD', n, f)
        else: print('NO FRAME', n, f)
    print(n, 'real', real, 'smoothed', mix, 'held', held, flush=True)
