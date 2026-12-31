"""The canteen. usage: film.py SHOT OUTDIR [--still t,t] [--res 540] [--spp 14] [--threads 4]"""
import numpy as np
import sys, os, json, time, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'exam'), os.path.join(HERE, '..')]
from hall import *; from crew import *
import perform
from mathutils import noise, Quaternion, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('out'); ap.add_argument('--still'); ap.add_argument('--res', type=int, default=540); ap.add_argument('--spp', type=int, default=8); ap.add_argument('--threads', type=int, default=4); ap.add_argument('--part', default='0/1'); ap.add_argument('--frames', help='render only these frame numbers'); ap.add_argument('--dof', action='store_true'); ap.add_argument('--cam', help='x,y,z,tx,ty,tz,lens override for close-up checks'); ap.add_argument('--every', type=int, default=1); ap.add_argument('--check', action='store_true')
A = ap.parse_args(); FPS = 24
WORDS = json.load(open(f'{HERE}/words.json')); LOUD = json.load(open(f'{HERE}/loud.json')); CUE = json.load(open(f'{HERE}/cues.json'))
SHOTS = dict(s01=(0, 1.5), s02=(1.5, 2.72), s03=(2.72, 4.35), s04=(4.35, 5.3), s05=(5.3, 6.65), s06=(6.65, 7.75), s07=(7.75, 8.85), s08=(8.85, 10.0), s09=(10.0, 11.2), s10=(11.2, 12.25), s11=(12.25, 13.65), s12=(13.65, 14.75), s13=(14.75, 15.95), s14=(15.95, 16.95), s15=(16.95, 18.0), s16=(18.0, 19.0),
             s17=(19.0, 20.4), s18=(20.4, 21.15), s30=(21.15, 21.85), s19=(21.85, 23.4), s20=(23.4, 24.6), s21=(24.6, 25.6), s22=(25.6, 27.4), s23=(27.4, 28.3), s24=(28.3, 29.1), s25=(29.1, 30.35), s26=(30.35, 31.75), s27=(31.75, 32.85), s28=(32.85, 34.5), s29=(34.5, 35.95))
T0, T1 = SHOTS[A.shot]; F0, F1 = round(T0 * FPS), round(T1 * FPS); N = F1 - F0
FILL = {}
sc = reset(); sc.render.fps = FPS
V = Vector; CASTED = []
ANGRY = dict(BrowDown=1.9, NoseSneer=1.3, EyeSquint=.5, MouthFrown=1.1, MouthStretch=.5); SHOCK = dict(EyeWide=1.9, BrowInnerUp=1.7, BrowOuterUp=1.2, JawOpen=.75); PLEAD = dict(BrowInnerUp=2, EyeWide=.8, MouthFrown=1.0, MouthStretch=.4)
SMIRK = dict(MouthSmileLeft=2, MouthSmileRight=1.1, MouthDimpleLeft=1.2, BrowDownLeft=.7, BrowOuterUpRight=1.3, EyeSquint=.9, CheekSquintLeft=1); HAPPY = dict(MouthSmile=2.1, CheekSquint=1.3, EyeSquint=.6, BrowOuterUp=.5, MouthShrugLower=.5); GUILT = dict(BrowInnerUp=1.9, EyeWide=1.4, MouthStretch=.2, MouthFrown=.7, MouthPress=.3); SAD = dict(BrowInnerUp=2, MouthFrown=1.4, EyeSquint=.5, MouthShrugLower=.6)
PINCH = {0: (52, 0, 10), 1: (-4, 8, 4.8), 2: (-8, 8, 4.8), 3: (-8, 8, 4.8), 4: (-8, 2, 1.2)}      # from gripfit.py
WORRY = dict(BrowInnerUp=1.8, EyeWide=.6, MouthPress=.5, MouthFrown=.6); SHY = dict(MouthSmile=1.3, BrowInnerUp=1.1, CheekSquint=.6, MouthPress=.2); TENSE = dict(BrowDown=.8, EyeWide=.7, MouthPress=.9); AWE = dict(EyeWide=1.5, BrowInnerUp=1.5, BrowOuterUp=1.1, JawOpen=.32)
PALM = {0: (30, 14, 12), 1: (12, 16, 12), 2: (12, 18, 14), 3: (14, 20, 14), 4: (16, 22, 16)}; FIST = {0: (50, 30, 30), 1: 62, 2: 66, 3: 68, 4: 68}
FIST = {0: (50, 30, 30), 1: 62, 2: 66, 3: 68, 4: 68}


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


def alive(a, adjust, k=1.7):
    """Breathing, weight shifts, a head that is never quite still. Baked before the hands are solved, so grips stay exact."""
    adjust = dict(adjust or {}); s0 = sum(map(ord, a.name)) * .37
    def lay(name, amp, rate, breath=0.0):
        b = adjust.get(name)
        def g(f):
            t = f / FPS; v = b(f) if callable(b) else (b or (0, 0, 0)); n = [noise.noise((t * rate + s0, i * 7.3, len(name))) * 2 for i in range(3)]
            return (v[0] + amp[0] * n[0] + breath * math.sin(t * 1.75 + s0), v[1] + amp[1] * n[1], v[2] + amp[2] * n[2])
        adjust[name] = g
    lay('Spine', (.7 * k, .9 * k, 1.1 * k), .55); lay('Spine2', (.4 * k, .7 * k, .6 * k), .7, 1.0 * k); lay('Neck', (.8 * k, 1.0 * k, .7 * k), .9, -.5 * k); lay('Head', (1.3 * k, 1.8 * k, 1.4 * k), 1.15)
    for sd in 'LR': lay(f'{sd} UpperArm', (1.6 * k, .8 * k, 1.1 * k), .8, .7 * k); lay(f'{sd} Forearm', (2.0 * k, 1.2 * k, .8 * k), .9)
    return adjust


def put(a, x, y, yaw, clip, folder='static', offset=0, adjust=None, speed=1.0, step=2, loop=False, z=0):
    adjust = alive(a, adjust); a.human = True; CASTED.append(a); a.blink = lambda *f, a=a: perform.blink(a, *[x / FPS for x in f]); a.play(clip, F0 - 4, offset, N + 8, step, folder, adjust, speed, loop); a.root.location = (x, y, z); a.root.rotation_euler = (0, 0, R(yaw)); a.step = step
    a.mesh.cycles.use_deform_motion = False
    if hasattr(a, 'head_mesh'): a.head_mesh.cycles.use_deform_motion = False
    return a


def ik(a, side, fn, elbow=(0, 0, -1)): a.reach(side, fn, range(F0 - 4, F1 + 5, a.step), elbow)


emote = perform.emote; look = perform.look


def speak(a, seg, strength=1.0, jaw=.36): P = perform.perf(a); P['words'] += [(w, x, y) for i, _, w, x, y in WORDS if i == seg]; P['jaw'] = jaw; CASTED.append(a) if a not in CASTED else None


def eyes(a, dz=0.0): return lambda f: (a.arm.matrix_world @ a.arm.pose.bones['Bip01 REye'].matrix.translation + a.arm.matrix_world @ a.arm.pose.bones['Bip01 LEye'].matrix.translation) / 2 + V((0, 0, dz))
def mid(M): return lambda f: M(f).translation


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


def blend(M, B, k):
    l, q, _ = M.decompose(); l2, q2, _ = B.decompose()
    if q.dot(q2) < 0: q2.negate()
    m = q.slerp(q2, k).to_matrix().to_4x4(); m.translation = l.lerp(l2, k); return m


def facing(x, y, look):
    d = V(look) - V((x, y, 0)); return math.degrees(math.atan2(d.x, -d.y))


def looker(x, y, look, nod=0, k=1.0, lim=80):
    """Turn spine, neck and head toward a point; look may be a function of the frame."""
    fn = look if callable(look) else (lambda f: look)
    yw = lambda f: max(-lim, min(lim, facing(x, y, fn(f)))) * k
    return {'Spine2': lambda f: (0, yw(f) * .2, 0), 'Neck': lambda f: (0, yw(f) * .35, 0), 'Head': lambda f: (nod, yw(f) * .4, 0)}


def set_key(o, frame, M):
    """Key a world matrix without quaternion flips."""
    o.rotation_mode = 'QUATERNION'; l, q, _ = M.decompose()
    if o.animation_data and q.dot(o.rotation_quaternion) < 0: q.negate()
    o.location, o.rotation_quaternion = l, q; o.keyframe_insert('location', frame=frame); o.keyframe_insert('rotation_quaternion', frame=frame)


def move(o, fn):
    for f in range(F0 - 2, F1 + 3): set_key(o, f, fn(f))



# ---------------------------------------------------------------- helpers for this story
def frame_at(x, y, yaw): return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(R(yaw), 4, 'Z')
def loc(FR, f, *a): p, u, n = f(*a) if callable(f) else (f,) + a; return FR @ page(p, u, n)


def pinch(M, h=NH, out=.066, x=0.0, lean=0.0, w=None, away=None):
    """Hold a small card from below: hand behind it, thumb on the visible face. lean tilts the fingers sideways in the card's plane."""
    def g(f):
        m = M(f); r3 = m.to_3x3().normalized(); d = V((math.sin(R(lean)), math.cos(R(lean)), 0)); p = V((x, -h / 2 + .012, -.040)) - d * (out + .012); return m @ p + (away(f) if away else V()), r3 @ d, r3 @ V((0, 0, 1)), w(f) if w else 1
    return g


def side(M, sx, hw, y=0.0, out=.070, w=None, z=-.040):
    """Hold something by its left (-1) or right (+1) edge, thumb on the visible face."""
    def g(f): m = M(f); r3 = m.to_3x3().normalized(); return m @ V((sx * (hw + out), y - .03, z)), r3 @ V((-sx, .22, 0)), r3 @ V((0, 0, 1)), w(f) if w else 1
    return g



