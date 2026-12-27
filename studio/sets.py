"""Night-time sets for Midnight Tales: living room, hallway, closet, street.
glTF models come from KhronosGroup/glTF-Sample-Assets (CC-BY 4.0 / CC0): see CREDITS.md"""
import os, random
from kit import *
GLB = os.environ.get('GLB_DIR', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'build', 'glb'))


def model(name, loc=(0, 0, 0), yaw=0, scale=1.0, skip=()):
    old = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{GLB}/{name}.glb')
    e = empty(name + '_at')
    for o in [o for o in bpy.data.objects if o not in old and o != e]:
        if any(s in o.name for s in skip): bpy.data.objects.remove(o, do_unlink=True)
        elif o.parent is None: o.parent = e
    e.location, e.rotation_euler, e.scale = loc, (0, 0, R(yaw)), (scale,) * 3
    return e


def light(kind, loc, power, color=(1, 1, 1), size=.5, target=None):
    d = bpy.data.lights.new('l', kind); d.energy = power; d.color = color
    if kind == 'AREA': d.size = size
    else: d.shadow_soft_size = size
    o = link(bpy.data.objects.new('l', d)); o.location = loc
    if target: o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def world(color=(.02, .03, .07), k=.6):
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True
    b = next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND')
    b.inputs[0].default_value = (*color, 1); b.inputs[1].default_value = k


