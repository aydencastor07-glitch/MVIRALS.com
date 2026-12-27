"""Test shot: 'I ordered a pizza at midnight, but the delivery guy was already inside my house.'
usage: python shot_test.py OUTDIR [--still f,f,...] [--range a b] [--res W H] [--samples n]"""
import sys, os, math, argparse, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--still'); ap.add_argument('--range', nargs=2, type=int)
ap.add_argument('--res', nargs=2, type=int, default=[720, 1280]); ap.add_argument('--step', type=int, default=1); ap.add_argument('--samples', type=int, default=24)
A = ap.parse_args()
sc = reset()
sc.render.fps = 24
sc.frame_start, sc.frame_end = 1, 168

# ---------- set ----------
wall = mat('wall', (0.055, 0.085, 0.16), .85, bump=.12, bump_scale=60)
trim = mat('trim', (0.62, 0.60, 0.58), .5)
rnd = random.Random(4)
for i in range(26):
    tone = rnd.uniform(.75, 1.2)
    box('plank', (0.195, 6, .04), mat(f'wood{i%7}', (0.20 * tone, 0.095 * tone, 0.045 * tone), .38), (-2.5 + i * .2, 0, -.02), bevel=.004)
box('wall_back', (5.4, .1, 3), wall, (0, 2.05, 1.5), bevel=0)
box('wall_left', (.1, 6, 3), wall, (-2.3, 0, 1.5), bevel=0)
box('wall_right', (.1, 6, 3), wall, (2.5, 0, 1.5), bevel=0)
box('wall_front', (5.4, .1, 3), wall, (0, -3.0, 1.5), bevel=0)
box('ceil', (5.4, 6, .1), mat('ceil', (.30, .30, .34), .9), (0, 0, 2.75), bevel=0)
box('skirt', (5.2, .03, .12), trim, (0, 1.985, .06), bevel=.008)
box('skirt2', (.03, 5.8, .12), trim, (-2.235, 0, .06), bevel=.008)
rug = lathe('rug', [(.2, 0), (1.18, 0), (1.22, .010), (1.18, .02), (.2, .02)], mat('rug', (.36, .10, .13), .95, bump=.8, bump_scale=120), None, (0, .25, .001), 64, .78, subsurf=1)
lathe('rug2', [(.2, 0), (.88, 0), (.9, .004), (.88, .008), (.2, .008)], mat('rugb', (.55, .40, .28), .95, bump=.8, bump_scale=120), None, (0, .25, .019), 64, .78, subsurf=1)

# couch
co = empty('couch', (0, 1.45, 0))
cm = mat('couch', (.045, .20, .19), .85, bump=.35, bump_scale=260)
box('c_base', (1.9, .82, .24), cm, (0, 0, .22), co, .05)
for x in (-.43, .43):
    box('c_seat', (.84, .74, .17), cm, (x, -.06, .385), co, .06)
    box('c_back', (.84, .20, .52), cm, (x, .30, .69), co, .08, (R(-9), 0, 0))
for x in (-.99, .99):
    box('c_arm', (.20, .86, .56), cm, (x, 0, .36), co, .08)
    for y in (-.33, .33):
        box('c_leg', (.05, .05, .1), mat('dark', (.03, .02, .015), .5), (x * .92, y, .05), co, .01)
pl = mat('pillow', (.85, .52, .10), .85, bump=.4, bump_scale=300)
p = ball('pillow', .2, pl, co, (-.68, .02, .63), (1, .42, 1)); p.rotation_euler = (R(-18), R(20), R(14))

# window with night sky and moon on the left of the back wall
wx, wz = -1.52, 1.68
box('w_sky', (.92, .02, 1.12), mat('sky', (.018, .045, .16), .9, emit=1.0), (wx, 1.985, wz), bevel=0)
ball('w_moon', .11, mat('moon', (1, .93, .72), .9, emit=5), None, (wx + .16, 1.97, wz + .26), (1, .05, 1))
for dx, dz, sx, sz in ((-.48, 0, .07, 1.22), (.48, 0, .07, 1.22), (0, .58, 1.03, .07), (0, -.58, 1.12, .08), (0, 0, .035, 1.12), (0, 0, .92, .035)):
    box('w_fr', (sx, .07, sz), trim, (wx + dx, 1.95, wz + dz), bevel=.01)