from exam_pen import PEN, PEN_AXIS
POINT = {0: (45, 25, 25), 1: (4, 6, 4), 2: (62, 72, 50), 3: (66, 74, 50), 4: (68, 74, 50)}; RELAX = {0: (12, 10, 10), 1: (14, 18, 12), 2: (18, 22, 14), 3: (22, 24, 16), 4: (24, 26, 18)}; GRASP = {0: (50, 10, 18), 1: (30, 34, 20), 2: (32, 36, 22), 3: (34, 38, 22), 4: (36, 40, 24)}; TRAYG = {0: (44, 4, 8), 1: (14, 22, 14), 2: (14, 24, 16), 3: (16, 24, 16), 4: (16, 24, 16)}; ROD = {0: (52, 28, 30), 1: (48, 62, 40), 2: (50, 64, 42), 3: (52, 66, 42), 4: (54, 66, 42)}; SPREAD = {0: (4, 0, 0), 1: 4, 2: 5, 3: 6, 4: 7}; THUMB = {0: (-18, -8, -6), 1: (72, 82, 55), 2: (74, 84, 55), 3: (76, 84, 55), 4: (76, 84, 55)}
CONF = dict(BrowDown=.9, BrowOuterUpLeft=1.0, EyeSquint=.5, MouthPress=.5, MouthFrown=.4); NERV = dict(BrowInnerUp=1.5, EyeWide=.8, MouthStretch=.4); HAPPY = dict(MouthSmile=3.5, MouthUpperUp=.35, CheekSquint=1.6, JawOpen=.14, EyeSquint=.3, BrowOuterUp=.6, BrowInnerUp=.6); GLEE = dict(MouthSmile=3.4, MouthUpperUp=.6, CheekSquint=1.7, JawOpen=.6, BrowOuterUp=1.0, EyeSquint=.3)
STERN = dict(BrowDown=1.6, EyeSquint=.45, MouthPress=.7, MouthFrown=.5); YELL = dict(BrowDown=2.2, NoseSneer=1.5, EyeWide=.6, MouthStretch=.9, MouthUpperUp=.7, MouthLowerDown=.8, JawOpen=.35); KIND = dict(BrowInnerUp=1.7, MouthSmile=.9, EyeSquint=.25, CheekSquint=.4); FEAR = dict(BrowInnerUp=2.0, EyeWide=2.0, MouthStretch=1.3, MouthFrown=.8, JawOpen=.22); SCREAM = dict(JawOpen=1.0, BrowDown=.6, BrowOuterUp=.8, EyeWide=.8, MouthStretch=.7, MouthUpperUp=.7, NoseSneer=.7)
COOK = (-.35, -4.22, 180); GZ = V((-.35, -4.10, 1.62)); T_ = lambda t: t * FPS


def milo(x=0, y=0, yaw=0, clip='m_idle_neutral_01', **k): return put(hero(), x, y, yaw, clip, **k)
def seated(**k): return milo(0, 0, 0, 'm_sit_table_idle_neutral_01', step=1, **k)
def cook_(x, y, yaw, clip='m_idle_neutral_02', **k): return put(cook(), x, y, yaw, clip, **k)
def boss(x, y, yaw, clip='m_idle_angry_01', tone='red', **k):
    a = put(headmaster(), x, y, yaw, clip, **k); a.tone.default_value = FLUSH[tone] if isinstance(tone, str) else tone; return a


def anchor(a, x, y):
    """Shift a walking actor so that the hips start the shot over (x, y)."""
    sc.frame_set(F0); bpy.context.view_layer.update(); p = a.arm.matrix_world @ a.arm.pose.bones['Bip01 Pelvis'].head; a.root.location.x += x - p.x; a.root.location.y += y - p.y


def drape(a, yaw):
    """Bake the apron frame by frame so that a walking leg pushes the cloth instead of going through it."""
    from mathutils.bvhtree import BVHTree
    o = a.apron; nx, nz = 25, 41; fr = Matrix.Rotation(R(yaw), 3, 'Z'); inv = fr.transposed(); extra = [m for m in o.modifiers if m.type != 'ARMATURE']; [setattr(m, 'show_viewport', False) for m in extra]; Q = {}; gn = {g.index: g.name for g in a.mesh.vertex_groups}
    arm = {v.index for v in a.mesh.data.vertices if v.groups and any(k in gn[max(v.groups, key=lambda g: g.weight).group] for k in ('Hand', 'Finger', 'Forearm', 'UpperArm'))}
    for f in range(F0 - 2, F1 + 4):
        sc.frame_set(f); dg = bpy.context.evaluated_depsgraph_get(); e = o.evaluated_get(dg); P = np.array([inv @ (e.matrix_world @ v.co) for v in e.data.vertices]); b = a.mesh.evaluated_get(dg); me = b.to_mesh(); W = [inv @ (b.matrix_world @ v.co) for v in me.vertices]
        t = BVHTree.FromPolygons(W, [tuple(p.vertices) for p in me.polygons if not arm.intersection(p.vertices)]); b.to_mesh_clear(); Y = P[:, 1].copy(); y0 = Y.mean(); H = np.full(len(Y), 9.)
        for i, p in enumerate(P):
            if p[2] < 1.02: h = t.ray_cast(V((p[0], y0 - 1.0, p[2])), V((0, 1, 0)), 1.35)[0]; H[i] = h.y - .016 if h else 9.
        H = H.reshape(nz, nx); G = H.copy()
        for dj in (-2, -1, 0, 1, 2):
            for di in (-1, 0, 1): G = np.minimum(G, np.pad(H, 2, mode='edge')[2 + dj:2 + dj + nz, 2 + di:2 + di + nx])
        D = np.maximum(0, Y.reshape(nz, nx) - G)
        for _ in range(3): q = np.pad(D, 1, mode='edge'); D = np.maximum(D, (q[:-2, 1:-1] + q[2:, 1:-1] + q[1:-1, :-2] + q[1:-1, 2:]) / 4)
        P[:, 1] -= D.ravel(); Q[f] = P @ np.array(inv)
    F = sorted(Q); S_ = {f: sum(Q[min(F[-1], max(F[0], f + k))] * w for k, w in ((-1, .2), (0, .6), (1, .2))) for f in F}
    o.modifiers.remove(next(m for m in o.modifiers if m.type == 'ARMATURE')); o.parent = None; o.matrix_world = Matrix(); o.shape_key_add(name='b')
    for f in F:
        k = o.shape_key_add(name=f'f{f}', from_mix=False); k.data.foreach_set('co', S_[f].astype(np.float32).ravel())
        for g, v in ((f - 1, 0), (f, 1), (f + 1, 0)): k.value = v; k.keyframe_insert('value', frame=g)
    ac = o.data.shape_keys.animation_data.action
    for c in (list(ac.fcurves) if hasattr(ac, 'fcurves') else [c for l in ac.layers for st in l.strips for bag in st.channelbags for c in bag.fcurves]): [setattr(p, 'interpolation', 'LINEAR') for p in c.keyframe_points]
    [setattr(m, 'show_viewport', True) for m in extra]


def rise(a, fn):
    b = a.root.location.copy()
    for f in range(F0 - 4, F1 + 6): a.root.location = b + V(fn(f)); a.root.keyframe_insert('location', frame=f)


def aim_hand(D, F, axis=PEN_AXIS):
    """Hand frame (fingers, palm, side) that points a pencil-gripped tool along D with the fingers as close as possible to F."""
    D = V(D).normalized(); a = (-V(axis)).normalized(); q = a.rotation_difference(D); best = None
    for k in range(72):
        h = (Quaternion(D, math.radians(k * 5)) @ q).to_matrix(); s = h.col[0].dot(V(F).normalized())
        if best is None or s > best[0]: best = (s, h)
    return best[1]


def forkarm(a, tip, D, F=(.9, .1, .15), side='R', load='spag', w=None):
    """Fork in the right hand: tip(frame) is where the food is, D(frame) where the tines point (world)."""
    e = fork(); e.rotation_mode = 'QUATERNION'; g = empty('bite', (0, .172, .004), e)
    if load == 'spag': spaghetti(g, r=.017, n=20, seed=len(a.name), h=.020); lump('sc', .011, sauce(), g, (0, 0, .014), (1.1, 1, .6), 3)
    else: lump('ms', .015, mashm(), g, (0, 0, .006), (1, 1.1, .7), 4)
    H = {}; P_ = V((.095, .0604, .0166)); ax = V(PEN_AXIS).normalized()
    fr = a.root.matrix_world.to_3x3().normalized()
    def hand(f):
        k = int(f); d = fr @ V(D(f) if callable(D) else D); key = tuple(round(x, 2) for x in d)
        if key not in H: H[key] = aim_hand(d, fr @ V(F))
        h = H[key]; at = V(tip(f)) - d.normalized() * .105; return at - h @ P_ + h @ (ax * .0), h.col[0].copy(), h.col[1].copy(), w(f) if w else 1
    def M(f): d = (fr @ V(D(f) if callable(D) else D)).normalized(); up = V((0, 0, 1)); x = d.cross(up).normalized(); z = x.cross(d); m = Matrix((x, d, z)).transposed().to_4x4(); m.translation = V(tip(f)) - d * .172; return m
    move(e, M); ik(a, side, hand, fr @ V((-.8, .2, -.7))); a.grip(side, PEN); return e


def mouth(a, f=None):
    if f is not None: sc.frame_set(int(f))
    h = head(a); m = (a.arm.matrix_world @ a.arm.pose.bones['Bip01 Head'].matrix @ a.arm.data.bones['Bip01 Head'].matrix_local.inverted()).to_3x3().normalized(); fr = (a.arm.matrix_world.inverted().to_3x3().normalized()); return h + m @ (fr @ V((0, 0, 0))) + m @ V((0, 0, 0)) + (a.root.matrix_world.to_3x3().normalized() @ V((0, -.030, -.070)))


# ---------------------------------------------------------------- flying food
_F = {}


def food(k):
    """Light instance of a food master."""
    if k not in _F:
        c = bpy.data.collections.new('f_' + k); old = set(bpy.data.objects); rnd = random.Random(len(k) + ord(k[0]))
        if k == 'spag': spaghetti(None, .055, 46, 5, .045); lump('sc', .032, sauce(), None, (0, 0, .03), (1.2, 1, .7), 5); ball('mb', .017, meatm(), None, (.02, .01, .045), seg=14); [tube('st', [[((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), .01), 1), ((rnd.uniform(-.08, .08), rnd.uniform(-.08, .08), -.03), 1), ((rnd.uniform(-.10, .10), rnd.uniform(-.10, .10), -.075), 1)]], .0021, noodle()) for _ in range(9)]
        elif k == 'mash': lump('ms', .036, mashm(), None, (0, 0, 0), (1.2, .9, .8), 7, .42); [lump('ms', .010, mashm(), None, (rnd.uniform(-.08, .08), rnd.uniform(-.08, .08), rnd.uniform(-.06, .06)), (1, 1, 1), i, .3, 12) for i in range(6)]
        elif k == 'peas': [ball('pea', .0055, peam(), None, tuple(rnd.gauss(0, .045) for _ in range(3)), seg=10) for _ in range(34)]
        elif k == 'apple': apple(None, (0, 0, 0))
        elif k == 'carton': carton(None, (0, 0, -.04)); [ball('mk', rnd.uniform(.004, .012), mat('milk', (.86, .86, .84), .15, sss=.2), None, (rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), .08 + i * .018), seg=10) for i in range(8)]
        elif k == 'ball': ball('mb', .019, meatm(), None, seg=16); lump('sc', .013, sauce(), None, (.004, 0, .012), (1.3, 1.1, .5), 2, seg=14)
        elif k == 'saus': tube('sg', [[((-.045, 0, 0), .7), ((0, .008, .004), 1), ((.045, 0, 0), .7)]], .013, mat('saus', (.24, .075, .025), .28, coat=.5, bump=.4, bump_scale=90))
        elif k == 'sauce': [lump('sc', rnd.uniform(.006, .017), sauce(), None, (rnd.uniform(-.06, .06), rnd.uniform(-.06, .06), rnd.uniform(-.05, .05)), (1, 1, 1.3), i, .3, 12) for i in range(12)]
        elif k == 'roll': lump('rl', .042, mat('bread', (.42, .20, .055), .5, bump=.4, bump_scale=60, sss=.05), None, (0, 0, 0), (1.25, 1, .75), 3, .06); 
        elif k == 'cup': glass(None, (0, 0, -.05), k=0)
        elif k == 'plate': plate('mash', None)
        elif k == 'mine': plate('spag', None, 3)
        for o in set(bpy.data.objects) - old: bpy.context.scene.collection.objects.unlink(o); c.objects.link(o)
        _F[k] = c
    e = empty('fd'); e.instance_type = 'COLLECTION'; e.instance_collection = _F[k]; return e


