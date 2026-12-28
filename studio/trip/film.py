"""Somebody stole our school trip money. usage: film.py SHOT OUTDIR [--still t,t] [--res 540] [--spp 14] [--threads 4]"""
import numpy as np
import sys, os, json, time, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'exam'), os.path.join(HERE, '..')]
from things import *; from cast import *
from mathutils import noise, Quaternion, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('out'); ap.add_argument('--still'); ap.add_argument('--res', type=int, default=540); ap.add_argument('--spp', type=int, default=8); ap.add_argument('--threads', type=int, default=4); ap.add_argument('--part', default='0/1'); ap.add_argument('--frames', help='render only these frame numbers'); ap.add_argument('--dof', action='store_true'); ap.add_argument('--cam', help='x,y,z,tx,ty,tz,lens override for close-up checks'); ap.add_argument('--every', type=int, default=1); ap.add_argument('--check', action='store_true')
A = ap.parse_args(); FPS = 24
WORDS = json.load(open(f'{HERE}/words.json'))
SHOTS = dict(s01=(0, 1.72), s02=(1.72, 3.08), s03=(3.08, 5.03), s04=(5.03, 6.42), s05=(6.42, 8.12), s06=(8.12, 10.36), s07=(10.36, 11.28), s08=(11.28, 13.26), s09=(13.26, 14.88), s10=(14.88, 17.25),
             s11=(17.25, 18.75), s12=(18.75, 20.42), s13=(20.42, 23.2), s14=(23.2, 24.15), s15=(24.15, 26.8), s16=(26.8, 27.3), s28=(27.3, 27.85), s27=(27.85, 28.62), s17=(28.62, 31.1), s18=(31.1, 31.72), s19=(31.72, 32.95), s20=(32.95, 33.95), s21=(33.95, 37.1),
             s22=(37.1, 38.2), s23=(38.2, 39.85), s24=(39.85, 41.2), s25=(41.2, 43.2), s26=(43.2, 45.13))
T0, T1 = SHOTS[A.shot]; F0, F1 = round(T0 * FPS), round(T1 * FPS); N = F1 - F0
FILL = dict(s26=4.5, s24=2.4, s25=2.4, s19=.4, s01=.9, s23=0)
sc = reset(); sc.render.fps = FPS
V = Vector
ANGRY = dict(BrowDown=1.9, NoseSneer=1.3, EyeSquint=.5, MouthFrown=1.1, MouthStretch=.5); SHOCK = dict(EyeWide=1.9, BrowInnerUp=1.7, BrowOuterUp=1.2, JawOpen=.75); PLEAD = dict(BrowInnerUp=2, EyeWide=.8, MouthFrown=1.0, MouthStretch=.4)
SMIRK = dict(MouthSmileLeft=2, MouthSmileRight=1.1, MouthDimpleLeft=1.2, BrowDownLeft=.7, BrowOuterUpRight=1.3, EyeSquint=.9, CheekSquintLeft=1); HAPPY = dict(MouthSmile=2.1, CheekSquint=1.3, EyeSquint=.6, BrowOuterUp=.5, MouthShrugLower=.5); GUILT = dict(BrowInnerUp=1.9, EyeWide=1.4, MouthStretch=.2, MouthFrown=.7, MouthPress=.3); SAD = dict(BrowInnerUp=2, MouthFrown=1.4, EyeSquint=.5, MouthShrugLower=.6)
FOCUS = dict(BrowDown=.7, EyeSquint=.4, EyeLookDown=.8, MouthPress=.5)


def ease(t, a, b):
    x = max(0, min(1, (t - a) / (b - a))); return x * x * (3 - 2 * x)


def tw(keys):
    """Keyed tuple/number over seconds -> function of frame."""
    def f(fr):
        t = fr / FPS; p = keys[0]
        if t <= p[0]: return p[1]
        for q in keys[1:]:
            if t <= q[0]:
                k = ease(t, p[0], q[0])
                return tuple(a + (b - a) * k for a, b in zip(p[1], q[1])) if isinstance(p[1], tuple) else p[1] + (q[1] - p[1]) * k
            p = q
        return p[1]
    return f


def put(a, x, y, yaw, clip, folder='static', offset=0, adjust=None, speed=1.0, step=2, loop=False, z=0):
    a.play(clip, F0 - 4, offset, N + 8, step, folder, adjust, speed, loop); a.root.location = (x, y, z); a.root.rotation_euler = (0, 0, R(yaw)); a.step = step
    a.mesh.cycles.use_deform_motion = False
    if hasattr(a, 'head_mesh'): a.head_mesh.cycles.use_deform_motion = False
    return a


def ik(a, side, fn, elbow=(0, 0, -1)): a.reach(side, fn, range(F0 - 4, F1 + 5, a.step), elbow)


def emote(a, *keys):
    for _ in 0, 1:                       # twice: the second pass also writes the zeros of expressions that only start later
        for t, e in keys: a.face(t * FPS, **e)


LOUD = json.load(open(f'{HERE}/loud.json'))


def speak(a, seg, strength=1.0, jaw=.42):
    """Mouth shapes from the words, plus a jaw that opens with the real loudness of the voice."""
    ws = [(w, x, y) for i, _, w, x, y in WORDS if i == seg]; a.say(ws, FPS, strength * 1.05); f0, f1 = int(ws[0][1] * FPS) - 1, int(ws[-1][2] * FPS) + 3
    for k in [k for k in a.keys if k.name.startswith('AK_') and k.name.endswith('JawOpen')]:
        o = next(o for o in bpy.data.objects if o.type == 'MESH' and o.data.shape_keys == k.id_data); t = o.shape_key_add(name='TALK', from_mix=False); v = np.empty(len(k.data) * 3, np.float32); k.data.foreach_get('co', v); t.data.foreach_set('co', v); t.relative_key = k.relative_key; t.slider_max = 2
        for f in range(max(F0 - 2, f0), min(F1 + 2, f1) + 1): e = LOUD[max(0, min(len(LOUD) - 1, f))]; t.value = jaw * e ** 1.2 if f0 < f < f1 else 0; t.keyframe_insert('value', frame=f)


def cam(keys, shake=.006, fstop=2.8, focus=None, rot=0, track=None):
    """keys: (t, loc, target, lens). Smooth path plus handheld drift."""
    c = bpy.data.cameras.new('cam'); o = link(bpy.data.objects.new('cam', c)); sc.camera = o; c.sensor_fit = 'VERTICAL'; c.clip_start = .02; o.rotation_mode = 'QUATERNION'
    c.dof.use_dof = A.dof; c.dof.aperture_fstop = fstop * 2
    el = light('AREA', (0, 0, 0), 1, (1, .95, .88), .45); el.parent = o; el.location = (-.12, .16, 0); el.rotation_euler = (0, 0, 0); el.visible_glossy = False
    L, G, Z = tw([(k[0], tuple(k[1])) for k in keys]), tw([(k[0], tuple(k[2])) for k in keys]), tw([(k[0], float(k[3])) for k in keys])
    fo = focus if callable(focus) else (lambda f: focus) if focus else G
    if track:                                    # targets become offsets from the actor's smoothed head position
        P = {}
        for f in range(F0 - 6, F1 + 8, 3): sc.frame_set(f); P[f] = head(track)
        g0, l0 = G, L; ks = sorted(P); at = lambda f: sum((P[k] * w for k in ks for w in [math.exp(-((k - f) / 5) ** 2)]), V()) / sum(math.exp(-((k - f) / 5) ** 2) for k in ks)
        G = lambda f: V(g0(f)) + at(f)
        if fo is g0: fo = lambda f: at(f) + V((0, 0, .02))
    for f in range(F0 - 1, F1 + 2):
        q = f / FPS * 1.1; j = V((noise.noise((q, 1, 0)), noise.noise((q, 5, 0)), noise.noise((q, 9, 0)))) * shake * 2; l = V(L(f)) + j; g = V(G(f)) + j * .4
        o.location = l; d = g - l; o.rotation_quaternion = d.to_track_quat('-Z', 'Y') @ Euler((0, 0, R(rot + noise.noise((q, 13, 0)) * shake * 100))).to_quaternion(); c.lens = Z(f); c.dof.focus_distance = max(.05, (V(fo(f)) - l).length); el.data.energy = FILL.get(A.shot, 1.5) * min(2.2, c.dof.focus_distance) ** 2; el.data.keyframe_insert('energy', frame=f)
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); c.keyframe_insert('lens', frame=f); c.dof.keyframe_insert('focus_distance', frame=f)


