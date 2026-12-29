"""The photo in the wallet. usage: film.py SHOT OUTDIR [--still t,t] [--res 540] [--spp 14] [--threads 4]"""
import numpy as np
import sys, os, json, time, random, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'exam'), os.path.join(HERE, '..')]
from places import *; from cast import *; import wallet as W_
import perform
from mathutils import noise, Quaternion, Euler
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('out'); ap.add_argument('--still'); ap.add_argument('--res', type=int, default=540); ap.add_argument('--spp', type=int, default=8); ap.add_argument('--threads', type=int, default=4); ap.add_argument('--part', default='0/1'); ap.add_argument('--frames', help='render only these frame numbers'); ap.add_argument('--dof', action='store_true'); ap.add_argument('--cam', help='x,y,z,tx,ty,tz,lens override for close-up checks'); ap.add_argument('--every', type=int, default=1); ap.add_argument('--check', action='store_true')
A = ap.parse_args(); FPS = 24
WORDS = json.load(open(f'{HERE}/words.json')); LOUD = json.load(open(f'{HERE}/loud.json')); CUE = json.load(open(f'{HERE}/cues.json'))
SHOTS = dict(s01=(0, 1.88), s02=(1.88, 3.25), s03=(3.25, 4.17), s04=(4.17, 6.0), s05=(6.0, 7.05), s06=(7.05, 8.35), s07=(8.35, 11.15), s09=(11.15, 11.85), s10=(11.85, 13.25), s11=(13.25, 14.35), s12=(14.35, 15.65), s13=(15.65, 17.55), s14=(17.55, 18.02), s15=(18.02, 19.05),
             s16=(19.05, 20.6), s17=(20.6, 22.65), s18=(22.65, 24.4), s19=(24.4, 26.6), s20=(26.6, 28.65), s21=(28.65, 29.6), s22=(29.6, 30.7), s23=(30.7, 32.1), s24=(32.1, 34.0), s25=(34.0, 35.6))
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
PH, PW = W_.PHH, W_.PHW
CONF = dict(BrowDown=.9, BrowOuterUpLeft=1.0, EyeSquint=.5, MouthPress=.5, MouthFrown=.4); SUSP = dict(BrowDown=1.3, EyeSquint=.9, MouthPress=.4); NERV = dict(BrowInnerUp=1.4, EyeWide=.7, MouthStretch=.3); TEARS = dict(BrowInnerUp=1.45, MouthFrown=.42, CheekSquint=.7, EyeSquint=.35, MouthShrugLower=.25); JOYT = dict(MouthSmile=3.2, MouthUpperUp=.35, CheekSquint=1.4, JawOpen=.1, EyeSquint=.3, BrowInnerUp=.6, BrowOuterUp=.35)
HAPPY = dict(MouthSmile=3.7, MouthUpperUp=.35, CheekSquint=1.6, JawOpen=.14, EyeSquint=.3, BrowOuterUp=.6, BrowInnerUp=.75)
POINT = {0: (45, 25, 25), 1: (4, 6, 4), 2: (62, 72, 50), 3: (66, 74, 50), 4: (68, 74, 50)}; RELAX = {0: (12, 10, 10), 1: (14, 18, 12), 2: (18, 22, 14), 3: (22, 24, 16), 4: (24, 26, 18)}; MUG = {0: (48, 18, 22), 1: (34, 46, 30), 2: (36, 48, 32), 3: (38, 50, 32), 4: (40, 50, 34)}; GRASP = {0: (50, 10, 18), 1: (30, 34, 20), 2: (32, 36, 22), 3: (34, 38, 22), 4: (36, 40, 24)}


def frame_at(x, y, yaw): return Matrix.Translation((x, y, 0)) @ Matrix.Rotation(R(yaw), 4, 'Z')
def loc(FR, f, *a): p, u, n = f(*a) if callable(f) else (f,) + a; return FR @ page(p, u, n)


def pinch(M, h=PH, out=.066, x=0.0, lean=0.0, w=None, away=None):
    """Hold a small card from below: hand behind it, thumb on the visible face. lean tilts the fingers sideways in the card's plane."""
    def g(f):
        m = M(f); r3 = m.to_3x3().normalized(); d = V((math.sin(R(lean)), math.cos(R(lean)), 0)); p = V((x, -h / 2 + .012, -.040)) - d * (out + .012); return m @ p + (away(f) if away else V()), r3 @ d, r3 @ V((0, 0, 1)), w(f) if w else 1
    return g


def side(M, sx, hw, y=0.0, out=.070, w=None):
    """Hold something by its left (-1) or right (+1) edge, thumb on the visible face."""
    def g(f): m = M(f); r3 = m.to_3x3().normalized(); return m @ V((sx * (hw + out), y - .03, -.040)), r3 @ V((-sx, .22, 0)), r3 @ V((0, 0, 1)), w(f) if w else 1
    return g


def photo(back=True): return W_.card('photo', PW, PH, W_.art_front(), W_.art_back() if back else None, bend=.0012)
def milo(x, y, yaw, clip='m_idle_neutral_01', **k): return put(hero(), x, y, yaw, clip, **k)
def claire_(x, y, yaw, clip='f_idle_neutral_01', **k): return put(claire(), x, y, yaw, clip, **k)
def leo_(x, y, yaw, clip='m_idle_neutral_02', **k): return put(leo(), x, y, yaw, clip, **k)
def inside(*pts): return [FR0 @ V(p) for p in pts]
READ = lambda f: page((-.05 + .002 * math.sin(f * .21), -.36, 1.385 + .003 * math.sin(f * .17)), (0, -.66, .75), (.02, .75, .66))       # reading height, tilted to the eyes


def tears(a, k=1.0):
    """Wet streaks under both eyes, stuck to the head."""
    m = bpy.data.materials.get('tear') or mat('tear', (.95, .97, 1), .03, coat=1); nt = m.node_tree; out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); tr, gl, mx = (nt.nodes.new(f'ShaderNode{k_}') for k_ in ('BsdfTransparent', 'BsdfGlossy', 'AddShader'))
    gl.inputs['Roughness'].default_value = .12; gl.inputs['Color'].default_value = (.30, .31, .33, 1); nt.links.new(tr.outputs[0], mx.inputs[0]); nt.links.new(gl.outputs[0], mx.inputs[1]); nt.links.new(mx.outputs[0], out.inputs['Surface'])        # a wet film that only adds light
    sc.frame_set(F0); h = head(a); fr = a.root.matrix_world.to_3x3(); dg = bpy.context.evaluated_depsgraph_get(); fwd = (a.arm.matrix_world @ a.arm.pose.bones['Bip01 Head'].matrix).to_3x3()
    for s in (-1, 1):
        P = []
        for i in range(13):
            u = i / 12; hit, p, n, _, ob, _ = sc.ray_cast(dg, h + fr @ V((s * (.031 + .007 * u + .0012 * math.sin(u * 7)), -.25, -.021 - .036 * u)), fr @ V((0, 1, 0)), distance=.4)
            if hit: P.append(p + n * .0001)
        if len(P) < 5: continue
        cu = bpy.data.curves.new('tr', 'CURVE'); cu.dimensions = '3D'; cu.bevel_depth = .00085 * k; cu.bevel_resolution = 4; cu.use_fill_caps = True; sp = cu.splines.new('NURBS'); sp.points.add(len(P) - 1); sp.use_endpoint_u = True; sp.order_u = 4
        for i, q in enumerate(P): sp.points[i].co = (*q, 1); sp.points[i].radius = .45 + .55 * i / len(P)
        o = link(bpy.data.objects.new('tr', cu)); cu.materials.append(m); drop = ball('tr', .0016 * k, m, None, P[-1], (1, .6, 1.5))
        for q in (o, drop): q.visible_shadow = q.visible_diffuse = q.visible_glossy = False; a.attach(q)


