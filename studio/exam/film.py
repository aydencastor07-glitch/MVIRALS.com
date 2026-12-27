"""He ripped my exam. usage: film.py SHOT OUTDIR [--still t,t] [--res 540] [--spp 14] [--threads 4]"""
import sys, os, json, time, random, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from room import *; from cast import *
from mathutils import noise
HERE = os.path.dirname(os.path.abspath(__file__))
ap = argparse.ArgumentParser(); ap.add_argument('shot'); ap.add_argument('out'); ap.add_argument('--still'); ap.add_argument('--res', type=int, default=540); ap.add_argument('--spp', type=int, default=8); ap.add_argument('--threads', type=int, default=4); ap.add_argument('--part', default='0/1'); ap.add_argument('--frames', help='render only these frame numbers'); ap.add_argument('--dof', action='store_true'); ap.add_argument('--cam', help='x,y,z,tx,ty,tz,lens override for close-up checks'); ap.add_argument('--every', type=int, default=1); ap.add_argument('--check', action='store_true')
A = ap.parse_args(); FPS = 24
WORDS = json.load(open(f'{HERE}/words.json'))
SHOTS = dict(s01=(0, 2.05), s02=(2.05, 3.0), s03=(3.0, 4.05), s04=(4.05, 4.92), s05=(4.92, 6.95), s06=(6.95, 8.38), s07=(8.38, 10.55), s08=(10.55, 11.92), s09=(11.92, 13.42), s10=(13.42, 14.92),
             s11=(14.92, 17.0), s12=(17.0, 18.3), s13=(18.3, 20.32), s14=(20.32, 23.75), s15=(23.75, 25.05), s16=(25.05, 26.1), s17=(26.1, 28.65), s18=(28.65, 30.45), s19=(30.45, 31.5), s20=(31.5, 33.45), s21=(33.45, 35.0),
             s22=(35.0, 37.45), s23=(37.45, 39.2), s24=(39.2, 42.0), s25=(42.0, 43.99))
T0, T1 = SHOTS[A.shot]; F0, F1 = round(T0 * FPS), round(T1 * FPS); N = F1 - F0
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


def put(a, x, y, yaw, clip, folder='static', offset=0, adjust=None, speed=1.0, step=2, loop=False):
    a.play(clip, F0 - 4, offset, N + 8, step, folder, adjust, speed, loop); a.root.location = (x, y, 0); a.root.rotation_euler = (0, 0, R(yaw)); a.step = step
    a.mesh.cycles.use_deform_motion = False
    if hasattr(a, 'head_mesh'): a.head_mesh.cycles.use_deform_motion = False
    return a


def ik(a, side, fn, elbow=(0, 0, -1)): a.reach(side, fn, range(F0 - 4, F1 + 5, a.step), elbow)


def emote(a, *keys):
    for _ in 0, 1:                       # twice: the second pass also writes the zeros of expressions that only start later
        for t, e in keys: a.face(t * FPS, **e)


def speak(a, seg, strength=1.0): a.say([(w, x, y) for i, _, w, x, y in WORDS if i == seg], FPS, strength)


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
        o.location = l; d = g - l; o.rotation_quaternion = d.to_track_quat('-Z', 'Y') @ Euler((0, 0, R(rot + noise.noise((q, 13, 0)) * shake * 100))).to_quaternion(); c.lens = Z(f); c.dof.focus_distance = max(.05, (V(fo(f)) - l).length); el.data.energy = dict(s25=5.5, s21=3).get(A.shot, 1.5) * min(2.2, c.dof.focus_distance) ** 2; el.data.keyframe_insert('energy', frame=f)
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


MATES = {(-1, 0): 'Female_Adult_08', (1, 0): 'Male_Adult_01', (-1, 1): 'Female_Adult_01', (1, 1): 'Female_Adult_11', (0, 2): 'Female_Adult_05', (1, 2): 'Male_Adult_10', (-1, 2): 'Male_Adult_11'}
CL = ['m_sit_table_idle_neutral_01', 'm_sit_table_idle_nervous_01', 'm_sit_table_idle_neutral_02', 'm_sit_table_idle_relaxed_01']


def mates(which=None, look=None, mood=None):
    """Classmates at their desks; look = world point they turn to, mood = expression keys."""
    for i, (s, av) in enumerate(MATES.items()):
        if which and s not in which: continue
        x, y = s[0] * COL, s[1] * ROW; adj = {'Head': (12, 0, 0)}
        if look:
            d = V(look) - V((x, y, 1.2)); yaw = max(-75, min(75, math.degrees(math.atan2(d.x, -d.y)))); adj = {'Spine2': (0, yaw * .2, 0), 'Neck': (0, yaw * .35, 0), 'Head': (0, yaw * .35, 0)}
        a = put(mate(f'mate{i}', av), x, y, 0, CL[i % 4], offset=i * 17, adjust=adj, step=4); emote(a, (T0, mood or {})); a.blink(F0 + 8 + i * 5)
        sh = Sheet(f'mp{i}', props.paint('Milo'), .001); sh.key(1, page((x + .02, y - .49, .762), (.08, -1, 0), (0, 0, 1)))