def head(a): bpy.context.view_layer.update(); return (a.arm.matrix_world @ a.arm.pose.bones['Bip01 REye'].head + a.arm.matrix_world @ a.arm.pose.bones['Bip01 LEye'].head) / 2


def pagex(pos, x, n): x, n = V(x).normalized(), V(n); n = (n - x * n.dot(x)).normalized(); return page(pos, n.cross(x), n)      # by page-right direction


def blend(M, B, k):
    l, q, _ = M.decompose(); l2, q2, _ = B.decompose()
    if q.dot(q2) < 0: q2.negate()
    m = q.slerp(q2, k).to_matrix().to_4x4(); m.translation = l.lerp(l2, k); return m


def anim(sheet, fn, half=None):
    for f in range(F0 - 2, F1 + 3): sheet.key(f, fn(f), half)


PEN = {0: (55, -6, 25), 1: (34, 40, 18), 2: (48, 40, 22), 3: (62, 58, 28), 4: (66, 60, 28)}; PEN_POINT, PEN_AXIS = (.095, .0604, .0166), (.04, -.93, .366)      # from penfit.py
PINCH = {0: (52, 0, 10), 1: (-4, 8, 4.8), 2: (-8, 8, 4.8), 3: (-8, 8, 4.8), 4: (-8, 2, 1.2)}      # from gripfit.py


def hold(fn, sx, y=0, read=True, away=None, out=.175):
    """Pinch the side edge of a page: thumb on the holder's side, fingers flat on the far side.
    sx = edge in page space; read = printed side faces the holder; away(frame) = world offset before contact."""
    k = -1 if read else 1
    def g(f):
        M = fn(f); r3 = M.to_3x3(); return M @ V((sx * out, y - .03, k * .040)) + (away(f) if away else V()), r3 @ V((-sx, .22, 0)), r3 @ V((0, 0, -k)), 1
    return g



WORRY = dict(BrowInnerUp=1.8, EyeWide=.6, MouthPress=.5, MouthFrown=.6); SHY = dict(MouthSmile=1.3, BrowInnerUp=1.1, CheekSquint=.6, MouthPress=.2); TENSE = dict(BrowDown=.8, EyeWide=.7, MouthPress=.9); AWE = dict(EyeWide=1.5, BrowInnerUp=1.5, BrowOuterUp=1.1, JawOpen=.32)
MATES = {(-1, 0): 'Female_Adult_08', (1, 0): 'tyler', (-1, 1): 'Female_Adult_01', (1, 1): 'Female_Adult_11', (0, 2): 'Female_Adult_05', (1, 2): 'Male_Adult_10', (-1, 2): 'Male_Adult_11'}
CL = ['m_sit_table_idle_neutral_01', 'm_sit_table_idle_nervous_01', 'm_sit_table_idle_neutral_02', 'm_sit_table_idle_relaxed_01']
ALL = [(c, r_) for c in (-1, 0, 1) for r_ in (0, 1, 2)]
PALM = {0: (30, 14, 12), 1: (12, 16, 12), 2: (12, 18, 14), 3: (14, 20, 14), 4: (16, 22, 16)}; FIST = {0: (50, 30, 30), 1: 62, 2: 66, 3: 68, 4: 68}


def facing(x, y, look):
    d = V(look) - V((x, y, 0)); return math.degrees(math.atan2(d.x, -d.y))


def looker(x, y, look, nod=0, k=1.0, lim=80):
    """Turn spine, neck and head toward a point; look may be a function of the frame."""
    fn = look if callable(look) else (lambda f: look)
    yw = lambda f: max(-lim, min(lim, facing(x, y, fn(f)))) * k
    return {'Spine2': lambda f: (0, yw(f) * .2, 0), 'Neck': lambda f: (0, yw(f) * .35, 0), 'Head': lambda f: (nod, yw(f) * .4, 0)}


def mates(which=None, look=None, mood=None, skip=()):
    for i, (s, av) in enumerate(MATES.items()):
        if (which is not None and s not in which) or s in skip: continue
        x, y = s[0] * COL, s[1] * ROW; adj = looker(x, y, look) if look else {'Head': (10, 0, 0)}
        a = tyler() if av == 'tyler' else mate(f'mate{i}', av); put(a, x, y, 0, CL[i % 4], offset=i * 17, adjust=adj, step=3); emote(a, (T0, (WORRY if av == 'tyler' else mood) or {})); a.blink(F0 + 6 + i * 5)
        box('nb', (.21, .28, .014), mat(f'nb{i%4}', ((.10, .25, .45), (.55, .10, .10), (.10, .35, .20), (.75, .72, .62))[i % 4], .6), (x + .02, y - .50, .768), bevel=.004, rot=(0, 0, .12 * (i % 3 - 1)))


def jake_(clip='m_sit_table_idle_neutral_01', adjust=None, **k): return put(jake(), 0, ROW, 0, clip, adjust=adjust, **k)
def prof_(x, y, yaw, clip='m_idle_angry_01', folder='static', **k): return put(teacher(), x, y, yaw, clip, folder, **k)
def milo_(x=0, y=0, yaw=0, clip='m_sit_table_idle_neutral_01', **k): return put(hero(), x, y, yaw, clip, **k)
def emma_(x, y, yaw, clip='f_idle_nervous_01', **k): return put(emma(), x, y, yaw, clip, **k)


def grab(fn, off, fingers, palm, w=None):
    """Hand rigidly placed in an object's own frame: wrist offset, finger direction, palm direction."""
    def g(f):
        M = fn(f); r3 = M.to_3x3(); return M @ V(off), (r3 @ V(fingers)).normalized(), (r3 @ V(palm)).normalized(), w(f) if w else 1
    return g


def move(o, fn):
    for f in range(F0 - 2, F1 + 3): set_key(o, f, fn(f))


def spilled(k=1.0):
    """Notes and the envelope after the backpack was emptied on Milo's desk."""
    def rest(i, rnd):
        if i % 5 < 3: return (rnd.uniform(-.34, .34), rnd.uniform(-.72, -.30), .764)
        return (rnd.uniform(-.75, .75), rnd.uniform(-1.35, -.80), .004)
    return rest


def note_pack(open_=True):
    p = milopack(open_); p.rotation_euler = (R(-5), 0, 0); p.location = (0, .06, .468); return p


