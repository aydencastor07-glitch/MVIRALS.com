"""Line edit for "The photo in the wallet": writes timeline.json (segments) and words.json (captions + lip sync)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); TEMPO = 1.06
W = dict(milo="I .08 .24|found .36 .48|a .56 .64|wallet .8 .96|on 1 1.04|the 1.12 1.2|street. 1.28 1.84|Inside… 2.08 2.853|was 2.907 2.96|a 3.04 3.12|photo 3.24 3.36|of 3.48 3.6|ME. 3.76 4.2|My 4.56 4.72|face. 4.8 5.493|My 5.547 5.6|eyes. 5.76 6.44|But 6.48 6.56|that 6.68 6.8|jacket? 6.84 7.4|I've 7.6 7.68|never 7.76 8|worn 8.08 8.24|it. 8.32 8.68|And 9.105 9.12|on 9.16 9.2|the 9.28 9.36|back, 9.44 9.88|two 10.08 10.24|words… 10.32 10.92|Find 11.2 11.52|him. 11.6 12.32|I 12.48 12.56|should've 12.64 12.88|called 12.96 13.04|the 13.08 13.12|police. 13.2 13.96|But 14 14.08|I 14.16 14.213|went 14.267 14.32|there 14.4 14.56|instead. 15 15.48|Why 15.662 15.68|do 15.72 15.76|you 15.84 15.92|have 16 16.08|my 16.2 16.32|photo? 16.48 16.96",
         claire="Oh .72 .8|my .88 1.12|God… 1.2 1.92|it's 2.24 2.56|YOU! 2.64 3.08|That's 3.787 3.92|NOT 4 4.24|you 4.32 4.48|in 4.52 4.56|the 4.64 4.72|photo. 4.8 5.44|Your 5.761 6.001|TWIN. 6.081 7.161|You 7.201 7.281|were 7.401 7.521|separated 7.601 8.081|as 8.161 8.321|babies. 8.441 9.254|We 9.308 9.361|looked 9.441 9.681|for 9.761 9.841|you 9.961 10.081|everywhere. 10.241 11.121",
         leo="Mom? .24 .76|Who .96 1.04|is 1.12 1.28|it? 1.4 1.54|My 2.32 2.4|brother… 2.52 3.12|wait, 3.68 4.08|where's 4.16 4.48|your 4.6 4.72|HAIR?! 4.96 5.52")
# id, voice, source in, source out, pause after (seconds of source time)
EDIT = [('wallet', 'milo', .04, 4.34, .12), ('face', 'milo', 4.50, 8.82, .15), ('back', 'milo', 9.06, 12.36, .34), ('police', 'milo', 12.42, 15.56, 1.25), ('oh', 'claire', 0, 3.14, .25), ('why', 'milo', 15.62, 16.99, .35), ('notyou', 'claire', 3.74, 5.52, .50), ('mom', 'leo', .18, 1.60, 1.15), ('twin', 'claire', 5.72, 11.18, .38), ('hair', 'leo', 2.26, 5.54, 1.75)]


def build():
    words = {v: [(w.rsplit(' ', 2)[0], float(w.rsplit(' ', 2)[1]), float(w.rsplit(' ', 2)[2])) for w in s.split('|')] for v, s in W.items()}; t, T, out = 0, {}, []
    for i, v, a, b, g in EDIT:
        T[i] = dict(voice=v, src=a, out=b, start=round(t, 3), end=round(t + (b - a) / TEMPO, 3))
        out += [(i, v, w, round(t + (x - a) / TEMPO, 3), round(t + (y - a) / TEMPO, 3)) for w, x, y in words[v] if x >= a - .02 and y <= b + .02]; t += (b - a + g) / TEMPO
    return T, out, t


if __name__ == '__main__':
    T, out, t = build(); json.dump(dict(tempo=TEMPO, total=round(t, 3), segments=T), open(f'{HERE}/timeline.json', 'w'), indent=1); json.dump(out, open(f'{HERE}/words.json', 'w')); print(round(t, 2), len(out)); print(' '.join(f'{w}@{a:.2f}' for i, _, w, a, b in out)); [print(k, v['start'], v['end']) for k, v in T.items()]
