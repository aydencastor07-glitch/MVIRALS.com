"""Line edit for "The canteen": writes timeline.json (segments), words.json (captions + lip sync). usage: cut.py AUDIO4_DIR"""
import json, os, sys, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); TEMPO = 1.15; SR = 44100
SRC = dict(milo='milo_b', cook='cook_a', head='head_b')
# id, voice, source in, source out, pause after, words (relative timing from the aligner, stretched onto the real speech below)
EDIT = [('found', 'milo', .03, 2.99, .22, "I .08 .16|was .24 .32|in .36 .4|the .48 .56|school .68 .8|canteen .84 1.2|when 1.28 1.36|I 1.52 1.57|found 1.63 1.68|a 1.84 1.92|note 2 2.08|under 2.16 2.32|my 2.4 2.48|plate. 2.68 3.0"),
        ('dont', 'milo', 3.42, 4.16, .13, "Don't 3.44 3.76|eat. 3.84 4.15"), ('watch', 'milo', 4.49, 5.26, .34, "He's 4.48 4.72|watching 4.84 5.0|YOU. 5.02 5.25"),
        ('look', 'milo', 6.00, 6.82, .14, "I 6 6.08|looked 6.16 6.35|up. 6.45 6.8"), ('behind', 'milo', 7.02, 9.71, .30, "Behind 7.04 7.28|the 7.32 7.36|counter, 7.44 7.88|the 8 8.04|new 8.08 8.24|cook 8.32 8.56|wouldn't 8.6 8.8|take 8.88 8.96|his 9.04 9.12|eyes 9.24 9.36|off 9.44 9.52|me. 9.55 9.68"),
        ('hungry', 'cook', 2.38, 3.36, .16, "Not 2.48 2.72|hungry? 2.8 3.34"), ('notreally', 'milo', 11.385, 12.54, .20, "Not 11.4 11.72|really, 11.78 12.1|sir. 12.16 12.5"),
        ('kids', 'milo', 12.80, 15.205, .16, "All 12.88 12.96|around 13.04 13.28|me, 13.4 13.56|three 13.6 13.76|hundred 13.84 14.08|kids 14.16 14.32|were 14.4 14.48|about 14.56 14.72|to 14.8 14.88|eat. 15.0 15.33"),
        ('tray', 'milo', 16.398, 17.93, .07, "I 16.42 16.47|flipped 16.5 16.8|my 16.84 16.92|tray 16.96 17.2|and 17.28 17.44|screamed… 17.48 17.9"), ('fight', 'milo', 18.09, 19.20, .18, "FOOD 18.12 18.5|FIGHT! 18.56 19.16"),
        ('flying', 'milo', 19.37, 21.74, .12, "In 19.44 19.6|two 19.68 19.76|seconds, 19.84 20.24|food 20.32 20.48|was 20.56 20.72|flying 20.85 21.12|everywhere! 21.2 21.72"), ('burst', 'milo', 21.92, 24.14, .15, "The 21.95 22|headmaster 22.12 22.56|burst 22.64 22.88|in, 22.96 23.24|red 23.28 23.44|with 23.52 23.68|rage. 23.84 24.12"),
        ('who', 'head', .085, 1.46, .28, "WHO .16 .5|DID .62 .88|THIS?! .94 1.42"), ('menu', 'milo', 24.37, 25.85, .14, "Then 24.4 24.56|I 24.66 24.72|saw 24.78 24.88|the 24.96 25.04|menu 25.12 25.28|on 25.36 25.44|the 25.48 25.52|wall. 25.56 25.82"),
        ('same', 'milo', 26.15, 27.75, .20, "The 26.2 26.26|same 26.34 26.52|handwriting 26.6 27.1|as 27.18 27.26|the 27.3 27.36|note. 27.42 27.72"), ('cook', 'milo', 28.02, 29.26, .10, "The 28.06 28.14|cook 28.22 28.4|wasn't 28.46 28.64|the 28.7 28.78|danger. 28.84 29.22"), ('warn', 'milo', 29.42, 30.43, .22, "He 29.46 29.52|was 29.6 29.76|warning 29.84 30.08|us. 30.14 30.4"),
        ('held', 'milo', 30.61, 32.49, .14, "So 30.66 30.8|I 30.92 31|held 31.06 31.16|out 31.2 31.32|a 31.4 31.46|plate 31.5 31.66|to 31.7 31.76|the 31.8 31.86|headmaster. 31.9 32.46"), ('bite', 'milo', 32.71, 33.49, .30, "One 32.76 32.92|bite, 32.98 33.18|sir? 33.24 33.46"),
        ('back', 'milo', 33.77, 34.51, .10, "He 33.8 33.9|backed 33.96 34.14|away. 34.18 34.48"), ('sick', 'milo', 34.77, 37.74, .10, "He 34.82 34.88|wanted 34.98 35.12|to 35.16 35.2|make 35.28 35.36|us 35.44 35.52|all 35.62 35.76|sick, 35.84 36.16|shut 36.24 36.4|the 36.44 36.48|school, 36.56 36.84|and 36.88 37.04|sell 37.12 37.28|the 37.32 37.36|land. 37.42 37.7"),
        ('police', 'milo', 38.02, 39.10, .20, "The 38.06 38.14|police 38.22 38.46|took 38.52 38.62|him 38.66 38.72|away. 38.78 39.06"), ('andme', 'milo', 39.34, 39.90, .10, "And 39.38 39.54|me? 39.62 39.88"), ('week', 'milo', 40.09, 41.18, .18, "A 40.12 40.18|week's 40.24 40.5|detention. 40.56 41.14"),
        ('would', 'milo', 41.36, 42.49, .45, "Would 41.4 41.52|YOU 41.6 41.76|have 41.82 41.92|punished 41.98 42.24|me? 42.28 42.46")]


def load(p): return np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-ac', '1', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout, np.float32)


if __name__ == '__main__':
    V = {k: load(f'{sys.argv[1]}/{f}.mp3') for k, f in SRC.items()}; t, T, out = 0, {}, []
    for i, v, a, b, g, w in EDIT:
        T[i] = dict(voice=v, src=a, out=b, start=round(t, 3), end=round(t + (b - a) / TEMPO, 3)); x = V[v][int(a * SR):int(b * SR)]; h = int(.01 * SR); e = np.sqrt((x[:len(x) // h * h].reshape(-1, h) ** 2).mean(1)); on = np.where(e > e.max() * .06)[0]; r0, r1 = a + on[0] * .01, a + (on[-1] + 1) * .01        # where the voice really starts and stops
        W = [(q.rsplit(' ', 2)[0], float(q.rsplit(' ', 2)[1]), float(q.rsplit(' ', 2)[2])) for q in w.split('|')]; p0, p1 = W[0][1], W[-1][2]; f = lambda s: t + (r0 + (s - p0) / (p1 - p0) * (r1 - r0) - a) / TEMPO
        out += [(i, v, n, round(f(p), 3), round(f(q), 3)) for n, p, q in W]; t += (b - a + g) / TEMPO
    json.dump(dict(tempo=TEMPO, total=round(t, 3), segments=T), open(f'{HERE}/timeline.json', 'w'), indent=1); json.dump(out, open(f'{HERE}/words.json', 'w')); print(round(t, 2), len(out)); print(' '.join(f'{w}@{a:.2f}' for i, _, w, a, b in out))