KINDS = ['spag', 'mash', 'peas', 'ball', 'saus', 'sauce', 'roll', 'apple', 'carton', 'spag', 'peas', 'mash', 'cup', 'sauce']


def fly(o, p0, v, t0, spin=(6, 5, 3), floor=.03, stop=None, rot0=(0, 0, 0)):
    """Ballistic flight from t0; hidden before, rests on the floor after. stop = (t, matrix function) to stick somewhere."""
    p0, v = V(p0), V(v)
    for f in range(F0 - 2, F1 + 3):
        t = f / FPS - t0
        if t < 0: p = V((0, 0, -9)) if t0 > T0 else p0; r_ = rot0
        else:
            p = p0 + v * t + V((0, 0, -4.9)) * t * t; r_ = tuple(a + s * t for a, s in zip(rot0, spin))
            if p.z < floor: tf = (v.z + math.sqrt(max(0, v.z ** 2 + 19.6 * (p0.z - floor)))) / 9.8; p = p0 + v * tf; p.z = floor; r_ = (0, 0, r_[2])
        if stop and f / FPS >= stop[0]: o.scale = (0, 0, 0)
        elif stop: o.scale = (1, 1, 1)
        o.location, o.rotation_euler = p, r_; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f)
        if stop: o.keyframe_insert('scale', frame=f)
    return o


def toss(kind, a, b, t0, dur, **k):
    """Throw from a to b, arriving dur seconds later."""
    a, b = V(a), V(b); v = (b - a) / dur + V((0, 0, 4.9 * dur)); return fly(food(kind), a, v, t0, **k)


def storm(n, seed, box_, t0=None, t1=None, dur=(.7, 1.15), avoid=None, lane=None):
    """Food criss-crossing the room. box_ = (xa, xb, ya, yb)."""
    rnd = random.Random(seed); t0 = T0 - .9 if t0 is None else t0; t1 = T1 if t1 is None else t1; xa, xb, ya, yb = box_; i = c = 0
    while i < n and c < n * 20:
        c += 1; p = V((rnd.uniform(xa, xb), rnd.uniform(ya, yb), rnd.uniform(1.0, 1.5))); an = rnd.uniform(0, 6.28); L_ = rnd.uniform(1.4, 3.4); q = V((p.x + math.cos(an) * L_, p.y + math.sin(an) * L_, rnd.uniform(.5, 1.6))); d = rnd.uniform(*dur)
        if lane and any(math.dist(p.lerp(q, u).xy, l) < .36 for l in lane for u in [k / 14 for k in range(15)]): continue
        if avoid and any((p.lerp(q, u) - V(avoid[0])).length < avoid[1] for u in (0, .2, .4, .6, .8, 1)): continue
        toss(KINDS[(i + seed) % len(KINDS)], p, q, rnd.uniform(t0, t1), d, spin=tuple(rnd.uniform(-11, 11) for _ in range(3))); i += 1


def mess(n, seed, box_):
    rnd = random.Random(seed); xa, xb, ya, yb = box_
    for i in range(n):
        k = KINDS[i % len(KINDS)]; o = food(k); o.location = (rnd.uniform(xa, xb), rnd.uniform(ya, yb), {'apple': .034, 'carton': .03, 'cup': .035, 'roll': .03}.get(k, .010)); o.rotation_euler = (R(90) if k in ('carton', 'cup') else 0, 0, rnd.uniform(0, 6)); o.scale = (1.25, 1.25, .35) if k in ('mash', 'spag', 'peas', 'sauce') else (1, 1, 1)
        if k in ('mash', 'spag', 'sauce'): s = lump('pud', .055, sauce() if k != 'mash' else mashm(), None, (o.location.x, o.location.y, .003), (1.3, .9, .10), i, .5); s.rotation_euler = (0, 0, i)


def stain(a, pts, bone='Bip01 Spine2', at=None):
    """Food stuck on the clothes or face: pts = (x, z, kind, size) seen from the front of the actor."""
    sc.frame_set(F0 if at is None else round(at * FPS)); bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); fr = a.root.matrix_world.to_3x3().normalized(); c = a.arm.matrix_world @ a.arm.pose.bones['Bip01 Pelvis'].head; out = []; own = {o.name for o in (a.mesh, getattr(a, 'head_mesh', a.mesh))}
    for i, (x, z, k, s) in enumerate(pts):
        o0 = V((c.x, c.y, 0)) + fr @ V((x, -1.0, 0)) + V((0, 0, z)); d = fr @ V((0, 1, 0)); hit = False
        for _ in range(12):
            hit, p, n, _i, ob, _m = sc.ray_cast(dg, o0, d)
            if not hit or ob.name in own: break
            o0 = p + d * .003
        if not hit: continue
        q = n.to_track_quat('Z', 'Y').to_matrix().to_4x4(); q.translation = p; m = {'sauce': sauce, 'mash': mashm, 'pea': peam}[k](); e = empty('stain'); e.matrix_world = q @ Matrix.Rotation(i * 1.3, 4, 'Z')
        lump('sp', s, m, e, (0, 0, 0), (1.15, .85, .20), i + 3, .55); rnd = random.Random(i)
        for j in range(5): an = rnd.uniform(0, 6.28); lump('sp', s * rnd.uniform(.12, .26), m, e, (math.cos(an) * s * 1.35, math.sin(an) * s * 1.2, -.002), (1, 1, .5), j, .3, 12)
        if k == 'sauce' and s > .016: noodles(e, s * .95, 8, i + 2)
        a.attach(e, bone); out.append(e)
    return out


MESSY = [(-.07, 1.31, 'mash', .036), (.05, 1.17, 'sauce', .030), (.10, 1.40, 'pea', .012), (-.12, 1.14, 'mash', .020), (.13, 1.24, 'mash', .015)]


# ---------------------------------------------------------------- the crowd
SITS = {'m': ['m_sit_table_idle_neutral_01', 'm_sit_table_idle_neutral_02', 'm_sit_table_idle_relaxed_01', 'm_sit_table_idle_look_around'], 'f': ['f_sit_table_idle_neutral_01', 'f_sit_table_idle_neutral_02', 'f_sit_table_idle_relaxed_01']}
RIOT = {'m': ['m_cheer_01', 'm_cheer_03', 'm_cheer_04', 'm_cheer_05'], 'f': ['f_cheer_01', 'f_cheer_03', 'f_cheer_04', 'f_cheer_05']}
SEX = dict(a='m', b='f', c='m', d='f', e='m', f='f', g='m', h='f', i='m', j='m', k='f', l='m')


def seats(): return [(x + s, y + (0 if near else OPP), 0 if near else 180) for x, y in TABLES for near in (1, 0) for s in SEATX if not (x == 0 and y == 0 and s == 0)]
def aisles(seed=3): rnd = random.Random(seed); return [(x + s + rnd.uniform(-.15, .15), y + rnd.uniform(.50, .98), rnd.uniform(-70, 70) + (180 if rnd.random() < .5 else 0)) for x, y in TABLES for s in (-1.1, -.35, .4, 1.15)]


def crowd(spots, near, kids='abcdefgh', clips=SITS, mood=None, skip=None, gaze=None, step=4, special=None):
    """Closest spots get their own acting; everybody else is an instance of one of them."""
    spots = [s for s in spots if not (skip and skip(*s[:2]))]; spots.sort(key=lambda s: (V((s[0], s[1], 0)) - V((near[0], near[1], 0))).length); src = []; out = {}; placed = []; rnd = random.Random(7)
    for i, (x, y, yaw) in enumerate(spots):
        T = frame_at(x, y, yaw)
        if i < len(kids):
            k = kids[i]; old = set(bpy.data.objects); adj = {}
            if gaze: d = V(gaze) - V((x, y, 0)); w = (math.degrees(math.atan2(d.x, -d.y)) - yaw + 180) % 360 - 180; w = max(-70, min(70, w)); adj = {'Spine2': (0, w * .2, 0), 'Neck': (0, w * .35, 0), 'Head': (0, w * .35, 0)}
            c = clips[SEX[k]]; a = put(KIDS[k](f'kid_{k}1'), x, y, yaw, c[i % len(c)], offset=(i * 13) % 40, adjust=adj, step=step); emote(a, (T0, (mood or {}))); a.blink(F0 + 6 + i * 4); out[k] = a
            q = bpy.data.collections.new('kid_' + k); [q.objects.link(o) for o in set(bpy.data.objects) - old if o.name in bpy.context.scene.collection.objects]; src.append((q, T.inverted())); placed.append((x, y, i))
        else: far = [min([math.hypot(x - a, y - b) for a, b, j in placed if j == n] or [9]) + rnd.uniform(0, .5) for n in range(len(src))]; n = far.index(max(far)); placed.append((x, y, n)); q, inv = src[n]; e = empty('k', ); e.instance_type = 'COLLECTION'; e.instance_collection = q; e.matrix_world = T @ inv
    return out


def lunch(plate_=True, **k):
    """Milo's own tray, turned to him; the plate is separate so that it can be lifted."""
    e = setting('spag', 0, with_plate=False, **k); e.location = (0, -.47, TOP); e.rotation_euler = (0, 0, math.pi); p = empty('mplate'); plate('spag', p, 3) if plate_ else None; return e, p


PL0 = V((.055, -.45, TOP + .005)); PR = .118
def tilted(k): return Matrix.Translation(PL0 + V((PR, 0, 0))) @ Matrix.Rotation(R(k), 4, 'Y') @ Matrix.Translation((-PR, 0, 0))       # hinge on the far-left rim


def flat_note(f): return page((.03, -.455, TOP + .008), (0, -1, 0), (0, 0, 1))


# ---------------------------------------------------------------- the shots
def s01():
    m = seated(adjust={'Spine1': (10, 0, 0), 'Neck': (10, 0, 0), 'Head': tw([(0, (14., -4., 0.)), (.7, (20., 3., 4.)), (1.5, (22., 4., 6.))])}); emote(m, (0, CONF), (.55, dict(CONF, EyeSquint=.2)), (1.05, dict(SHOCK, JawOpen=.12))); speak(m, 'found', .8); m.blink(8)
    e, p = lunch(); ang = tw([(-.2, 14.), (.55, 24.), (1.5, 30.)]); W = lambda f: tilted(ang(f)); move(p, W); n = note(.06); move(n, flat_note); ik(m, 'R', side(W, -1, PR - .012, z=-.050), (-.8, .5, -.4)); m.grip('R', PINCH); m.grip('L', RELAX)
    ik(m, 'L', lambda f: (V((.235, -.36, TOP + .045)), V((-.35, -.9, -.05)), V((.1, 0, -1)), 1), (.7, .3, -.6)); hall(); crowd(seats(), (0, 1.5), 'cbgdafhl'); look(m, mid(W))
    cam([(0, (-.62, -1.62, 1.42), (.01, -.20, 1.02), 27), (.8, (-.36, -1.36, 1.28), (.02, -.24, 1.01), 30), (1.5, (-.24, -1.18, 1.22), (.02, -.26, .99), 32)], shake=.007, rot=-2)


