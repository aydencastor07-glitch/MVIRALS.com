"""Soundtrack for the school-trip story. usage: mix.py AUDIO2_DIR MUSIC_SRC.wav OUT.wav [--nomusic]   (levels: voices loud and clear, music under them)"""
import sys, os, json, subprocess, numpy as np, scipy.io.wavfile as wv
from scipy.signal import butter, sosfilt, fftconvolve
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..'))
import sound
SR = 44100; A, SRC, OUT = sys.argv[1:4]; J = json.load(open(f'{HERE}/timeline.json')); T, TEMPO, total = J['segments'], J['tempo'], J['total']; N = int(total * SR)


def load(p, af='anull'):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', af, '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


V = {k: load(f'{A}/e_{k}.mp3', f'highpass=f=75,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.1:g=3,atempo={TEMPO}') for k in ('milo', 'prof', 'jake', 'emma')}
y = np.zeros(N)
for i, q in T.items():
    s = V[q['voice']][int(q['src'] / TEMPO * SR):int(q['out'] / TEMPO * SR)].copy(); n = int(.008 * SR); s[:n] *= np.linspace(0, 1, n); s[-n:] *= np.linspace(1, 0, n)
    act = np.abs(s) > np.abs(s).max() * .06; s *= .16 / np.sqrt((s[act] ** 2).mean()); k = int(q['start'] * SR); s = s[:N - k]; y[k:k + len(s)] += s
wv.write(f'{A}/v_raw.wav', SR, (np.clip(y / max(1, np.abs(y).max()), -1, 1) * 32767).astype(np.int16))
rng = np.random.default_rng(1); fx = np.zeros(N); bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)


def put(s, at, g): k = int(at * SR); s = s[:N - k]; fx[k:k + len(s)] += s * g


def clip(name, a, b, level=.10, fi=.02, fo=.12):
    s = X[name][int(a * SR):int(b * SR)].copy(); s *= level / np.sqrt(np.sort(s ** 2)[-len(s) // 4:].mean()); n, m = int(fi * SR), int(fo * SR); s[:n] *= np.linspace(0, 1, n); s[-m:] *= np.linspace(1, 0, m); return s


def whoosh(d=.34): n = int(d * SR); return bp(rng.standard_normal(n), 300, 2600) * np.sin(np.linspace(0, np.pi, n)) ** 3
def thud(): n = int(.6 * SR); q = np.arange(n) / SR; return np.sin(2 * np.pi * (48 * q + 14 * (1 - np.exp(-q * 18)) / 18 * 6)) * np.exp(-q * 8)


X = {k: load(f'{A}/x_{k}.mp3', 'highpass=f=60') for k in ('gasp', 'bus', 'drawer', 'bag')}
put(clip('drawer', .22, 1.25), .08, .9); put(clip('drawer', 3.0, 4.3), 1.10, .7); put(clip('drawer', 3.05, 4.1), 3.22, .7); put(clip('drawer', .22, 1.0), 4.92, .8)
put(clip('bag', .15, 3.4), 6.40, 1.1); put(clip('gasp', .18, 1.3), 7.02, .8); put(clip('gasp', .18, 1.3), 26.72, .7); put(clip('gasp', .18, 1.2), 32.35, .55)
b = clip('bus', 6.0, 13.2, .09, .5, 1.2); env = np.sqrt(np.maximum(fftconvolve(b ** 2, np.ones(SR // 2) / (SR // 2), 'same'), 0) + 1e-7); b *= np.clip((.045 / env) ** .65, .3, 6); put(b, 37.95, .9)
for at in (3.06, 10.22, 20.30, 31.02, 33.80): put(whoosh(), at, .30)
for at in (T['thief']['start'], T['pack']['start'] + 1.15, 31.40): put(thud(), at, .45)
wv.write(f'{A}/fx.wav', SR, (np.clip(fx, -1, 1) * 32767).astype(np.int16)); sound.bed(SRC, f'{A}/bed.wav', total)
fc = ('[0]acompressor=threshold=-24dB:ratio=5:attack=3:release=80:makeup=4,equalizer=f=2800:t=q:w=1:g=3,alimiter=limit=0.7:level=false,volume=2dB,asplit=2[v][k];[1]volume=%s[m];[m][k]sidechaincompress=threshold=0.04:ratio=3:attack=25:release=320[d];'
      '[v]aformat=channel_layouts=stereo[vs];[2]aformat=channel_layouts=stereo[f];[vs][d][f]amix=inputs=3:normalize=0,loudnorm=I=-11:TP=-1.5:LRA=6,alimiter=limit=0.80:level=false') % ('0' if '--nomusic' in sys.argv else '-17dB')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{A}/v_raw.wav', '-i', f'{A}/bed.wav', '-i', f'{A}/fx.wav', '-filter_complex', fc, '-ar', str(SR), '-t', str(total), OUT], check=True); print('ok', total)