# ---------------------------------------------------------------- the theft
def dbg(a):
    if not A.check: return
    for f in (F0, (F0 + F1) // 2, F1):
        sc.frame_set(f); bpy.context.view_layer.update(); print('DBG', a.root.name, f, {b: [round(v, 2) for v in a.arm.matrix_world @ a.arm.pose.bones['Bip01 ' + b].head] for b in ('Pelvis', 'Head', 'L UpperArm', 'R UpperArm', 'R Hand')})


def s01():
    a = put(tyler(), -1.42, -3.86, -128, 'm_idle_neutral_01', step=1, adjust={'Spine': (14, 0, 0), 'Spine1': (30, 0, 0)}); d = drawer(); D = tw([(0., .05), (.12, .05), (.62, .285)])
    for f in range(F0 - 2, F1 + 3): d.location.y = DY - D(f); d.keyframe_insert('location', frame=f)
    lie = lambda f: page((DX - .01, DY - D(f) + .165, .606), (.12, 1, 0), (0, 0, 1)); up = page((DX + .06, DY - .30, .98), (0, .55, .75), (-.25, -.75, .5)); E_ = lambda f: blend(lie(f), up, ease(f / FPS, 1.14, 1.95)); e = envelope(); move(e, E_)
    def H(f):
        t = f / FPS; A1 = (V((DX + .215, DY - D(f) - .075, .800)), V((-.72, .42, -.55)), V((-.35, .45, -.82))); G = E_(f); g3 = G.to_3x3(); B1 = (G @ V((.185, -.015, .040)), g3 @ V((-1, .12, -.30)), g3 @ V((-.28, 0, -1))); k = ease(t, .60, 1.06); lift = V((0, -.02, .10 * math.sin(math.pi * k)))
        return A1[0].lerp(B1[0], k) + lift, A1[1].lerp(B1[1], k).normalized(), A1[2].lerp(B1[2], k).normalized(), 1
    ik(a, 'R', H, (.3, .2, -1)); a.grip('R', PINCH); room(seats=[(c, r_) for c in (-1, 0, 1) for r_ in (0, 1)])
    cam([(0, (-2.22, -4.02, 1.22), (-1.72, -3.42, .70), 36), (1.0, (-2.12, -3.98, 1.16), (-1.72, -3.45, .67), 41), (1.72, (-2.06, -3.98, 1.20), (-1.70, -3.54, .84), 36)], shake=.007, focus=(-1.72, -3.45, .68), rot=-4)


def s02():
    a = put(tyler(), -1.28, -3.42, -80, 'm_idle_neutral_01', step=1); wob = lambda f: V((.004 * math.sin(f * .55), 0, .005 * math.sin(f * .41))); z = tw([(1.72, .98), (2.2, 1.14)])
    M = lambda f: page(V((-1.72, -3.52, z(f))) + wob(f), (.05, .10, 1), (.10, -1, .16)); e = envelope(); move(e, M); ik(a, 'R', hold(M, 1, y=.015, read=True, out=.205), (.3, .3, -1)); a.grip('R', PINCH); room()
    cam([(1.72, (-1.84, -4.10, 1.12), (-1.712, -3.52, 1.09), 28), (3.08, (-1.785, -4.04, 1.16), (-1.708, -3.52, 1.14), 29.5)], shake=.008, focus=(-1.72, -3.52, 1.14), rot=3)


def steal(t0, sneak=True):
    """Tyler leans over Milo's chair and slides the envelope into the open backpack."""
    a = put(tyler(), .47, .06, -92, 'm_idle_neutral_01', step=1, adjust={'Spine1': (18, 0, 0), 'Neck': (10, 0, 0), 'Head': tw([(t0, (18., 0., 0.)), (t0 + .75, (14., 6., 0.)), (t0 + 1.02, (-6., -40., 0.)), (t0 + 1.9, (-4., 26., 0.))]) if sneak else (18, 0, 0)}); p = note_pack()
    hi, lo = page((.03, .055, 1.10), (.10, 0, 1), (0, -1, .1)), page((.0, .055, .812), (.03, 0, 1), (0, -1, .03)); M = lambda f: blend(hi, lo, ease(f / FPS, t0 + .05, t0 + .78)); e = envelope(); move(e, M)
    away = lambda f: V((.10, 0, .16)) * ease(f / FPS, t0 + .95, t0 + 1.5); G = grab(M, (.075, .197, .046), (-.20, -1, -.05), (-.15, .05, -1)); ik(a, 'R', lambda f: (G(f)[0] + away(f),) + G(f)[1:], (.5, .5, -.4)); a.grip('R', PINCH)
    ik(a, 'L', lambda f: ((.245, -.115, .905), (-.80, .50, -.28), (-.25, .10, -1), 1), (.3, -.6, -.6)); a.grip('L', {0: (40, 20, 20), 1: 38, 2: 42, 3: 44, 4: 46}); emote(a, (T0, TENSE), (t0 + .9, dict(TENSE, EyeWide=1.3, BrowInnerUp=.8)), (t0 + 1.9, TENSE)); return a


def s03():
    steal(3.18); room()
    cam([(3.08, (-.46, -.86, 1.34), (.02, .02, .92), 34), (3.9, (-.34, -.70, 1.36), (0, .02, .87), 38), (5.03, (-.20, -.60, 1.40), (0, .02, .845), 44)], shake=.008, focus=(0, .03, .88), rot=-5)


# ---------------------------------------------------------------- the accusation
def s04():
    p = prof_(DX + .02, -3.85, 180, 'm_idle_neutral_01', step=1, adjust={'Spine': (10, 0, 0), 'Spine1': tw([(5.03, (28., 0., 0.)), (5.5, (36., 0., 0.))]), 'Neck': (12, 0, 0), 'Head': tw([(5.03, (12., 0., 0.)), (5.55, (18., 0., 0.)), (5.95, (6., 10., 0.)), (6.42, (6., -8., 0.))])}); emote(p, (5.03, dict(BrowDown=.8)), (5.4, dict(BrowDown=.5, EyeWide=.6)), (5.7, SHOCK), (6.42, dict(SHOCK, JawOpen=.55, BrowDown=.6))); p.blink(5.52 * FPS)
    d = drawer(); D = tw([(5.0, .20), (5.32, .30)])
    for f in range(F0 - 2, F1 + 3): d.location.y = DY - D(f); d.keyframe_insert('location', frame=f)
    for side, x in (('R', 1), ('L', -1)): ik(p, side, lambda f, x=x: ((DX + x * .20, DY - D(f) - .125, .790), (x * -.05, .80, -.52), (0, -.52, -.80), 1), (x, -.2, -.5)); p.grip(side, {0: (45, 20, 25), 1: (30, 45, 30), 2: (30, 48, 32), 3: (32, 50, 32), 4: (34, 50, 32)})
    room(seats=()); cam([(5.03, (DX - .05, DY - .035, .70), (DX, -3.66, 1.42), 21), (6.42, (DX + .04, DY - .06, .74), (DX, -3.66, 1.44), 24)], shake=.010, focus=(DX, -3.66, 1.45), rot=2)


def s05():
    p = prof_(0, -1.30, 180, step=1, adjust={'Spine1': (12, 0, 0), 'Head': (12, 0, 0)}); emote(p, (T0, ANGRY)); m = milo_(adjust={'Head': tw([(6.42, (-6., 0., 0.)), (7.0, (8., 0., 0.))]), 'Spine1': tw([(6.42, (0., 0., 0.)), (6.9, (-6., 0., 0.))])}); emote(m, (T0, dict(BrowInnerUp=1.2, EyeWide=.8)), (6.95, dict(BrowInnerUp=1.4, EyeWide=1)), (7.25, SHOCK))
    c = lambda f: V((.0, -.66, 1.23 + .035 * math.sin(f * 1.35) * (1 - ease(f / FPS, 7.3, 7.6)))); rot = lambda f: Euler((R(180 + 5 * math.sin(f * 1.35 + 1)), R(6 * math.sin(f * .9)), R(180))).to_matrix().to_4x4(); PM = lambda f: Matrix.Translation(c(f)) @ rot(f) @ Matrix.Translation((0, 0, -.22)); k = milopack(True); move(k, PM)
    for side, x in (('R', 1), ('L', -1)): ik(p, side, lambda f, x=x: (c(f) + V((x * .196, -.115, .035)), V((-x * .10, 1, .05)), V((-x, -.05, 0)), 1), (x * .6, -.2, -.8)); p.grip(side, {0: (45, 12, 10), 1: (10, 18, 14), 2: (12, 20, 16), 3: (14, 22, 16), 4: (16, 22, 16)})
    e = envelope(); T = 6.72; land = page((.03, -.52, .772), (.35, 1, 0), (0, 0, 1)); st = lambda f: PM(f) @ Matrix.Translation((0, 0, .30)) @ Euler((R(90), 0, R(180))).to_matrix().to_4x4()
    def fall(f):
        t = f / FPS; u = max(0, min(1, (t - T) / .34)); M = blend(st(f), land, u ** 1.3); M.translation.z = st(f).translation.z + (land.translation.z - st(f).translation.z) * u * u + .012 * math.sin(math.pi * max(0, min(1, (t - T - .34) / .14))); return M
    move(e, fall); scatter(25, spilled(), 6.84, lambda f: c(f) + V((0, 0, -.22)), FPS, F0, F1); mates([(1, 0), (1, 1)], look=(0, -.6, 1), mood=dict(EyeWide=1.2, BrowInnerUp=1.3, JawOpen=.3)); j = jake_(adjust={'Head': (-4, 0, 0)}); emote(j, (T0, SHOCK)); room()
    cam([(6.42, (-1.02, -1.42, 1.44), (0, -.55, 1.08), 27), (7.0, (-.92, -1.40, 1.34), (.02, -.52, 1.02), 27), (8.12, (-.80, -1.42, 1.38), (.02, -.45, 1.00), 29)], shake=.014, focus=(0, -.55, 1.0), rot=-3)


PY = -2.45                                                               # where the teacher stands
def cash(): scatter(25, spilled())


def s06():
    p = prof_(0, PY, 180, 'm_gestic_talk_angry_01', 'xyz', offset=8, step=1, adjust={'Head': (2, 0, 0)}); speak(p, 'stole', 1.4); emote(p, (8.12, ANGRY), (8.6, dict(ANGRY, MouthUpperUp=.6)), (9.5, dict(ANGRY, NoseSneer=1.7)), (10.36, ANGRY)); p.blink(9.05 * FPS)
    W_ = tw([(8.12, (.33, PY + .28, 1.04)), (8.5, (.20, PY + .37, 1.20))]); wob = lambda f: V(W_(f)) + V((.010 * math.sin(f * .9), .012 * math.sin(f * .7), .008 * math.sin(f * 1.1))); ik(p, 'R', lambda f: (wob(f), (-.16, .05, 1), (0, 1, 0), 1), (.7, 0, -1)); p.grip('R', {**PINCH, 0: (60, 10, 14)})
    e = envelope(); move(e, lambda f: page(wob(f) + V((-.060, .040, .150)), (.10, 0, 1), (.05, 1, .05))); mates([(-1, 0)]) if False else None; room(seats=())
    cam([(8.12, (-.22, PY + 1.55, 1.44), (.12, PY + .1, 1.40), 29), (8.6, (-.14, PY + 1.42, 1.50), (.12, PY + .1, 1.43), 31), (10.36, (-.04, PY + 1.24, 1.52), (.10, PY + .1, 1.46), 33)], shake=.012, focus=(.03, PY + .2, 1.55), rot=3)


def s07():
    p = prof_(0, PY, 180, 'm_gestic_talk_angry_01', 'xyz', offset=20, adjust={'Spine1': tw([(10.36, (0., 0., 0.)), (10.5, (10., 0., 0.))])}, step=1); speak(p, 'thief', 1.5); emote(p, (10.36, ANGRY), (10.48, dict(ANGRY, MouthUpperUp=1, NoseSneer=1.9)), (11.28, ANGRY))
    j = tw([(10.36, 0.), (10.49, 1.)]); ik(p, 'R', lambda f: ((.17, PY + .30 + .17 * j(f), 1.27 + .012 * math.sin(f * 1.7)), (-.10, 1, .10), (-1, -.22, -.15), 1), (.35, -.2, -1)); p.grip('R', {0: (50, 20, 45), 1: (4, 4, 3), 2: (72, 80, 40), 3: (76, 84, 40), 4: (78, 84, 40)})
    room(seats=()); cam([(10.36, (.05, PY + 1.67, 1.30), (.06, 0, -.10), 40), (10.5, (-.08, PY + 1.54, 1.36), (.05, 0, -.13), 38), (11.28, (-.10, PY + 1.44, 1.36), (.05, 0, -.13), 39)], shake=.024, rot=6, track=p)


def s08():
    y = -1.28; sh = lambda f: (-4., 11 * math.sin(f * .40) * ease(f / FPS, 12.0, 12.2), 0.); m = milo_(0, y, 0, 'm_idle_nervous_01', step=1, adjust={'Head': sh, 'Spine1': (5, 0, 0)}); speak(m, 'swear', 1.35); emote(m, (11.28, SHOCK), (11.5, PLEAD), (12.8, dict(PLEAD, EyeWide=1.6))); m.blink(11.95 * FPS)
    b = lambda f: .028 * math.sin(f * .62) + .02 * math.sin(f * 1.1)
    for side, x in (('R', -1), ('L', 1)): ik(m, side, lambda f, x=x: ((x * (.235 + .015 * math.sin(f * .31)), y - .33, 1.13 + b(f)), (x * .38, -1, .42), (-x * .25, .35, 1), ease(f / FPS, 11.2, 11.55)), (x * .5, .1, -1)); m.grip(side, 10)
    cash(); mates([(-1, 0), (1, 0), (1, 1)], look=(0, y, 1.5), mood=dict(BrowInnerUp=1.3, EyeWide=.8)); j = jake_(); emote(j, (T0, dict(EyeWide=1.2, BrowInnerUp=1))); room()
    cam([(11.28, (.62, y - 1.62, 1.55), (0, y, 1.42), 35), (13.26, (.26, y - 1.20, 1.50), (0, y, 1.47), 39)], shake=.012, focus=(0, y - .05, 1.55))


def s09():
    y = -1.40; m = milo_(0, y, 0, 'm_idle_neutral_02', step=1, adjust={'Head': tw([(13.26, (0., -42., 0.)), (13.75, (0., -46., 0.)), (14.2, (4., 40., 0.)), (14.88, (14., 6., 0.))])}); emote(m, (13.26, PLEAD), (14.2, SAD), (14.88, SAD)); m.blink(13.95 * FPS)
    for n, av, x, o in (('mate7', 'Male_Adult_01', -.50, 6), ('mate8', 'Female_Adult_01', .50, 22)):
        a = put(mate(n, av), x, y - .30, 0, 'm_walk_slow_01' if n == 'mate7' else 'f_walk_slow_01', 'xy', offset=60 + o, step=1, speed=-.80, loop=True, adjust=looker(x, y - .3, (0, y - .10, 0), k=.55, lim=70)); sc.frame_set(F0); bpy.context.view_layer.update(); pv = a.arm.matrix_world @ a.arm.pose.bones['Bip01 Pelvis'].head; a.root.location.y += y - .32 - pv.y; x -= pv.x - x; [(setattr(a.root.location, 'x', x + math.copysign(.16, x) * ease(f / FPS, 13.3, 14.7)), a.root.keyframe_insert('location', frame=f)) for f in range(F0 - 2, F1 + 3)]; emote(a, (T0, dict(BrowInnerUp=1.2, BrowDown=.5, MouthFrown=1.2, EyeSquint=.3))); a.blink(F0 + 20 + o)
    dbg(a); cash(); mates([(-1, 0), (1, 0), (0, 2), (-1, 2), (1, 2)], look=(0, y, 1.5), mood=dict(BrowDown=.7, MouthFrown=.8)); j = jake_(); emote(j, (T0, dict(BrowOuterUp=1))); room()
    cam([(13.26, (0, y - 2.15, 1.52), (0, y + .1, 1.36), 25), (14.88, (.08, y - 2.45, 1.66), (0, y + .4, 1.24), 25)], shake=.007, focus=(0, y, 1.5))


def s10():
    p = prof_(0, PY, 180, 'm_idle_angry_02', step=1, adjust={'Head': tw([(14.9, (4., 0., 0.)), (15.95, (4., 0., 0.)), (16.15, (2., -9., 0.))])}); speak(p, 'pack', 1.3); emote(p, (14.88, dict(ANGRY, EyeSquint=1.1)), (16.0, dict(ANGRY, MouthPress=.6)), (16.2, dict(ANGRY, MouthUpperUp=.7, NoseSneer=1.6)), (17.2, dict(ANGRY, MouthPress=1))); p.blink(15.75 * FPS)
    k = tw([(14.88, 0.), (15.95, 0.), (16.18, 1.)]); ik(p, 'R', lambda f: (V((.25, PY + .16, 1.02)).lerp(V((.70, PY - .10, 1.47)), k(f)) + V((0, 0, .004 * math.sin(f * 1.3))), V((-.1, .75, -.5)).lerp(V((1, -.22, .02)), k(f)), V((-1, 0, 0)).lerp(V((0, -.2, -1)), k(f)), 1), (.2, -.4, -1)); p.grip('R', {0: 40, 1: 2, 2: 72, 3: 78, 4: 80})
    room(seats=()); cam([(14.88, (-.22, PY + 1.55, 1.42), (.02, 0, -.06), 42), (15.9, (-.16, PY + 1.40, 1.44), (.02, 0, -.06), 44), (16.25, (-.02, PY + 1.78, 1.42), (.36, 0, -.10), 21), (17.25, (.02, PY + 1.66, 1.42), (.36, 0, -.10), 21)], shake=.009, rot=-2, track=p)


# ---------------------------------------------------------------- the tiny voice
KN = V((3.495, -3.09, 1.02)); MD = (2.96, -2.88)


def s11():
    m = milo_(MD[0] + .02, MD[1], 88, 'm_idle_neutral_01', step=1, adjust={'Head': (16, 0, 0), 'Spine1': (6, 0, 0)}); emote(m, (T0, SAD)); k = tw([(17.25, 0.), (17.85, 1.)]); tr = lambda f: 7 * ease(f / FPS, 18.0, 18.4) * (1 - ease(f / FPS, 18.5, 18.75) * .6)
    A0, A1 = V((3.14, -3.10, 1.00)), KN + V((-.112, .0, .070)); ik(m, 'R', lambda f: (A0.lerp(A1, k(f)) + V((0, 0, .0015 * math.sin(f * 2.1))), V((1, .02, -.30)), V((-.30, R(tr(f)), -1)), 1), (-.2, -.7, -.7)); m.grip('R', {0: (45, 26, 26), 1: (22, 52, 34), 2: (24, 54, 36), 3: (26, 56, 36), 4: (30, 56, 36)}); m.play if False else None
    sc.frame_set(F0); wear(m); room(seats=ALL)
    cam([(17.25, (2.72, -3.74, 1.40), (3.32, -3.06, 1.07), 36), (18.1, (2.94, -3.70, 1.28), (3.42, -3.08, 1.04), 44), (18.75, (3.00, -3.66, 1.25), (3.44, -3.08, 1.035), 47)], shake=.006, focus=tuple(KN))


def s12():
    m = milo_(*MD, 88, 'm_idle_neutral_01', step=1, adjust={'Head': tw([(18.75, (15., 0., 0.)), (19.35, (12., 0., 0.)), (19.55, (-2., 4., 0.)), (20.15, (-4., 44., 0.))]), 'Neck': tw([(19.4, (6., 0., 0.)), (20.2, (0., 26., 0.))]), 'Spine2': tw([(19.6, (0., 0., 0.)), (20.3, (0., 12., 0.))])}); emote(m, (18.75, SAD), (19.35, SAD), (19.6, dict(EyeWide=1.2, BrowInnerUp=1.6, BrowOuterUp=.6, MouthFrown=.4)), (20.42, dict(AWE, JawOpen=.12))); m.blink(18.95 * FPS, 19.42 * FPS)
    ik(m, 'R', lambda f: (KN + V((-.112, .0, .070)), V((1, .02, -.30)), V((-.30, 0, -1)), 1), (-.2, -.7, -.7)); m.grip('R', {0: (45, 26, 26), 1: (22, 52, 34), 2: (24, 54, 36), 3: (26, 56, 36), 4: (30, 56, 36)}); sc.frame_set(F0); wear(m); room(seats=()); picture_plane('pf', props.poster(0), .60, .84, (2.62, FRONT + .02, 1.72), (90, 0, 180))
    cam([(18.75, (3.32, -1.72, 1.50), (.02, 0, -.05), 44), (20.42, (3.02, -1.86, 1.52), (.0, 0, -.045), 52)], shake=.006, track=m)


EX, EYY = -.74, 1.18


def phone_up(a, M, two=True):
    """Phone held upright: right hand wraps it from behind, left hand steadies the bottom."""
    ik(a, 'R', grab(M, (.052, -.098, -.040), (-.42, 1, .10), (-.10, .10, 1)), (-.6, .3, -1)); a.grip('R', {0: (48, 20, 26), 1: (16, 30, 26), 2: (18, 34, 28), 3: (20, 38, 30), 4: (24, 42, 32)})
    if two: ik(a, 'L', grab(M, (-.075, -.112, -.036), (.62, 1, .10), (.10, .08, 1)), (.6, .3, -1)); a.grip('L', {0: (48, 18, 24), 1: (18, 34, 28), 2: (20, 38, 30), 3: (24, 42, 32), 4: (28, 44, 32)})


def emma_stand(T_look=(2.9, -2.9, 1.5), mood=WORRY, hgt=1.20, **k):
    yaw = 34; a = emma_(EX, EYY, yaw, step=1, **k); d = V((math.sin(R(yaw)), -math.cos(R(yaw)), 0)); s_ = V((d.y, -d.x, 0)); emote(a, (T0, mood))
    M = lambda f: page(V((EX, EYY, hgt)) + d * .30 + s_ * .015 + V((.003 * math.sin(f * 2.3), .002 * math.sin(f * 1.9), .003 * math.sin(f * 2.7))), V((0, 0, 1)) + d * .42, -d + V((0, 0, .42))); ph = phone(FOOT() if A.shot != 's19' else None); move(ph, M); phone_up(a, M); return a, d, M


def FOOT():
    p = os.path.join(HERE, '..', 'build', 'footage.jpg'); return p if os.path.exists(p) else os.path.join(HERE, '..', 'build', 'note.png')


def s13():
    a, d, M = emma_stand(adjust={'Head': tw([(20.42, (16., 0., 0.)), (20.75, (2., 0., 0.)), (21.4, (2., 0., 0.)), (21.7, (10., 0., 0.)), (22.0, (0., 3., 0.)), (23.2, (2., 0., 4.))])}); speak(a, 'wait', 1.15); emote(a, (20.42, WORRY), (20.8, dict(BrowInnerUp=2, EyeWide=1.1)), (21.35, dict(WORRY, MouthPress=1)), (22.0, dict(BrowInnerUp=1.8, EyeWide=.9)), (23.2, dict(WORRY, MouthPress=.9))); a.blink(21.2 * FPS, 21.65 * FPS, 23.0 * FPS)
    mates([(-1, 2), (0, 2)], look=(EX, EYY, 1.5), mood=dict(EyeWide=1.1, BrowOuterUp=1)); room(); e = V((EX, EYY, 0)); s_ = V((d.y, -d.x, 0))
    cam([(20.42, e + d * 1.60 + s_ * .30 + V((0, 0, 1.36)), e + V((0, 0, 1.34)), 36), (21.4, e + d * 1.38 + s_ * .16 + V((0, 0, 1.40)), e + V((0, 0, 1.37)), 38), (23.2, e + d * 1.12 + s_ * .06 + V((0, 0, 1.44)), e + V((0, 0, 1.41)), 41)], shake=.006, focus=e + V((0, 0, 1.5)))


def s14():
    m = milo_(2.80, -2.80, 222, 'm_idle_neutral_02', step=1, adjust={'Head': (-2, 4, 0)}); emote(m, (T0, dict(AWE, JawOpen=.12)), (23.6, AWE)); m.blink(23.42 * FPS); sc.frame_set(F0); wear(m); room(seats=())
    cam([(23.2, (1.80, -1.94, 1.52), (0, 0, -.05), 42), (24.15, (1.95, -2.06, 1.54), (0, 0, -.04), 48)], shake=.005, track=m)


def s15():
    a, d, M = emma_stand(adjust={'Head': tw([(24.15, (4., 0., 0.)), (25.4, (10., 0., 0.)), (25.9, (2., 0., 0.))])}, mood=dict(WORRY, EyeWide=.9)); a.blink(24.9 * FPS, 26.1 * FPS); mates(look=(EX, EYY, 1.5), mood=dict(EyeWide=1.4, BrowOuterUp=1.1, BrowInnerUp=.6, JawOpen=.3), skip=[(-1, 1)]); j = jake_(adjust=looker(0, ROW, (EX, EYY, 1.4), lim=70)); emote(j, (T0, dict(EyeWide=1.3, BrowOuterUp=1.2, JawOpen=.25))); room()
    cam([(24.15, (1.05, -1.95, 1.82), (-.50, 1.0, 1.12), 28), (26.8, (.22, -.42, 1.55), (EX + .02, EYY, 1.34), 33)], shake=.005, focus=(EX, EYY, 1.4))


def s16():
    """Jake's point of view: the whole class swings round to stare at him."""
    J = (0, ROW - .05, 1.30); fr = lambda x, y, dl: (lambda f: tuple(V((EX - .2, EYY, 1.4)).lerp(V(J), ease(f / FPS - dl, 26.85, 27.35))))
    for i, (s, av) in enumerate((((-1, 0), 'Female_Adult_08'), ((1, 0), 'tyler'), ((1, 1), 'Female_Adult_11'))):
        x, y = s[0] * COL, s[1] * ROW; dl = .07 * i; k = lambda f, dl=dl: ease(f / FPS - dl, 26.70, 27.06); bd = facing(x, y, J) * .40; q = tyler() if av == 'tyler' else mate(f'mate{i}', av); lk = facing(x, y, J) - bd; l0 = facing(x, y, (EX, EYY, 1.4)) * .5
        put(q, x, y, 0, CL[i % 4], offset=i * 17, step=1, adjust={n: (lambda f, w=w, k=k, lk=lk, l0=l0: (0, w * (l0 + (lk - l0) * k(f)), 0)) for n, w in (('Spine2', .22), ('Neck', .33), ('Head', .42))}); emote(q, (T0, dict(EyeWide=1, BrowOuterUp=.8)), (27.1, dict(BrowDown=1.2, EyeSquint=.6, MouthFrown=.6))); q.blink(26.86 * FPS + 2 * i)
        for f in range(F0 - 2, F1 + 3): q.root.rotation_euler = (0, 0, R(bd * k(f))); q.root.keyframe_insert('rotation_euler', frame=f)
    room(seats=[s for s in ALL if s != (0, 1)]); cam([(26.8, (.02, ROW + .02, 1.40), (1.34, 0, 1.18), 31), (27.3, (.05, ROW - .06, 1.40), (1.34, -.02, 1.19), 34)], shake=.008, focus=(COL, 0, 1.2))


def s28():
    f_ = put(mate('mate7', 'Male_Adult_01'), .42, -1.05, 192, 'm_idle_neutral_01', step=1, adjust={'Head': tw([(27.3, (0., 22., 0.)), (27.62, (0., 4., 0.))]), 'Neck': tw([(27.3, (0., 12., 0.)), (27.62, (0., 0., 0.))])}); emote(f_, (T0, dict(EyeWide=.8, BrowOuterUp=.8)), (27.6, dict(BrowDown=1.2, EyeSquint=.7, MouthFrown=.6))); f_.blink(27.42 * FPS)
    p = prof_(-.34, -1.75, 172, 'm_idle_angry_01', step=1, adjust={'Head': tw([(27.3, (0., 30., 0.)), (27.7, (2., 0., 0.))])}); emote(p, (T0, dict(BrowInnerUp=1, EyeWide=1)), (27.7, ANGRY)); room(seats=[s for s in ALL if s != (0, 1)])
    cam([(27.3, (.02, ROW - .40, 1.42), (.06, -1.1, 1.36), 29), (27.85, (.02, ROW - .62, 1.44), (.05, -1.1, 1.38), 31)], shake=.008, focus=(0, -1.2, 1.3))


def s27():
    j = jake_(adjust={'Head': tw([(27.85, (0., -26., 0.)), (28.1, (-6., 22., 0.)), (28.45, (-6., -4., 0.))]), 'Spine2': tw([(27.85, (0., 0., 0.)), (28.15, (-7., 0., 0.))])}, step=1); emote(j, (T0, dict(EyeWide=.9, BrowOuterUp=.8)), (28.15, SHOCK)); j.blink(27.93 * FPS); mates([(-1, 2), (0, 2), (1, 2)], look=(0, ROW, 1.2), mood=dict(BrowDown=1, EyeSquint=.5)); room()
    cam([(27.85, (.12, -.30, 1.42), (0, 1.5, 1.20), 36), (28.62, (.05, .14, 1.38), (0, 1.5, 1.22), 40)], shake=.007, focus=(0, 1.5, 1.25))


def s17():
    j = jake_('m_sit_table_idle_nervous_01', step=1, adjust={'Head': lambda f: (-5., 13 * math.sin((f / FPS - 30.1) * 10) * ease(f / FPS, 30.1, 30.3) * (1 - ease(f / FPS, 30.95, 31.1)), 5.), 'Spine2': (-6, 0, 0)}); speak(j, 'notme', 1.3); G = dict(EyeWide=1.4, BrowInnerUp=1.4, BrowOuterUp=1.1); emote(j, (28.62, SHOCK), (28.9, G), (29.9, dict(BrowDownLeft=1.0, BrowOuterUpRight=1.5, EyeWide=.8)), (30.8, dict(G, MouthFrown=.6)), (31.1, dict(G, MouthPress=.7))); j.blink(29.42 * FPS)
    k = lambda f: ease(f / FPS, 28.6, 28.85); b = lambda f: .02 * math.sin(f * .8)
    for side, x in (('R', -1), ('L', 1)): ik(j, side, lambda f, x=x: ((x * (.22 + b(f)), ROW - .36, 1.13 + b(f)), (x * .25, -.18, 1), (0, -1, .15), k(f)), (x * .6, .1, -1)); j.grip(side, 8)
    mates([(-1, 2), (0, 2), (1, 2)], look=(0, ROW, 1.2), mood=dict(BrowDown=.8, EyeSquint=.5)); room(); cam([(28.62, (.18, -.04, 1.32), (0, 1.48, 1.18), 29), (31.1, (-.06, .12, 1.30), (0, 1.48, 1.195), 31)], shake=.010, focus=(0, 1.46, 1.25), rot=-2)


def s18():
    yaw = 20; a = emma_(EX, EYY, yaw, step=1, adjust={'Head': (2, 0, 0)}); emote(a, (T0, dict(BrowInnerUp=1.2, BrowDown=.4, MouthPress=.7, EyeWide=.5))); d = V((math.sin(R(yaw)), -math.cos(R(yaw)), 0)); s_ = V((d.y, -d.x, 0)); k = tw([(31.1, 0.), (31.38, 1.)])
    M = lambda f: page(V((EX, EYY, 1.27 + .10 * k(f))) + d * (.32 + .17 * k(f)) + s_ * .06, V((0, 0, 1)) - d * .05, d + V((0, 0, .05))); ph = phone(FOOT(), glow=1.35); move(ph, M)
    ik(a, 'R', grab(M, (-.074, -.116, -.068), (.40, 1, .10), (.12, -.05, 1)), (-.6, .2, -1)); a.grip('R', {0: (14, 4, 6), 1: (6, 14, 12), 2: (7, 15, 12), 3: (8, 17, 13), 4: (10, 20, 14)}); mates([(-1, 2), (0, 2)], look=(EX, EYY, 1.5), mood=dict(EyeWide=1.1)); room()
    e = V((EX, EYY, 0)); c = e + d * .49 + s_ * .06 + V((0, 0, 1.372)); cam([(31.1, e + d * 1.35 + V((0, 0, 1.47)), e + V((0, 0, 1.38)), 36), (31.36, e + d * 1.20 + V((0, 0, 1.44)), c, 38), (31.72, c + d * .27 + V((0, 0, .012)), c, 38)], shake=.004, focus=c)


def s19():
    steal(31.28); room(); o = light('AREA', (-.8, -.9, 2.1), 20, (1, .95, .88), .8, (.4, 0, 1.4)); o.visible_camera = False
    cam([(31.72, (-1.32, 1.36, 1.24), (.10, .06, .92), 58), (31.88, (-1.32, 1.36, 1.24), (.12, .06, .95), 58), (32.22, (-1.32, 1.36, 1.24), (.36, .03, 1.42), 60), (32.95, (-1.32, 1.36, 1.24), (.36, .03, 1.45), 66)], shake=.012, focus=(.3, 0, 1.2), rot=1)


def s20():
    a = put(tyler(), COL, 0, 0, 'm_sit_table_idle_nervous_01', step=1, adjust={'Head': tw([(32.95, (0., -20., 0.)), (33.25, (0., 12., 0.)), (33.6, (10., 0., 0.))])}); emote(a, (32.95, SHOCK), (33.35, dict(GUILT, EyeWide=1.7)), (33.6, dict(GUILT, MouthPress=1.4)), (33.95, dict(GUILT, MouthStretch=.7))); a.blink(33.2 * FPS, 33.7 * FPS)
    mates([(1, 1), (1, 2), (0, 2)], look=(COL, 0, 1.2), mood=dict(BrowDown=1.3, MouthFrown=1, EyeSquint=.4)); j = jake_(adjust=looker(0, ROW, (COL, 0, 1.2), lim=60)); emote(j, (T0, dict(BrowOuterUp=1.2, MouthSmileLeft=1))); room()
    cam([(32.95, (COL - .30, -1.72, 1.42), (COL, 0, 1.17), 38), (33.95, (COL - .10, -1.08, 1.34), (COL, 0, 1.20), 44)], shake=.006, focus=(COL, -.1, 1.25), rot=3)


# ---------------------------------------------------------------- the apology
def s21():
    y = -2.05; m = milo_(-.27, y, 104, 'm_idle_neutral_01', step=1, adjust={'Head': (-2, 4, 0)}); emote(m, (T0, dict(BrowInnerUp=.9, MouthPress=.4)), (35.9, dict(BrowInnerUp=.9, MouthSmile=.7)), (37.1, dict(HAPPY, MouthSmile=1.5))); m.blink(34.6 * FPS, 36.3 * FPS)
    p = prof_(.21, y, -102, 'm_idle_neutral_02', step=1, adjust={'Head': tw([(33.95, (24., 0., 0.)), (34.4, (22., 0., 0.)), (35.0, (5., 0., 0.)), (36.3, (5., 0., 0.)), (36.6, (12., 0., 0.)), (37.1, (6., 0., 0.))]), 'Spine1': (6, 0, 0)}); speak(p, 'sorry', 1.15); emote(p, (33.95, dict(SAD, EyeLookDown=.9)), (35.0, dict(BrowInnerUp=2, MouthFrown=.5)), (37.1, dict(BrowInnerUp=1.9, MouthSmile=.4))); p.blink(34.2 * FPS, 35.4 * FPS)
    sh = V((-.27, y + .175, 1.415)); k = lambda f: ease(f / FPS, 34.75, 35.3); ik(p, 'R', lambda f: (V((.10, y + .26, 1.10)).lerp(V((-.205, y + .215, 1.490)), k(f)), V((-1, -.06, -.22 + .6 * (1 - k(f)))), V((-.12, -.12, -1)), ease(f / FPS, 34.5, 34.9)), (.2, .7, -.8)); p.grip('R', {0: (25, 14, 14), 1: (10, 22, 18), 2: (12, 24, 18), 3: (14, 24, 18), 4: (16, 24, 18)})
    dbg(m); dbg(p); room(seats=()); cam([(33.95, (.20, -.36, 1.52), (.02, y, 1.40), 25), (37.1, (-.10, -.44, 1.54), (.02, y, 1.44), 28)], shake=.005, focus=(0, y, 1.5))


def s22():
    y = -2.05; p = prof_(.36, y, -118, 'm_idle_neutral_02', offset=70, step=1, adjust={'Head': tw([(37.1, (2., 0., 0.)), (37.55, (11., 6., 0.)), (38.2, (4., 0., 5.))])}); speak(p, 'again', 1.2); emote(p, (37.1, dict(BrowInnerUp=1.9)), (37.8, dict(BrowInnerUp=2, EyeSquint=.6, MouthSmile=.5)), (38.05, dict(HAPPY, BrowInnerUp=2, MouthStretch=.3))); p.blink(37.62 * FPS)
    room(seats=())
    cam([(37.1, (-.50, y + .98, 1.56), (0, 0, -.055), 38), (38.2, (-.42, y + .90, 1.57), (0, 0, -.05), 41)], shake=.006, track=p)


# ---------------------------------------------------------------- the trip
def sky(k, rot=0):
    w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True; nt = w.node_tree; n = nt.nodes.new('ShaderNodeTexEnvironment'); n.image = bpy.data.images.load(os.path.join(HERE, '..', 'build', 'sky.exr')); b = next(q for q in nt.nodes if q.type == 'BACKGROUND'); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, 0, R(rot)); nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], n.inputs[0]); nt.links.new(n.outputs[0], b.inputs[0]); b.inputs[1].default_value = k
    s = light('SUN', (0, 0, 10), 3.6, (1, .89, .74), .02); s.rotation_euler = (R(50), R(20), R(-35)); return s