cur = mat('curtain', (.30, .07, .10), .9, bump=.3, bump_scale=200)
for s in (-1, 1):
    tube('curtain', [[((wx + s * (.50 + .05 * i), 1.90 + .025 * (i % 2), 2.38), 1), ((wx + s * (.50 + .05 * i), 1.90, 1.5), 1), ((wx + s * (.52 + .055 * i), 1.90 + .02 * (i % 2), .72), 1.1)] for i in range(5)], .036, cur)
tube('rod', [[((wx - .85, 1.89, 2.40), 1), ((wx, 1.89, 2.40), 1), ((wx + .85, 1.89, 2.40), 1)]], .014, mat('brass', (.75, .50, .20), .3, 1))

# framed posters, lamp, plant, side table
for x, z, w, h, c in ((-.25, 1.78, .46, .60, (.62, .22, .12)), (.42, 1.88, .38, .38, (.12, .32, .36))):
    box('fr', (w, .035, h), mat('frame', (.04, .03, .03), .4), (x, 1.975, z), bevel=.008)
    box('art', (w - .07, .01, h - .07), mat(f'art{x}', c, .7), (x, 1.955, z), bevel=0)
moon_shape('art_moon', .12, mat('artmoon', (.95, .80, .45), .7), None, (-.25, 1.945, 1.80), (0, R(25), 0))
ball('art_ball', .10, mat('artball', (.92, .72, .40), .7), None, (.42, 1.948, 1.88), (1, .03, 1))
lx, ly = 1.42, 1.62
lathe('lamp_base', [(.02, 0), (.15, 0), (.16, .012), (.15, .028), (.02, .035)], mat('brass', (0, 0, 0)), None, (lx, ly, 0))
tube('lamp_pole', [[((lx, ly, .02), 1), ((lx, ly, .8), 1), ((lx, ly, 1.50), 1)]], .012, mat('brass', (0, 0, 0)))
shade = lathe('shade', [(.21, 0), (.205, .01), (.14, .27), (.145, .28)], mat('shade', (1, .62, .28), .8, emit=2.6), None, (lx, ly, 1.42), subsurf=0)
pot = lathe('pot', [(.09, 0), (.10, .01), (.13, .22), (.14, .23), (.12, .235), (.11, .2)], mat('pot', (.70, .32, .18), .7), None, (1.98, 1.6, 0))
leaf = mat('leaf', (.05, .22, .07), .45)
for i in range(16):
    a = i * 2.4; l = .28 + .22 * rnd.random(); h = .45 + .5 * rnd.random()
    q = Vector((1.98 + l * math.cos(a) * .9, 1.55 + l * math.sin(a) * .75, .2 + h))
    b0 = Vector((1.98, 1.6, .2))
    tube('leaf', [[(b0, .16), (b0.lerp(q, .5) + Vector((0, 0, .14)), .5), (q, 2.3), (q + Vector((math.cos(a) * .10, math.sin(a) * .08, -.07)), .05)]], .020, leaf)

# ---------- lights ----------
def light(kind, loc, power, color, size=.5, target=None):
    d = bpy.data.lights.new('l', kind); d.energy = power; d.color = color
    if kind == 'AREA': d.size = size
    else: d.shadow_soft_size = size
    o = link(bpy.data.objects.new('l', d)); o.location = loc
    if target: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o
light('POINT', (lx, ly - .02, 1.60), 26, (1, .60, .28), .10)
light('POINT', (lx, ly - .32, 1.36), 16, (1, .60, .28), .10)
light('AREA', (-1.9, -.4, 2.3), 60, (.30, .45, 1), 1.0, (0, .6, .9))        # moonlight rim
light('AREA', (1.7, -2.2, 2.3), 34, (1, .74, .52), 1.4, (0, .3, 1.1))       # soft warm key
light('AREA', (-1.2, -2.6, 1.6), 12, (.45, .52, 1), 1.6, (0, .3, 1.1))      # cool fill
w = bpy.data.worlds.new('w'); sc.world = w; w.use_nodes = True
bg = next((n for n in w.node_tree.nodes if n.type == 'BACKGROUND'), None)
if bg: bg.inputs[0].default_value = (.02, .03, .07, 1); bg.inputs[1].default_value = .6