def s02():
    m = seated(adjust={'Spine1': (-2, 0, 0), 'Neck': (-10, 0, 0), 'Head': (-8, 0, 0)}); e, p = lunch(); ang = tw([(1.4, 24.), (1.8, 31.), (2.8, 31.)]); W = lambda f: tilted(ang(f)); move(p, W); n = note(.05); k = lambda f: ease(f / FPS, 1.95, 2.62)
    out = page((.045, -.375, TOP + .060), (0, -.93, .36), (0, .36, .93)); G = lambda f: blend(flat_note(f), out, k(f)); move(n, G); ik(m, 'R', side(W, -1, PR - .012, z=-.050), (-.8, .5, -.4)); m.grip('R', PINCH)
    def L_(f): M = G(f); r3 = M.to_3x3(); w = 1 - ease(f / FPS, 1.5, 1.92); return M @ V((-.040, -NH / 2 - .128, .040)) + V((.10, .07, .07)) * w, r3 @ V((.12, 1, -.24)), r3 @ V((0, -.2, -1)), 1
    ik(m, 'L', L_, (.7, .5, -.5)); m.grip('L', {0: (48, 6, 10), 1: (10, 14, 8), 2: (12, 16, 10), 3: (20, 24, 14), 4: (26, 28, 16)}); hall(detail=False)
    cam([(1.5, (.07, -.30, 1.36), (.035, -.46, .79), 27), (2.72, (.05, -.27, 1.27), (.035, -.40, .80), 29)], shake=.005, rot=2)


HOLD = lambda f: page((.0, -.47, 1.03 + .002 * math.sin(f * .2)), (0, -.62, .78), (0, .78, .62))


def s03():
    m = seated(adjust={'Spine1': (-2, 0, 0), 'Neck': (-12, 0, 0), 'Head': (-8, 0, 0)}); lunch()[1].matrix_world = Matrix.Translation(PL0); n = note(.05); move(n, HOLD); ik(m, 'L', side(HOLD, -1, NW / 2 - .010, y=-.006, out=.083), (.7, .3, -1)); ik(m, 'R', side(HOLD, 1, NW / 2 - .010, y=-.006, out=.083), (-.7, .3, -1)); m.grip('L', PINCH); m.grip('R', PINCH); hall(detail=False); crowd(seats(), (0, -1), 'gd', skip=lambda x, y: y > -.5 or abs(x) > 2); B = HOLD(80)
    cam([(2.72, B @ V((.008, .010, .290)), B @ V((0, .004, 0)), 22), (3.85, B @ V((.004, .004, .272)), B @ V((0, -.002, 0)), 22.5), (4.08, B @ V((.002, -.010, .250)), B @ V((0, -.012, 0)), 23), (4.35, B @ V((0, -.012, .244)), B @ V((0, -.014, 0)), 23)], shake=.003, rot=-2)


def s04():
    LOW = lambda f: page((.0, -.34, .98), (0, -.72, .69), (0, .69, .72)); m = seated(adjust={'Spine1': (4, 0, 0), 'Neck': tw([(4.35, (10., 0., 0.)), (4.85, (0., 0., 0.))]), 'Head': tw([(4.35, (18., 0., 0.)), (4.55, (17., 0., 0.)), (4.92, (-3., 4., 0.)), (5.3, (-2., 4., 0.))])})
    emote(m, (4.35, dict(SHOCK, JawOpen=.1)), (4.7, NERV), (5.05, dict(SHOCK, JawOpen=.25)), (5.3, dict(FEAR, JawOpen=.2))); speak(m, 'look'); n = note(.05); move(n, LOW); ik(m, 'L', side(LOW, -1, NW / 2 - .010, y=.012), (.7, .3, -1)); ik(m, 'R', side(LOW, 1, NW / 2 - .010, y=.012), (-.7, .3, -1)); m.grip('L', PINCH); m.grip('R', PINCH); lunch()[1].matrix_world = Matrix.Translation(PL0); hall(); crowd(seats(), (0, 1.5), 'cbgdafhl'); look(m, (0, mid(LOW)), (4.72, GZ))
    cam([(4.35, (.16, -1.12, 1.30), (0, -.12, 1.15), 31), (5.3, (.10, -.88, 1.27), (0, -.12, 1.19), 34)], shake=.006, rot=2)


def s05():
    c = cook_(*COOK, adjust={'Spine1': (15, 0, 0), 'Neck': (2, 0, 0), 'Head': tw([(5.3, (-2., 0., 0.)), (6.65, (-4., 0., 4.))])}, step=1); emote(c, (T0, STERN), (6.0, dict(STERN, EyeSquint=.9)), (T1, dict(STERN, EyeSquint=1.0)))
    for s, sx in (('R', 1), ('L', -1)): ik(c, s, lambda f, sx=sx: (V((COOK[0] + sx * .27, -3.885, .965)), V((-sx * .12, .95, -.22)), V((0, -.2, -1)), 1), (sx, -.3, -.2)); c.grip(s, {0: (14, 6, 6), 1: (18, 22, 12), 2: (20, 24, 14), 3: (22, 24, 14), 4: (24, 26, 14)})
    hall(); look(c, V((0, -.5, 1.30))); c.P['auto'] = False
    cam([(5.3, (.0, -1.55, 1.62), (-.33, -4.10, 1.50), 40), (6.65, (-.10, -2.15, 1.66), (-.345, -4.08, 1.55), 45)], shake=.005, rot=0)


def s06():
    c = cook_(.05, -3.0, 180, 'm_walk_neutral', folder='xy', loop=True, offset=8, step=1, adjust={'Spine1': (3, 0, 0), 'Head': (4, 0, 0)}); anchor(c, .02, -2.95); drape(c, 180); emote(c, (T0, STERN)); c.grip('R', RELAX); c.grip('L', RELAX); m = seated(adjust={'Head': (-6, 0, 0)}); hall(); crowd(seats(), (0, -1.3), 'gdeb', skip=lambda x, y: y > .1 or abs(x) > 2); lunch()[1].matrix_world = Matrix.Translation(PL0); look(c, eyes(m)); look(m, eyes(c)); m.grip('L', RELAX); m.grip('R', RELAX)
    cam([(6.65, (.34, .58, 1.42), (.02, -1.9, 1.30), 27), (7.75, (.30, .52, 1.36), (.02, -1.9, 1.36), 27)], shake=.007, rot=-1)


CK2 = (0, -1.66, 180)


def s07():
    c = cook_(*CK2, step=1, adjust={'Spine': tw([(7.75, (6., 0., 0.)), (8.25, (14., 0., 0.)), (8.85, (15., 0., 0.))]), 'Neck': (6, 0, 0), 'Head': tw([(7.75, (2., 0., 0.)), (8.2, (4., 0., 7.)), (8.85, (4., 0., 9.))])}); emote(c, (T0, STERN), (8.2, dict(STERN, BrowOuterUpRight=1.6, EyeSquint=.3)), (T1, STERN)); speak(c, 'hungry', 1.0, .30); c.grip('R', RELAX); c.grip('L', RELAX); hall(); look(c, V((.0, -.12, 1.2))); c.blink(8.7 * FPS)
    cam([(7.75, (.16, -.52, 1.06), (.0, -1.50, 1.50), 28), (8.85, (.10, -.66, 1.10), (.0, -1.46, 1.53), 32)], shake=.005, rot=-3)


def s08():
    m = seated(adjust={'Spine1': tw([(8.85, (0., 0., 0.)), (9.4, (-6., 0., 0.))]), 'Neck': (-6, 0, 0), 'Head': tw([(8.85, (-8., 0., 0.)), (9.05, (-7., 7., 0.)), (9.3, (-7., -6., 0.)), (9.55, (-8., 2., 3.)), (10, (-6., 0., 4.))])}); c = cook_(*CK2, step=2, adjust={'Spine': (14, 0, 0), 'Neck': (6, 0, 0)}); emote(m, (T0, NERV), (9.6, dict(NERV, MouthSmile=1.6, EyeWide=1.0)), (T1, dict(NERV, MouthSmile=2.0, MouthPress=.6))); speak(m, 'notreally'); m.blink(9.2 * FPS)
    LAP = lambda f: page((.02, -.20, .66), (0, -1, .1), (0, .1, 1)); n = note(.05); move(n, LAP); ik(m, 'R', lambda f: (V((-.09, -.20, .74)), V((.55, -.8, -.25)), V((-.1, -.1, -1)), 1), (-.8, .5, -.5)); ik(m, 'L', lambda f: (V((.11, -.20, .74)), V((-.55, -.8, -.25)), V((.1, -.1, -1)), 1), (.8, .5, -.5)); m.grip('R', RELAX); m.grip('L', RELAX); lunch()[1].matrix_world = Matrix.Translation(PL0); hall(); crowd(seats(), (0, 1.5), 'cbgdafhl'); look(m, eyes(c)); look(c, eyes(m))
    cam([(8.85, (.44, -1.62, 1.58), (.03, -.12, 1.17), 30), (10.0, (.38, -1.42, 1.52), (.02, -.12, 1.20), 32)], shake=.006, rot=2)


def eater(a, t0, t1, face=None, stopat=1.0, load='spag', dz=0.0):
    """Lift a loaded fork from the plate to the mouth."""
    fr = a.root.matrix_world.copy(); r3 = fr.to_3x3(); ik(a, 'L', lambda f: (fr @ V((.27, -.33, TOP + .035)), r3 @ V((-.35, -.93, -.06)), r3 @ V((0, 0, -1)), 1), r3 @ V((.8, .3, -.5)))
    sc.frame_set(round(t1 * FPS)); mo = mouth(a); fr = a.root.matrix_world; lo = fr @ V((.03, -.46, TOP + .07)); tip = lambda f: lo.lerp(mo + fr.to_3x3() @ V((0, -.022, dz)), ease(f / FPS, t0, t1) * stopat) + V((0, 0, .03 * math.sin(math.pi * ease(f / FPS, t0, t1))))
    D = lambda f: tuple(V((.35, .55, -.55)).lerp(V((.42, .90, .05)), ease(f / FPS, t0, t1 - .05))); return forkarm(a, tip, D, load=load)


