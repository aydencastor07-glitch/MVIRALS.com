"""Music bed and voice levelling.
  sound.py bed SRC.wav OUT.wav SECONDS    calm part of the track, looped to any length
  sound.py voice IN OUT.wav               even, loud, clear voice"""
import sys, subprocess, numpy as np, scipy.io.wavfile as wv
from scipy.signal import butter, sosfiltfilt, fftconvolve
SR = 44100
BPM, BARS = 130.0, 16               # calm section = 16 bars, the drop starts right after


def drop_onset(x):
    """First loud high-frequency transient near the expected drop."""
    hi = np.abs(sosfiltfilt(butter(4, 2000, 'high', fs=SR, output='sos'), x.mean(1)))
    a, b = int(28 * SR), int(31 * SR)
    ref = hi[int(20 * SR):int(28 * SR)].max()
    return (a + np.argmax(hi[a:b] > ref * 2.5)) / SR


def bed(src, out, secs):
    _, x = wv.read(src); x = x.astype(np.float64) / 32768
    d = drop_onset(x); L = BARS * 4 * 60 / BPM
    print(f'drop at {d:.3f}s, 16 bars = {L:.3f}s')
    n = int(round(L * SR)); end = min(n, int((d - .012) * SR)); f = int(.045 * SR)
    seg = x[:end].copy()
    # flatten slow swells so the voice always has the same room
    env = np.sqrt(np.maximum(fftconvolve((seg ** 2).mean(1), np.ones(SR * 2) / (SR * 2), 'same'), 0) + 1e-9)
    seg *= np.clip((np.median(env) / env) ** .6, .5, 1.8)[:, None]
    ramp = np.sin(np.linspace(0, np.pi / 2, f))[:, None]
    seg[-f:] *= ramp[::-1]
    y = np.zeros((int(secs * SR) + n, 2)); at = 0
    while at < secs * SR:
        s = seg.copy()
        if at: s[:f // 6] *= np.linspace(0, 1, f // 6)[:, None]
        y[at:at + len(s)] += s
        if at and n - end + f > 0:                                   # cover the seam with a held tail
            k = n - end + f; t = seg[end - f - k:end - f][::-1] * np.hanning(k)[:, None]; y[at - k:at] += t * .8
        at += n
    y = y[:int(secs * SR)]; o = int(1.2 * SR); y[-o:] *= np.linspace(1, 0, o)[:, None] ** 1.5
    wv.write(out, SR, (y / np.abs(y).max() * .7 * 32767).astype(np.int16))


def voice(src, out):
    af = ('highpass=f=75,equalizer=f=250:t=q:w=1:g=-2,equalizer=f=3500:t=q:w=1.1:g=3.5,equalizer=f=9000:t=h:w=2000:g=2,'
          'dynaudnorm=f=180:g=9:p=0.9:m=12:s=6,acompressor=threshold=-20dB:ratio=3.5:attack=4:release=90:makeup=4,'
          'loudnorm=I=-14:TP=-1.5:LRA=7,alimiter=limit=0.89')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', src, '-af', af, '-ar', str(SR), out], check=True)


if __name__ == '__main__':
    if sys.argv[1] == 'bed': bed(sys.argv[2], sys.argv[3], float(sys.argv[4]))
    else: voice(sys.argv[2], sys.argv[3])