# ---------------------------------------------------------------- the street
SP = (0, -1.75, -90); FR0 = frame_at(*SP)                                   # Milo looks along the street, shops on his right


def s01():
    y0 = SP[1]; m = milo(*SP, 'm_crouch_in', folder='xy', offset=48, step=1, adjust={'Spine': tw([(0, (34., 0., 0.)), (.60, (60., 0., 0.)), (.92, (58., 0., 0.)), (1.75, (8., 0., 0.))]), 'Neck': tw([(0, (14., 0., 0.)), (.9, (6., 0., 0.)), (1.8, (8., 0., 0.))]), 'Head': tw([(0, (18., 0., 0.)), (.9, (6., 0., 0.)), (1.8, (12., 0., 0.))])})
    emote(m, (0, CONF), (1.2, CONF), (1.8, dict(CONF, EyeWide=.6, EyeSquint=0))); speak(m, 'wallet'); m.blink(.9 * FPS)
    root, flap = W_.wallet(180); flap.location.z = .009; lie = FR0 @ page((-.24, -.60, .006), (.35, -1, 0), (0, 0, 1)); up = FR0 @ page((-.10, -.60, .76), (.1, -.70, .70), (0, .7, .7)); G = lambda f: blend(lie, up, ease(f / FPS, .78, 1.65)); move(root, G)
    r3 = FR0.to_3x3(); reach_ = lambda f: r3 @ V((-.06, .16, .26)) * (1 - ease(f / FPS, .10, .66))
    def H(f): M = G(f); q = M.to_3x3(); return M @ V((-.005, -.165, .058)) + reach_(f), (q @ V((.05, 1, -.42))).normalized(), (q @ V((0, -.42, -1))).normalized(), 1
    ik(m, 'R', H, r3 @ V((-.5, .4, .2))); m.grip('R', GRASP); street()
    look(m, (-1, mid(G)))
    cam([(0, FR0 @ V((.02, -1.20, .17)), FR0 @ V((-.22, -.60, .075)), 27), (.70, FR0 @ V((.06, -1.24, .20)), FR0 @ V((-.20, -.58, .14)), 25), (1.70, FR0 @ V((.20, -1.72, .62)), FR0 @ V((-.09, -.40, .84)), 32), (1.88, FR0 @ V((.19, -1.68, .64)), FR0 @ V((-.09, -.40, .85)), 33)], shake=.007, rot=-3)


def opened(f): return page((-.02, -.345, 1.33 + .003 * math.sin(f * .2)), (0, -.60, .80), (0, .80, .60))


def s02():
    m = milo(*SP, step=1, adjust={'Neck': (12, 0, 0), 'Head': (16, 0, 0)}); emote(m, (T0, CONF), (3.2, SHOCK)); a = tw([(1.88, 150.), (2.55, 6.), (3.3, 4.)]); root, flap = W_.wallet(150); W = lambda f: FR0 @ opened(f); move(root, W)
    for f in range(F0 - 2, F1 + 3): flap.rotation_euler = (R(a(f)), 0, 0); flap.keyframe_insert('rotation_euler', frame=f)
    up = tw([(2.62, 0.), (3.22, 1.)]); p = photo(); PIN = Matrix.Translation((.0, -.047, .0085)); move(p, lambda f: W(f) @ Matrix.Translation((0, .010 * up(f), .006 * up(f))) @ PIN)
    ik(m, 'L', side(W, -1, W_.WW / 2, y=-.045), FR0.to_3x3() @ V((.5, .3, -1))); m.grip('L', PINCH); FL = lambda f: W(f) @ Matrix.Rotation(R(a(f)), 4, 'X'); ik(m, 'R', side(FL, 1, W_.WW / 2, y=.075), FR0.to_3x3() @ V((-.6, .3, -.6))); m.grip('R', PINCH); street()
    look(m, mid(W))
    c = lambda f, d, l, dy=0: (f, W(48) @ V((.012, dy - .02, d)), W(48) @ V((0, dy, 0)), l); cam([c(1.88, .255, 27, -.008), c(2.55, .245, 29, -.018), c(3.25, .180, 40, -.040)], shake=.004, rot=2)


def s03():
    m = milo(*SP, step=1, adjust={'Neck': (6, 0, 0), 'Head': tw([(3.25, (13., 0., 0.)), (3.55, (5., 0., 0.)), (4.1, (8., 0., 0.))])}); emote(m, (3.25, dict(CONF, EyeLookDown=.8)), (3.45, dict(SHOCK, EyeLookDown=.6, JawOpen=.2)), (4.17, dict(SHOCK, EyeLookDown=.7, JawOpen=.35))); speak(m, 'wallet'); m.blink(3.32 * FPS)
    p = photo(back=False); M = lambda f: FR0 @ page((-.06, -.33, 1.345), (0, -.5, .85), (0, .85, .5)); move(p, M); ik(m, 'R', pinch(M, lean=12), FR0.to_3x3() @ V((-.5, .2, -1))); m.grip('R', PINCH); street()
    look(m, mid(M))
    cam([(3.25, FR0 @ V((.22, -1.12, 1.50)), FR0 @ V((-.01, -.08, 1.565)), 38), (4.17, FR0 @ V((.13, -.80, 1.55)), FR0 @ V((-.01, -.08, 1.60)), 41)], shake=.007, rot=-2)


MW = (-.3, -1.35, 180); FRM = frame_at(*MW)                                  # in front of the shop window