def s09():
    y0 = 2.75; hall(); K = crowd(seats(), (0, 2.75), 'acd', skip=lambda x, y: y != y0 or x < -1 or x > 1); [bpy.data.objects.remove(o) for o in []]
    crowd(seats(), (0, 5.4), 'gbekl', skip=lambda x, y: y < 3.5)
    for i, (k, t) in enumerate((('a', 10.05), ('c', 10.3), ('d', 10.2))): eater(K[k], t, t + .85, load='spag' if i % 2 == 0 else 'mash'); emote(K[k], (T0, dict(MouthSmile=.8)), (t + .45, dict(MouthSmile=.6)), (t + .85, dict(JawOpen=.62, BrowOuterUp=.5))); K[k].grip('L', RELAX)
    cam([(10.0, (-1.05, .95, 1.46), (-.55, 2.7, 1.12), 26), (11.2, (.75, .95, 1.40), (.45, 2.7, 1.13), 26)], shake=.006, rot=-1)


def s10():
    hall(); K = crowd(seats(), (0, 2.75), 'fgc', skip=lambda x, y: y != 2.75 or x < -1 or x > 1); crowd(seats(), (0, 5.4), 'abek', skip=lambda x, y: y < 3.5); a = K['f']; eater(a, 11.0, 12.05, stopat=.96); emote(a, (T0, dict(MouthSmile=.8, BrowOuterUp=.4)), (11.75, dict(JawOpen=.3)), (12.05, dict(JawOpen=.85, MouthUpperUp=.4, BrowOuterUp=.7))); a.grip('L', RELAX); a.P['auto'] = False; r_ = a.root.location
    h = head(a); cam([(11.2, h + V((.36, -.74, .03)), h + V((-.02, 0, -.075)), 33), (12.25, h + V((.27, -.58, .02)), h + V((-.02, 0, -.055)), 36)], shake=.005, rot=3)


def thrown_tray(t):
    """Tray matrix: on the table, heaved up and over, then flying."""
    k = ease(t, 12.42, 12.86); p = V((0, -.47, TOP + .012)).lerp(V((0, -.53, 1.33)), k); a = 78 * ease(t, 12.55, 12.92)
    if t > 12.92: q = t - 12.92; p = V((0, -.53, 1.33)) + V((.25, -1.3, 2.9)) * q + V((0, 0, -4.9)) * q * q; a = 78 + 420 * q
    return Matrix.Translation(p) @ Matrix.Rotation(R(a), 4, 'X') @ Matrix.Rotation(math.pi, 4, 'Z')


def s11():
    m = milo(0, .05, 0, step=1, adjust={'Spine': tw([(12.25, (24., 0., 0.)), (12.5, (30., 0., 0.)), (12.9, (-6., 0., 0.)), (13.65, (-8., 0., 0.))]), 'Neck': tw([(12.25, (-8., 0., 0.)), (12.9, (0., 0., 0.))]), 'Head': tw([(12.25, (-6., 0., 0.)), (12.8, (-6., 0., 0.)), (13.2, (-14., 0., 0.)), (13.65, (-16., 0., 0.))])}); up = tw([(12.25, -.24), (12.5, -.20), (12.85, 0.), (13.65, 0.)]); rise(m, lambda f: (0, 0, up(f)))
    e = empty('mytray'); tray(e, (.055, .17, .33), k=0); W = lambda f: thrown_tray(f / FPS); move(e, W); emote(m, (T0, dict(TENSE, MouthPress=1.2)), (12.6, dict(ANGRY, MouthPress=1.0)), (12.95, dict(SCREAM, JawOpen=.4)), (13.3, SCREAM)); speak(m, 'tray', .5); m.P['auto'] = False; m.P['open'] = lambda t, g=tw([(12.98, 0.), (13.2, 1.4), (13.7, 1.45)]): g(t * FPS)
    for s, sx, h in (('R', 1, -1), ('L', -1, 1)):               # tray is turned half a circle: its +x is Milo's right
        g = side(W, sx, .200, y=.03); up_ = V((h * .36, -.16, 1.98)); inv = lambda f: ease(f / FPS, 12.90, 13.16)
        def tg(f, g=g, up_=up_, h=h): p, fd, n, _ = g(f if f / FPS < 12.92 else 12.92 * FPS); k = inv(f); return p.lerp(up_, k), V(fd).lerp(V((h * .15, -.1, 1)), k), V(n).lerp(V((-h * .3, -1, .1)), k), 1
        ik(m, s, tg, (h, .25, -.5)); m.grip(s, TRAYG)
        for f in range(F0 - 2, F1 + 3): m.grip(s, {i: tuple(a + (b - a) * inv(f) for a, b in zip(TRAYG[i], (SPREAD[i] if isinstance(SPREAD[i], tuple) else (SPREAD[i],) * 3))) for i in range(5)}, f)
    rnd = random.Random(4); base = V((0, -.62, 1.42)); rest = {'spag': (.055, -.45, TOP + .03), 'apple': (-.14, -.42, TOP + .04), 'cup': (-.145, -.555, TOP + .06), 'ball': (.05, -.46, TOP + .07), 'sauce': (.05, -.45, TOP + .05), 'mine': (.055, -.45, TOP + .008)}
    for i, (k, v) in enumerate((('mine', (.55, -1.0, 3.2)), ('spag', (.70, -1.2, 3.3)), ('apple', (-.75, -.9, 3.5)), ('cup', (.85, -1.1, 2.7)), ('ball', (.10, -1.5, 3.7)), ('sauce', (.0, -1.4, 2.7)), ('ball', (.55, -1.0, 2.6)), ('sauce', (.3, -.8, 3.3)))):
        o = food(k); r0 = V(rest[k]) - V((0, -.47, TOP + .012)); r0 = Matrix.Rotation(math.pi, 4, 'Z') @ r0; tl = 12.80 + .015 * i; P1 = W(tl * FPS) @ r0; sp = tuple(rnd.uniform(-9, 9) for _ in range(3))
        for f in range(F0 - 2, F1 + 3):
            t = f / FPS; ro = Matrix.Rotation(R(78 * ease(t, 12.55, 12.92)), 4, 'X')
            if t <= tl: M = W(f) @ Matrix.Translation(r0)
            else: q = t - tl; M = Matrix.Translation(P1 + V(v) * q + V((0, 0, -4.9)) * q * q) @ Euler([s * q for s in sp]).to_matrix().to_4x4() @ W(tl * FPS).to_3x3().to_4x4()
            set_key(o, f, M)
            if k in ('spag', 'ball', 'sauce'): o.scale = (.02 + .98 * ease(t, tl - .02, tl + .16),) * 3; o.keyframe_insert('scale', frame=f)      # loose pieces burst out of the plate
    hall(); crowd(seats(), (0, 1.5), 'cbgdafhl', gaze=(0, 0, 1.4), mood=dict(SHOCK, JawOpen=.3)); look(m, (0, V((0, -3.2, 1.35))), (12.95, V((0, -3.2, 2.0))))
    cam([(12.25, (-.55, -2.05, 1.06), (0, -.10, 1.20), 27), (12.75, (-.45, -1.95, 1.04), (0, -.15, 1.32), 26), (13.65, (-.24, -1.42, 1.18), (0, -.05, 1.60), 28)], shake=.014, rot=-4)


def upright(m, t, amp=.03):
    """Both fists pumping above the head."""
    z = m.root.location.z
    for s, h in (('R', -1), ('L', 1)):
        b = V((m.root.location.x, m.root.location.y, z)); ik(m, s, lambda f, h=h: (b + V((h * (.36 + .02 * math.sin(f * .8 + h)), -.10, 1.90 + amp * math.sin(f * 1.1 + h * .6))), V((h * .12, -.08, 1)), V((-h * .35, -1, .1)), 1), (h, -.15, -.4)); m.grip(s, FIST if h > 0 else SPREAD)


def s12():
    m = milo(0, .03, 0, step=1, z=.463, adjust={'Spine1': tw([(13.65, (4., 0., 0.)), (13.9, (-10., 0., 0.)), (14.75, (-6., 0., 0.))]), 'Neck': (-4, 0, 0), 'Head': tw([(13.65, (0., 0., 0.)), (13.85, (-4., 0., 0.)), (14.15, (2., 7., 0.)), (14.75, (0., -5., 0.))])}); emote(m, (T0, SCREAM), (T1, SCREAM)); speak(m, 'fight', 1.25, .85); m.P['auto'] = False; m.P['open'] = lambda f, g=tw([(13.6, 1.35), (13.75, .9), (13.95, 1.6), (14.1, 1.2), (14.3, 1.7), (14.75, 1.3)]): g(f * FPS); upright(m, 0)
    hall(); K = crowd(aisles(), (0, .8), 'cgdab', clips=RIOT, mood=GLEE, skip=lambda x, y: abs(x) < .55 and y < 1.5); storm(44, 3, (-1.5, 1.5, -.6, 2.2), lane=((-.32, -1.65), (-.22, -1.2), (-.12, -.8), (-.05, -.4), (0, -.05))); look(m, V((0, -3.2, 1.7)))
    for i, (k, a, b, t) in enumerate((('spag', (.8, .9, 1.4), (-.75, -1.0, 1.75), 13.55), ('peas', (-.9, .5, 1.3), (.55, -.9, 2.1), 13.8), ('ball', (.9, -.2, 1.2), (-.5, .6, 2.4), 13.95), ('roll', (-1.0, .8, 1.5), (.65, -.6, 1.6), 14.15), ('mash', (.9, 1.2, 1.6), (-.7, .4, 2.5), 13.5), ('apple', (-1.1, .9, 1.7), (.6, .5, 2.6), 13.65), ('peas', (.9, .7, 1.6), (-.6, .3, 2.3), 13.9), ('spag', (-1.0, .7, 1.8), (.7, .4, 2.4), 14.0), ('carton', (.9, 1.0, 1.8), (-.6, .5, 2.5), 14.2))): toss(k, a, b, t, .75, spin=(7, -5, 4))
    cam([(13.65, (-.34, -1.75, 1.10), (0, -.02, 2.02), 29), (14.0, (-.24, -1.36, 1.30), (0, -.04, 2.08), 31), (14.75, (-.12, -1.16, 1.40), (0, -.04, 2.09), 33)], shake=.018, rot=-5)


def s13():
    m = milo(0, .03, 0, step=1, z=.463, adjust={'Head': (-8, 10, 0)}); emote(m, (T0, GLEE)); upright(m, 0, .05); hall(); crowd(aisles(5), (0, .8), 'bcgdaleh', clips=RIOT, mood=GLEE, skip=lambda x, y: abs(x) < .5 and y < .7); storm(150, 11, (-2.2, 2.4, -2.0, 3.0), avoid=((1.9, -2.9, 2.1), .9)); mess(26, 4, (-3, 4, -2.9, -1.6)); look(m, V((1.5, -3, 1.8)))
    cam([(14.75, (2.3, -3.0, 2.25), (-.25, 1.2, 1.05), 21), (15.95, (1.5, -2.95, 2.0), (-.15, 1.2, 1.15), 22)], shake=.012, rot=3)


