"""Soundtrack for the photo in the wallet. usage: mix.py AUDIO3_DIR MUSIC_SRC.wav OUT.wav [--nomusic]   (levels: voices loud and clear, music under them)"""
import sys, os, json, subprocess, numpy as np, scipy.io.wavfile as wv
from scipy.signal import butter, sosfilt, fftconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import sound
SR = 44100; A, SRC, OUT = sys.argv[1:4]; J = json.load(open(f'{HERE}/timeline.json')); T, TEMPO, total = J['segments'], J['tempo'], J['total']; N = int(total * SR)


def load(p, af='anull'):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', af, '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


V = {k: load(f'{A}/{f}.mp3', f'highpass=f=75,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.1:g=3,atempo={TEMPO}') for k, f in (('milo', 'milo_a'), ('claire', 'claire_b'), ('leo', 'leo_b'))}
y = np.zeros(N)
for i, q in T.items():
    s = V[q['voice']][int(q['src'] / TEMPO * SR):int(q['out'] / TEMPO * SR)].copy(); n = int(.008 * SR); s[:n] *= np.linspace(0, 1, n); s[-n:] *= np.linspace(1, 0, n)
    act = np.abs(s) > np.abs(s).max() * .06; s *= .16 / np.sqrt((s[act] ** 2).mean()); k = int(q['start'] * SR); s = s[:N - k]; y[k:k + len(s)] += s
wv.write(f'{A}/v_raw.wav', SR, (np.clip(y / max(1, np.abs(y).max()), -1, 1) * 32767).astype(np.int16))
hop = SR / 24; e = np.array([np.sqrt((y[int(f * hop):int((f + 1) * hop) + 1] ** 2).mean() + 1e-12) for f in range(int(N / hop))]); json.dump([round(float(min(1, v / np.percentile(e, 93))), 3) for v in e], open(f'{HERE}/loud.json', 'w'))
rng = np.random.default_rng(1); fx = np.zeros(N); bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)


def put(s, at, g): k = int(at * SR); s = s[:N - k]; fx[k:k + len(s)] += s * g


def clip(name, a, b, level=.10, fi=.02, fo=.12):
    s = X[name][int(a * SR):int(b * SR)].copy(); s *= level / np.sqrt(np.sort(s ** 2)[-len(s) // 4:].mean()); n, m = int(fi * SR), int(fo * SR); s[:n] *= np.linspace(0, 1, n); s[-m:] *= np.linspace(1, 0, m); return s


def whoosh(d=.34): n = int(d * SR); return bp(rng.standard_normal(n), 300, 2600) * np.sin(np.linspace(0, np.pi, n)) ** 3
def thud(): n = int(.6 * SR); q = np.arange(n) / SR; return np.sin(2 * np.pi * (48 * q + 14 * (1 - np.exp(-q * 18)) / 18 * 6)) * np.exp(-q * 8)
def paper(d=.22): n = int(d * SR); return bp(rng.standard_normal(n), 1800, 9000) * np.sin(np.linspace(0, np.pi, n)) ** 2 * (.5 + .5 * np.abs(np.sin(np.linspace(0, 23, n))))


X = {k: load(f'{A}/x_{k}.mp3', 'highpass=f=60') for k in ('street', 'bell', 'cup', 'steps', 'laugh')}
C = json.load(open(f'{HERE}/cues.json'))
put(clip('street', 1, 1 + C['ring'] + .4, .030, .05, .5), 0, 1); put(clip('steps', C['steps'][2], C['steps'][2] + C['steps'][1] - C['steps'][0], .075, .03, .15), C['steps'][0], 1)
put(clip('bell', 0, 2.6, .080, .003, .8), C['ring'], 1); put(clip('cup', .12, 1.4, .30, .004, .4), C['smash'], 1); put(clip('laugh', .1, 2.4, .11, .05, .7), C['laugh'], 1)
for at in C['whoosh']: put(whoosh(), at, .28)
for at in C['paper']: put(paper(), at, .20)
for at in C['thud']: put(thud(), at, .42)
wv.write(f'{A}/fx.wav', SR, (np.clip(fx, -1, 1) * 32767).astype(np.int16)); sound.bed(SRC, f'{A}/bed.wav', total)
_, b = wv.read(f'{A}/bed.wav'); b = b.astype(np.float64); g = np.interp(np.arange(len(b)) / SR, C['duck_t'], C['duck_g']); wv.write(f'{A}/bed.wav', SR, (b * g[:, None]).astype(np.int16))      # the music holds its breath, then returns for the ending
fc = ('[0]acompressor=threshold=-24dB:ratio=5:attack=3:release=80:makeup=4,equalizer=f=2800:t=q:w=1:g=3,alimiter=limit=0.7:level=false,volume=2dB,asplit=2[v][k];[1]volume=%s[m];[m][k]sidechaincompress=threshold=0.04:ratio=3:attack=25:release=320[d];'
      '[v]aformat=channel_layouts=stereo[vs];[2]aformat=channel_layouts=stereo[f];[vs][d][f]amix=inputs=3:normalize=0,loudnorm=I=-11:TP=-1.5:LRA=6,alimiter=limit=0.80:level=false') % ('0' if '--nomusic' in sys.argv else '-17dB')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{A}/v_raw.wav', '-i', f'{A}/bed.wav', '-i', f'{A}/fx.wav', '-filter_complex', fc, '-ar', str(SR), '-t', str(total), OUT], check=True); print('ok', total)