# ---------- characters ----------
milo = Character('milo', mat('skinM', (.80, .46, .31), .48, sss=.18), mat('hoodie', (.17, .055, .42), .9, bump=.5, bump_scale=320),
                 mat('jeans', (.035, .055, .12), .85, bump=.4, bump_scale=420), mat('yellow', (.95, .58, .03), .45),
                 mat('hairM', (.013, .011, .018), .42), mat('irisM', (.30, .15, .05), .15, coat=1),
                 streak=mat('silver', (.72, .74, .82), .35), seed=3)
moon_shape('emblem', .062, mat('emblem', (1, .72, .08), .6), milo.chest, (0, -.128, .235), (R(3), R(25), 0), .012)
milo.root.location = (0, -.55, .0)
guy = Character('guy', mat('skinG', (.78, .60, .50), .5, sss=.18), mat('red', (.62, .025, .02), .75, bump=.3, bump_scale=320),
                mat('blackp', (.02, .02, .025), .85), mat('grey', (.16, .16, .18), .5), mat('hairG', (.16, .06, .02), .45),
                mat('irisG', (.10, .42, .30), .15, coat=1), seed=8, hood=False, cap=mat('red', (0, 0, 0)), hair_len=.55, slim=.86, ears=1.7)
text('PIZZA', .062, mat('white', (.92, .90, .84), .6), (0, -.243, .172), (R(72), 0, 0), guy.head)
guy.root.location = (.12, 1.30, .02)
guy.sit(1)
# pizza box on his lap
pz = empty('pbox', (0, -.235, .115), guy.hips)
card = mat('card', (.66, .46, .27), .85, bump=.2, bump_scale=90)
box('pb', (.40, .36, .05), card, (0, 0, 0), pz, .006)
box('pbl', (.408, .368, .012), card, (0, 0, .028), pz, .004)
text('PIZZA', .10, mat('redink', (.65, .05, .03), .8), (0, .02, .036), (0, 0, 0), pz)
for s, k in ((-1, 'R'), (1, 'L')):
    guy.set_arm(k, (s * .285, -.05, .16), (s * .222, -.235, .085), (-75, s * 8, s * -6), 1)
guy.face(1, lid=.62, low=.85, brow_up=.012, brow_tilt=-10, line='smile')
guy.look(1, (0, 0, 0), (0, 0))

# Milo's phone, in his right hand
ph = empty('phone', (0, 0, 0), milo.hand['R'])
box('ph', (.012, .076, .150), mat('phonebody', (.03, .03, .035), .3), (0, 0, 0), ph, .010)
box('ph_s', (.002, .068, .140), mat('screen', (.55, .78, 1), .3, emit=2.2), (.0068, 0, 0), ph, .008)
ph.location = (.030, -.004, -.045)
pl_ = bpy.data.lights.new('phl', 'AREA'); pl_.energy = .55; pl_.color = (.55, .78, 1); pl_.size = .1
plo = link(bpy.data.objects.new('phl', pl_), ph); plo.location = (.02, 0, 0); plo.rotation_euler = (0, R(-90), 0)

# ---------- animation ----------
M = milo
phone_arm = ((-.235, -.045, .165), (-.085, -.275, .275), (155, 0, 78))
M.stand(1)
for f, dz in ((1, 0), (24, .006), (48, 0), (66, .004)):
    M.set_arm('R', phone_arm[0], (phone_arm[1][0], phone_arm[1][1], phone_arm[1][2] + dz), phone_arm[2], f)