def riders(rows, skip=()):
    """Happy classmates, arms up, swaying together."""
    import bus as Bz
    for i, (s, k, r_, av) in enumerate(rows):
        x, y = s * Bz.SX[k], Bz.row_y(r_); q = jake() if av == 'jake' else teacher() if av == 'prof' else mate(f'r{i}', av); sw = lambda f, i=i: (3 * math.sin(f * .50 + i), 5 * math.sin(f * .26 + i * .8), 6 * math.sin(f * .26 + i * .5)); put(q, x, y, 0, ('m_sit_chair_idle_neutral_01', 'm_sit_chair_idle_neutral_02')[i % 2], adjust={'Spine2': sw, 'Head': (-3, 0, 0)}, step=2, z=Bz.FL); emote(q, *[(T0 + .30 * n, dict(MouthSmile=2.4, CheekSquint=1.3, EyeSquint=.5, JawOpen=.5 if (n + i) % 2 else .18, BrowOuterUp=.6)) for n in range(int((T1 - T0) / .30) + 2)]); q.blink(F0 + 9 + i * 7)
        if av not in ('prof',) and i % 2 == 0:
            side, sx = ('R', -1) if s > 0 else ('L', 1); ik(q, side, lambda f, sx=sx, i=i: ((x + sx * .20 + .03 * math.sin(f * .52 + i), y - .16, Bz.FL + 1.50 + .05 * math.sin(f * .52 + i)), (sx * .1, -.1, 1), (0, -1, .1), 1), (sx * .7, -.2, -.3)); q.grip(side, FIST if i % 4 else 8)