def s04():
    m = milo(*MW, step=1, adjust={'Head': tw([(4.17, (0., -4., 0.)), (4.55, (0., 12., -3.)), (5.0, (0., 4., 0.)), (5.5, (0., -8., 3.)), (6.0, (0., 2., 0.))])}); emote(m, (4.17, dict(CONF, EyeWide=.5, EyeSquint=0)), (5.0, dict(CONF, EyeWide=.5, EyeSquint=0)), (5.3, dict(BrowInnerUp=1.4, EyeWide=1.2)), (6, dict(BrowInnerUp=1.4, EyeWide=1.0))); speak(m, 'face'); m.blink(4.75 * FPS)
    p = photo(); lo, hi = page((-.16, -.30, 1.38), (0, 0, 1), (0, -1, .1)), page((-.150, -.225, 1.585), (.05, 0, 1), (-.05, -1, .02)); M = lambda f: FRM @ blend(lo, hi, ease(f / FPS, 4.0, 4.5)); move(p, M); ik(m, 'R', pinch(M, lean=-10), FRM.to_3x3() @ V((-1, .1, -.8))); m.grip('R', PINCH); street()
    C_ = FRM @ V((-.05, -1.05, 1.60)); look(m, (0, C_), (4.40, mid(M)), (4.98, C_), (5.42, mid(M)), (5.85, C_))
    cam([(4.17, FRM @ V((-.10, -1.13, 1.58)), FRM @ V((-.055, -.08, 1.545)), 34), (6.0, FRM @ V((-.05, -.94, 1.60)), FRM @ V((-.062, -.08, 1.56)), 36)], shake=.006, rot=1)


def s05():
    m = milo(*SP, step=1, adjust={'Neck': (12, 0, 0), 'Head': (14, 0, 0)}); p = photo(); M = lambda f: FR0 @ READ(f); move(p, M); ik(m, 'R', pinch(M, lean=12, x=.004), FR0.to_3x3() @ V((-.5, .2, -1))); m.grip('R', PINCH); street(); B = M(150)
    cam([(6.0, B @ V((.004, .012, .185)), B @ V((0, .016, 0)), 44), (6.3, B @ V((.004, .012, .180)), B @ V((0, .014, 0)), 44), (7.05, B @ V((.004, -.020, .150)), B @ V((0, -.016, 0)), 44)], shake=.003, rot=-2)


def s06():
    m = milo(*SP, step=1, adjust={'Neck': (4, 0, 0), 'Head': tw([(7.05, (8., 0., 0.)), (7.25, (0., 11., 0.)), (7.5, (0., -11., 0.)), (7.76, (0., 9., 0.)), (8.0, (1., -5., 0.)), (8.3, (7., 0., 0.))])}); emote(m, (7.05, dict(CONF, EyeLookDown=.6)), (7.3, dict(CONF, BrowInnerUp=1)), (8.0, dict(CONF, BrowInnerUp=1)), (8.35, dict(CONF, EyeLookDown=.7))); speak(m, 'face'); m.blink(7.18 * FPS, 8.1 * FPS)
    p = photo(); M = lambda f: FR0 @ page((-.10, -.34, 1.17), (0, -.80, .60), (0, .60, .80)); move(p, M); ik(m, 'R', pinch(M, lean=16), FR0.to_3x3() @ V((-.5, .3, -1))); m.grip('R', PINCH); street()
    look(m, (0, FR0 @ V((-.1, -.5, 1.2))), (7.22, FR0 @ V((-.15, -2.2, 1.55))), (8.12, FR0 @ V((-.1, -.6, 1.15))))
    cam([(7.05, FR0 @ V((-.42, -1.05, 1.44)), FR0 @ V((-.02, -.08, 1.53)), 34), (8.35, FR0 @ V((-.20, -1.08, 1.50)), FR0 @ V((-.02, -.08, 1.54)), 36)], shake=.008, rot=3)


def s07():
    m = milo(*SP, step=1, adjust={'Neck': (12, 0, 0), 'Head': (16, 0, 0)}); p = photo(); turn = tw([(8.85, 0.), (9.32, 180.), (12, 180.)]); lift = tw([(8.8, 0.), (9.08, .02), (9.35, 0.)]); M = lambda f: FR0 @ (Matrix.Translation((0, 0, lift(f))) @ READ(f)) @ Matrix.Rotation(R(turn(f)), 4, 'Y'); move(p, M); BK = lambda f: M(f) @ Matrix.Rotation(R(180), 4, 'Y')
    r3 = FR0.to_3x3(); g = tw([(8.94, (0., 0., 0.)), (9.05, (-.022, .0, -.022)), (9.14, (-.03, .01, -.03)), (9.4, (-.12, .02, -.2))]); h = tw([(8.72, (.12, .02, -.2)), (8.99, (.03, .01, -.03)), (9.09, (.022, .0, -.022)), (9.22, (0., 0., 0.))]); FX = lambda f: FR0 @ READ(f)
    ik(m, 'R', pinch(FX, lean=12, away=lambda f: r3 @ V(g(f))), r3 @ V((-.5, .2, -1))); m.grip('R', PINCH); ik(m, 'L', pinch(FX, lean=-12, away=lambda f: r3 @ V(h(f))), r3 @ V((.5, .2, -1))); m.grip('L', PINCH); street(); B = FX(230)
    look(m, mid(M))
    cam([(8.35, B @ V((.02, -.01, .33)), B @ V((0, -.008, 0)), 42), (9.4, B @ V((.01, -.01, .29)), B @ V((0, -.004, 0)), 42), (10.34, B @ V((.004, 0, .25)), B @ V((0, 0, 0)), 42), (10.46, B @ V((.002, .004, .165)), B @ V((0, .003, 0)), 42), (11.15, B @ V((.002, .004, .145)), B @ V((0, .003, 0)), 42)], shake=.003, rot=2)


def s09():
    y = tw([(11.15, 0.), (11.24, 2.), (11.62, 1.), (11.62, 1.)]); m = milo(*SP, step=1, adjust={'Spine2': tw([(11.15, (0., 0., 0.)), (11.5, (0., 16., 0.))]), 'Neck': tw([(11.15, (8., 0., 0.)), (11.45, (0., 22., 0.))]), 'Head': tw([(11.15, (10., 0., 0.)), (11.42, (-2., 34., 0.)), (11.85, (-2., 38., 0.))])}); emote(m, (11.15, dict(NERV, EyeLookDown=.6)), (11.4, dict(SHOCK, JawOpen=.2)), (11.85, dict(SHOCK, JawOpen=.28))); m.blink(11.26 * FPS)
    p = photo(); M = lambda f: FR0 @ page((-.10, -.34, 1.17), (0, -.80, .60), (0, .60, .80)); move(p, M); ik(m, 'R', pinch(M, lean=16), FR0.to_3x3() @ V((-.5, .3, -1))); m.grip('R', PINCH); street()
    look(m, (0, FR0 @ V((-.05, -.5, 1.2))), (11.24, FR0 @ V((1.6, 1.0, 1.6))), (11.62, FR0 @ V((2.4, .2, 1.5))))
    cam([(11.15, FR0 @ V((.50, -1.10, 1.50)), FR0 @ V((.0, -.05, 1.52)), 31), (11.85, FR0 @ V((.62, -.92, 1.54)), FR0 @ V((.04, .0, 1.55)), 30)], shake=.012, rot=-3)