M.look(1, (16, 0, -6), (12, -4)); M.look(40, (18, 3, -8), (13, -6)); M.look(66, (17, 2, -6), (12, -4))
M.face(1, lid=.60, line='smile'); M.face(28, lid=.60, line='smile'); M.face(31, lid=.02, line='smile'); M.face(34, lid=.60, line='smile'); M.face(64, lid=.60, line='smile')
# he senses something: eyes first, then the head
M.look(70, (12, 0, -4), (0, 30)); M.look(76, (2, -3, 8), (0, 34)); M.look(84, (-2, -4, 26), (0, 20)); M.look(112, (-2, -5, 28), (0, 20))
M.face(68, lid=.98, brow_up=.022, brow_tilt=14, line='smile')
M.face(69, lid=1.0, brow_up=.026, brow_tilt=16, mouth=(.55, .30)); M.face(80, lid=1.05, brow_up=.032, brow_tilt=18, mouth=(.80, .72)); M.face(112, lid=1.05, brow_up=.032, brow_tilt=18, mouth=(.86, .84))
M.set_arm('R', (-.25, -.04, .19), (-.10, -.285, .315), phone_arm[2], 78)
M.key(M.chest, 68, rot=(0, 0, 0)); M.key(M.chest, 78, rot=(-6, 0, 8)); M.key(M.chest, 112, rot=(-7, 0, 9))
# delivery guy: slow tilt, blink, then grin
G = guy
G.look(112, (4, 0, 0), (-2, 0)); G.look(134, (4, 0, 0), (-2, 0)); G.look(150, (6, 14, 0), (-4, 0)); G.look(168, (6, 16, 0), (-4, 0))
for f, l in ((124, .62), (127, .0), (130, .62), (146, .62), (156, .90), (168, .92)):
    G.face(f, lid=l, low=.85, brow_up=.012 if f < 150 else .03, brow_tilt=-10, line='smile')

# ---------- cameras ----------
def cam(name, keys, lens):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_fit = 'VERTICAL'; c.sensor_height = 36
    c.dof.use_dof = True; c.dof.aperture_fstop = 2.8
    o = link(bpy.data.objects.new(name, c)); o.rotation_mode = 'QUATERNION'
    pq = None
    for f, loc, tgt in keys:
        o.location = loc
        q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y')
        if pq and q.dot(pq) < 0: q.negate()
        pq = q; o.rotation_quaternion = q
        c.dof.focus_distance = (Vector(tgt) - Vector(loc)).length - .15
        o.keyframe_insert('location', frame=f); o.keyframe_insert('rotation_quaternion', frame=f); c.dof.keyframe_insert('focus_distance', frame=f)
    return o
c1 = cam('A', [(1, (.75, -2.55, 1.30), (0, -.55, 1.12)), (66, (.28, -2.05, 1.38), (0, -.55, 1.24))], 42)
c2 = cam('B', [(67, (-.25, -1.95, 1.36), (0, -.55, 1.32)), (78, (-.06, -1.66, 1.38), (.02, -.55, 1.36)), (112, (.02, -1.50, 1.38), (.02, -.55, 1.37))], 40)
c3 = cam('C', [(113, (-.55, -1.35, 1.40), (.12, 1.2, .95)), (124, (-.25, -.75, 1.25), (.12, 1.2, .98)), (168, (.08, -.02, 1.20), (.12, 1.2, 1.12))], 38)
for f, c in ((1, c1), (67, c2), (113, c3)):
    mk = sc.timeline_markers.new(c.name, frame=f); mk.camera = c
sc.camera = c1
# Milo leaves frame for the reverse shot
for f, h in ((1, False), (112, False), (113, True)):
    for o in [milo.root, *milo.root.children_recursive]:
        if o.type == 'EMPTY' or 'smile' in o.name or 'frown' in o.name: continue
        o.hide_render = h; o.keyframe_insert('hide_render', frame=f)
for k, o in milo.smile.items():
    o.hide_render = True; o.keyframe_insert('hide_render', frame=113)

# ---------- render ----------
r = sc.render
r.engine = 'CYCLES'; cy = sc.cycles
cy.samples = A.samples; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04
cy.use_denoising = True; cy.max_bounces = 5; cy.diffuse_bounces = 3; cy.glossy_bounces = 2; cy.sample_clamp_indirect = 4
r.use_persistent_data = True; r.use_motion_blur = True; r.motion_blur_shutter = .35
r.resolution_x, r.resolution_y = A.res
try: sc.view_settings.look = 'AgX - Medium High Contrast'
except TypeError: print('look fallback')
sc.view_settings.exposure = .35
r.image_settings.file_format = 'PNG'
os.makedirs(A.out, exist_ok=True)
import time
frames = [int(x) for x in A.still.split(',')] if A.still else range(A.range[0], A.range[1] + 1) if A.range else []
for f in frames[::1] if A.still else list(frames)[::A.step]:
    fp = os.path.abspath(f'{A.out}/{f:04d}.png')
    if not A.still and os.path.exists(fp): continue
    t = time.time(); sc.frame_set(f); r.filepath = fp
    bpy.ops.render.render(write_still=True); print('FRAME', f, round(time.time() - t, 1), flush=True)