def cabin(nobench, speed=13.0, k=1.0):
    from bus import bus, countryside, cabin_light
    sky(1.0); bus(True, nobench=nobench); e = countryside(-150, 34, seed=9, near=7.5); cabin_light(k)
    for f in (F0 - 4, F1 + 4): e.location.y = (f - F0) / FPS * speed + 20; e.keyframe_insert('location', frame=f)
    for fc in e.animation_data.action.layers[0].strips[0].channelbag(e.animation_data.action_slot).fcurves:
        for kp in fc.keyframe_points: kp.interpolation = 'LINEAR'


def s23():
    from bus import bus, countryside, tufts
    sky(1.0); b, wh = bus(True); e = countryside(-70, 50); tufts(e, -9.5, -2.6, -14, -3); u = lambda f: 7.0 - (f / FPS - T0) * 9.5
    for f in range(F0 - 2, F1 + 3):
        b.location = (0, u(f), .006 * math.sin(f * 1.1)); b.keyframe_insert('location', frame=f)
        for w in wh: s = 1 if w.location.x > 0 else -1; w.rotation_mode = 'QUATERNION'; w.rotation_quaternion = Quaternion((1, 0, 0), -u(f) / .48) @ Quaternion((0, 1, 0), R(90) * s); w.keyframe_insert('rotation_quaternion', frame=f)
    c = lambda t: (t - T0) / (T1 - T0)
    cam([(38.2, (-6.0, -12.2, .85), (-.2, 3.4, 1.9), 40), (39.0, (-6.0, -12.2, .88), (-.2, -4.0, 1.75), 37), (39.85, (-6.0, -12.2, .92), (-.4, -12.0, 1.7), 30)], shake=.010, focus=(0, -4, 1.6))


