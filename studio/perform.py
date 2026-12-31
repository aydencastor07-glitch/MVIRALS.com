"""Acting layer: living eyes, soft lip sync, blended emotions and a joint check that refuses broken wrists.
Collect everything first (emote / speak / look / blink), then finish() writes one clean curve per frame."""
import bpy, math, random
from mathutils import Vector, Quaternion, Matrix, noise

SAY = {'i': 'aa I', 'found': 'FF aa U nn', 'a': 'E', 'wallet': 'U O nn E DD', 'on': 'O nn', 'the': 'TH E', 'street': 'SS DD RR I DD', 'inside': 'I nn SS aa I DD', 'was': 'U aa SS', 'photo': 'FF O DD O', 'of': 'aa FF', 'me': 'PP I', 'my': 'PP aa I', 'face': 'FF E I SS', 'eyes': 'aa I SS',
       'but': 'PP aa DD', 'that': 'TH aa DD', 'jacket': 'CH aa KK E DD', "i've": 'aa I FF', 'never': 'nn E FF RR', 'worn': 'U O RR nn', 'it': 'I DD', 'and': 'aa nn DD', 'back': 'PP aa KK', 'two': 'DD U', 'words': 'U RR DD SS', 'find': 'FF aa I nn DD', 'him': 'I PP', "should've": 'CH U DD FF', 'called': 'KK O nn DD',
       'police': 'PP O nn I SS', 'went': 'U E nn DD', 'there': 'TH E RR', 'instead': 'I nn SS DD E DD', 'oh': 'O U', 'god': 'KK O DD', "it's": 'I DD SS', 'you': 'I U', 'why': 'U aa I', 'do': 'DD U', 'have': 'aa FF', "that's": 'TH aa DD SS', 'not': 'nn O DD', 'in': 'I nn', 'mom': 'PP O PP', 'who': 'U', 'is': 'I SS',
       'your': 'I O RR', 'twin': 'DD U I nn', 'were': 'U RR', 'separated': 'SS E PP aa RR E I DD E DD', 'as': 'aa SS', 'babies': 'PP E I PP I SS', 'we': 'U I', 'looked': 'nn U KK DD', 'for': 'FF O RR', 'everywhere': 'E FF RR I U E RR', 'brother': 'PP RR aa TH RR', 'wait': 'U E I DD', "where's": 'U E RR SS', 'hair': 'E RR'}
SAY.update({'school': 'SS KK U nn', 'canteen': 'KK aa nn DD I nn', 'when': 'U E nn', 'note': 'nn O U DD', 'under': 'aa nn DD RR', 'plate': 'PP nn E I DD', "don't": 'DD O U nn DD', 'eat': 'I DD', "he's": 'I SS', 'watching': 'U O CH I nn', 'up': 'aa PP', 'behind': 'PP I aa I nn DD', 'counter': 'KK aa U nn DD RR', 'new': 'nn I U', 'cook': 'KK U KK',
            "wouldn't": 'U DD nn DD', 'take': 'DD E I KK', 'his': 'I SS', 'off': 'O FF', 'hungry': 'aa nn KK RR I', 'really': 'RR I nn I', 'sir': 'SS E RR', 'all': 'O nn', 'around': 'E RR aa U nn DD', 'three': 'TH RR I', 'hundred': 'aa nn DD RR DD', 'kids': 'KK I DD SS', 'about': 'E PP aa U DD', 'to': 'DD U', 'flipped': 'FF nn I PP DD', 'tray': 'DD RR E I',
            'screamed': 'SS KK RR I PP DD', 'food': 'FF U U DD', 'fight': 'FF aa I DD', 'seconds': 'SS E KK nn SS', 'flying': 'FF nn aa I nn', 'headmaster': 'E DD PP aa SS DD RR', 'burst': 'PP E RR SS DD', 'red': 'RR E DD', 'with': 'U I TH', 'rage': 'RR E I CH', 'did': 'DD I DD', 'this': 'TH I SS', 'then': 'TH E nn', 'saw': 'SS O', 'menu': 'PP E nn I U', 'wall': 'U O nn',
            'same': 'SS E I PP', 'handwriting': 'aa nn DD RR aa I DD I nn', "wasn't": 'U aa SS nn DD', 'danger': 'DD E I nn CH RR', 'he': 'I', 'warning': 'U O RR nn I nn', 'us': 'aa SS', 'so': 'SS O U', 'held': 'E nn DD', 'out': 'aa U DD', 'one': 'U aa nn', 'bite': 'PP aa I DD', 'backed': 'PP aa KK DD', 'away': 'E U E I', 'wanted': 'U O nn DD DD', 'make': 'PP E I KK',
            'sick': 'SS I KK', 'shut': 'CH aa DD', 'sell': 'SS E nn', 'land': 'nn aa nn DD', 'took': 'DD U KK', "week's": 'U I KK SS', 'detention': 'DD I DD E nn CH nn', 'would': 'U U DD', 'punished': 'PP aa nn I CH DD'})