def jake_(clip='m_sit_table_idle_neutral_01', adjust=None, **k): return put(jake(), 0, ROW, 0, clip, adjust=adjust, **k)
def prof_(x, y, yaw, clip='m_idle_angry_01', folder='static', **k): return put(teacher(), x, y, yaw, clip, folder, **k)
def milo_(x=0, y=0, yaw=0, clip='m_sit_table_idle_neutral_01', **k): return put(hero(), x, y, yaw, clip, **k)


def pencil(a, tip):
    """Pencil in the right hand; tip(frame) is where it writes."""
    e = empty('pencil'); tube('body', [[((0, 0, .02), 1), ((0, 0, .09), 1), ((0, 0, .17), 1)]], .0038, mat('pcl', (.85, .45, .03), .4, coat=.3), e); lathe('lead', [(.0004, 0), (.0038, .02)], mat('plead', (.55, .38, .22), .7), e, subsurf=0)
    F, Np = V((.30, -.93, -.20)).normalized(), V((.85, .10, -.50)); Np = (Np - F * Np.dot(F)).normalized(); H = Matrix((F, Np, F.cross(Np))).transposed()
    ax = (H @ V(PEN_AXIS)).normalized(); off = ax * .030 - H @ V(PEN_POINT)          # wrist relative to the lead
    e.rotation_mode = 'QUATERNION'; e.rotation_quaternion = ax.to_track_quat('Z', 'Y')
    for f in range(F0 - 2, F1 + 3): e.location = tip(f); e.keyframe_insert('location', frame=f)
    ik(a, 'R', lambda f: (V(tip(f)) + off, F, Np, 1), (-.7, .3, -.6)); a.grip('R', PEN)


DESK_PAGE = lambda y=0: page((0, y - .50, .763), (0, -1, 0), (0, 0, 1))
scribble = lambda f, y=0: (-.055 + .05 * ((f * .03) % 1) + .004 * math.sin(f * 1.9), y - .52 + .007 * math.sin(f * 1.3), .766)
MF = (.45, -1.75)                       # where Milo stands or kneels, in front of the class


def s01():
    m = milo_(adjust={'Spine1': (7, 0, 0), 'Neck': (9, 0, 0), 'Head': tw([(1.2, (13., 0., 0.)), (1.75, (-14., 0., 0.))])}); pencil(m, lambda f: scribble(min(f, 1.45 * FPS)))
    emote(m, (0, FOCUS), (1.2, FOCUS), (1.6, dict(EyeWide=1.2, BrowInnerUp=1.2, BrowOuterUp=.8))); m.blink(14)
    j = jake_(adjust={'Head': (0, -8, 0)}); emote(j, (0, dict(EyeSquint=.5))); mates(); p = prof_(-.72, 2.5, 0, 'm_walk_neutral', 'xy', loop=True, step=1, adjust={'Head': (6, 12, 0)}); emote(p, (0, dict(BrowDown=1.2, EyeSquint=.7))); Sheet('ex', props.paint('Milo'), .001).key(1, DESK_PAGE()); Sheet('jx', props.paint('Jake'), .001).key(1, DESK_PAGE(ROW)); room()
    cam([(0, (1.75, -2.75, 2.1), (0, .5, .95), 27), (1.5, (.42, -1.45, 1.38), (0, -.12, 1.17), 33), (2.05, (.25, -1.15, 1.30), (0, -.10, 1.24), 38)], fstop=3.5, focus=(0, -.12, 1.22))


def s02():
    m = milo_(adjust={'Head': tw([(2.05, (4., 0., 0.)), (2.5, (-12., 0., 0.))])}); p = prof_(-.12, -.97, 180, adjust={'Spine1': tw([(2.05, (12., 0., 0.)), (2.32, (50., 0., 0.)), (2.55, (48., 0., 0.)), (2.95, (0., 0., 0.))])}, step=1); emote(p, (T0, ANGRY)); emote(m, (T0, dict(BrowInnerUp=.6)), (2.42, SHOCK))
    a, b = DESK_PAGE(), page((.10, -.56, 1.10), (.15, -.75, .60), (0, .6, .75)); M = lambda f: blend(a, b, ease(f / FPS, 2.46, 2.85)); s = Sheet('ex', props.paint('Jake'), .002); anim(s, M)
    def hand(f):
        t = f / FPS; X = M(f); r3 = X.to_3x3(); w = V((.02, PH / 2 + .070, .036)); up = 1 - ease(t, 2.05, 2.36)
        return X @ w + V((.10, -.18, .45)) * up, r3 @ V((-.1, -1, 0)), r3 @ V((0, 0, -1)), 1
    ik(p, 'R', hand, (.4, -.3, -1)); p.grip('R', PINCH); mates([(-1, 1), (-1, 0)]); j = jake_(); emote(j, (T0, SMIRK)); room()
    cam([(2.05, (1.22, -1.40, 1.30), (-.02, -.36, .99), 27), (2.45, (1.10, -1.36, 1.24), (-.02, -.38, 1.00), 28), (3.0, (1.22, -1.30, 1.30), (-.04, -.44, 1.10), 27)], shake=.012, fstop=4)