def s14():
    hall(); K = crowd(aisles(5), (0, .8), 'bcd', clips=RIOT, mood=GLEE, skip=lambda x, y: y > 2.2 or abs(x) > 2.4 or abs(x - .3) < .45); a = put(jake('victim1'), .3, .62, 0, 'm_idle_neutral_01', step=1, adjust={'Head': tw([(15.95, (0., 10., 0.)), (16.26, (0., 4., 0.)), (16.36, (-15., -12., 8.)), (16.62, (4., -2., 0.)), (16.95, (6., 0., 0.))]), 'Spine2': tw([(16.27, (0., 0., 0.)), (16.38, (-8., -5., 0.)), (16.7, (0., 0., 0.))])}); emote(a, (T0, GLEE), (16.25, GLEE), (16.36, dict(EyeSquint=2, CheekSquint=1.6, MouthPress=1.0, BrowDown=1.4, NoseSneer=1)), (16.62, dict(EyeSquint=1.5, MouthPress=.6, BrowDown=1)), (16.8, dict(JawOpen=.35, EyeWide=1.2, BrowInnerUp=1.4)))
    perform.perf(a).update(auto=False, shut=lambda t: perform.smooth((t - 16.24) / .06) * (1 - perform.smooth((t - 16.68) / .10))); h = mouth(a, 16.29 * FPS); S_ = stain(a, [(-.036, h.z + .052, 'mash', .046), (.030, h.z + .026, 'mash', .024), (-.030, h.z + .125, 'mash', .034), (.046, h.z + .10, 'pea', .010), (.010, h.z + .085, 'pea', .008)], 'Bip01 Head', 16.29)
    for e in S_:
        s0 = e.scale.copy()
        for f in range(F0 - 1, F1 + 2): e.scale = s0 * max(.0001, ease(f / FPS, 16.24, 16.31)); e.keyframe_insert('scale', frame=f)
    toss('mash', (.75, -1.7, 1.35), h + V((-.01, -.05, .07)), 15.98, .29, stop=(16.29, 0)); toss('peas', (.55, -1.5, 1.2), h + V((.03, -.05, .03)), 16.03, .26, stop=(16.29, 0)); toss('peas', h + V((0, -.06, .05)), h + V((.45, -.7, -.5)), 16.29, .5); toss('mash', h + V((0, -.06, .05)), h + V((-.45, -.6, -.4)), 16.29, .5); storm(36, 23, (-.9, 1.6, .5, 2.4), avoid=((.3, .1, 1.55), .5)); look(a, V((.4, -1.6, 1.6))); a.grip('L', RELAX); a.grip('R', RELAX)
    cam([(15.95, (.52, -.62, 1.60), (.30, .55, 1.56), 31), (16.28, (.48, -.50, 1.60), (.30, .55, 1.58), 33), (16.95, (.44, -.42, 1.60), (.30, .55, 1.58), 34)], shake=.012, rot=3)


def swing(h, t0):
    for k, e in enumerate(h):
        s = -1 if k == 0 else 1; an = tw([(t0 - .04, 0.), (t0 + .16, 98.), (t0 + .40, 86.), (t0 + .7, 90.)])
        for f in range(F0 - 2, F1 + 3): e.rotation_euler = (0, 0, R(s * an(f))); e.keyframe_insert('rotation_euler', frame=f)


def s15():
    hg = hall(); swing(hg, 17.02); b = boss(7.6, DOOR[1], -90, 'm_walk_fast_01', folder='xy', loop=True, step=1, offset=4, speed=1.15, adjust={'Spine1': (5, 0, 0), 'Head': (2, 0, 0)}); anchor(b, 7.35, DOOR[1]); emote(b, (T0, ANGRY)); b.grip('L', FIST); b.grip('R', FIST); storm(60, 31, (2.6, 5.4, -3.3, -1.2), avoid=((2.4, -2.6, 1.25), .8), dur=(.5, .9)); mess(10, 6, (4.0, 6.0, -3.2, -1.6)); look(b, V((3.2, -2.3, 1.5)))
    cam([(16.95, (1.95, -2.62, 1.15), (6.3, -2.27, 1.20), 25), (17.35, (2.15, -2.60, 1.18), (6.3, -2.27, 1.22), 26), (18.0, (3.05, -2.50, 1.30), (6.0, -2.25, 1.40), 28)], shake=.012, rot=-3)


HB = (4.55, -2.3, -90)


def s16():
    swing(hall(), 17.0); b = boss(*HB, 'm_idle_angry_01', step=1, adjust={'Head': tw([(18.0, (0., 14., 0.)), (18.35, (0., -12., 0.)), (18.52, (0., 0., 0.)), (18.60, (-8., 0., 0.)), (18.82, (24., 0., 0.)), (19.0, (22., 0., 0.))]), 'Spine2': tw([(18.55, (0., 0., 0.)), (18.63, (-7., 0., 0.)), (18.8, (0., 0., 0.))])}); emote(b, (T0, ANGRY), (18.55, dict(ANGRY, EyeWide=1)), (18.65, dict(EyeSquint=1.5, BrowDown=1.6, MouthPress=1)), (18.85, dict(SHOCK, BrowDown=1.4, JawOpen=.2))); b.grip('L', FIST); b.grip('R', FIST)
    S_ = stain(b, SUIT, at=18.6)
    for e in S_:
        s0 = e.scale.copy()
        for f in range(F0 - 1, F1 + 2): e.scale = s0 * max(.0001, ease(f / FPS, 18.56, 18.62)); e.keyframe_insert('scale', frame=f)
    h = V((HB[0] - .14, HB[1], 1.29)); toss('spag', (3.2, -3.0, 1.5), h, 18.28, .32, stop=(18.6, 0)); toss('mash', (3.1, -2.9, 1.4), h + V((0, .05, -.05)), 18.3, .30, stop=(18.6, 0)); toss('sauce', h, h + V((-.6, .4, -.5)), 18.6, .45); toss('peas', h, h + V((-.5, -.3, -.6)), 18.6, .45); storm(44, 37, (3.6, 6.2, -3.2, -1.4), avoid=((3.7, -2.4, 1.5), .7), dur=(.5, .9)); look(b, (0, V((3.2, -1.2, 1.4))), (18.3, V((3.2, -3.4, 1.4))), (18.52, V((3.2, -2.6, 1.5))), (18.72, h + V((-.05, 0, 0))))
    cam([(18.0, (3.12, -2.55, 1.46), (4.52, -2.3, 1.40), 29), (19.0, (3.34, -2.48, 1.50), (4.52, -2.3, 1.43), 31)], shake=.010, rot=2)


SUIT = [(.04, 1.30, 'sauce', .040), (-.05, 1.23, 'mash', .042), (.09, 1.19, 'pea', .013), (-.07, 1.37, 'mash', .016)]


def s17():
    swing(hall(), 16); b = boss(*HB, 'm_idle_angry_01', step=1, tone=(1.20, .60, .53), adjust={'Spine1': tw([(19.0, (-4., 0., 0.)), (19.12, (12., 0., 0.)), (19.5, (9., 0., 0.)), (19.75, (15., 0., 0.)), (20.4, (12., 0., 0.))]), 'Neck': (-4, 0, 0), 'Head': tw([(19.0, (4., 0., 0.)), (19.14, (-8., -6., 0.)), (19.46, (-6., 8., 0.)), (19.78, (-10., 0., 0.)), (20.05, (-8., 3., 0.)), (20.4, (-4., 0., 0.))])}); emote(b, (T0, YELL), (20.2, YELL), (20.4, dict(ANGRY, JawOpen=.1))); speak(b, 'who', 1.25, .80); b.P['auto'] = False; b.P['open'] = lambda t, g=tw([(19.02, .2), (19.14, .75), (19.42, .5), (19.52, .95), (19.72, .45), (19.84, 1.1), (20.10, .85), (20.26, .15)]): g(t * FPS); stain(b, SUIT)
    fr = frame_at(*HB); [ik(b, s, lambda f, h=h: (fr @ V((h * .34, -.27, 1.10 + .035 * math.sin(f * 2.1 + h) + .10 * ease(f / FPS, 19.72, 19.80))), fr.to_3x3() @ V((-h * .25, -.8, .55)), fr.to_3x3() @ V((-h * .9, .1, -.3)), 1), fr.to_3x3() @ V((h, .5, -.6))) for s, h in (('R', -1), ('L', 1))]; b.grip('L', FIST); b.grip('R', FIST); storm(5, 41, (4.9, 6.0, -3.6, -1.0), t0=18.2, t1=18.9, avoid=((3.9, -2.4, 1.5), .8), dur=(.5, .8)); look(b, V((3.0, -2.4, 1.5)))
    sc.frame_set(round(19.6 * FPS)); h = head(b); cam([(19.0, h + V((-1.05, -.12, -.12)), h + V((0, 0, -.12)), 30), (19.12, h + V((-.92, -.10, -.11)), h + V((0, 0, -.07)), 31), (20.4, h + V((-.70, -.07, -.09)), h + V((0, 0, -.045)), 31)], shake=.018, rot=-3)


MP, HP = (3.10, -2.95, 90), (3.90, -2.95, -90)


def s18():
    m = milo(1.9, -2.15, 70, step=1, adjust={'Neck': tw([(20.4, (0., 0., 0.)), (20.9, (0., -9., 0.))]), 'Head': tw([(20.4, (4., 6., 0.)), (20.62, (3., 4., 0.)), (20.95, (-2., -26., 0.)), (21.15, (-2., -28., 0.))])}); stain(m, MESSY); emote(m, (T0, GUILT), (20.72, NERV), (21.0, dict(AWE, BrowDown=.3))); speak(m, 'menu', .9); m.grip('L', RELAX); m.grip('R', RELAX); hall(); crowd(aisles(5), (0, .8), 'cgdab', clips={'m': ['m_idle_nervous_01', 'm_idle_neutral_01'], 'f': ['f_idle_nervous_01', 'f_idle_nervous_02']}, mood=GUILT, gaze=(4.5, -2.3, 1.5)); mess(12, 9, (.6, 3.5, -3, -1.6)); look(m, (0, V((4.5, -2.3, 1.62))), (20.68, V((3.45, -5.1, 1.7))))
    cam([(20.4, (2.92, -2.72, 1.58), (1.95, -2.18, 1.53), 31), (21.15, (2.78, -2.74, 1.60), (1.95, -2.18, 1.565), 35)], shake=.006, rot=2)


def s30():
    hall(); cam([(21.15, (3.10, -1.55, 1.62), (3.44, -5.14, 1.78), 22.5), (21.45, (3.18, -1.85, 1.62), (3.45, -5.14, 1.75), 23.5), (21.85, (3.34, -2.75, 1.60), (3.45, -5.14, 1.60), 25)], shake=.008, rot=-2)


def s19():
    m = milo(3.66, -3.08, 0, step=1); BD = lambda f: page((3.345 + .001 * math.sin(f * .3), -3.55, 1.455 + .03 * (1 - ease(f / FPS, 21.7, 22.1)) * -4), (.0, .12, 1), (-.02, 1, -.10)); n = note(.05); move(n, BD); ik(m, 'R', pinch(BD, h=NH, x=-.045, lean=24), (-.8, .1, -1)); m.grip('R', PINCH); m.grip('L', RELAX); hall(detail=False)
    cam([(21.85, (3.34, -3.10, 1.62), (3.44, -5.14, 1.33), 25), (23.4, (3.335, -3.12, 1.615), (3.40, -5.14, 1.31), 25.5)], shake=.004, rot=0)


