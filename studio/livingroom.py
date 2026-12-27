"""Night living room set with lamp, moonlit window and couch (couch centre 0,1.45)."""
from kit import *


def build(sc):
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