def s03():
    p = prof_(0, -1.42, 180, step=1, adjust={'Head': (6, 0, 0)}); emote(p, (3.0, ANGRY), (3.12, dict(ANGRY, JawOpen=.35, MouthUpperUp=1.0, MouthLowerDown=1.0)), (3.7, dict(ANGRY, MouthPress=.8)))
    C = page((0, -.98, 1.33), (0, 0, 1), (0, -1, .1)); s = Sheet('ex', props.paint('Jake'), .002)
    def H(sx):
        def M(f):
            t = f / FPS; k = ease(t, 3.08, 3.42); b = ease(t, 3.05, 3.24) * (1 - ease(t, 3.24, 3.5)); piv = Matrix.Translation((0, -PH / 2, 0))
            return C @ Matrix.Translation((sx * .055 * k, .02 * k, .02 * sx * k)) @ piv @ Matrix.Rotation(R(-sx * (13 * b + 7 * k)), 4, 'Z') @ piv.inverted()
        return M
    for h, sx, side in (('L', -1, 'L'), ('R', 1, 'R')): anim(s, H(sx), h); ik(p, side, hold(H(sx), sx, y=.03)); p.grip(side, PINCH)
    rnd = random.Random(2)
    for i in range(16):                                 # paper crumbs
        o = mesh('bit', [(-.004, 0, 0), (.004, .001, 0), (.002, .007, .001)], [(0, 1, 2)], mat('bit', (.85, .84, .80), .9), smooth=False); v = V((rnd.uniform(-.35, .35), rnd.uniform(.05, .3), rnd.uniform(.0, .55))); t0 = 3.10 + i * .015
        for f in range(F0 - 1, F1 + 2):
            q = max(0, f / FPS - t0); o.location = V((0, -.98, 1.20 + i * .015)) + v * q + V((0, 0, -1.1 * q * q)); o.rotation_euler = (q * 9, q * 13 + i, q * 5); o.hide_render = q == 0; o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_euler', frame=f); o.keyframe_insert('hide_render', frame=f)
    room(seats=()); cam([(3.0, (.18, .22, 1.22), (0, -1.0, 1.38), 38), (3.10, (.16, .10, 1.22), (0, -1.0, 1.39), 40), (4.05, (-.14, .08, 1.20), (0, -1.05, 1.41), 36)], shake=.012, fstop=4, focus=(0, -1.0, 1.35), rot=-3)


def s04():
    p = prof_(0, -1.42, 180, 'm_gestic_talk_angry_01', 'xyz', offset=20, adjust={'Spine1': tw([(4.05, (0., 0., 0.)), (4.2, (10., 0., 0.))])}, step=1); speak(p, 'cheater', 1.4); emote(p, (4.05, ANGRY), (4.2, dict(ANGRY, MouthUpperUp=1, NoseSneer=1.8)), (4.92, ANGRY))
    j = tw([(4.05, 0.), (4.18, 1.)]); ik(p, 'R', lambda f: ((.17, -1.12 + .17 * j(f), 1.27 + .012 * math.sin(f * 1.7)), (-.10, 1, .10), (-1, -.22, -.15), 1), (.35, -.2, -1)); p.grip('R', {0: (50, 20, 45), 1: (4, 4, 3), 2: (72, 80, 40), 3: (76, 84, 40), 4: (78, 84, 40)})
    room(seats=()); cam([(4.05, (.05, .25, 1.30), (.06, 0, -.10), 40), (4.2, (-.08, .12, 1.36), (.05, 0, -.13), 38), (4.92, (-.10, .02, 1.36), (.05, 0, -.13), 39)], shake=.022, fstop=4, rot=5, track=p)


def s05():
    p = prof_(0, -1.42, 180, adjust={'Head': (3, -7, 0)}, step=2); emote(p, (4.92, ANGRY), (5.8, dict(ANGRY, BrowOuterUpRight=1.2, MouthPress=.7))); p.blink(6.2 * FPS)
    W_ = tw([(4.92, (.30, -1.10, 1.30)), (5.4, (.25, -1.06, 1.46))]); wob = lambda f: V(W_(f)) + V((.006 * math.sin(f * .5), 0, .004 * math.sin(f * .37))); ik(p, 'R', lambda f: (wob(f), (-.10, 0, 1), (0, 1, 0), 1), (.7, 0, -1)); p.grip('R', {**PINCH, 0: (60, 10, 14)})
    n = picture_plane('note', props.note(), .118, .078, (0, 0, 0), (0, 0, 0)); n.rotation_mode = 'QUATERNION'; n.rotation_quaternion = page((0, 0, 0), (-.06, 0, 1), (0, 1, 0)).to_quaternion()
    for f in range(F0 - 2, F1 + 3): n.location = wob(f) + V((-.012, .037, .118)); n.keyframe_insert('location', frame=f)
    room(seats=()); cam([(4.92, (.45, -.02, 1.32), (.06, -1.2, 1.45), 34), (5.5, (.26, -.18, 1.50), (.12, -1.1, 1.57), 38), (6.95, (.20, -.40, 1.58), (.16, -1.08, 1.58), 43)], fstop=5.6, focus=(.2, -1.0, 1.58))