def s10():
    m = milo(*SP, step=1, adjust={'Neck': (12, 0, 0), 'Head': (16, 0, 0)}); k = W_.card('id', W_.CW, W_.CH, W_.art_card(), None); up = tw([(11.85, -.03), (12.15, .0)]); M = lambda f: FR0 @ (Matrix.Translation((0, 0, up(f))) @ READ(f)); move(k, M); ik(m, 'R', side(M, 1, W_.CW / 2, y=.012, out=.082), FR0.to_3x3() @ V((-.5, .2, -1))); m.grip('R', PINCH)
    root, flap = W_.wallet(4); W = lambda f: FR0 @ page((.05, -.33, 1.27), (0, -.55, .83), (0, .83, .55)); move(root, W); ik(m, 'L', side(W, -1, W_.WW / 2, y=-.045), FR0.to_3x3() @ V((.5, .3, -1))); m.grip('L', PINCH); street(); B = M(300)
    look(m, mid(M))
    cam([(11.85, B @ V((.01, -.012, .30)), B @ V((.004, -.014, 0)), 36), (12.5, B @ V((.0, -.004, .25)), B @ V((-.003, -.010, 0)), 38), (13.25, B @ V((-.006, .0, .205)), B @ V((-.010, -.006, 0)), 38)], shake=.003, rot=-2)


def s11():
    m = milo(-1.9, -1.7, 90, 'm_walk_neutral', folder='xy', loop=True, step=1, offset=6, speed=1.2, adjust={'Head': tw([(13.25, (4., 0., 0.)), (13.7, (-2., 14., 0.)), (14.3, (0., 2., 0.))])}); emote(m, (T0, NERV), (T1, NERV)); speak(m, 'police'); m.grip('R', RELAX); m.grip('L', RELAX); street()
    ahead = lambda dy, z=1.45: (lambda f: V((m.arm.matrix_world @ m.arm.pose.bones['Bip01 Pelvis'].head).to_tuple()) * 1 + V((2.6, dy, z - .9))); look(m, (0, ahead(0)), (13.52, ahead(1.3, 1.6)), (13.98, ahead(-.1)))
    cam([(13.25, (1.35, -.12, -.10), (0, 0, -.10), 30), (14.35, (1.30, -.20, -.04), (0, 0, -.12), 31)], shake=.012, track=m, rot=1); o = sc.camera
    P = {f: None for f in range(F0 - 1, F1 + 2)}
    for f in P: sc.frame_set(f); P[f] = head(m)
    ks = sorted(P); sm = {f: sum((P[k] * math.exp(-((k - f) / 6) ** 2) for k in ks), V()) / sum(math.exp(-((k - f) / 6) ** 2) for k in ks) for f in ks}
    for f in ks: sc.frame_set(f); l = o.location.copy() + sm[f]; g = sm[f] + V((0, 0, -.13)); o.location = l; o.rotation_quaternion = (g - l).to_track_quat('-Z', 'Y'); o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f)


# ---------------------------------------------------------------- the house
PHOTOS = [f'{HERE}/../build/photo_leo.png']


def home(ajar, outside=True):
    h = house(0, PHOTOS, outside); g = ajar if callable(ajar) else (lambda f: ajar)
    for f in range(F0 - 2, F1 + 3): h.rotation_euler = (0, 0, R(-g(f))); h.keyframe_insert('rotation_euler', frame=f)
    fl = light('AREA', (.5, -1.9, 1.95), 5, (1, .95, .9), .5, (0, .6, 1.5)); fl.visible_glossy = False; return h


def cup(): 
    e = empty('cup'); c = mat('mugc', (.80, .78, .72), .18, coat=.6); lathe('mug', [(.001, 0), (.034, 0), (.039, .006), (.040, .092), (.037, .094), (.036, .09), (.034, .010), (.001, .008)], c, e, (0, 0, -.047), 36); lathe('cof', [(.001, .078), (.0365, .078)], mat('coffee', (.055, .022, .010), .08, coat=.6), e, (0, 0, -.047), 32, subsurf=0)
    tube('mh', [[((.039, 0, .026), 1), ((.062, 0, .024), 1), ((.070, 0, 0), 1), ((.060, 0, -.026), 1), ((.039, 0, -.028), 1)]], .0062, c, e); return e


def s12():
    FR = frame_at(-.40, -.70, 172); m = milo(-.40, -.70, 172, step=1, adjust={'Head': tw([(14.35, (6., 8., 0.)), (15.0, (4., 14., 0.)), (15.4, (-2., -4., 0.))]), 'Spine1': tw([(14.35, (0., 0., 0.)), (14.9, (7., 0., 0.)), (15.4, (0., 0., 0.))])}); emote(m, (T0, NERV)); speak(m, 'police')
    b = V((-.72, -.125, 1.22)); k = tw([(14.40, 0.), (14.86, 1.), (15.12, 1.), (15.6, .0)]); push = tw([(14.84, .03), (14.95, 0.), (15.08, 0.), (15.2, .04)])
    ik(m, 'L', lambda f: (b + V((.055, -.182 - push(f), -.020)) + V((.16, -.10, -.22)) * (1 - k(f)), V((-.22, 1, .10)), V((.25, .10, -1)), ease(f / FPS, 14.35, 14.6) * (1 - ease(f / FPS, 15.3, 15.7)) * .999 + 1e-4), (-.5, -.3, -1)); m.grip('L', POINT); m.grip('R', RELAX); home(0)
    look(m, (0, b), (15.12, V((-.05, 0, 1.55))))
    cam([(14.35, (.10, -5.3, 1.20), (-.02, -.2, 1.45), 27), (14.92, (-.84, -2.75, 1.44), (-.50, -.30, 1.33), 30), (15.65, (-.86, -2.55, 1.46), (-.47, -.30, 1.34), 31)], shake=.008, rot=2)


CD = (-.06, 1.10); MP = (-.30, -.98)