def pair(ma, ea, mk=(), ek=()):
    import bus as Bz
    y = Bz.row_y(2); jog = lambda f: .004 * math.sin(f * 1.3) + .003 * math.sin(f * 2.1); m = put(hero(), Bz.SX[0] - .02, y, 0, 'm_sit_chair_idle_neutral_01', step=1, z=Bz.FL, adjust=ma); e = put(emma(), Bz.SX[1] - .01, y, 0, 'f_sit_chair_idle_neutral_01', step=1, z=Bz.FL, adjust=ea); emote(m, *mk); emote(e, *ek)
    for a in (m, e):
        for f in range(F0 - 2, F1 + 3): a.root.location.z = Bz.FL + jog(f); a.root.keyframe_insert('location', frame=f)
    return m, e, y, Bz.FL


BACKS = [(1, 0, 3, 'jake'), (1, 1, 3, 'Female_Adult_11'), (-1, 0, 2, 'Male_Adult_01'), (-1, 1, 3, 'Female_Adult_08'), (-1, 0, 4, 'prof'), (1, 0, 4, 'Male_Adult_10')]


def s24():
    m, e, y, z = pair({'Head': tw([(39.85, (0., 14., 0.)), (40.1, (0., 38., 0.))]), 'Neck': (0, 14, 0), 'Spine2': (0, 8, 0)}, {'Head': tw([(39.85, (12., -6., 0.)), (40.6, (12., -8., 0.)), (41.0, (4., -34., 0.))]), 'Neck': (0, 0, 0)}, [(39.85, dict(BrowInnerUp=.8, MouthSmile=.9)), (41.2, dict(BrowInnerUp=1.2, MouthSmile=.8))], [(39.85, SHY), (41.2, dict(SHY, EyeWide=.5))]); speak(m, 'why', 1.15); m.blink(40.55 * FPS); e.blink(40.3 * FPS, 40.85 * FPS)
    riders(BACKS[:5]); cabin([(1, 1), (1, 0), (-1, 1), (-1, 0)]); cam([(39.85, (.02, y - 1.52, z + 1.30), (.68, y, z + 1.12), 30), (41.2, (.14, y - 1.36, z + 1.28), (.70, y, z + 1.14), 31)], shake=.008, focus=(.6, y, z + 1.2))