def s06():
    sh = lambda f: (-6., 24 * math.sin((f / FPS - 7.0) * 9.5) * ease(f / FPS, 6.95, 7.25) * (1 - ease(f / FPS, 8.1, 8.45)), 0.); m = milo_(adjust={'Head': sh}, step=1); emote(m, (6.95, SHOCK), (7.4, dict(PLEAD, JawOpen=.3)), (8.0, dict(SHOCK, MouthFrown=1)))
    for side, x in (('R', -1), ('L', 1)): ik(m, side, lambda f, x=x: ((x * (.24 + .012 * math.sin(f * .6)), -.36, 1.10), (x * .25, -.15, 1), (0, -1, .1), ease(f / FPS, 6.95, 7.2)), (x * .5, 0, -1)); m.grip(side, 7)
    j = jake_(adjust={'Head': (0, 6, 0)}); emote(j, (T0, SMIRK)); mates([(-1, 1), (1, 1), (-1, 0), (1, 0)], look=(0, 0, 1.3), mood=dict(BrowInnerUp=1.2, EyeWide=.8)); room()
    cam([(6.95, (-.55, -1.25, 1.28), (0, -.08, 1.24), 38), (8.38, (.22, -1.12, 1.30), (0, -.08, 1.25), 42)], shake=.012, focus=(0, -.12, 1.28))


def s07():
    m = milo_(adjust={'Head': tw([(8.4, (0., 0., 0.)), (9.6, (0., 42., 0.))]), 'Neck': tw([(8.6, (0., 0., 0.)), (9.6, (0., 20., 0.))])}); emote(m, (T0, PLEAD), (9.3, dict(BrowDown=1.2, EyeSquint=.8, EyeLookOutLeft=1)))
    j = jake_(adjust={'Head': tw([(9.4, (10., 0., 0.)), (10.0, (0., 0., 4.))])}); emote(j, (9.5, {}), (10.1, SMIRK)); j.blink(9.7 * FPS); mates([(-1, 1), (1, 1), (0, 2), (1, 2)], look=(0, 0, 1.2)); Sheet('jx', props.paint('Milo'), .001).key(1, DESK_PAGE(ROW)); room()
    cam([(8.38, (.18, -.95, 1.28), (0, -.08, 1.25), 38), (9.25, (.32, -.80, 1.32), (.04, .1, 1.25), 36), (10.0, (.46, .30, 1.31), (.0, 1.5, 1.22), 38), (10.55, (.36, .55, 1.29), (.0, 1.5, 1.23), 42)], fstop=3, focus=tw([(8.38, (0., -.12, 1.26)), (9.3, (0., -.1, 1.26)), (9.85, (0., 1.48, 1.26))]))


def s08():
    n = lambda f: (3 + 3 * math.sin(f * 1.1) * ease(f / FPS, 10.8, 10.95) * (1 - ease(f / FPS, 11.7, 11.9)), 4., 5.); j = jake_(adjust={'Head': n, 'Spine2': lambda f: (1.2 * math.sin(f * 1.1), 0, 0)}, step=1); speak(j, 'smirk', .5); emote(j, (T0, SMIRK), (11.2, dict(SMIRK, MouthSmileRight=1.2, JawOpen=.15))); j.blink(11.5 * FPS)
    mates([(-1, 2), (0, 2), (1, 2)]); room(); cam([(10.55, (.36, .55, 1.29), (0, 1.5, 1.23), 42), (10.72, (.16, .72, 1.28), (0, 1.48, 1.235), 47), (11.92, (.05, .76, 1.27), (0, 1.48, 1.235), 50)], shake=.008, fstop=2.8, focus=(0, 1.46, 1.27), rot=-6)


def s09():
    m = milo_(adjust={'Head': lambda f: (-9., 7 * math.sin(f * .42), 0.), 'Spine1': (5, 0, 0)}, step=1); speak(m, 'notme', 1.35); emote(m, (T0, PLEAD), (13.0, dict(PLEAD, EyeWide=1.6)))
    for side, x in (('R', -1), ('L', 1)): ik(m, side, lambda f, x=x: ((x * .20, -.44, 1.0 + .025 * math.sin(f * .55)), (x * .35, -1, .35), (0, .25, 1), 1), (x * .5, 0, -1)); m.grip(side, 9)
    p = prof_(-.30, -1.55, 172); j = jake_(); emote(j, (T0, SMIRK)); mates([(1, 0), (1, 1), (-1, 1)], look=(0, 0, 1.2), mood=dict(BrowInnerUp=1)); room()
    cam([(11.92, (.55, -1.55, 1.42), (0, -.1, 1.17), 38), (13.42, (.30, -1.22, 1.36), (0, -.1, 1.20), 43)], shake=.012, focus=(0, -.12, 1.27))


