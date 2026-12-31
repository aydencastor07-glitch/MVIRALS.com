"""Voice loudness per film frame (drives jaw opening). usage: loud.py VOICE.mp3"""
import sys, os, json, numpy as np
from cut import load, SR, HERE
y = load(sys.argv[1]); h = SR / 24; e = np.array([np.sqrt((y[int(f * h):int((f + 1) * h) + 1] ** 2).mean() + 1e-12) for f in range(int(len(y) / h))]); json.dump([round(float(min(1, v / np.percentile(e, 93))), 3) for v in e], open(f'{HERE}/loud.json', 'w')); print(len(e))
