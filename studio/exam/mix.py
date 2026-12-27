"""Soundtrack for "He ripped my exam". usage: mix.py AUDIO_DIR OUT.wav  (also writes timeline.json)"""
import sys, os, json, subprocess, numpy as np, scipy.io.wavfile as wv
from scipy.signal import butter, sosfilt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import sound
SR = 44100; A, OUT = sys.argv[1:3]; TEMPO = 1.05
EDIT = [('hook', 'milo', .03, 4.22, .10), ('cheater', 'prof', .26, 1.00, .14), ('note', 'milo', 4.86, 8.34, .16), ('behind', 'milo', 8.84, 11.32, .06), ('smirk', 'jake', .48, 1.50, .16),
        ('notme', 'milo', 11.86, 13.36, .06), ('out', 'prof', 2.42, 3.74, .28), ('pieces', 'milo', 13.94, 19.42, .14), ('name', 'milo', 19.88, 25.72, .22), ('his', 'milo', 26.17, 28.52, .35),
        ('turn', 'milo', 29.15, 31.90, .22), ('hundred', 'milo', 32.33, 35.85, .16), ('sorry', 'prof', 5.44, 7.84, .18), ('hand', 'milo', 36.22, 37.82, .22), ('tape', 'jake', 3.36, 6.20, 2.0)]


def load(p, af='anull'):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-af', af, '-ar', str(SR), '-ac', '1', '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


V = {k: load(f'{A}/e_{k}.mp3', f'highpass=f=75,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.1:g=3,atempo={TEMPO}') for k in ('milo', 'prof', 'jake')}
T, t = {}, .0
total = sum((b - a) / TEMPO + g for _, _, a, b, g in EDIT); y = np.zeros(int(total * SR) + SR)
for i, v, a, b, g in EDIT:
    s = V[v][int(a / TEMPO * SR):int(b / TEMPO * SR)].copy(); n = int(.008 * SR); s[:n] *= np.linspace(0, 1, n); s[-n:] *= np.linspace(1, 0, n)
    act = np.abs(s) > np.abs(s).max() * .06
    s *= .16 / np.sqrt((s[act] ** 2).mean()); k = int(t * SR); y[k:k + len(s)] += s
    T[i] = dict(voice=v, src=a, start=round(t, 3), end=round(t + len(s) / SR, 3)); t += len(s) / SR + g
y = y[:int(total * SR)]; json.dump(dict(tempo=TEMPO, total=total, segments=T), open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'timeline.json'), 'w'), indent=1)
wv.write(f'{A}/v_raw.wav', SR, (np.clip(y / max(1, np.abs(y).max()), -1, 1) * 32767).astype(np.int16))
# effects
rng = np.random.default_rng(1); fx = np.zeros_like(y)
bp = lambda x, a, b: sosfilt(butter(2, [a, b], 'band', fs=SR, output='sos'), x)


def put(s, at, g): k = int(at * SR); s = s[:len(fx) - k]; fx[k:k + len(s)] += s * g


def rip(d=.42):
    n = int(d * SR); e = np.linspace(.4, 1, n) * (rng.random(n // 90 + 1).repeat(90)[:n] ** 2.2); return bp(rng.standard_normal(n) * e, 1400, 9000) * np.minimum(1, np.linspace(8, 0, n))


def whoosh(d=.34):
    n = int(d * SR); return bp(rng.standard_normal(n), 300, 2600) * np.sin(np.linspace(0, np.pi, n)) ** 3


def thud():
    n = int(.6 * SR); q = np.arange(n) / SR; return np.sin(2 * np.pi * (48 * q + 14 * (1 - np.exp(-q * 18)) / 18 * 6)) * np.exp(-q * 8)
rp = T['hook']['start'] + (3.28 - .03) / TEMPO; put(rip(), rp - .03, .55)
for k in ('cheater', 'behind', 'notme', 'name', 'his', 'hundred', 'tape'): put(whoosh(), T[k]['start'] - .20, .30)
for at in (T['cheater']['start'], T['out']['start'], T['name']['start'] + (22.68 - 19.88) / TEMPO): put(thud(), at, .45)
wv.write(f'{A}/fx.wav', SR, (np.clip(fx, -1, 1) * 32767).astype(np.int16))
sound.bed(f'{A}/src.wav', f'{A}/bed.wav', total)
fc = ('[0]acompressor=threshold=-24dB:ratio=5:attack=3:release=80:makeup=4,equalizer=f=2800:t=q:w=1:g=3,alimiter=limit=0.7:level=false,volume=2dB,asplit=2[v][k];[1]volume=-17dB[m];[m][k]sidechaincompress=threshold=0.04:ratio=3:attack=25:release=320[d];'
      '[v]aformat=channel_layouts=stereo[vs];[2]aformat=channel_layouts=stereo[f];[vs][d][f]amix=inputs=3:normalize=0,loudnorm=I=-11:TP=-1.5:LRA=6,alimiter=limit=0.80:level=false')
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{A}/v_raw.wav', '-i', f'{A}/bed.wav', '-i', f'{A}/fx.wav', '-filter_complex', fc, '-ar', str(SR), OUT], check=True)
print('total', round(total, 2)); [print(k, v['start'], v['end']) for k, v in T.items()]