def s20():
    c = cook_(*COOK, step=1, adjust={'Spine1': (4, 0, 0), 'Head': tw([(23.4, (4., 0., 0.)), (23.75, (0., 0., 4.)), (24.05, (12., 0., 4.)), (24.3, (0., 0., 3.)), (24.6, (1., 0., 3.))])}); emote(c, (T0, dict(KIND, MouthSmile=.2)), (24.0, KIND), (24.6, dict(KIND, MouthSmile=1.4))); c.blink(23.62 * FPS, 24.1 * FPS)
    ik(c, 'R', lambda f: (V((COOK[0] + .19, -4.03, 1.24 + .004 * math.sin(f * .3))), V((-.88, .0, .20)), V((.05, -1, .1)), 1), (1, -.1, -.7)); c.grip('R', PALM); c.grip('L', RELAX); hall(); look(c, V((.1, -2.0, 1.6)))
    cam([(23.4, (.02, -2.62, 1.62), (-.34, -4.15, 1.46), 33), (24.6, (-.06, -2.86, 1.62), (-.34, -4.15, 1.50), 36)], shake=.005, rot=-1)


def s21():
    m = milo(*MP, step=1, adjust={'Neck': tw([(24.6, (0., -14., 0.)), (25.1, (0., -2., 0.))]), 'Head': tw([(24.6, (2., -26., 0.)), (24.85, (2., -26., 0.)), (25.2, (4., 0., 0.)), (25.6, (6., 0., 0.))])}); stain(m, MESSY); emote(m, (T0, AWE), (24.9, dict(AWE, JawOpen=.1)), (25.3, dict(BrowDown=1.2, EyeSquint=.5, MouthPress=.8)), (25.6, dict(SMIRK, EyeSquint=.7))); speak(m, 'warn', .9); m.blink(24.95 * FPS); m.grip('L', RELAX); m.grip('R', RELAX); hall(); crowd(aisles(5), (0, .8), 'cgdab', clips={'m': ['m_idle_nervous_01', 'm_idle_neutral_01'], 'f': ['f_idle_nervous_01', 'f_idle_nervous_02']}, mood=GUILT); look(m, (0, V((2.0, -4.4, 1.6))), (24.98, V((4.6, -2.95, 1.62))))
    cam([(24.6, (4.12, -3.22, 1.58), (3.14, -2.95, 1.53), 31), (25.6, (3.96, -3.16, 1.60), (3.14, -2.95, 1.565), 35)], shake=.005, rot=-2)


def offer(f):
    """The plate Milo pushes under the headmaster's nose."""
    k = ease(f / FPS, 25.85, 26.75); return Matrix.Translation(V((3.36, -2.95, 1.13)).lerp(V((3.50, -2.95, 1.27)), k) + V((0, 0, .003 * math.sin(f * .25)))) @ Matrix.Rotation(R(90), 4, 'Z')


def give(m, plate_=True):
    p = empty('gp'); plate('spag', p, 3); move(p, offer); fr = frame_at(*MP).to_3x3()
    for s, sx, h in (('R', -1, -1), ('L', 1, 1)): ik(m, s, side(offer, sx, PR - .012, y=.035, z=-.050), fr @ V((h * .8, .3, -.8))); m.grip(s, PINCH)
    return p


def s22():
    m = milo(*MP, step=1, adjust={'Head': tw([(25.6, (4., 0., 0.)), (26.6, (-2., 0., 0.)), (27.4, (0., 0., 4.))])}); stain(m, MESSY); give(m); b = boss(*HP, 'm_idle_angry_02', step=1, tone=(1.15, .72, .64), adjust={'Head': tw([(25.6, (-4., 0., 0.)), (26.3, (0., 0., 0.)), (26.75, (14., 0., 0.)), (27.1, (8., 0., 0.)), (27.4, (0., 0., 0.))]), 'Spine1': tw([(26.4, (0., 0., 0.)), (26.9, (-7., 0., 0.))])}); stain(b, SUIT); b.grip('L', FIST); b.grip('R', FIST)
    emote(m, (T0, dict(SMIRK, EyeSquint=.5)), (T1, SMIRK)); speak(m, 'held', .8); emote(b, (T0, ANGRY), (26.6, ANGRY), (27.0, dict(SHOCK, JawOpen=.12)), (27.4, NERV)); hall(); crowd(aisles(5), (0, .8), 'cgd', clips={'m': ['m_idle_nervous_01'], 'f': ['f_idle_nervous_01']}, skip=lambda x, y: x > 1.6 or y < -.2, gaze=(3.5, -2.9, 1.4)); mess(10, 9, (2, 5.5, -4.4, -2)); look(m, eyes(b)); look(b, (0, eyes(m)), (26.55, mid(offer)), (27.15, eyes(m)))
    cam([(25.6, (3.68, -.92, 1.52), (3.55, -2.95, 1.36), 24), (27.4, (3.58, -1.02, 1.52), (3.55, -2.95, 1.42), 25)], shake=.006, rot=1)


def s23():
    m = milo(*MP, step=1, adjust={'Head': tw([(27.4, (0., 0., 4.)), (27.65, (-2., 0., 9.)), (28.0, (2., 0., 12.)), (28.3, (1., 0., 11.))])}); stain(m, MESSY); give(m); b = boss(*HP, 'm_idle_angry_02', step=2); emote(m, (T0, SMIRK), (27.75, dict(SMIRK, BrowOuterUp=1.4)), (28.3, dict(SMIRK, BrowOuterUp=1.6, MouthSmile=2.2))); speak(m, 'bite'); m.P['auto'] = False; hall(); crowd(aisles(5), (0, .8), 'cgd', clips={'m': ['m_idle_nervous_01'], 'f': ['f_idle_nervous_01']}, gaze=(3.5, -2.9, 1.4)); look(m, eyes(b)); look(b, eyes(m))
    cam([(27.4, (4.06, -2.58, 1.60), (3.20, -2.95, 1.44), 28), (28.3, (4.00, -2.60, 1.58), (3.18, -2.95, 1.47), 31)], shake=.005, rot=2)


def s24():
    b = boss(*HP, 'm_walk_neutral', folder='xy', step=1, offset=34, speed=-.62, tone='white', adjust={'Spine1': (-6, 0, 0), 'Head': tw([(28.3, (8., 0., 0.)), (28.6, (-2., 0., 0.)), (28.8, (-2., 10., 0.)), (29.0, (-2., -8., 0.))])}); anchor(b, 3.98, -2.95); stain(b, SUIT); emote(b, (T0, FEAR), (T1, FEAR)); fr = frame_at(*HP); q = fr.to_3x3()
    off = lambda f: V((b.arm.matrix_world @ b.arm.pose.bones['Bip01 Spine2'].head).to_tuple()); sc.frame_set(F0); X = {}
    for f in range(F0 - 4, F1 + 6): sc.frame_set(f); X[f] = off(f)
    for s, h in (('R', -1), ('L', 1)): ik(b, s, lambda f, h=h: (X[int(f)] + q @ V((h * .24, -.34, .02 + .012 * math.sin(f * 1.9))), q @ V((h * .12, -.18, 1)), q @ V((-h * .1, -1, -.15)), ease(f / FPS, 28.22, 28.55) * .999 + 1e-4), q @ V((h, .3, -.8))); b.grip(s, SPREAD)
    m = milo(*MP, step=1); give(m); sw = hall(); look(b, (0, mid(offer)), (28.62, V((3.1, -2.95, 1.6))), (28.85, V((3.4, -2.0, 1.5)))); look(m, eyes(b))
    cam([(28.3, (3.02, -2.62, 1.66), (4.0, -2.90, 1.44), 27), (29.1, (3.10, -2.60, 1.66), (4.25, -2.80, 1.48), 28)], shake=.008, rot=-2)


def s25():
    b = boss(4.45, -2.95, -90, 'm_idle_nervous_01', step=1, tone='white', adjust={'Spine1': tw([(29.1, (-3., 0., 0.)), (29.7, (10., 0., 0.)), (30.3, (18., 0., 0.))]), 'Head': tw([(29.1, (0., 0., 0.)), (29.5, (14., 0., 0.)), (30.2, (26., 0., 0.))])}); stain(b, SUIT); emote(b, (T0, FEAR), (29.6, dict(FEAR, JawOpen=.5))); d = slip('deed', art_deed(), .17, .22, .006)
    pts = [(29.1, (4.235, -2.90, 1.12)), (29.35, (4.17, -2.92, 1.06)), (29.6, (4.02, -2.78, .72)), (29.85, (4.06, -3.02, .36)), (30.05, (3.92, -2.90, .012)), (30.4, (3.90, -2.90, .012))]; pos = tw(pts); an = tw([(29.1, (80., 0.)), (29.35, (70., 10.)), (29.6, (25., -32.)), (29.85, (20., 30.)), (30.05, (0., 0.)), (30.4, (0., 0.))])
    P = {f: V(pos(f)) for f in range(F0 - 8, F1 + 9)}; S_ = {f: sum((P[max(F0 - 8, min(F1 + 8, f + k))] * w for k, w in ((-2, .1), (-1, .2), (0, .4), (1, .2), (2, .1))), V()) for f in P}
    up = page((0, 0, 0), (1, 0, 0), (0, 0, 1))
    move(d, lambda f: Matrix.Translation(S_[f]) @ Matrix.Rotation(R(an(f)[1]), 4, 'X') @ Matrix.Rotation(R(-an(f)[0]), 4, 'Y') @ up)
    fr = frame_at(4.45, -2.95, -90); q = fr.to_3x3(); hz = tw([(29.3, 1.05), (29.55, .95), (29.95, .70), (30.3, .66)]); ik(b, 'R', lambda f: (fr @ V((-.10, -.44, hz(f))), q @ V((.15, -.75, -.6)), q @ V((.3, -.3, -.9)), ease(f / FPS, 29.32, 29.6) * .999 + 1e-4), q @ V((-1, .4, -.4))); b.grip('R', SPREAD); b.grip('L', RELAX); hall(); mess(8, 12, (3.0, 5.4, -3.6, -2.2)); look(b, lambda f: S_[int(max(F0 - 8, min(F1 + 8, f)))])
    cam([(29.1, (3.02, -2.62, 1.30), (4.35, -2.93, 1.22), 27), (29.5, (3.02, -2.62, 1.22), (4.25, -2.92, .98), 27), (30.05, (3.18, -2.66, 1.02), (3.98, -2.90, .18), 29), (30.35, (3.42, -2.74, .84), (3.95, -2.90, .06), 31)], shake=.008, rot=3)


DEED = lambda f: page((3.56, -2.95, 1.20 + .003 * math.sin(f * .2)), (.60, 0, .80), (-.80, 0, .60))


