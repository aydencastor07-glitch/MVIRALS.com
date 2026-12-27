"""Fill missing odd frames: motion-interpolate inside a shot where movement is slow, hold the previous frame where it is fast. usage: smooth.py FRAMES_DIR OUT_DIR"""
import sys, os, re, subprocess, tempfile, shutil
import numpy as np
from PIL import Image
src, out = sys.argv[1:3]; os.makedirs(out, exist_ok=True)
shots = [(round(float(a) * 24), round(float(b) * 24)) for a, b in re.findall(r"s\d\d=\(([\d.]+), ([\d.]+)\)", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'film.py')).read())]
P = lambda d, f: f'{d}/{f:05d}.jpg'
small = lambda p: np.asarray(Image.open(p).convert('L').resize((90, 160), Image.BOX)).astype(float)
mix = held = real = 0
for a, b in shots:
    ev = [f for f in range(a, b) if f % 2 == 0 and os.path.exists(P(src, f))]
    for f in range(a, b):
        if os.path.exists(P(src, f)): shutil.copy(P(src, f), P(out, f)); real += 1
    odd = [f for f in range(a, b) if f % 2 and not os.path.exists(P(src, f))]
    if not odd or not ev: continue
    t = tempfile.mkdtemp()
    for i, f in enumerate(ev): shutil.copy(P(src, f), f'{t}/i{i:04d}.jpg')
    if len(ev) > 3: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', '12', '-i', f'{t}/i%04d.jpg', '-vf', 'minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1:scd=none', '-q:v', '2', '-start_number', '0', f'{t}/o%04d.jpg'], check=True)
    for f in odd:
        k = (f - ev[0]); o = f'{t}/o{k:04d}.jpg'; p, n = f - 1, f + 1
        if p in ev and n in ev and os.path.exists(o):
            A, B, O = small(P(src, p)), small(P(src, n)), small(o); d = np.sort(np.abs(A - B).ravel())[-300:].mean(); e = np.maximum(np.minimum(A, B) - O, O - np.maximum(A, B)).clip(0); q = np.sort(e.ravel())[-300:].mean()
            if d < 34 and q < 9: shutil.copy(o, P(out, f)); mix += 1; continue
        s = p if p in ev else n if n in ev else None
        if s is not None: shutil.copy(P(src, s), P(out, f)); held += 1
    shutil.rmtree(t)
print('real', real, 'interpolated', mix, 'held', held)