def s13():
    m = milo(*MP, 166, step=2, adjust={'Head': (2, -2, 0)}); emote(m, (T0, NERV)); aj = tw([(15.55, 14.), (16.2, 84.), (16.4, 82.)]); h = home(aj)
    c = claire_(*CD, 0, step=1, adjust={'Spine1': tw([(15.65, (6., 0., 0.)), (16.4, (0., 0., 0.)), (16.62, (-7., 0., 0.))]), 'Head': tw([(15.65, (6., -4., 0.)), (16.4, (0., 4., 0.)), (16.62, (-6., 4., 0.)), (17.5, (-2., 4., 0.))])}); emote(c, (15.65, dict(MouthSmile=.9, CheekSquint=.4)), (16.25, dict(MouthSmile=.9, CheekSquint=.4)), (16.5, dict(SHOCK, JawOpen=.45)), (17.55, dict(SHOCK, JawOpen=.3))); speak(c, 'oh'); c.blink(16.15 * FPS)
    KN = lambda f: V((.465, .035, 0)) + Matrix.Rotation(R(-aj(f)), 3, 'Z') @ V((-.865, .10, 1.02)); ik(c, 'L', lambda f: (KN(f) + V((-.02, .10, .015)), V((.25, -1, -.10)), V((.2, .15, -1)), ease(aj(f), 28, 72) * (1 - ease(f / FPS, 16.45, 16.85)) * .999 + 1e-4), (.6, .4, -1)); c.grip('L', GRASP)
    e = cup(); base = V((CD[0] - .20, CD[1] - .30, 1.17)); fall = 17.26
    def G(f): t = f / FPS; d = max(0, t - fall); M = Matrix.Translation(base + V((.003 * math.sin(f), 0, .004 * math.sin(f * .7) - 4.905 * d * d))) @ Matrix.Rotation(R(200), 4, 'Z') @ Matrix.Rotation(R(70 * d / .5), 4, 'X'); return M
    move(e, G); op = tw([(17.2, 0.), (17.34, 1.)]); ik(c, 'R', lambda f: (base + V((-.085, .115, .0)) + V((-.02, .0, .02)) * op(f), V((.42, -1, .04)), V((1, .42, 0)), 1), (-.7, .3, -1)); c.grip('R', MUG, F0 - 2); c.grip('R', MUG, round(17.2 * FPS)); c.grip('R', {0: (10, 0, 0), 1: 8, 2: 8, 3: 10, 4: 12}, round(17.36 * FPS))
    look(c, (0, V((-.2, -.5, 1.45))), (16.02, eyes(m))); look(m, eyes(c))
    cam([(15.65, (.42, -2.10, 1.70), (-.06, .6, 1.44), 31), (16.45, (.36, -1.95, 1.68), (-.05, 1.0, 1.42), 34), (17.55, (.24, -1.55, 1.62), (-.06, 1.0, 1.42), 38)], shake=.007, rot=-1)