AMP = dict(aa=.78, O=.85, E=.66, I=.60, U=.85, PP=1.0, FF=.85, TH=.55, DD=.42, nn=.42, KK=.38, SS=.50, CH=.70, RR=.48); VOW = {'aa', 'O', 'E', 'I', 'U'}
OPEN = dict(aa=1, O=.8, E=.6, I=.32, U=.28, PP=0, FF=.06, TH=.22, DD=.2, nn=.24, KK=.3, SS=.1, CH=.2, RR=.28)
TALK = dict(JawOpen=1, MouthPress=1, MouthFrown=.6, MouthSmile=.35, MouthStretch=.6, MouthShrugLower=.8, MouthDimple=.4, MouthUpperUp=.6, MouthLowerDown=.6)      # how much speech takes over these


def smooth(x): x = max(0, min(1, x)); return x * x * (3 - 2 * x)
ROOM = dict(MouthSmile=9, MouthDimple=2.0, CheekSquint=4, JawOpen=.95)
def cap(v, n=''): m = ROOM.get(n.replace('Left', '').replace('Right', ''), 1.15); return m * math.tanh(v / m)                              # expressions never leave the range the face was sculpted for


def perf(a): return a.__dict__.setdefault('P', dict(emo=[], words=[], blinks=[], look=[], auto=True, jaw=.36, k=1.0))
def emote(a, *keys): perf(a)['emo'] += list(keys)
def blink(a, *times): perf(a)['blinks'] += list(times)
def look(a, *keys): perf(a)['look'] += [k if isinstance(k, tuple) and len(k) == 2 and not hasattr(k, 'x') else (-1e9, k) for k in keys]


def _emotion(E, t):
    if not E: return {}
    E = sorted(E, key=lambda e: e[0]); p = E[0]
    if t <= p[0]: return dict(p[1])
    for q in E[1:]:
        if t <= q[0]:
            k = smooth((t - max(p[0], q[0] - .42)) / max(1e-3, q[0] - max(p[0], q[0] - .42))); return {n: p[1].get(n, 0) * (1 - k) + q[1].get(n, 0) * k for n in {**p[1], **q[1]}}
        p = q
    return dict(p[1])


def _visemes(words):
    ev = []
    for w, a, b in words:
        v = SAY[''.join(c for c in w.lower() if c.isalpha() or c == "'")].split(); big = 1.1 if len(w.strip('.,?!')) > 1 and w.strip('.,?!').isupper() else 1; b = min(b, a + .15 * len(v) + .12); wt = [1.9 if x in VOW else .8 for x in v]; at = a
        for x, q in zip(v, wt): d = (b - a) * q / sum(wt); ev.append((x, at + d / 2 - .025, max(.058, d * .85), AMP[x] * big)); at += d
    return ev


def _blinkv(B, t, fps):
    v = 0
    for b in B:
        d = (t - b) * fps
        if -2.5 < d < 5: v = max(v, smooth((d + 2.5) / 2.2) if d < 0 else 1 if d < .8 else 1 - smooth((d - .8) / 4.0))
    return v