def s25():
    m, e, y, z = pair({'Head': (0, 40, 0), 'Neck': (0, 16, 0), 'Spine2': (0, 8, 0)}, {'Head': tw([(41.2, (8., -14., 0.)), (41.7, (2., -30., 0.)), (42.4, (2., -32., 3.)), (43.0, (10., -18., 5.))]), 'Neck': (0, -14, 0), 'Spine2': (0, -6, 0)}, [(41.2, dict(MouthSmile=.8))], [(41.2, dict(SHY, MouthPress=0)), (42.2, dict(SHY, MouthPress=0, MouthSmile=1.8, CheekSquint=1)), (42.95, dict(HAPPY, BrowInnerUp=.8, MouthSmile=2.4))]); speak(e, 'because', 1.1); e.blink(41.55 * FPS, 42.7 * FPS); m.blink(42.2 * FPS)
    riders([(1, 1, 3, 'Female_Adult_11')]); cabin([(1, 1), (1, 0), (-1, 1), (-1, 0)]); cam([(41.2, (.18, y - .98, z + 1.24), (.86, y - .02, z + 1.15), 40), (43.2, (.24, y - .88, z + 1.23), (.87, y - .02, z + 1.165), 44)], shake=.007, focus=(.90, y, z + 1.2))


def s26():
    m, e, y, z = pair({'Head': tw([(43.2, (0., 34., 0.)), (43.8, (-4., 20., 3.)), (44.6, (-5., -6., -3.))]), 'Neck': (0, 8, 0)}, {'Head': tw([(43.2, (6., -24., 0.)), (43.9, (0., -14., -3.)), (44.6, (-2., -12., 4.))])}, [(43.2 + .19 * n, dict(MouthSmile=2.8, CheekSquint=1.6, EyeSquint=.8, JawOpen=.40 if n % 2 else .20, BrowOuterUp=.4)) for n in range(12)], [(43.2, SHY)] + [(43.7 + .2 * n, dict(MouthSmile=2.5, CheekSquint=1.4, EyeSquint=.6, JawOpen=.26 if n % 2 else .12, BrowInnerUp=.6)) for n in range(9)])
    ik(m, 'R', lambda f: ((m.root.location.x - .24 + .02 * math.sin(f * .5), y - .20, z + 1.36 + .05 * math.sin(f * .52)), (-.10, -.1, 1), (0, -1, .1), ease(f / FPS, 43.6, 44.0)), (-.7, -.2, -.3)); m.grip('R', FIST)
    riders(BACKS); cabin([(1, 1), (1, 0), (-1, 1), (-1, 0)]); cam([(43.2, (.06, y - 1.30, z + 1.26), (.62, y, z + 1.12), 34), (45.13, (.10, y - 2.0, z + 1.40), (.58, y + .3, z + 1.12), 24)], shake=.007, focus=(.6, y, z + 1.2))