def s26():
    m = milo(*MP, step=1, adjust={'Spine1': (-2, 0, 0), 'Neck': (-12, 0, 0), 'Head': (-8, 0, 0)}); d = slip('deed', art_deed(), .17, .22, .004); move(d, DEED); q = frame_at(*MP).to_3x3(); ik(m, 'L', side(DEED, -1, .085 - .008, y=-.045, z=-.050), q @ V((.7, .3, -1))); ik(m, 'R', side(DEED, 1, .085 - .008, y=-.045, z=-.050), q @ V((-.7, .3, -1))); m.grip('L', PINCH); m.grip('R', PINCH); b = boss(4.7, -2.95, -90, 'm_idle_nervous_01', tone='white'); emote(b, (T0, FEAR)); hall(); B = DEED(740); look(b, V((3.3, -2.95, 1.6)))
    cam([(30.35, B @ V((.008, .01, .285)), B @ V((0, .010, 0)), 21), (30.85, B @ V((.004, .030, .262)), B @ V((0, .030, 0)), 21.5), (31.15, B @ V((.002, .010, .255)), B @ V((0, .0, 0)), 21.5), (31.75, B @ V((.0, -.030, .235)), B @ V((0, -.042, 0)), 22)], shake=.003, rot=-2)


def s27():
    swing(hall(), 10); Y = DOOR[1]; W_ = dict(folder='xy', loop=True, step=1, speed=.92); b = boss(3.9, Y, 90, 'm_walk_neutral', tone='white', offset=8, adjust={'Spine1': (8, 0, 0), 'Neck': (8, 0, 0), 'Head': tw([(31.75, (10., -10., 0.)), (32.3, (12., 10., 0.)), (32.85, (14., 0., 0.))])}, **W_); anchor(b, 4.15, Y); stain(b, SUIT); emote(b, (T0, dict(SAD, MouthFrown=1.8))); c1 = put(police('cop1'), 3.8, Y - .5, 90, 'm_walk_neutral', offset=8, adjust={'Head': (0, 10, 0)}, **W_); anchor(c1, 4.02, Y - .50); c2 = put(police2('cop2'), 3.8, Y + .5, 90, 'm_walk_neutral', offset=8, adjust={'Head': (0, -8, 0)}, **W_); anchor(c2, 4.02, Y + .50)
    J = {}
    for f in range(F0 - 4, F1 + 6): sc.frame_set(f); J[f] = {k: (b.arm.matrix_world @ b.arm.pose.bones[k].head).copy() for k in ('Bip01 Pelvis', 'Bip01 L UpperArm', 'Bip01 R UpperArm')}
    q = frame_at(0, 0, 90).to_3x3()
    for s, h in (('R', -1), ('L', 1)): ik(b, s, lambda f, h=h: (J[int(f)]['Bip01 Pelvis'] + q @ V((h * .07, .19, .06)), q @ V((-h * .85, .1, -.4)), q @ V((0, -1, 0)), 1), q @ V((h, .8, -.2))); b.grip(s, RELAX)
    ik(c1, 'L', lambda f: (J[int(f)]['Bip01 R UpperArm'] + q @ V((-.12, -.06, -.17)), q @ V((.75, .45, .15)), q @ V((.5, .8, 0)), 1), q @ V((.3, .5, -1))); ik(c2, 'R', lambda f: (J[int(f)]['Bip01 L UpperArm'] + q @ V((.12, -.06, -.17)), q @ V((-.75, .45, .15)), q @ V((-.5, .8, 0)), 1), q @ V((-.3, .5, -1))); c1.grip('L', GRASP); c2.grip('R', GRASP)
    for c in (c1, c2): emote(c, (T0, dict(TENSE, EyeWide=0)))
    c1.grip('R', RELAX); c2.grip('L', RELAX); crowd([(x, y, 90 + (y + 2) * -12) for x, y in ((3.0, -1.55), (2.5, -2.9), (1.9, -1.9), (2.35, -.95 - 1.0), (1.2, -2.6), (1.0, -1.7), (3.1, -3.35))], (3, -2), 'gdcab', clips=RIOT, mood=GLEE, step=2); mess(9, 5, (3.5, 6, -3, -1.5)); look(b, V((7.5, Y, .9))); look(c1, V((9, Y, 1.6))); look(c2, V((9, Y, 1.6)))
    cam([(31.75, (6.95, Y - .22, 1.52), (4.2, Y, 1.30), 26), (32.85, (7.25, Y - .10, 1.50), (4.8, Y, 1.32), 26)], shake=.007, rot=1)


MM = (2.2, -2.25, 90)


def mop(tip, top):
    """Mop whose head rests at tip(frame) and whose handle passes through top(frame)."""
    e = empty('mop'); tube('stick', [[((0, 0, .06), 1), ((0, 0, .7), 1), ((0, 0, 1.36), 1)]], .0125, mat('stick', (.55, .33, .13), .45, coat=.3), e); lathe('ferr', [(.012, .02), (.030, .02), (.034, .05), (.022, .10), (.013, .11)], mat('ferr', (.70, .06, .04), .4, coat=.3), e); rnd = random.Random(3)
    tube('str', [[((math.cos(a) * .022, math.sin(a) * .022, .035), 1), ((math.cos(a) * .075 * k, math.sin(a) * .075 * k, .035), 1), ((math.cos(a) * .125 * k, math.sin(a) * .125 * k, .008 - .0), 1.1)] for i in range(64) for a, k in ((i * .39, rnd.uniform(.75, 1.15)),)], .0065, mat('strand', (.66, .64, .58), .95, bump=.8, bump_scale=300), e)
    def M(f): a, b = V(tip(f)), V(top(f)); z = (b - a).normalized(); x = V((0, 1, 0)).cross(z).normalized(); m = Matrix((x, z.cross(x), z)).transposed().to_4x4(); m.translation = a; return m
    move(e, M); return M


def rod_hand(M, d, sx, z=-1):
    """Fist around the mop handle, d metres up from the floor; palm faces +/- the handle's side."""
    def g(f): m = M(f); r3 = m.to_3x3(); ax = r3.col[2]; F = V((.92, 0, .0)); F = (F - ax * F.dot(ax)).normalized(); N = (F.cross(ax) * sx).normalized(); return m @ V((0, 0, d)) - F * .088 - N * .030, F, N, 1
    return g


def helper_bg(thumb=True):
    c = cook_(.35, -2.95, 90, 'm_idle_neutral_02', step=1, adjust={'Head': (0, 6, 0)}); emote(c, (T0, HAPPY)); fr = frame_at(.35, -2.95, 90); q = fr.to_3x3()
    if thumb: ik(c, 'L', lambda f: (fr @ V((.20, -.36, 1.30 + .012 * math.sin(f * .45))), q @ V((-.45, -.85, .12)), q @ V((-.85, .45, 0)), 1), q @ V((.7, .4, -.8))); c.grip('L', THUMB)
    c.grip('R', RELAX); look(c, V((2.4, -2.4, 1.6))); return c


def s28():
    m = milo(*MM, step=1, adjust={'Spine': tw([(32.85, (14., -8., 0.)), (33.25, (16., 9., 0.)), (33.65, (14., -8., 0.)), (34.05, (15., 8., 0.)), (34.5, (12., -4., 0.))]), 'Neck': (6, 0, 0), 'Head': tw([(32.85, (14., 4., 0.)), (33.3, (-4., 0., 0.)), (33.55, (2., 0., 6.)), (34.0, (16., 0., 0.)), (34.5, (4., 0., 0.))])}); stain(m, MESSY); fr = frame_at(*MM); sw = tw([(32.85, -.26), (33.25, .26), (33.65, -.26), (34.05, .24), (34.5, -.1)]); M = mop(lambda f: fr @ V((-.02 + sw(f), -.80, .012)), lambda f: fr @ V((.02 + sw(f) * .15, -.33, 1.30))); q = fr.to_3x3()
    ik(m, 'L', rod_hand(M, 1.28, 1), q @ V((1, .1, -.4))); ik(m, 'R', rod_hand(M, 1.09, -1), q @ V((-1, .2, -.3))); m.grip('L', ROD); m.grip('R', ROD); emote(m, (T0, dict(MouthPress=.8, MouthFrown=.8, BrowInnerUp=.8)), (33.3, dict(SAD, EyeSquint=.2)), (33.9, dict(MouthPress=1.1, MouthShrugLower=1, BrowInnerUp=1.2)), (34.5, dict(MouthPress=.8, BrowInnerUp=.6))); speak(m, 'andme'); speak(m, 'week'); hall(); mess(22, 15, (1.4, 4.6, -3.3, -1.3)); C_ = V((4.2, -2.5, 1.45)); look(m, (0, mid(M)), (33.12, C_), (33.85, mid(M)), (34.25, C_))
    cam([(32.85, (4.75, -2.80, 1.10), (2.55, -2.27, .84), 24), (34.5, (4.55, -2.74, 1.20), (2.50, -2.26, .93), 24.5)], shake=.006, rot=-1)


def s29():
    m = milo(MM[0], MM[1], 78, step=1, adjust={'Spine1': (7, 0, 0), 'Neck': (2, 0, 0), 'Head': tw([(34.5, (4., 0., 0.)), (34.75, (-2., 0., 0.)), (35.0, (3., 0., -7.)), (35.4, (-1., 0., -9.)), (35.95, (0., 0., -8.))])}); stain(m, MESSY); fr = frame_at(MM[0], MM[1], 78); q = fr.to_3x3(); M = mop(lambda f: fr @ V((.30, -.44, .012)), lambda f: fr @ V((.21, -.33, 1.26)))
    ik(m, 'L', rod_hand(M, 1.24, 1), q @ V((1, .0, -.25))); ik(m, 'R', lambda f: (fr @ V((-.215, -.015, 1.035)), q @ V((.42, -.80, -.42)), q @ V((.85, .30, -.25)), 1), q @ V((-1, .55, .0))); m.grip('L', ROD); m.grip('R', PALM); emote(m, (T0, dict(MouthPress=.6, BrowInnerUp=.6)), (34.85, dict(BrowOuterUp=1.5, EyeWide=.4)), (35.45, dict(BrowOuterUp=1.7, BrowInnerUp=.6, MouthSmile=1.6)), (35.8, dict(SMIRK, BrowOuterUp=1.4, MouthSmile=2.6))); speak(m, 'would'); m.blink(35.6 * FPS); hall(); mess(18, 15, (1.0, 4.6, -3.3, -1.3)); helper_bg(); C_ = lambda f: sc.camera.matrix_world.translation if sc.camera else V((3.6, -2.4, 1.6)); look(m, V((3.55, -2.42, 1.60)))
    cam([(34.5, (3.90, -2.40, 1.52), (2.28, -2.36, 1.38), 28), (35.95, (3.48, -2.36, 1.58), (2.27, -2.34, 1.46), 28)], shake=.005, rot=1)


t_ = time.time(); globals()[A.shot]()
for a_ in CASTED: perform.finish(a_, F0, F1, FPS, LOUD); getattr(a_, '_gave', None) and print('GAVE', A.shot, a_.name, 'hand turned', round(a_._gave[0]), 'deg at', a_._gave[1], flush=True)
if A.check: [perform.audit(a_, F0, F1, FPS) for a_ in CASTED]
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