def finish(a, f0, f1, fps, loud, seed=0):
    P = perf(a); sc = bpy.context.scene; rnd = random.Random(sum(map(ord, a.name)) + f0 + seed); ev = _visemes(P['words']); K = {}
    for k in a.keys:
        if k.name.startswith(('AK_', 'AA_VI')): k.slider_max = 5; K.setdefault(k.name, []).append(k)
    T0, T1 = f0 / fps, f1 / fps; bl = list(P['blinks'])
    # ---- gaze first: it decides when the lids move
    pb = a.arm.pose.bones; B = a.arm.data.bones; side = {}; pitchv = {}; over = [0, 0]
    if P['look']:
        L = sorted(P['look'], key=lambda e: e[0]); fix = []; t = T0 - 1
        while t < T1 + 1: fix.append((t, rnd.gauss(0, .9), rnd.gauss(0, .7))); t += rnd.uniform(.28, .85)
        pt = lambda q, f: Vector(q(f)) if callable(q) else Vector(q)
        for f in range(f0 - 3, f1 + 5):
            sc.frame_set(f); bpy.context.view_layer.update(); t = f / fps; i = max([n for n, e in enumerate(L) if e[0] <= t] or [0]); tg = pt(L[i][1], f)
            if i and t - L[i][0] < 3 / fps: tg = pt(L[i - 1][1], f).lerp(tg, smooth((t - L[i][0]) * fps / 3))
            fx = [e for e in fix if e[0] <= t][-1]; inv = a.arm.matrix_world.inverted(); tl = inv @ tg; hd = pb['Bip01 Head'].matrix @ B['Bip01 Head'].matrix_local.inverted(); ce = (pb['Bip01 REye'].matrix.translation + pb['Bip01 LEye'].matrix.translation) / 2
            for s in 'LR':
                b = B[f'Bip01 {s}Eye']; M0 = pb['Bip01 Head'].matrix @ (B['Bip01 Head'].matrix_local.inverted() @ b.matrix_local); d = (hd.to_3x3().inverted() @ (tl - M0.translation)).normalized()
                yw, pt_ = math.degrees(math.atan2(d.y, d.x)), math.degrees(math.asin(max(-1, min(1, d.z)))); over[0] = max(over[0], abs(yw) - 28); over[1] = max(over[1], abs(pt_ + 6) - 24)
                yw = 30 * math.tanh(yw / 30) if abs(yw) > 18 else yw; yw = max(-28, min(28, yw)) + fx[1]; pt_ = (17 * math.tanh(pt_ / 17) if pt_ < 0 else 9 * math.tanh(pt_ / 9)) + fx[2] * .7; q = Quaternion((0, 0, 1), math.radians(yw)) @ Quaternion((0, 1, 0), -math.radians(pt_)); r0 = b.matrix_local.to_quaternion(); lq = r0.inverted() @ q @ r0
                p = pb[f'Bip01 {s}Eye']; p.rotation_mode = 'QUATERNION'
                if s in side and side[s].dot(lq) < 0: lq.negate()
                side[s] = lq.copy(); p.rotation_quaternion = lq; p.keyframe_insert('rotation_quaternion', frame=f); pitchv[f] = pt_
        for n, e in enumerate(L):
            if n and T0 < e[0] < T1 and P['auto'] and all(abs(e[0] - b) > .5 for b in bl): bl.append(e[0] + .03)                   # people blink when the gaze jumps
    if P['auto'] and not bl and T1 - T0 > 1.0: bl.append(T0 + rnd.uniform(.35, .75) * (T1 - T0))
    rate = 0
    for f in range(f0 - 3, f1 + 5):
        t = f / fps; e = {n: cap(v * P['k'], n) for n, v in _emotion(P['emo'], t).items()}; ld = loud[max(0, min(len(loud) - 1, f))]; ld = (ld + loud[max(0, min(len(loud) - 1, f - 1))] + loud[max(0, min(len(loud) - 1, f + 1))]) / 3
        vis, tot = {}, 0
        for x, c, h, m in ev:
            d = abs(t - c) / (h * 1.25)
            if d < 1: v = m * (.5 + .5 * math.cos(math.pi * d)); vis[x] = max(vis.get(x, 0), v)
        lips = max(vis.get('PP', 0), vis.get('FF', 0) * .8)
        for x in vis:
            if x not in ('PP', 'FF'): vis[x] *= (1 - .85 * lips) * (.78 + .22 * ld)                   # lips really meet on m, b, p
        tot = sum(vis.values()); vis = {x: v / max(1, tot / 1.15) for x, v in vis.items()}; talk = min(1, tot * 1.6)
        for n in e:
            s = n.replace('Left', '').replace('Right', '')
            if s in TALK: e[n] *= 1 - TALK[s] * talk
        jaw = P['jaw'] * sum(OPEN[x] * v for x, v in vis.items()) / max(.35, tot) * (.5 + .5 * ld) * talk * (1 - lips)
        e['JawOpen'] = max(e.get('JawOpen', 0) + jaw, P['open'](t) * (1 - .9 * lips) if 'open' in P else 0)      # a shout keeps the mouth wide between consonants
        for n, g in (('MouthLowerDownLeft', 1.5), ('MouthLowerDownRight', 1.5), ('MouthUpperUpLeft', .8), ('MouthUpperUpRight', .8)): e[n] = e.get(n, 0) + g * jaw
        bv = _blinkv(bl, t, fps); pv = pitchv.get(f, 0); bv = max(bv, P.get('shut', lambda t: 0)(t)); lid = max(0, -pv - 3) * .017
        for n in list(e):
            if n.startswith('Brow'): e[n] *= 1 + .16 * noise.noise((t * 1.7, len(n), f0))
            if n.startswith(('EyeWide', 'EyeSquint')): e[n] *= 1 - bv
        if pv > 3: e['EyeWide'] = e.get('EyeWide', 0) + (pv - 3) * .02 * (1 - bv)
        for name, ks in K.items():
            s = name.split('_', 2)[2]
            if name.startswith('AA_VI'): v = vis.get(s, 0)
            elif 'EyeBlink' in s: v = min(1, max(bv, lid))
            elif 'EyeLook' in s: v = 0
            else: v = e.get(s, e.get(s.replace('Left', '').replace('Right', ''), 0)); v *= (1.06 if s.endswith('Left') else .94) if s.startswith(('MouthSmile', 'BrowOuter', 'CheekSquint')) else 1
            for k in ks:
                if v or k.id_data.animation_data and name in a.__dict__.setdefault('_w', set()) or f == f0 - 3: a._w = getattr(a, '_w', set()) | {name}; k.value = v; k.keyframe_insert('value', frame=f)
    if over[0] > 6 or over[1] > 6: print(f'GAZE {a.name}: target outside the eyes by yaw {over[0]:.0f} pitch {over[1]:.0f} deg (turn the head)', flush=True)