t_ = time.time(); globals()[A.shot]()
if A.check: print(A.shot, 'checked', round(time.time() - t_, 1)); sys.exit()
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.samples = A.spp; cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04; cy.max_bounces = 5; cy.transparent_max_bounces = 40; cy.denoising_quality = 'FAST'; cy.denoising_prefilter = 'FAST'; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.sample_clamp_indirect = 4; cy.use_fast_gi = False
r.use_persistent_data = True; r.use_motion_blur = not A.still; r.motion_blur_shutter = .22; r.threads_mode = 'FIXED'; r.threads = A.threads; r.resolution_x, r.resolution_y = A.res, A.res * 16 // 9; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25; r.image_settings.file_format = 'JPEG'; r.image_settings.quality = 96
os.makedirs(A.out, exist_ok=True); i, n = map(int, A.part.split('/'))
frames = [int(x) for x in A.frames.split(',') if F0 <= int(x) < F1] if A.frames else [round(float(t) * FPS) for t in A.still.split(',')] if A.still else [f for f in range(F0, F1) if f % A.every == 0][i::n]
if A.cam:
    v = [float(q) for q in A.cam.split(',')]; c = bpy.data.cameras.new('chk'); o = link(bpy.data.objects.new('chk', c)); sc.camera = o; c.sensor_fit = 'VERTICAL'; c.clip_start = .01; c.lens = v[6]; o.location = v[:3]; o.rotation_euler = (V(v[3:6]) - V(v[:3])).to_track_quat('-Z', 'Y').to_euler()
print(A.shot, 'built', round(time.time() - t_, 1), flush=True)
for f in frames:
    fp = os.path.join(os.path.abspath(A.out), f'{f:05d}.jpg')
    if os.path.exists(fp) and not A.still: continue
    sc.frame_set(f); r.filepath = fp if not A.still else f'{os.path.abspath(A.out)}/{A.shot}_{f}.jpg'; q = time.time(); bpy.ops.render.render(write_still=True); print(A.shot, f, round(time.time() - q, 1), flush=True)