def s10():
    p = prof_(0, -1.42, 180, 'm_idle_angry_02', step=1, adjust={'Head': (4, 0, 0), 'Spine1': tw([(13.42, (0., 0., 0.)), (13.6, (8., 0., 0.))])}); speak(p, 'out', 1.5); emote(p, (13.42, ANGRY), (13.6, dict(ANGRY, MouthUpperUp=1.1, NoseSneer=1.9)), (14.7, ANGRY))
    k = tw([(13.42, 0.), (13.52, 0.), (13.70, 1.)]); ik(p, 'R', lambda f: (V((.22, -1.05, 1.30)).lerp(V((.84, -1.60, 1.53)), k(f)) + V((0, 0, .006 * math.sin(f * 2.1))), V((.1, .6, .6)).lerp(V((1, -.30, .02)), k(f)), (0, -.2, -1), 1), (0, -.3, -1)); p.grip('R', {0: 40, 1: 0, 2: 74, 3: 80, 4: 82})
    room(seats=()); cam([(13.42, (-.20, .85, 1.10), (.10, 0, -.18), 34), (13.62, (.02, .62, 1.08), (.38, 0, -.19), 27), (14.92, (.12, .50, 1.12), (.38, 0, -.18), 27)], shake=.022, fstop=5.6, rot=-5, track=p)


def crouched(**k): return milo_(*MF, 0, 'm_crouch_idle', **k)


def halves(M, gap=.0, tilt=0):
    """World matrices of both halves for a page matrix function; gap/tilt are functions of frame."""
    g = gap if callable(gap) else (lambda f: gap); a = tilt if callable(tilt) else (lambda f: tilt)
    return {h: (lambda f, sx=sx: M(f) @ Matrix.Translation((sx * g(f), sx * g(f) * .12, 0)) @ Matrix.Rotation(R(-sx * a(f)), 4, 'Z')) for h, sx in (('L', -1), ('R', 1))}


def grabpage(m, sheet, H, y=-.03):
    """Milo reads the page: printed side faces him, so page-right is his right hand... which is at -x when he faces -Y."""
    for h, sx, side in (('L', -1, 'L'), ('R', 1, 'R')): anim(sheet, H[h], h); ik(m, side, hold(H[h], sx, y=y), (sx * -.3, .2, -1)); m.grip(side, PINCH)


def s11():
    x, y = MF; m = crouched(step=1, adjust={'Spine': tw([(14.92, (22., 0., 0.)), (15.6, (56., 0., 0.)), (16.08, (56., 0., 0.)), (16.8, (0., 0., 0.))]), 'Head': tw([(15.6, (-6., 0., 0.)), (16.0, (-6., 0., 0.)), (16.8, (10., 0., 0.))])}); emote(m, (T0, SAD), (16.6, SAD)); m.blink(15.6 * FPS)
    FL = {'L': pagex((x + .05, y - .50, .008), (-.55, -.83, 0), (0, 0, -1)), 'R': pagex((x - .20, y - .50, .008), (-.45, .89, 0), (0, 0, -1))}; UP = halves(lambda f: page((x - .10, y - .54, .62), (0, -.62, .8), (0, .8, .62)), .06, 5)
    s = Sheet('ex', props.paint('Jake'), .002)
    for h, sx, side, t in (('L', -1, 'L', 15.75), ('R', 1, 'R', 16.0)):
        M = lambda f, h=h, t=t: blend(FL[h], UP[h](f), ease(f / FPS, t, t + .75)); anim(s, M, h)
        ik(m, side, hold(M, sx, away=lambda f, t=t: V((0, .12, .26)) * (1 - ease(f / FPS, t - .75, t - .05))), (0, .3, .2)); m.grip(side, PINCH)
    p = prof_(x - 1.15, y - .75, 65); mates([(1, 0), (-1, 0), (1, 1)], look=(x, y, .8), mood=dict(BrowInnerUp=1.5)); room()
    cam([(14.92, (x + 1.15, y - 2.0, 1.75), (x - .05, y - .25, .62), 30), (17.0, (x + .50, y - 1.85, .86), (x - .16, y - .36, .66), 32)], fstop=4, focus=(x, y - .35, .8))


def s12():
    x, y = MF; m = crouched(step=2, adjust={'Head': tw([(17.0, (12., 0., 0.)), (17.5, (5., 0., 0.))])}); emote(m, (17.0, SAD), (17.35, SAD), (17.55, dict(SHOCK, EyeLookDown=.7, JawOpen=.55)), (18.3, dict(SHOCK, EyeLookDown=.7, JawOpen=.4))); s = Sheet('ex', props.paint('Jake'), .002)
    grabpage(m, s, halves(lambda f: page((x - .10, y - .56, .68), (0, -.62, .8), (0, .8, .62)), .06, 5)); mates([(1, 0), (-1, 0)], look=(x, y, .8), mood=dict(BrowInnerUp=1.5)); room()
    cam([(17.0, (x - .02, y - 1.42, .86), (x - .14, y - .32, .92), 42), (17.42, (x - .04, y - 1.36, .88), (x - .14, y - .32, .95), 45), (18.3, (x - .10, y - 1.15, .92), (x - .14, y - .32, .985), 56)], shake=.006, fstop=2.8, focus=(x - .14, y - .40, .98))


READ = lambda f: page((MF[0] - .10, MF[1] - .57, .66 + .003 * math.sin(f * .3)), (0, -.62, .8), (0, .8, .62))