def audit(a, f0, f1, fps):
    """Measure the finished performance: wrist flexion / sideways bend, forearm twist, elbow, hand speed, sliding feet."""
    sc = bpy.context.scene; pb = a.arm.pose.bones; mw = a.arm.matrix_world; R0 = {s: a._basis(*a._axes(s)) for s in 'LR'}; B = a.arm.data.bones; out = {}; prev = {}; slide = {}; jerk = {}
    for f in range(f0, f1):
        sc.frame_set(f); bpy.context.view_layer.update(); mw = a.arm.matrix_world
        for s in 'LR':
            U, E, H = (pb[f'Bip01 {s} {n}'] for n in ('UpperArm', 'Forearm', 'Hand')); fw = (H.matrix.translation - E.matrix.translation).normalized(); up = (E.matrix.translation - U.matrix.translation).normalized()
            Q = (H.matrix.to_3x3().normalized() @ B[H.name].matrix_local.to_3x3().normalized().inverted() @ R0[s]); ff, n, k = Q.col[0], Q.col[1], Q.col[2]; flex = math.degrees(math.atan2(-fw.dot(n), fw.dot(ff))); dev = math.degrees(math.asin(max(-1, min(1, fw.dot(k)))))
            elb = math.degrees(math.acos(max(-1, min(1, up.dot(fw))))); p = mw @ H.matrix.translation
            for n_, v in ((f'{s} flex', flex), (f'{s} side', dev), (f'{s} elbow', elb)):
                if abs(v) > abs(out.get(n_, (0, 0))[0]): out[n_] = (v, f)
            if s in prev:
                v = (p - prev[s][0]) * fps
                if v.length > out.get(f'{s} speed', (0, 0))[0]: out[f'{s} speed'] = (v.length, f)
                if prev[s][1] is not None:
                    j = (v - prev[s][1]).length * fps
                    if j > out.get(f'{s} acc', (0, 0))[0]: out[f'{s} acc'] = (j, f)
                prev[s] = (p, v)
            else: prev[s] = (p, None)
            q = mw @ pb[f'Bip01 {s} Toe0'].head; r_ = mw @ pb[f'Bip01 {s} Toe0'].head; o = slide.get(s)
            if o: jerk[s] = Vector((q.x - o.x, q.y - o.y)).length * fps
            slide[s] = q.copy()
        if len(jerk) == 2: out['LR slide'] = max(out.get('LR slide', (0, 0)), (min(jerk.values()), f))        # the standing foot must stay put
    lim = {'flex': 62, 'side': 24, 'elbow': 145, 'speed': 4.5, 'acc': 70, 'slide': .45}; bad = {k: (round(v[0], 2), v[1]) for k, v in out.items() if abs(v[0]) > lim[k.split()[1]]}
    print('AUDIT', a.name, 'OK' if not bad else bad, '|', {k: round(v[0], 1) for k, v in out.items()}, flush=True); return bad