def s14():
    hit = CUE['smash']; o = V((-.22, .70, 0)); home(83); c = claire_(-.02, 1.16, 0, step=2); rnd = random.Random(5); m = mat('mugc', (.80, .78, .72), .18, coat=.6); e = cup()
    def G(f): d = max(0, hit - f / FPS); z = .05 + 3.6 * d + 1.0 * d * d if f / FPS < hit else -.5; return Matrix.Translation(o + V((.05 * d, 0, z))) @ Matrix.Rotation(R(72 - 140 * d), 4, 'X')
    move(e, G)
    for i in range(34):                                                     # curved shards of the wall of the cup, thrown outwards
        a0 = rnd.uniform(0, 6.28); w, h, r_ = rnd.uniform(.25, .75), rnd.uniform(.012, .044), .038; P = [(r_ * math.cos(a0 + u * w + rnd.uniform(-.08, .08)), r_ * math.sin(a0 + u * w), (v - .5) * h * (1 + .5 * math.sin(3 * u + i))) for v in (0, 1) for u in (0, .33, .66, 1)]; q = sum((V(p) for p in P), V()) / 8; s = mesh(f'sh{i}', [tuple(V(p) - q) for p in P], [(j, j + 1, j + 5, j + 4) for j in range(3)], m); so = s.modifiers.new('t', 'SOLIDIFY'); so.thickness = .0035
        v = V((math.cos(a0) * rnd.uniform(.35, 1.6), math.sin(a0) * rnd.uniform(.3, 1.2), rnd.uniform(.5, 2.1))); ax = V((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(); sp = rnd.uniform(6, 22); fl = 2 * v.z / 9.81
        for f in range(F0 - 2, F1 + 3): t = f / FPS - hit; tt = max(0, min(t, fl)); set_key(s, f, Matrix.Translation((o + V((v.x * tt, v.y * tt, max(.006, q.z * .3 + .03 + v.z * tt - 4.905 * tt * tt)))) if t >= 0 else V((0, 0, -1))) @ Matrix.Rotation(sp * tt, 4, ax))
    cf = mat('coffee', (.055, .022, .010), .08, coat=.6)
    for i in range(80):
        d = ball('drop', rnd.uniform(.0016, .0046), cf); a0 = rnd.uniform(0, 6.28); v = V((math.cos(a0) * rnd.uniform(.2, 1.3), math.sin(a0) * rnd.uniform(.2, 1.1), rnd.uniform(.6, 2.6))); fl = 2 * v.z / 9.81
        for f in range(F0 - 2, F1 + 3): t = f / FPS - hit; tt = max(0, min(t, fl)); d.location = o + V((v.x * tt, v.y * tt, .012 + v.z * tt - 4.905 * tt * tt)) if t >= 0 else V((0, 0, -1)); d.scale = (1, 1, 1) if t < fl else (1.8, 1.8, .25); d.keyframe_insert('location', frame=f); d.keyframe_insert('scale', frame=f)
    pu = lathe('puddle', [(.001, .004), (.9, .004), (1, .001)], cf, None, o, 40, warp=lambda v: V((v.x * (1 + .22 * math.sin(3 * math.atan2(v.y, v.x)) + .12 * math.sin(7 * math.atan2(v.y, v.x) + 1)), v.y * (1 + .2 * math.cos(2 * math.atan2(v.y, v.x))), v.z)))
    for f in range(F0 - 2, F1 + 3): k = .001 + .115 * ease(f / FPS, hit - .02, hit + .28); pu.scale = (k, k, 1); pu.keyframe_insert('scale', frame=f)
    cam([(17.55, (-.33, -.16, .24), (-.18, .80, .14), 26), (17.70, (-.33, -.16, .23), (-.18, .80, .13), 26), (18.02, (-.31, -.10, .24), (-.18, .80, .11), 28)], shake=.012, rot=-4)


def hand_chest(c, FR, a, b, sd='R'): s = -1 if sd == 'R' else 1; ik(c, sd, lambda f: (FR @ V((s * .115, -.185, 1.225)) + V((0, 0, -.10)) * (1 - ease(f / FPS, a, b)), FR.to_3x3() @ V((-s * .85, -.10, .50)), FR.to_3x3() @ V((-s * .12, 1, .05)), ease(f / FPS, a, b) * .999 + 1e-4), FR.to_3x3() @ V((s * .8, .1, -1))); c.grip(sd, {0: (10, 8, 8), 1: (8, 14, 10), 2: (8, 14, 10), 3: (10, 16, 10), 4: (12, 16, 12)})


def s15():
    FR = frame_at(*CD, 0); c = claire_(*CD, 0, step=1, adjust={'Head': tw([(18.02, (-3., 3., 0.)), (18.45, (2., 3., 0.)), (19.0, (0., 3., 4.))])}); emote(c, (18.02, dict(SHOCK, JawOpen=.1)), (18.5, dict(TEARS, EyeWide=1.0, EyeSquint=0)), (19.05, dict(TEARS, EyeWide=.8, EyeSquint=0))); speak(c, 'oh', 1.1); c.blink(18.93 * FPS); hand_chest(c, FR, 17.6, 18.3); home(83)
    ME_ = V((MP[0], MP[1], 1.66)); look(c, (0, ME_), (18.62, ME_ + V((.02, 0, -.06))), (18.86, ME_))
    cam([(18.02, (-.30, .12, 1.46), (-.06, 1.02, 1.455), 34), (19.05, (-.24, .28, 1.47), (-.06, 1.02, 1.465), 37)], shake=.006, rot=1)


def show(f, FR, a=19.08, b=19.55): lo, hi = page((-.165, -.235, 1.40), (.0, 0, 1), (.05, -1, .06)), page((-.165, -.265, 1.505), (.05, 0, 1), (.10, -1, .03)); return FR @ blend(lo, hi, ease(f / FPS, a, b))


def s16():
    FR = frame_at(*MP, 170); m = milo(*MP, 170, step=1, adjust={'Spine1': tw([(19.05, (-6., 0., 0.)), (19.5, (0., 0., 0.))]), 'Head': tw([(19.05, (-4., 0., 0.)), (19.4, (2., 3., 0.)), (20.2, (5., 2., -3.)), (20.6, (3., 2., -3.))])}); emote(m, (19.05, dict(BrowInnerUp=1.1, EyeWide=.5)), (19.6, dict(BrowDown=.45, BrowInnerUp=1.1, EyeWide=.4)), (20.6, dict(BrowInnerUp=1.3, EyeWide=.35, MouthFrown=.25))); speak(m, 'why', 1.1); m.blink(19.82 * FPS); p = photo(); M = lambda f: show(f, FR); move(p, M); ik(m, 'R', pinch(M, lean=-8), FR.to_3x3() @ V((-1, .1, -.9))); m.grip('R', PINCH); home(83)
    CL_ = V((CD[0], CD[1], 1.55)); look(m, (0, CL_ + V((0, 0, -.12))), (19.30, CL_), (20.06, mid(M)), (20.34, CL_))
    cam([(19.05, (-.02, .42, 1.50), (-.23, -.95, 1.47), 36), (20.6, (-.08, .20, 1.51), (-.21, -.95, 1.485), 38)], shake=.007, rot=-2)


def s17():
    FR = frame_at(*CD, 0); FRX = frame_at(*MP, 170); c = claire_(*CD, 0, step=1, adjust={'Head': tw([(20.6, (3., 2., 0.)), (20.85, (0., 11., 0.)), (21.12, (0., -10., 0.)), (21.42, (0., 9., 0.)), (21.75, (2., -3., 3.)), (22.6, (4., 3., 4.))])}); emote(c, (20.6, TEARS), (22.0, dict(TEARS, MouthSmile=.5)), (22.65, dict(TEARS, MouthSmile=.9, MouthFrown=0))); speak(c, 'notyou', 1.0, .40); c.blink(20.72 * FPS, 21.95 * FPS); tears(c); hand_chest(c, FR, 17, 18); m = milo(*MP, 170, step=2); p = photo(); M = lambda f: show(f, FRX); move(p, M); ik(m, 'R', pinch(M, lean=-8), FRX.to_3x3() @ V((-1, .1, -.9))); m.grip('R', PINCH); home(83)
    look(c, (0, mid(M)), (21.05, eyes(m)), (21.72, mid(M)), (22.12, eyes(m)))
    cam([(20.6, (.20, -.05, 1.50), (-.05, 1.02, 1.455), 37), (22.65, (.10, .22, 1.49), (-.06, 1.02, 1.462), 41)], shake=.005, rot=0)


def s18():
    c = claire_(.0, 1.22, 0, step=2, adjust={'Spine2': (0, -24, 0), 'Neck': (0, -30, 0), 'Head': (0, -34, 0)}); emote(c, (T0, TEARS)); l = leo_(-.30, 5.45, 0, 'm_walk_neutral', folder='xy', loop=True, speed=1.2, offset=3, step=1, adjust={'Head': tw([(22.65, (6., 8., 0.)), (23.3, (0., 0., 0.)), (24.0, (-2., 0., 5.))])}); emote(l, (22.65, dict(MouthSmile=.5)), (23.6, dict(MouthSmile=.3, BrowOuterUp=.7)), (24.05, dict(CONF, EyeWide=1.0, EyeSquint=0)), (24.4, dict(SHOCK, JawOpen=.25))); speak(l, 'mom'); l.blink(23.4 * FPS); l.grip('R', RELAX); l.grip('L', RELAX); home(83)
    look(l, (0, eyes(c)), (23.92, V((-.28, -.95, 1.66)))); look(c, eyes(l))
    cam([(22.65, (-.42, -.05, 1.60), (-.24, 4.0, 1.38), 32), (24.4, (-.40, .55, 1.58), (-.27, 3.6, 1.44), 42)], shake=.008, rot=1)


# twins face to face in the wide opening of the hall, seen from the living room; Claire between them, further back
TM, TL, TC = (.05, 3.08, 180), (.05, 3.72, 0), (.88, 3.40, -90)


def twins(m_adj=None, l_adj=None, c_adj=None, near=0.0, who='mlc', **k):
    out = []
    if 'm' in who: out.append(milo(TM[0], TM[1] + near, TM[2], step=1, adjust=m_adj))
    if 'l' in who: out.append(leo_(TL[0], TL[1] - near, TL[2], step=1, adjust=l_adj))
    if 'c' in who: out.append(claire_(*TC, step=1, adjust=c_adj))
    home(0, outside=False); fl = light('AREA', (-1.7, 3.4, 2.2), 16, (1, .92, .80), .9, (.1, 3.4, 1.4)); fl.visible_glossy = False
    for a in out:
        for sd in 'LR': a.grip(sd, RELAX)
    return out


def s19():
    m, l, c = twins({'Head': tw([(24.4, (0., 0., 0.)), (25.2, (0., 0., 5.)), (26.4, (1., 0., -2.))])}, {'Head': tw([(24.4, (0., 0., 0.)), (25.5, (0., 0., 5.)), (26.5, (1., 0., 0.))])}, {'Head': (2, 0, 0)}); emote(m, (24.4, AWE), (25.9, dict(AWE, JawOpen=.12, BrowInnerUp=2))); emote(l, (24.4, AWE), (25.9, dict(AWE, JawOpen=.12, BrowInnerUp=2))); emote(c, (24.4, TEARS)); speak(c, 'twin'); m.blink(25.0 * FPS); l.blink(25.35 * FPS); c.blink(25.1 * FPS)
    look(m, eyes(l)); look(l, eyes(m)); look(c, (0, eyes(m)), (25.75, eyes(l)), (26.2, eyes(m)))
    cam([(24.4, (-1.95, 2.92, 1.56), (.06, 3.40, 1.46), 31), (26.6, (-1.72, 3.82, 1.56), (.08, 3.40, 1.48), 32.5)], shake=.006, rot=0)


def s20():
    m, l, c = twins(None, None, {'Head': tw([(26.6, (3., 0., 0.)), (27.2, (0., -8., 0.)), (28.0, (2., 8., 3.)), (28.6, (4., 0., 0.))])}); FR = frame_at(*TC); emote(m, (T0, AWE)); emote(l, (T0, AWE)); emote(c, (26.6, TEARS), (27.9, dict(TEARS, MouthSmile=.5, MouthFrown=.3)), (28.65, dict(TEARS, MouthSmile=.6, MouthFrown=0))); speak(c, 'twin', 1.1); c.blink(27.05 * FPS, 28.4 * FPS); tears(c); hand_chest(c, FR, 25, 26)
    look(m, eyes(l)); look(l, eyes(m)); look(c, (0, eyes(m)), (27.38, eyes(l)), (28.10, eyes(m)))
    cam([(26.6, (-.70, 3.42, 1.50), (.85, 3.40, 1.44), 44), (28.65, (-.55, 3.40, 1.50), (.85, 3.40, 1.465), 50)], shake=.005, rot=0)


def s21():
    m, l, c = twins({'Head': tw([(28.65, (0., 0., 0.)), (29.0, (3., 8., 0.)), (29.6, (0., 0., 4.))])}, None, None); emote(l, (T0, AWE)); emote(c, (T0, TEARS)); speak(c, 'twin'); emote(m, (28.65, dict(TEARS, EyeWide=.6, EyeSquint=0)), (29.35, JOYT)); m.blink(28.9 * FPS); tears(m, .9)
    look(l, eyes(m)); look(m, (0, eyes(l, -.14)), (29.05, eyes(l))); look(c, eyes(m))
    cam([(28.65, (-.42, 4.06, 1.60), (.03, 2.98, 1.535), 33), (29.6, (-.36, 3.96, 1.60), (.03, 2.98, 1.545), 36)], shake=.006, rot=-1)


def s22():
    m, l, c = twins(None, {'Head': tw([(29.6, (0., 0., 3.)), (30.2, (3., 0., -3.)), (30.7, (-1., 0., 2.))])}, None); emote(m, (T0, JOYT)); emote(c, (T0, TEARS)); speak(c, 'twin'); emote(l, (29.6, dict(TEARS, EyeWide=.7, EyeSquint=0)), (30.25, JOYT)); l.blink(29.85 * FPS); tears(l, .9)
    look(m, eyes(l)); look(l, (0, eyes(m)), (29.95, eyes(m, -.09)), (30.22, eyes(m))); look(c, eyes(l))
    cam([(29.6, (-.42, 2.74, 1.60), (.03, 3.82, 1.535), 33), (30.7, (-.36, 2.84, 1.60), (.03, 3.82, 1.545), 36)], shake=.006, rot=1)


def s23():
    hx = .095; mv = tw([(30.7, 0.), (31.15, 1.), (32.2, 1.)]); m = milo(TM[0], TM[1], 180, step=1, adjust={'Spine1': tw([(30.7, (0., 0., 0.)), (31.2, (7., 0., 0.))]), 'Neck': tw([(30.7, (0., 0., 0.)), (31.2, (6., 0., 0.))]), 'Head': tw([(30.7, (0., 0., 0.)), (31.2, (2., 0., -10.))])}); l = leo_(TL[0], TL[1], 0, step=1, adjust={'Spine1': tw([(30.7, (0., 0., 0.)), (31.2, (7., 0., 0.))]), 'Neck': tw([(30.7, (0., 0., 0.)), (31.2, (6., 0., 0.))]), 'Head': tw([(30.7, (0., 0., 0.)), (31.2, (2., 0., -10.))])}); c = claire_(*TC, step=2); emote(c, (T0, JOYT)); FC = frame_at(*TC); hand_chest(c, FC, 25, 26)
    for a, s, y in ((m, 1, TM[1]), (l, -1, TL[1])):
        for f in range(F0 - 6, F1 + 8): a.root.location = (TM[0] + s * hx * mv(f) * -1, y + s * .185 * mv(f), 0); a.root.keyframe_insert('location', frame=f)
    k = lambda f, d=0: ease(f / FPS, 30.62 + d, 31.18 + d) * .999 + 1e-4
    # over with the left arm, under with the right (each on the side where the other leaves room), hands flat on the other's back
    for a, o, s in ((m, l, 1), (l, m, -1)):
        q = Matrix.Rotation(R(180 if s > 0 else 0), 3, 'Z'); bk = lambda f, o=o, s=s: V((o.root.matrix_world.translation.x, 0, 0)) + V((0, (TL[1] if s > 0 else TM[1]) - s * .185 * mv(f), 0))
        ik(a, 'L', lambda f, bk=bk, q=q: (bk(f) + q @ V((.12, -.155, 1.36)), q @ V((-.82, .10, -.28)), q @ V((.10, 1, .05)), k(f)), q @ V((1, .1, .1))); ik(a, 'R', lambda f, bk=bk, q=q: (bk(f) + q @ V((-.115, -.105, 1.20)), q @ V((.90, -.12, .30)), q @ V((.10, 1, .05)), k(f, .06)), q @ V((-1, -.25, -.12)))
        for sd in 'LR': a.grip(sd, {0: (18, 8, 8), 1: (10, 14, 8), 2: (10, 14, 8), 3: (12, 14, 8), 4: (12, 16, 10)})
    home(0, outside=False); fl = light('AREA', (-1.7, 3.4, 2.2), 16, (1, .92, .80), .9, (.1, 3.4, 1.4)); fl.visible_glossy = False
    emote(m, (30.7, JOYT), (31.3, JOYT), (32.1, JOYT)); emote(l, (30.7, JOYT), (31.3, JOYT)); speak(l, 'hair', 1.0)
    look(m, eyes(l)); look(l, eyes(m)); look(c, eyes(m)); [perform.perf(a).update(shut=lambda t: perform.smooth((t - 31.08) / .22) * (1 - perform.smooth((t - 32.3) / .2))) for a in (m, l)]
    cam([(30.7, (-1.80, 3.62, 1.56), (.05, 3.40, 1.43), 32), (32.1, (-1.42, 4.02, 1.60), (.05, 3.40, 1.45), 33)], shake=.007, rot=2)


GM, GL = (.05, 3.11, 180), (.05, 3.69, 0)


def laughing(a, t0, t1, amp=.62, rate=.21, ph=0): return [(t0 + rate * n + ph, dict(MouthSmile=3.6, MouthUpperUp=.7 if n % 2 else .5, MouthLowerDown=.4 if n % 2 else .2, CheekSquint=1.9, EyeSquint=.65, JawOpen=amp if n % 2 else amp * .55, BrowOuterUp=.75, BrowInnerUp=.8)) for n in range(int((t1 - t0) / rate) + 2)]


def s24():
    m = milo(GM[0], GM[1], 204, step=1, adjust={'Neck': (0, -4, 0), 'Head': tw([(32.1, (0., 0., 0.)), (32.9, (0., 0., 3.)), (33.05, (11., 0., 0.)), (34.0, (7., 0., -3.))])}); l = leo_(GL[0], GL[1], -20, step=1, adjust={'Neck': (0, 4, 0), 'Head': tw([(32.1, (0., 0., 0.)), (32.45, (-5., 0., 6.)), (33.1, (-7., 0., -6.)), (34.0, (-4., 0., 4.))]), 'Spine1': tw([(32.1, (-4., 0., 0.)), (33.0, (12., 0., 0.))])}); c = claire_(*TC, step=2); emote(c, (T0, JOYT))
    emote(l, (32.1, JOYT), (32.5, dict(BrowInnerUp=.8, BrowOuterUp=1.4, EyeWide=.6, MouthSmile=.8)), (33.0, dict(BrowOuterUp=1.6, EyeWide=1.0, MouthSmile=1.1)), (33.9, dict(HAPPY, BrowOuterUp=1.2))); emote(m, (32.1, JOYT), (32.9, dict(JOYT, BrowOuterUpLeft=1.0)), (33.5, dict(HAPPY, EyeLookUp=1.2)), (34.0, HAPPY)); speak(l, 'hair', 1.1); l.blink(32.4 * FPS); m.blink(32.8 * FPS, 33.45 * FPS)
    top = V((GM[0] + .02, GM[1] - .02, 1.755)); pat = tw([(32.3, .22), (32.85, .05), (33.02, .0), (33.18, .035), (33.34, 0.), (33.5, .035), (33.66, 0.), (34, .0)]); rub = lambda f: .022 * math.sin((f / FPS - 33.0) * 9) if f / FPS > 33 else 0
    gap = tw([(32.2, .34), (32.58, .28), (32.92, 0.), (34, 0.)])      # rise in front of him, then come down on the head
    ik(l, 'L', lambda f: (top + V((.050 + rub(f), .150 + gap(f), .012 + pat(f))), V((-.32, -1, -.12)), V((0, -.12, -1)), ease(f / FPS, 32.16, 32.72) * .999 + 1e-4), (.8, .4, -.5)); l.grip('L', {0: (22, 8, 8), 1: (12, 16, 12), 2: (12, 16, 12), 3: (12, 18, 12), 4: (14, 18, 12)}); l.grip('R', RELAX); m.grip('L', RELAX); m.grip('R', RELAX); home(0, outside=False); fl = light('AREA', (-1.7, 3.4, 2.2), 16, (1, .92, .80), .9, (.1, 3.4, 1.4)); fl.visible_glossy = False
    look(l, (0, eyes(m)), (32.36, eyes(m, .11)), (33.36, eyes(m)), (33.62, eyes(m, .10))); look(m, (0, eyes(l)), (32.92, eyes(l, .13)), (33.55, eyes(l))); look(c, (0, eyes(l)), (33.2, eyes(m, .1)))
    cam([(32.1, (-1.80, 3.56, 1.58), (.04, 3.40, 1.535), 35), (34.0, (-1.62, 3.70, 1.62), (.04, 3.40, 1.555), 36)], shake=.007, rot=-2)


PM, PL = (.02, 3.15, 238), (.02, 3.63, -58)            # side by side, open to the camera


def s25():
    sway = lambda p: tw([(33.6 + .32 * n, ((-7. if n % 2 else 3.), -15. * p, (4. if (n // 2) % 2 else -4.) * p)) for n in range(8)]); m = milo(*PM, step=1, adjust={'Head': sway(1), 'Neck': (0, -10, 0), 'Spine1': tw([(34, (0., 0., 0.)), (34.6, (-6., 0., 0.)), (35.2, (4., 0., 0.)), (35.7, (-3., 0., 0.))])}); l = leo_(*PL, step=1, adjust={'Head': sway(-1), 'Neck': (0, 10, 0), 'Spine1': tw([(34, (0., 0., 0.)), (34.5, (5., 0., 0.)), (35.1, (-6., 0., 0.)), (35.7, (2., 0., 0.))])}); c = claire_(.66, 3.39, -90, step=1, adjust={'Head': tw([(34, (4., 0., 0.)), (34.8, (0., 0., 5.)), (35.6, (3., 0., -4.))])})
    emote(m, *laughing(m, 33.9, 35.7)); emote(l, *laughing(l, 33.95, 35.7, .72, .19)); emote(c, *laughing(c, 34.0, 35.7, .34, .27)); q, r_ = Matrix.Rotation(R(166), 3, 'Z'), Matrix.Rotation(R(14), 3, 'Z')
    sh = lambda a, s: a.arm.matrix_world @ a.arm.pose.bones[f'Bip01 {s} UpperArm'].head
    sc.frame_set(F0 + 12); J = sh(l, 'R').copy()
    # Milo's arm around his brother's shoulders, Claire's hands on both of their backs
    ik(m, 'R', lambda f: (J + V((.075, -.015, .085 + .005 * math.sin(f * .6))), V((-.62, .75, -.18)), V((-.15, -.32, -1)), 1), (1, .1, -.35)); m.grip('R', {0: (30, 16, 12), 1: (16, 26, 20), 2: (16, 28, 20), 3: (18, 28, 20), 4: (20, 28, 20)})
    for sd, y_, d in (('R', PL[1] - .02, 1), ('L', PM[1] + .02, -1)): ik(c, sd, lambda f, y_=y_, d=d: (V((.325, y_, 1.30)), V((-.25, .10 * d, .95)), V((-1, .1 * d, -.2)), 1), (.3, d, -.8)); c.grip(sd, PALM)
    m.grip('L', RELAX); l.grip('R', RELAX); l.grip('L', RELAX); home(0, outside=False); fl = light('AREA', (-1.7, 3.4, 2.2), 16, (1, .92, .80), .9, (.1, 3.4, 1.4)); fl.visible_glossy = False
    look(m, (0, eyes(l)), (34.7, eyes(l, .12)), (35.15, eyes(l))); look(l, (0, eyes(m)), (34.9, eyes(m, .12)), (35.3, eyes(m))); look(c, (0, eyes(m)), (34.6, eyes(l)), (35.2, eyes(m)))
    cam([(34.0, (-1.70, 3.30, 1.60), (.10, 3.43, 1.52), 33), (35.6, (-2.35, 3.46, 1.62), (.12, 3.44, 1.38), 30)], shake=.007, rot=1)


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