def s13():
    x, y = MF; m = crouched(step=2); s = Sheet('ex', props.paint('Jake'), .002); grabpage(m, s, halves(READ, .035, 3), y=.03); room()
    c = V((x - .10, y - .57, .66)); u, n = V((0, -.62, .8)), V((0, .8, .62)); cam([(18.3, c + V((.25, .31, .38)), c - u * .02, 36), (20.32, c + V((.20, .24, .30)), c - u * .045, 38)], fstop=9, focus=c - u * .03, rot=-14)


def s14():
    x, y = MF; m = crouched(step=2); s = Sheet('ex', props.paint('Jake'), .002); g = tw([(20.35, .06), (21.3, 0.)]); a = tw([(20.35, 7.), (21.3, 0.)]); grabpage(m, s, halves(READ, g, a), y=-.02); room()
    c = V((x - .10, y - .57, .66)); u, n = V((0, -.62, .8)), V((0, .8, .62)); nm = c + u * .105 + V((.022, 0, 0)); hit = 23.0
    cam([(20.32, c + V((.25, .32, .40)), c - u * .02, 34), (21.35, c + V((.21, .27, .36)), c - u * .01, 34), (22.6, c + V((.12, .16, .27)), c + u * .07, 36), (hit - .05, c + V((.11, .15, .26)), c + u * .08, 37), (hit + .06, nm + n * .20, nm, 50), (23.75, nm + n * .165, nm, 50)], shake=.004, fstop=11, focus=tw([(20.32, tuple(c)), (22.6, tuple(nm)), (23.75, tuple(nm))]), rot=-3)


def s15():
    j = jake_(adjust={'Spine1': (8, 0, 0), 'Head': (16, 0, 0)}); pencil(j, lambda f: scribble(f, ROW)); Sheet('jx', props.paint('Milo'), .001).key(1, DESK_PAGE(ROW)); room()
    nm = V((-.02, ROW - .608, .765)); cam([(23.75, (.50, ROW + .42, 1.62), (0, ROW - .42, .80), 34), (25.05, (.20, ROW - .26, 1.13), nm, 44)], fstop=5.6, focus=tw([(23.75, (0., ROW - .4, .8)), (24.6, tuple(nm))]))


def s16():
    j = jake_('m_sit_table_idle_nervous_01', adjust={'Head': tw([(25.05, (14., 0., 0.)), (25.4, (-3., 14., 0.)), (25.7, (0., 14., 0.)), (25.95, (0., -14., 0.))])}, step=1); emote(j, (25.05, dict(FOCUS, MouthSmile=.6)), (25.4, dict(GUILT, EyeLookOutLeft=.8)), (26.1, dict(GUILT, EyeLookOutRight=.8))); Sheet('jx', props.paint('Milo'), .001).key(1, DESK_PAGE(ROW)); mates([(-1, 2), (0, 2), (1, 2)]); room()
    cam([(25.05, (-.42, .32, 1.32), (0, 1.45, 1.12), 36), (25.35, (-.22, .52, 1.27), (0, 1.48, 1.22), 46), (26.1, (-.12, .60, 1.27), (0, 1.48, 1.235), 50)], shake=.010, focus=(0, 1.46, 1.27), rot=4)


def s17():
    x, y = MF; m = milo_(x, y, 0, 'm_idle_neutral_01', step=2, adjust={'Head': (0, 0, 3)}); speak(m, 'his', 1.15); emote(m, (T0, dict(BrowOuterUp=.6, MouthSmileLeft=.4)), (27.7, dict(BrowOuterUp=1.1, MouthSmile=.6)), (28.6, dict(SMIRK, EyeSquint=.4))); m.blink(26.8 * FPS)
    k = tw([(26.1, 0.), (26.9, 0.), (27.35, 1.)]); M = lambda f: page((x, y - .30 - .11 * k(f), 1.12 + .15 * k(f)), (0, -.05, 1), (0, -1, .12)); H = halves(M, .003, .6); s = Sheet('ex', props.paint('Jake'), .002);
    for h, sx, side in (('L', -1, 'R'), ('R', 1, 'L')): anim(s, H[h], h); ik(m, side, hold(H[h], sx, y=-.055, read=False, out=.200)); m.grip(side, PINCH)
    mates([(1, 0), (-1, 0), (1, 1), (-1, 1)], look=(x, y, 1.5), mood=dict(BrowInnerUp=1.3, EyeWide=1, JawOpen=.4)); room()
    cam([(26.1, (x + .38, y - 1.55, 1.38), (x, y - .1, 1.46), 38), (27.0, (x + .2, y - 1.45, 1.38), (x, y - .1, 1.46), 38), (28.65, (x - .14, y - 1.42, 1.38), (x, y - .2, 1.42), 39)], fstop=5, focus=(x, y - .28, 1.45))


