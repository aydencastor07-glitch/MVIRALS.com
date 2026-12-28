"""Assemble frames + soundtrack + word captions. usage: edit.py FRAMES_DIR MIX.wav OUT.mp4 [--fps 24] [--size 1080]"""
import sys, os, json, subprocess, argparse
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('frames'); ap.add_argument('mix'); ap.add_argument('out'); ap.add_argument('--fps', type=int, default=24); ap.add_argument('--size', type=int, default=1080); ap.add_argument('--span', default='0,1083', help='first,last+1 frame for an excerpt'); A = ap.parse_args(); SA, SB = map(int, A.span.split(','))
W, H = A.size, A.size * 16 // 9; F = ImageFont.truetype(f'{HERE}/../build/caption.ttf', round(W * .088)); step = 24 // A.fps
COL = dict(milo=(255, 255, 255), prof=(255, 92, 72), jake=(110, 205, 255), emma=(255, 200, 60)); HOT = {'$500', 'MY', 'THIEF!', 'expelled.', 'NEVER', 'NOT', 'Tyler!', 'filmed', 'everything.', 'Jake.', 'Again.'}; REC = (762, 791)
words = json.load(open(f'{HERE}/words.json')); cues = []
for seg, who, w, a, b in words:
    if w.strip(',.').lower() == 'dollars': cues[-1]['b'] = b; continue
    if w == '500': w = '$500'
    c = cues[-1] if cues else None
    if c and c['seg'] == seg and len(c['w']) < 3 and len(' '.join(c['w'] + [w])) <= 13 and c['w'][-1][-1] not in '.!?,' and w not in HOT and c['w'][-1] not in HOT and a - c['b'] < .3: c['w'].append(w); c['b'] = b
    else: cues.append(dict(seg=seg, who=who, w=[w], a=a, b=b))
for c, n in zip(cues, cues[1:] + [dict(a=99)]): c['b'] = min(n['a'], c['b'] + .35)


def caption(im, t):
    c = next((c for c in cues if c['a'] - .03 <= t < c['b']), None)
    if not c: return
    s = ' '.join(c['w']).upper(); k = min(1, (t - c['a'] + .07) / .10); hot = any(w in HOT for w in c['w']); size = round(F.size * (.82 + .18 * k) * (1.28 if hot else 1))
    f = F.font_variant(size=size)
    while f.getlength(s) > W * .88: size -= 4; f = F.font_variant(size=size)
    col = (180, 140, 255) if hot and c['who'] == 'milo' else COL[c['who']]; d = ImageDraw.Draw(im); p = (W / 2, H * .725)
    d.text((p[0], p[1] + size * .06), s, font=f, anchor='mm', fill=(0, 0, 0), stroke_width=round(size * .13), stroke_fill=(0, 0, 0)); d.text(p, s, font=f, anchor='mm', fill=col, stroke_width=round(size * .09), stroke_fill=(12, 10, 16))


def phone_hud(im, f):
    """Camera-app overlay: this shot is what Emma filmed."""
    d = ImageDraw.Draw(im, 'RGBA'); u = W / 1080; g = F.font_variant(size=round(46 * u)); d.rounded_rectangle((W / 2 - 130 * u, 150 * u, W / 2 + 130 * u, 226 * u), 20 * u, fill=(215, 25, 25, 235)); d.text((W / 2, 188 * u), f'00:{7 + (f - REC[0]) // 24:02d}', font=g, fill='white', anchor='mm')
    if (f // 8) % 2 == 0: d.ellipse((70 * u, 165 * u, 112 * u, 207 * u), fill=(230, 25, 25, 255))
    d.text((128 * u, 187 * u), 'REC', font=g, fill='white', anchor='lm'); m, l, k = 48 * u, 120 * u, max(2, round(7 * u))
    for x, sx in ((m, 1), (W - m, -1)):
        for y, sy in ((110 * u, 1), (H - 130 * u, -1)): d.line((x, y, x + sx * l, y), fill=(255, 255, 255, 220), width=k); d.line((x, y, x, y + sy * l), fill=(255, 255, 255, 220), width=k)


ff = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(A.fps), '-i', '-', '-ss', str(SA / 24), '-t', str((SB - SA) / 24), '-i', A.mix, '-vf', 'colorbalance=rm=-.015:bm=.045:rh=-.01:bh=.04,eq=contrast=1.06:saturation=1.14:gamma=1.09,unsharp=5:5:.45:5:5:0,vignette=PI/12', '-c:v', 'libx264', '-preset', 'medium', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', A.out], stdin=subprocess.PIPE)
last, miss = None, []
for f in range(SA, SB, step):
    p = f'{A.frames}/{f:05d}.jpg'
    if os.path.exists(p): last = Image.open(p).convert('RGB').resize((W, H), Image.LANCZOS)
    else: miss.append(f)
    im = (last or Image.new('RGB', (W, H))).copy(); phone_hud(im, f) if REC[0] <= f < REC[1] else None; caption(im, f / 24); ff.stdin.write(im.tobytes())
ff.stdin.close(); ff.wait(); print('missing', len(miss), miss[:10], 'cues', len(cues))
