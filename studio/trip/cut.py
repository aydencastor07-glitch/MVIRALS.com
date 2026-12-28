"""Line edit for "They found $500 in my backpack": writes timeline.json (segments) and words.json (captions + lip sync)."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__)); TEMPO = 1.05
W = dict(milo='''Somebody .24 .64|stole .72 .88|the .96 1.12|500 1.24 1.6|dollars 1.68 2|for 2.08 2.16|our 2.24 2.32|school 2.4 2.64|trip… 2.72 3.2|and 3.48 3.6|hid 3.68 3.76|it 3.8 3.84|in 3.92 4.16|MY 4.24 4.56|backpack! 4.72 5.3|We'd 5.824 6|saved 6.12 6.24|up 6.32 6.56|all 6.64 6.8|year 6.88 7.12|for 7.2 7.28|that 7.36 7.52|trip. 7.6 7.95|Sir, 8.4 8.76|I 8.88 8.92|swear, 8.96 9.32|it 9.36 9.52|wasn't 9.6 9.84|me! 9.96 10.2|Even 10.56 10.8|my 10.92 11.04|friends 11.2 11.36|backed 11.44 11.68|away. 11.76 12.05|My 12.56 12.72|hand 12.84 12.96|was 13.04 13.12|on 13.2 13.28|the 13.36 13.44|door… 13.6 13.9|when 14.06 14.16|I 14.24 14.28|heard 14.32 14.4|a 14.64 14.747|tiny 14.853 14.96|voice. 15.04 15.5|Emma. 15.92 16.25|In 16.72 16.88|three 16.96 17.2|years, 17.28 17.76|she 17.84 17.92|had 18.04 18.16|NEVER 18.24 18.48|said 18.56 18.72|a 18.76 18.8|word. 18.88 19.25|Everybody 19.6 20.08|turned 20.16 20.4|to 20.48 20.56|look 20.6 20.64|at 20.72 20.88|Jake. 21.04 21.25|It 21.589 21.6|was 21.68 21.84|Tyler! 21.92 22.42|The 22.72 22.8|teacher's 22.92 23.2|favorite. 23.44 23.75|Why 24.16 24.24|did 24.32 24.4|you 24.48 24.56|speak 24.6 24.8|up? 24.88 25.15''',
         prof='''You .2 .24|stole .4 .72|from .8 .96|your 1.04 1.12|own 1.24 1.36|classmates? 1.56 2.25|THIEF! 2.6 3.08|Pack 3.6 3.76|your 3.84 4|things. 4.2 4.5|You're 4.8 4.88|expelled. 4.96 5.65|Milo… 6.773 7.4|I 7.96 8.08|owe 8.16 8.24|you 8.32 8.4|an 8.44 8.48|apology. 8.56 9.25|Again. 9.8 10.35''',
         jake='''Hey! .16 .58|For .81 .96|once, 1.04 1.4|it's 1.44 1.76|NOT 1.92 2.08|me! 2.16 2.6''', emma='''Wait… .24 .9|I 1.24 1.36|filmed 1.52 1.9|everything. 2.04 2.8|Because 3.36 3.68|you 3.76 3.84|always 3.92 4.16|said 4.24 4.32|hi 4.4 4.56|to 4.64 4.72|me. 4.84 5.05''')
# id, voice, source in, source out, pause after
EDIT = [('hook', 'milo', .20, 5.40, .12), ('saved', 'milo', 5.76, 8.02, .95), ('stole', 'prof', .10, 2.36, .06), ('thief', 'prof', 2.54, 3.22, .30), ('swear', 'milo', 8.34, 10.28, .12), ('friends', 'milo', 10.53, 12.12, .12), ('pack', 'prof', 3.56, 5.74, .30),
        ('door', 'milo', 12.50, 15.58, .22), ('wait', 'emma', .18, 2.90, .30), ('emma', 'milo', 15.86, 19.33, .20), ('turned', 'milo', 19.56, 21.32, .16), ('notme', 'jake', .10, 2.66, .25), ('tyler', 'milo', 21.54, 23.80, .45), ('sorry', 'prof', 6.22, 9.32, .25), ('again', 'prof', 9.76, 10.44, .40),
        ('why', 'milo', 24.13, 25.20, .30), ('because', 'emma', 3.26, 5.12, 2.1)]
BUS = 1.7                                                               # music-only drive-by before the last scene


def build():
    words = {v: [(w.rsplit(' ', 2)[0], float(w.rsplit(' ', 2)[1]), float(w.rsplit(' ', 2)[2])) for w in s.split('|')] for v, s in W.items()}; t, T, out = .0, {}, []
    for i, v, a, b, g in EDIT:
        if i == 'why': t += BUS
        T[i] = dict(voice=v, src=a, out=b, start=round(t, 3), end=round(t + (b - a) / TEMPO, 3))
        out += [(i, v, w, round(t + (x - a) / TEMPO, 3), round(t + (y - a) / TEMPO, 3)) for w, x, y in words[v] if x >= a - .02 and y <= b + .02]; t += (b - a) / TEMPO + g
    return T, out, t


if __name__ == '__main__':
    T, out, t = build(); json.dump(dict(tempo=TEMPO, total=round(t, 3), segments=T), open(f'{HERE}/timeline.json', 'w'), indent=1); json.dump(out, open(f'{HERE}/words.json', 'w')); print(round(t, 2), len(out)); [print(k, v['start'], v['end']) for k, v in T.items()]
    print([(w, a) for i, _, w, a, b in out if w in ('trip…', 'and', 'for', 'MY', 'door…', 'when', 'In', 'NEVER', 'Jake.', 'The', 'Tyler!', 'I', 'You\'re', 'year', 'trip.')])