def s18():
    p = prof_(.35, -2.75, 0, 'm_idle_neutral_01', step=2, adjust={'Head': tw([(28.8, (0., 0., 0.)), (29.6, (0., 34., 0.))]), 'Neck': tw([(28.8, (0., 0., 0.)), (29.6, (0., 16., 0.))])}); emote(p, (28.65, ANGRY), (28.95, dict(SHOCK, JawOpen=.9, MouthStretch=.5)), (29.6, dict(SHOCK, JawOpen=.6, MouthStretch=.6)), (30.4, dict(BrowDown=1.6, EyeSquint=.9, MouthPress=1))); p.blink(29.15 * FPS)
    for t, a in ((28.65, 0), (29.2, 0), (30.7, 118)): p.root.rotation_euler = (0, 0, R(a)); p.root.keyframe_insert('rotation_euler', frame=t * FPS)
    m = milo_(-.35, -1.55, 0, 'm_idle_neutral_02'); emote(m, (T0, SMIRK)); j = jake_('m_sit_table_idle_nervous_01'); emote(j, (T0, GUILT)); mates([(1, 0), (1, 1), (-1, 1)], look=(.3, -2.7, 1.5), mood=dict(EyeWide=1, BrowInnerUp=1)); room()
    cam([(28.65, (.40, -3.80, 1.56), (0, 0, -.07), 38), (30.45, (.58, -3.66, 1.60), (.02, 0, -.06), 42)], shake=.004, track=p)


def s19():
    j = jake_('m_sit_table_idle_nervous_01', adjust={'Head': (-12, 0, 0), 'Spine2': (-6, 0, 0)}); emote(j, (T0, GUILT), (30.95, dict(GUILT, JawOpen=.3)), (31.15, dict(GUILT, MouthPress=1.5)), (31.5, GUILT)); j.blink(30.7 * FPS); p = prof_(.70, -.75, 180, 'm_walk_neutral', 'xy', loop=True, step=1); mates([(-1, 2), (0, 2), (1, 2), (-1, 1)], look=(0, 1.6, 1.2), mood=dict(BrowInnerUp=.8)); room()
    cam([(30.45, (.12, -.62, 1.50), (.10, 1.5, 1.22), 42), (31.5, (.0, -.15, 1.42), (.05, 1.48, 1.24), 46)], shake=.008, focus=(0, 1.46, 1.26), rot=6)


def s20():
    x, y = .60, .98; p = prof_(x, y, -90, step=1, adjust={'Spine1': tw([(31.5, (8., 0., 0.)), (32.0, (54., 0., 0.)), (32.2, (54., 0., 0.)), (32.9, (3., 0., 0.))]), 'Head': (8, 0, 0)}); emote(p, (T0, ANGRY), (32.8, dict(BrowInnerUp=1.4, EyeWide=1.4, BrowOuterUp=1)))
    a, b = DESK_PAGE(ROW), pagex((.14, 1.14, 1.17), (-.92, -.25, .30), (.28, -.15, .95)); M = lambda f: blend(a, b, ease(f / FPS, 32.12, 32.75)); s = Sheet('ex', props.paint('Milo', '100%'), .004); anim(s, M)
    ik(p, 'R', hold(M, -1, read=False, away=lambda f: V((.10, .02, .30)) * (1 - ease(f / FPS, 31.55, 32.05))), (.3, 0, -1)); p.grip('R', PINCH)
    j = jake_('m_sit_table_idle_nervous_01', adjust={'Head': (-6, 25, 0), 'Spine2': (-8, -4, 0)}); emote(j, (T0, GUILT)); mates([(-1, 2), (0, 2), (1, 2), (1, 1)], look=(.3, 1.2, 1.3), mood=dict(EyeWide=1, BrowInnerUp=1)); room()
    cam([(31.5, (-.80, -.40, 1.50), (.25, 1.35, 1.10), 28), (32.1, (-.66, -.36, 1.45), (.26, 1.35, 1.12), 28), (33.45, (-.42, -.62, 1.52), (.34, 1.25, 1.27), 30)], shake=.008, fstop=4)


def s21():
    p = prof_(.35, -2.5, 0, 'm_idle_neutral_01', step=2); emote(p, (T0, dict(HAPPY, EyeWide=.8)), (34.6, HAPPY)); M = lambda f: page((.35, -2.95, 1.36 + .003 * math.sin(f * .4)), (0, 0, 1), (0, -1, .08)); s = Sheet('ex', props.paint('Milo', '100%'), .006); anim(s, M)
    for side, sx in (('R', -1), ('L', 1)): ik(p, side, hold(M, sx, y=-.02, read=False)); p.grip(side, PINCH)
    room(seats=[(c, r_) for c in (-1, 0, 1) for r_ in (0, 1)]); g = V((.375, -2.95, 1.45)); cam([(33.45, (.35, -3.72, 1.42), (.35, -2.8, 1.47), 38), (33.8, (.36, -3.66, 1.42), (.36, -2.8, 1.45), 40), (34.05, (.40, -3.46, 1.46), g, 40), (35.0, (.40, -3.42, 1.46), g, 42)], shake=.006, fstop=9, focus=g, rot=-3)