def planks(name, tone, sx=7.0, rough=.35):
    """Procedural floorboards / siding: brick texture for boards, stretched noise for grain."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, tone, rough); nt = m.node_tree; N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    tc = N.new('ShaderNodeTexCoord'); mp = N.new('ShaderNodeMapping'); L.new(tc.outputs['Object'], mp.inputs[0])
    br = N.new('ShaderNodeTexBrick'); L.new(mp.outputs[0], br.inputs['Vector'])
    for k, v in (('Scale', 1), ('Mortar Size', .0035), ('Brick Width', 1.7), ('Row Height', 1 / sx)): br.inputs[k].default_value = v
    br.inputs['Color1'].default_value = (*[c * .75 for c in tone], 1); br.inputs['Color2'].default_value = (*[c * 1.3 for c in tone], 1); br.inputs['Mortar'].default_value = (*[c * .12 for c in tone], 1)
    g = N.new('ShaderNodeTexNoise'); st = N.new('ShaderNodeMapping'); st.inputs['Scale'].default_value = (2.2, 38, 38); L.new(tc.outputs['Object'], st.inputs[0]); L.new(st.outputs[0], g.inputs['Vector']); g.inputs['Detail'].default_value = 5
    mr = N.new('ShaderNodeMapRange'); L.new(g.outputs[0], mr.inputs[0]); mr.inputs['To Min'].default_value = .55; mr.inputs['To Max'].default_value = 1.35
    v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; L.new(br.outputs['Color'], v.inputs[0]); L.new(mr.outputs[0], v.inputs['Scale']); L.new(v.outputs[0], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .25; bp.inputs['Distance'].default_value = .004; L.new(v.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    return m


def door(loc, yaw=0, color=(.20, .045, .03), ajar=0.0):
    """Panelled door in a trimmed frame. Local -Y faces the viewer; hinge on the left."""
    e = empty('door', loc); e.rotation_euler = (0, 0, R(yaw))
    tr = mat('trim', (.62, .59, .54), .5); dm = mat('door%s' % (color,), color, .42, coat=.2)
    for x in (-.52, .52): box('jamb', (.10, .16, 2.15), tr, (x, 0, 1.075), e, .012)
    box('head', (1.22, .17, .12), tr, (0, 0, 2.19), e, .012)
    h = empty('hinge', (-.46, 0, 0), e); h.rotation_euler = (0, 0, R(ajar))
    box('leaf', (.92, .045, 2.10), dm, (.46, 0, 1.06), h, .006)
    for z, hh in ((1.60, .72), (.62, .80)):
        for x in (.26, .66):
            for y in (-.026, .026):
                box('pan', (.30, .016, hh), dm, (x, y, z), h, .012); box('pan2', (.22, .024, hh - .09), dm, (x, y, z), h, .010)
    br = mat('brass', (.75, .50, .20), .28, 1)
    for y in (-.065, .065): ball('knob', .031, br, h, (.85, y, 1.02))
    box('plate', (.05, .054, .16), br, (.85, 0, 1.03), h, .004)
    return e, h


def picture(x, y, z, w, h, col, yaw=0, art='moon'):
    e = empty('pic', (x, y, z)); e.rotation_euler = (0, 0, R(yaw))
    box('fr', (w, .035, h), mat('frame', (.05, .028, .015), .35, coat=.3), (0, 0, 0), e, .010)
    box('mat', (w - .06, .01, h - .06), mat('passe', (.62, .58, .50), .8), (0, -.016, 0), e, 0)
    box('art', (w - .16, .01, h - .16), mat(f'art{col}', col, .7), (0, -.019, 0), e, 0)
    k = min(w, h) * .20
    if art == 'moon': moon_shape('am', k, mat('artmoon', (.90, .72, .36), .6), e, (0, -.027, h * .06), (0, R(25), 0))
    else:
        for i in range(3): ball('hill', k * (1.3 - .2 * i), mat(f'hill{i}', (.05 + .06 * i, .09 + .05 * i, .10 + .03 * i), .8), e, ((i - 1) * k * .75, -.026 - .002 * i, -h * .16), (1, .02, .7))


def lamp(loc, k=1.0):
    x, y, _ = loc; br = mat('brass', (.75, .50, .20), .28, 1)
    lathe('lbase', [(.02, 0), (.15, 0), (.16, .012), (.15, .028), (.02, .035)], br, None, (x, y, 0))
    tube('lpole', [[((x, y, .02), 1), ((x, y, .8), 1), ((x, y, 1.5), 1)]], .012, br)
    sh = lathe('shade', [(.21, 0), (.205, .01), (.14, .27), (.145, .28)], mat('shade', (1, .56, .22), .8, emit=2.4 * k), None, (x, y, 1.42), subsurf=0)
    return [light('POINT', (x, y - .02, 1.78), 30 * k, (1, .60, .28), .10), light('POINT', (x, y - .05, 1.34), 26 * k, (1, .60, .28), .10)], sh


def living():
    """Couch at (0,1.5) facing -Y; door in the right-hand wall; window back left."""
    wall = mat('wallp', (.075, .115, .16), .85, bump=.10, bump_scale=60); tr = mat('trim', (.62, .59, .54), .5); wain = mat('wain', (.11, .15, .19), .55)
    box('floor', (6, 6.5, .04), planks('oak', (.24, .115, .05)), (0, -.6, -.02), bevel=0)
    for n, s, l in (('b', (6, .1, 3), (0, 2.15, 1.5)), ('l', (.1, 6.6, 3), (-2.6, -.8, 1.5)), ('r', (.1, 6.6, 3), (2.7, -.8, 1.5)), ('f', (6, .1, 3), (0, -3.8, 1.5))): box('w' + n, s, wall, l, bevel=0)
    box('ceil', (6, 6.6, .1), mat('ceil', (.36, .35, .34), .9), (0, -.8, 2.75), bevel=0)
    box('crown', (5.3, .09, .11), tr, (0, 2.06, 2.64), bevel=.03); box('skirt', (5.3, .035, .16), tr, (0, 2.085, .08), bevel=.01); box('rail', (5.3, .045, .05), tr, (0, 2.08, .92), bevel=.012)
    for i in range(9): box('panel', (.48, .02, .60), wain, (-2.3 + i * .58, 2.09, .53), bevel=.008)
    for x in (-2.53, 2.63): box('skirt', (.035, 6, .16), tr, (x, -.8, .08), bevel=.01)
    model('SheenWoodLeatherSofa', (0, 1.45, 0), 0, .80)
    model('DiffuseTransmissionPlant', (-1.55, 1.55, 0), 30, 1.35, ('firefly',))
    model('DiffuseTransmissionPlant', (2.10, 1.05, 0), 200, 1.05, ('firefly',))
    for i, (r_, c) in enumerate(((1.45, (.22, .035, .045)), (1.30, (.52, .36, .20)), (1.22, (.19, .03, .05)), (.55, (.52, .36, .20)), (.49, (.10, .05, .12)))):
        lathe('rug', [(.01, 0), (r_ - .02, 0), (r_, .004), (r_ - .02, .008), (.01, .008)], mat(f'rug{i}', c, .95, bump=.9, bump_scale=150), None, (0, .1, .001 + .004 * i), 72, .74, subsurf=0)
    # window with the moon
    wx, wz = -1.62, 1.72
    box('sky', (.92, .02, 1.12), mat('sky', (.012, .035, .13), .9, emit=1.0), (wx, 2.09, wz), bevel=0)
    ball('moon', .10, mat('moon', (1, .93, .72), .9, emit=5), None, (wx + .16, 2.075, wz + .26), (1, .05, 1))
    for dx, dz, sx, sz in ((-.48, 0, .08, 1.24), (.48, 0, .08, 1.24), (0, .60, 1.08, .09), (0, -.60, 1.20, .09), (0, 0, .035, 1.12), (0, 0, .92, .035)): box('wf', (sx, .08, sz), tr, (wx + dx, 2.06, wz + dz), bevel=.012)
    cur = mat('curtain', (.24, .045, .06), .9, bump=.3, bump_scale=200)
    for s in (-1, 1): tube('curtain', [[((wx + s * (.50 + .05 * i), 2.0 + .03 * (i % 2), 2.42), 1), ((wx + s * (.50 + .05 * i), 2.0, 1.5), 1), ((wx + s * (.52 + .055 * i), 2.0 + .02 * (i % 2), .35), 1.1)] for i in range(6)], .036, cur)
    tube('rod', [[((wx - .9, 1.98, 2.44), 1), ((wx, 1.98, 2.44), 1), ((wx + .9, 1.98, 2.44), 1)]], .014, mat('brass', (.75, .50, .20), .28, 1))
    picture(-.42, 2.08, 1.70, .56, .72, (.10, .13, .30)); picture(.30, 2.08, 1.82, .50, .42, (.42, .20, .09), art='hills'); picture(.32, 2.08, 1.36, .36, .30, (.06, .20, .20), art='hills')
    ls, shade = lamp((1.50, 1.72, 0))
    ls += [light('AREA', (1.9, -2.6, 2.4), 62, (1, .76, .54), 1.3, (0, .3, 1.1)), light('AREA', (-2.2, -.2, 2.3), 55, (.34, .48, 1), .9, (0, .6, .9)), light('AREA', (-1.6, -2.9, 1.7), 13, (.5, .58, 1), 1.6, (0, .3, 1.1))]
    world()
    return ls, shade


def hallway(col=(.20, .045, .03), ajar=0.0):
    """Corridor along Y, door at y=2.4 facing -Y, open at the camera end."""
    wall = mat('hall', (.17, .13, .085), .85, bump=.1, bump_scale=60); tr = mat('trim', (.62, .59, .54), .5)
    box('floor', (6, 9, .04), planks('oak', (.24, .115, .05)), (0, -1.5, -.02), bevel=0)
    for x in (-1.15, 1.15):
        box('hw', (.1, 9, 3), wall, (x * 1.045, -1.5, 1.5), bevel=0); box('hs', (.035, 9, .16), tr, (x * .985, -1.5, .08), bevel=.01); box('hr', (.045, 9, .05), tr, (x * .985, -1.5, .95), bevel=.012)
    box('endL', (.75, .1, 3), wall, (-.90, 2.45, 1.5), bevel=0); box('endR', (.75, .1, 3), wall, (.90, 2.45, 1.5), bevel=0); box('endT', (1.2, .1, .8), wall, (0, 2.45, 2.62), bevel=0)
    box('far', (3, .1, 3), wall, (0, -5.9, 1.5), bevel=0); box('ceil', (3, 9, .1), mat('ceil', (.36, .35, .34), .9), (0, -1.5, 2.75), bevel=0)
    box('runner', (.95, 7.2, .012), mat('runner', (.20, .03, .045), .95, bump=.9, bump_scale=150), (0, -1.6, .008), bevel=.004)
    for x in (-.41, .41): box('rs', (.04, 7.2, .013), mat('rug1', (.52, .36, .20), .95), (x, -1.6, .010), bevel=.003)
    d = door((0, 2.42, 0), 0, col, ajar)
    box('night', (2.2, .02, 2.6), mat('nightsky', (.008, .018, .06), 1, emit=.8), (0, 5.2, 1.3), bevel=0)
    for y, s in ((.9, 1), (-1.0, -1), (-3.0, 1)):
        picture(-1.125 * s, y, 1.62, .46, .58, (.10, .13, .30) if s > 0 else (.42, .20, .09), 90 * s, 'moon' if s > 0 else 'hills')
        x = 1.06 * s
        lathe('sconce', [(.05, 0), (.075, .02), (.095, .17), (.09, .17)], mat('shade2', (1, .60, .27), .8, emit=5), None, (x, y, 1.78), subsurf=0)
        light('POINT', (x * .86, y, 1.92), 17, (1, .62, .32), .08)
    model('DiffuseTransmissionPlant', (.82, 1.95, 0), 80, .95, ('firefly',))
    light('AREA', (0, .4, 2.6), 16, (1, .80, .60), .8, (0, .4, 0)); light('AREA', (0, -3.5, 2.6), 16, (1, .80, .60), .8, (0, -3.5, 0))
    world()
    return d


def closet():
    """Tight wardrobe, open toward -Y (camera side); clothes hang behind and beside."""
    w = planks('cedar', (.13, .062, .032), 8, .6)
    for s, l, r_ in (((1.7, .05, 2.4), (0, .95, 1.2), 0), ((.05, 1.8, 2.4), (-.80, .1, 1.2), 0), ((.05, 1.8, 2.4), (.80, .1, 1.2), 0), ((1.7, 1.9, .05), (0, .1, -.02), 0), ((1.7, 1.9, .05), (0, .1, 2.3), 0)): box('cw', s, w, l, bevel=0)
    tube('rail', [[((-.8, .62, 1.92), 1), ((0, .62, 1.92), 1), ((.8, .62, 1.92), 1)]], .014, mat('steel', (.6, .6, .6), .25, 1))
    rnd = random.Random(5); cols = [(.30, .05, .05), (.05, .10, .22), (.32, .24, .12), (.05, .16, .10), (.20, .20, .22), (.22, .06, .20)]
    for i, x in enumerate([-.70, -.58, -.46, -.35, .36, .47, .58, .70]):
        c = cols[i % 6]; m = mat(f'cl{i%6}', c, .92, bump=.5, bump_scale=240); L = rnd.uniform(.75, 1.05)
        lathe('coat', [(.02, 0), (.05, -.02), (.21, -.10), (.235, -.20), (.215, -.45), (.24, -L), (.20, -L + .004)], m, None, (x, .60, 1.86), 28, 1.0,
              warp=lambda v: Vector((v.x * .22 * (1 + .25 * math.sin(v.y * 60 + v.z * 5)), v.y, v.z)), subsurf=1)
    for i, x in enumerate((-.55, -.30, .30, .56)):
        box('shoebox', (.22, .30, .13), mat(f'sb{i}', cols[(i * 2 + 1) % 6], .7), (x, .72, .075), bevel=.006)
    light('AREA', (.35, -1.6, 1.8), 5, (.40, .52, 1), .5, (0, .2, .9))
    world((.01, .015, .04), .3)


def tree(x, y, h, seed=1):
    rnd = random.Random(seed); bark = mat('bark', (.05, .032, .02), .95, bump=1, bump_scale=30)
    st = [[((x, y, -.1), 1.6), ((x + .1, y, h * .3), 1.1), ((x, y + .1, h * .62), .7)]]
    tips = []
    for i in range(9):
        a = i * 2.4; r_ = h * rnd.uniform(.16, .30); z = h * rnd.uniform(.60, .95); p = Vector((x + r_ * math.cos(a), y + r_ * math.sin(a), z)); tips.append(p)
        st.append([((x, y, h * rnd.uniform(.34, .5)), .6), ((x + (p.x - x) * .5, y + (p.y - y) * .5, z * .82), .4), (tuple(p), .12)])
    tube('trunk', st, .11 * h / 5, bark)
    vs, fs = [], []
    for p in tips + [Vector((x, y, h * .92))]:
        for _ in range(420):
            d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, .75))).normalized() * h * .15 * rnd.random() ** .4
            c = p + d; u = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * .07; v = u.orthogonal().normalized() * .04
            n = len(vs); vs += [c - u, c + v, c + u, c - v]; fs.append((n, n + 1, n + 2, n + 3))
    mesh('leaves', vs, fs, mat('tleaf', (.035, .10, .03), .6), smooth=False)


def bush(x, y, r_, seed=1):
    rnd = random.Random(seed); vs, fs = [], []
    for _ in range(1500):
        d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), abs(rnd.gauss(0, .8)))).normalized() * r_ * rnd.uniform(.75, 1)
        c = Vector((x, y, .02)) + d; u = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * .045; v = u.orthogonal().normalized() * .028
        n = len(vs); vs += [c - u, c + v, c + u, c - v]; fs.append((n, n + 1, n + 2, n + 3))
    mesh('bush', vs, fs, mat('tleaf', (0, 0, 0)), smooth=False)


def street():
    """Suburban house at night, car with a pizza sign at the kerb. House front at y=4."""
    grass = mat('lawn', (.030, .075, .022), .95, bump=1, bump_scale=45); side = planks('siding', (.36, .40, .46), 5.5, .7)
    box('lawn', (60, 40, .1), grass, (0, 14, -.05), bevel=0)
    vs, fs = [], []; rnd = random.Random(2)
    for _ in range(45000):
        x, y = rnd.uniform(-7, 7), rnd.uniform(-3.1, 3.6)
        if abs(x - .9) < .65: continue
        a = rnd.uniform(0, 6.3); w = .006; hh = rnd.uniform(.05, .11); n = len(vs); dx, dy = math.cos(a) * w, math.sin(a) * w; lx, ly = rnd.gauss(0, .025), rnd.gauss(0, .025)
        vs += [Vector((x - dx, y - dy, 0)), Vector((x + dx, y + dy, 0)), Vector((x + lx, y + ly, hh))]; fs.append((n, n + 1, n + 2))
    mesh('blades', vs, fs, mat('blade', (.05, .14, .03), .7), smooth=False)
    conc = mat('conc', (.30, .29, .28), .9, bump=.6, bump_scale=60)
    box('path', (1.2, 7.4, .06), conc, (.9, .4, .0), bevel=.01); box('walk', (60, 1.5, .10), conc, (0, -4.0, .0), bevel=.02); box('kerb', (60, .16, .14), conc, (0, -4.85, 0), bevel=.02)
    box('road', (60, 8, .02), mat('road', (.035, .035, .040), .55, bump=1, bump_scale=140), (0, -8.9, -.07), bevel=0)
    for i in range(-6, 7): box('dash', (1.6, .12, .004), mat('paint', (.6, .55, .35), .7), (i * 3.2, -8.8, -.056), bevel=0)
    # house
    box('body', (9, 6, 3.1), side, (0, 7, 1.65), bevel=0)
    tr = mat('trimx', (.70, .68, .64), .5); warm = mat('winlit', (1, .60, .26), .8, emit=3.2); roof = planks('roof', (.075, .06, .065), 6, .9)
    for s in (-1, 1):
        o = box('roof', (10, 4.4, .14), roof, (0, 7 + s * 1.85, 4.12), rot=(R(-s * 26), 0, 0), bevel=.01)
    mesh('gable', [(-4.5, 4, 3.2), (-4.5, 10, 3.2), (-4.5, 7, 4.75), (4.5, 4, 3.2), (4.5, 10, 3.2), (4.5, 7, 4.75)], [(0, 1, 2), (3, 5, 4)], side, smooth=False)
    box('chim', (.7, .7, 1.8), mat('brick', (.22, .07, .05), .9, bump=.8, bump_scale=40), (2.8, 7.6, 5.0), bevel=.02)
    for x in (-2.6, 3.2):
        box('win', (1.5, .04, 1.3), warm, (x, 3.985, 1.85), bevel=0)
        for dx, dz, sx, sz in ((-.78, 0, .11, 1.5), (.78, 0, .11, 1.5), (0, .70, 1.72, .12), (0, -.70, 1.8, .12), (0, 0, .05, 1.3), (0, 0, 1.5, .05)): box('wf', (sx, .1, sz), tr, (x + dx, 3.95, 1.85 + dz), bevel=.01)
        light('AREA', (x, 3.8, 1.9), 45, (1, .60, .28), 1.2, (x, -1, 0)); bush(x - .5, 3.45, .55, int(x * 10)); bush(x + .5, 3.5, .45, int(x * 7))
    door((.9, 3.96, .12), 0); box('porch', (2.6, 1.6, .16), conc, (.9, 3.2, .06), bevel=.02)
    box('awn', (2.8, 1.7, .10), roof, (.9, 3.2, 2.62), rot=(R(8), 0, 0), bevel=.01)
    for x in (-.30, 2.1): box('post', (.11, .11, 2.5), tr, (x, 2.5, 1.35), bevel=.012)
    light('POINT', (.9, 3.3, 2.35), 40, (1, .70, .40), .08); ball('bulb', .06, mat('bulb', (1, .75, .45), .5, emit=14), None, (.9, 3.4, 2.42))
    tree(-5.4, 1.2, 5.6, 3); tree(6.2, 1.8, 6.4, 8); tree(-9, 9, 7, 5); tree(9.5, 9, 7.5, 6)
    # delivery car
    c = model('CarConcept', (3.1, -6.0, .10), 90)
    b = box('sign', (.95, .36, .30), mat('signbox', (.75, .04, .03), .4, emit=.7), (3.1, -6.0, 1.42), bevel=.04)
    for y, a in ((-6.19, 0), (-5.81, 180)): text('PIZZA', .24, mat('signw', (1, .92, .75), .5, emit=3), (3.1, y, 1.42), (R(90), 0, R(a)))
    # street light and moon
    tube('pole', [[((-3.6, -4.5, 0), 1.3), ((-3.6, -4.5, 3), 1), ((-3.6, -4.6, 5.0), .9), ((-3.4, -5.6, 5.3), .8)]], .05, mat('steel', (.6, .6, .6), .25, 1))
    light('SPOT', (-3.4, -5.7, 5.2), 900, (1, .74, .44), .15, (-1.5, -5.2, 0)).data.spot_size = R(110)
    light('AREA', (-9, -6, 11), 1500, (.36, .48, 1), 5, (0, 2, 0)); light('AREA', (6, -13, 5), 260, (.55, .62, 1), 3, (2.5, -5, .6))
    ball('mooon', 1.5, mat('moon2', (1, .94, .78), .9, emit=3), None, (-13, 48, 19))
    world((.012, .022, .065), 1.0)