def s22():
    y = -2.15; m = milo_(-.38, y, 90, 'm_idle_neutral_01', step=1, adjust={'Head': (0, -14, 0)}); p = prof_(.38, y, -90, 'm_idle_neutral_02', step=1, adjust={'Head': (6, 10, 0), 'Spine1': (5, 0, 0)}); speak(p, 'sorry', 1.15); emote(p, (T0, dict(BrowInnerUp=1.9, MouthSmile=.5)), (37.3, dict(BrowInnerUp=1.5, MouthSmile=1.1))); emote(m, (T0, dict(BrowInnerUp=.7, MouthSmile=.6)), (36.3, HAPPY)); m.blink(35.8 * FPS); p.blink(36.2 * FPS)
    z = lambda f: 1.06 + .022 * math.sin(f * .75); ik(m, 'R', lambda f: ((-.085, y - .035, z(f)), (1, .12, .02), (0, 1, 0), 1)); ik(p, 'R', lambda f: ((.085, y + .035, z(f)), (-1, -.12, .02), (0, -1, 0), 1))
    for a in (m, p): a.grip('R', {0: 16, 1: 22, 2: 24, 3: 26, 4: 28})
    mates([(-1, 0), (1, 0), (-1, 1), (1, 1), (0, 2)], look=(0, y, 1.4), mood=HAPPY); room(); cam([(35.0, (-.75, -3.95, 1.45), (0, y, 1.32), 25), (37.45, (-.25, -3.85, 1.47), (.03, y, 1.36), 26)], fstop=5.6, focus=(0, y - .1, 1.5))


def raise_hand(j, a, b, wig=True): ik(j, 'R', lambda f: ((-.24 + (.02 * math.sin(f * .7) if wig else 0), ROW - .12, 1.55), (-.05, -.1, 1), (0, -1, .1), ease(f / FPS, a, b)), (-.6, -.2, -.3)); j.grip('R', 8)


def s23():
    j = jake_('m_sit_table_idle_neutral_02', step=1, adjust={'Head': tw([(37.45, (14., 0., 0.)), (38.3, (0., 0., 0.))])}); emote(j, (T0, SAD), (38.5, GUILT)); j.blink(38.1 * FPS); raise_hand(j, 38.0, 38.65); s = Sheet('ex', props.paint('Jake'), .003)
    s.key(1, page((-.10, ROW - .50, .764), (-.2, -1, 0), (0, 0, 1)), 'L'); s.key(1, page((.10, ROW - .50, .764), (.25, -1, 0), (0, 0, 1)), 'R'); mates([(-1, 1), (1, 1), (0, 2), (1, 2), (-1, 2)], look=(0, ROW, 1.2), mood=dict(BrowOuterUp=1, MouthSmile=.7)); room()
    cam([(37.45, (.55, -.55, 1.72), (0, 1.35, .98), 34), (39.2, (.15, .08, 1.38), (-.05, 1.45, 1.25), 34)], fstop=4, focus=(0, 1.42, 1.25))


def s24():
    j = jake_('m_sit_table_idle_neutral_01', step=1, adjust={'Head': lambda f: (-2., 5 * math.sin(f * .16), 5.)}); raise_hand(j, 30, 31); speak(j, 'tape', 1.1); emote(j, (T0, GUILT), (41.2, dict(GUILT, BrowInnerUp=2)), (41.8, dict(MouthSmile=1.2, MouthStretch=.8, BrowInnerUp=2, EyeWide=.8))); j.blink(39.9 * FPS, 40.0 * FPS + 5, 41.7 * FPS)
    s = Sheet('ex', props.paint('Jake'), .004); M = lambda f: page((.05, ROW - .40, 1.06), (.12, 0, 1), (0, -1, .1)); anim(s, M, 'R'); ik(j, 'L', hold(M, 1, read=False)); j.grip('L', PINCH)
    s.key(1, page((-.02, ROW - .52, .764), (.25, -1, 0), (0, 0, 1)), 'L'); mates([(0, 2), (1, 2), (-1, 2)], look=(0, ROW, 1.2), mood=HAPPY); room()
    cam([(39.2, (.10, .22, 1.30), (0, 1.45, 1.19), 36), (42.0, (-.05, .46, 1.29), (0, 1.47, 1.20), 40)], shake=.006, fstop=4, focus=(0, 1.44, 1.27))


def s25():
    ha = lambda k: (lambda f: (2.2 * math.sin(f * .95 + k), 0, 0)); laugh = lambda i: [(42 + .165 * k, dict(MouthSmile=3, CheekSquint=1.7, EyeSquint=.9, MouthUpperUp=.15, BrowOuterUp=.3, JawOpen=.46 if (k + i) % 2 else .26)) for k in range(13)]
    m = milo_(-.29, -1.95, 24, 'm_idle_neutral_02', step=1, adjust={'Spine1': ha(0), 'Head': lambda f: (-5 + 2 * math.sin(f * .95), -6, 3)}); p = prof_(.31, -2.0, -24, 'm_idle_neutral_01', step=1, adjust={'Spine1': ha(1.5), 'Head': lambda f: (-3 + 2 * math.sin(f * .95 + 1.5), 6, -3)}); emote(m, *laugh(0)); emote(p, *laugh(1))
    j = jake_(); emote(j, (T0, dict(MouthSmile=1, BrowInnerUp=2, MouthStretch=.7))); raise_hand(j, 30, 31)
    mates(look=(0, -.5, 1.2), mood=dict(MouthSmile=3.2, CheekSquint=1.5, EyeSquint=.8, JawOpen=.4)); room(); cam([(42, (.0, -3.45, 1.46), (0, -1.9, 1.44), 28), (43.99, (.06, -3.95, 1.68), (0, -1.2, 1.26), 23)], fstop=8, focus=(0, -2.1, 1.5))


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
