"""Yellow school bus, inside and out. The front points to -Y, the door is on -X, like the characters' own right.
Seat hips sit at (side * SX[k], row_y(r), SEAT)."""
from sets import *
from kit import pane
from mathutils import noise
W, FL, SILL, HEAD, TOP = 1.20, .92, 1.78, 2.42, 2.98
PITCH, ROWS, Y0 = .86, 9, -2.55                                          # window / seat pitch, first seat row
Y1 = Y0 - 1.10; Y2 = Y0 + PITCH * ROWS + .35                             # bulkhead and rear wall
SX = (.45, .93); SEAT = FL + .46


def weathered(name, tone):
    """Coach paint with road dust low down, faint streaks and uneven gloss."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, tone, .3, coat=.5); nt = m.node_tree; N, L = nt.nodes, nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); tc = N.new('ShaderNodeTexCoord'); g = N.new('ShaderNodeNewGeometry')
    mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (3, 3, .35); L.new(g.outputs['Position'], mp.inputs[0]) if False else L.new(tc.outputs['Object'], mp.inputs[0]); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3.2; n.inputs['Detail'].default_value = 9; L.new(mp.outputs[0], n.inputs[0])
    z = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], z.inputs[0]); lo = N.new('ShaderNodeMapRange'); L.new(z.outputs[2], lo.inputs[0]); lo.inputs[1].default_value = .55; lo.inputs[2].default_value = 1.5; lo.inputs[3].default_value = .75; lo.inputs[4].default_value = .10
    k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L.new(lo.outputs[0], k.inputs[0]); L.new(n.outputs[0], k.inputs[1]); mx = N.new('ShaderNodeMixRGB'); mx.inputs[1].default_value = (*tone, 1); mx.inputs[2].default_value = (.24, .19, .13, 1); L.new(k.outputs[0], mx.inputs[0]); L.new(mx.outputs[0], b.inputs['Base Color'])
    ro = N.new('ShaderNodeMath'); ro.operation = 'MULTIPLY_ADD'; L.new(k.outputs[0], ro.inputs[0]); ro.inputs[1].default_value = 1.1; ro.inputs[2].default_value = .25; L.new(ro.outputs[0], b.inputs['Roughness']); return m


def row_y(r): return Y0 + PITCH * r


def arc(w, n=18, z0=HEAD, z1=TOP, p=2.5):
    """Superellipse roof section from -w to w."""
    out = []
    for i in range(n + 1):
        t = math.pi * (1 - i / n); c, s = math.cos(t), math.sin(t)
        out.append((w * math.copysign(abs(c) ** (2 / p), c), z0 + (z1 - z0) * abs(s) ** (2 / p)))
    return out


def extrude(name, sec, y0, y1, material, thick=.02, parent=None):
    n = len(sec); ob = mesh(name, [(x, y0, z) for x, z in sec] + [(x, y1, z) for x, z in sec], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], material, parent)
    s = ob.modifiers.new('s', 'SOLIDIFY'); s.thickness = thick; s.offset = 0; return ob


def lathe_open(*a, **k):
    """Lathe without its two end caps."""
    import bmesh
    o = lathe(*a, **k); bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4], context='FACES'); bm.to_mesh(o.data); bm.free(); return o


def arch(ob, x, y, r_=.62):
    """Cut a wheel arch out of a body panel."""
    c = lathe('cut', [(r_, -.2), (r_, .2)], None, None, (x, y, .50), 48, subsurf=0) if False else bpy.data.objects.get('archcut%d' % (x > 0))
    if not c:
        me = bpy.data.meshes.new('arch'); n = 48; v = [(x + q, y + r_ * math.cos(2 * math.pi * i / n), .50 + r_ * math.sin(2 * math.pi * i / n)) for q in (-.2, .2) for i in range(n)]
        me.from_pydata(v, [], [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)] + [tuple(reversed(range(n))), tuple(range(n, 2 * n))]); c = bpy.data.objects.new('archcut%d' % (x > 0), me); bpy.context.scene.collection.objects.link(c); c.hide_render = c.hide_viewport = True
    m = ob.modifiers.new('arch', 'BOOLEAN'); m.object = c; m.solver = 'EXACT'; ob.modifiers.move(len(ob.modifiers) - 1, 0)


def wheel(x, y, e, side):
    ty = mat('tyre', (.018, .018, .02), .85, bump=.3, bump_scale=60); rim = mat('rim', (.72, .72, .72), .35, .8); dk = mat('hub', (.10, .10, .11), .5, .5)
    h = empty('wheel', (x, y, .48), e); h.rotation_euler = (0, R(90) * side, 0)
    lathe_open('tyre', [(.27, -.13), (.40, -.14), (.465, -.11), (.48, -.06), (.48, .06), (.465, .11), (.40, .14), (.27, .13)], ty, h, seg=48)
    lathe('rim', [(.02, .02), (.16, .03), (.20, .09), (.27, .12), (.285, .135), (.285, .10), (.27, -.02), (.02, -.02)], rim, h, seg=40)
    lathe('hub', [(.01, .15), (.07, .145), (.085, .10), (.09, .02)], dk, h, seg=24)
    for i in range(8): ball('nut', .016, dk, h, (.125 * math.cos(i * math.pi / 4), .125 * math.sin(i * math.pi / 4), .045), seg=10)
    return h


def bench(x, y, e, m):
    """Two-place vinyl bench: cushion, high rolled back, steel legs."""
    st = mat('steel', (.35, .36, .38), .4, .9); s = 1 if x > 0 else -1; cx = s * .715; w = .80
    box('cush', (w, .42, .13), m, (cx, y + .02, FL + .385), e, .045)
    b = box('back', (w, .10, .66), m, (cx, y + .285, FL + .80), e, .048, (R(-7), 0, 0))
    for k in (-1, 0, 1): tube('seam', [[((cx + k * .25, y - .195, FL + .42), 1), ((cx + k * .25, y - .16, FL + .4525), 1), ((cx + k * .25, y + .16, FL + .4525), 1)]], .0022, mat('seam', (.012, .02, .05), .7), e)
    for k in (-1, 1): tube('leg', [[((cx - s * .33, y + .02 + k * .15, FL), 1), ((cx - s * .33, y + .02 + k * .15, FL + .32), 1)]], .014, st, e)
    tube('bar', [[((cx - s * .36, y - .17, FL + .30), 1), ((cx - s * .36, y + .24, FL + .30), 1)]], .014, st, e)


def bus(inside=True, skip=(), nobench=(), door_open=False, sign='SCHOOL BUS', roof=True):
    """Build it; returns (root, wheels). skip: 'left' / 'right' leaves that wall out so a camera can look in."""
    e = empty('bus'); ye = weathered('busyellow', (.86, .43, .012)); bk = mat('busblack', (.012, .012, .014), .42); li = mat('liner', (.62, .65, .64), .45, bump=.05); rb = mat('gasket', (.02, .02, .022), .7); ch = mat('chrome', (.8, .8, .82), .16, 1); wh = mat('buswhite', (.85, .85, .83), .4)
    gl = pane('busglass'); L_ = Y2 - Y1; my = (Y1 + Y2) / 2
    for s, k in ((-1, 'right'), (1, 'left')):
        if k in skip: continue
        ya = Y1 + (.98 if s < 0 else 0); lw, lm = Y2 - ya, (Y2 + ya) / 2     # the door opening
        arch(box('side', (.03, lw, SILL - .62), ye, (s * W, lm, (SILL + .62) / 2), e, .008), s * W, Y2 - 1.95); box('sidein', (.02, lw, SILL - FL), li, (s * (W - .035), lm, (SILL + FL) / 2), e, .004)
        box('header', (.03, L_, .13), ye, (s * W, my, HEAD - .02), e, .006); box('headerin', (.02, L_, .13), li, (s * (W - .035), my, HEAD - .02), e, .004)
        for z in (.98, 1.30, SILL - .06):
            q = box('rail', (.022, lw, .055), bk, (s * (W + .018), lm, z), e, .009)
            if z < 1: arch(q, s * W, Y2 - 1.95)
        box('sill', (.05, lw, .025), li, (s * (W - .045), lm, SILL + .005), e, .008)
        for r in range(ROWS + 1):
            y = Y0 - .36 + PITCH * r
            box('post', (.045, .075, HEAD - SILL), ye, (s * (W - .004), y, (HEAD + SILL) / 2), e, .008); box('postin', (.03, .070, HEAD - SILL), li, (s * (W - .036), y, (HEAD + SILL) / 2), e, .008)
            if r == ROWS: break
            yc = y + PITCH / 2; w = PITCH - .075; zm = (HEAD + SILL) / 2 - .01
            g = box('pane', (.004, w, HEAD - SILL - .06), gl, (s * (W - .012), yc, zm), e, 0); g.visible_shadow = False
            for z in (SILL + .02, zm + .02, HEAD - .075): box('frame', (.022, w, .022), rb, (s * (W - .012), yc, z), e, .004)
            for q in (-1, 1): box('frame', (.022, .018, HEAD - SILL - .06), rb, (s * (W - .012), yc + q * (w / 2 - .008), zm), e, .004); box('latch', (.018, .035, .012), ch, (s * (W - .030), yc + q * .24, zm + .035), e, .003)
        for r in range(4):                                                    # rivets catch the light
            for i in range(0, int(lw / .14)): ball('rv', .006, ye, e, (s * (W + .015), ya + .07 + i * .14, (.72, 1.12, 1.46, SILL + .0)[r]), (.6, 1, 1), seg=8)
    box('floor', (2 * W - .04, L_, .05), mat('busfloor', (.05, .052, .055), .6, bump=.15, bump_scale=40), (0, my, FL - .025), e, .002)
    for i in range(9): box('rib', (.012, L_ - .1, .005), mat('ribs', (.035, .036, .038), .5), ((i - 4) * .062, my, FL + .002), e, .002)
    if roof:
        extrude('roof', arc(W + .005), Y1 - .02, Y2 + .02, wh if False else ye, .02, e); extrude('ceil', arc(W - .045, z1=TOP - .045), Y1, Y2, li, .008, e)
        for r in range(ROWS + 2): extrude('hoop', arc(W - .055, z1=TOP - .058), Y0 - .36 + PITCH * r - .025, Y0 - .36 + PITCH * r + .025, li, .012, e); extrude('hoopo', arc(W + .018, z1=TOP + .012), Y0 - .36 + PITCH * r - .02, Y0 - .36 + PITCH * r + .02, ye, .012, e)
        for s in (-1, 1): tube('grab', [[((s * .36, Y1 + .1, TOP - .16), 1), ((s * .36, Y2 - .1, TOP - .16), 1)]], .013, ch, e)
    # rear wall, front bulkhead with windshield
    def cap(y, out, front):
        sec = arc(W, 24); n = len(sec); zb = 2.36 if front else 2.34
        mesh('cap', [(x, y, z) for x, z in sec] + [(x, y, zb) for x, _ in sec], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], ye, e, smooth=False).modifiers.new('s', 'SOLIDIFY').thickness = .05
        mesh('capin', [(x * .97, y - out * .058, z - .03) for x, z in sec] + [(x * .97, y - out * .058, zb) for x, _ in sec], [(i, i + 1, n + i + 1, n + i) for i in range(n - 1)], li, e, smooth=False)
        zl = 1.62 if front else 1.55
        box('low', (2 * W, .05, zl - .62), ye, (0, y, (zl + .62) / 2), e, .02); box('lowin', (2 * W - .08, .02, zl - FL), li, (0, y - out * .035, (zl + FL) / 2), e, .004)
        for x in (-W + .05, 0, W - .05): box('pillar', (.09 if x else .05, .05, zb - zl + .04), ye, (x, y, (zb + zl) / 2), e, .015)
        for s in (-1, 1): g = box('screen', (W - .09, .006, zb - zl), gl, (s * W / 2, y, (zb + zl) / 2), e, 0); g.visible_shadow = False
        box('signb', (1.10, .03, .20), mat('signy', (.92, .56, .02), .4), (0, y + out * .058, 2.62), e, .008); text(sign, .155, bk, (0, y + out * .0755, 2.62), (R(90), 0, 0 if out < 0 else R(180)), e, .001)
        for s in (-1, 1):
            for x, c in ((.70, (.9, .25, .01)), (.90, (.75, .012, .01))): box('hoodl', (.17, .03, .17), bk, (s * x, y + out * .052, 2.60), e, .02); o = ball('lampr', .062, mat('lamp%.2f' % c[1], c, .15, emit=.35, coat=1), e, (s * x, y + out * .068, 2.60), (1, .35, 1))
    cap(Y1, -1, True); cap(Y2, 1, False)
    box('bumper', (2 * W + .02, .10, .22), bk, (0, Y2 + .07, .66), e, .02)
    for s in (-1, 1):
        for i, c in enumerate(((.7, .01, .01), (.9, .3, .01))): ball('tail', .07, mat('tail%d' % i, c, .15, emit=.4, coat=1), e, (s * .98, Y2 + .035, 1.05 + i * .2), (1, .35, 1))
    # hood
    hy0, hy1 = Y1 - 1.45, Y1 + .02
    P, F = [], []; n = 13; st = [(hy1, .93, 1.58), (hy1 - .4, .92, 1.52), (hy1 - .9, .88, 1.43), (hy0 + .1, .84, 1.33), (hy0, .80, 1.20)]
    for y, w, z in st: P += [(x, y, q) for x, q in [(-w, .70)] + [(a, b) for a, b in arc(w, n - 3, z - .28, z, 3.2)] + [(w, .70)]]
    n = len(P) // len(st); F = [(j * n + i, j * n + i + 1, (j + 1) * n + i + 1, (j + 1) * n + i) for j in range(len(st) - 1) for i in range(n - 1)] + [tuple(range(4 * n, 5 * n))]
    mesh('hood', P, F, ye, e, subsurf=1).modifiers['sub'].levels = 1
    box('grille', (.92, .05, .46), bk, (0, hy0 - .005, .97), e, .03)
    for i in range(7): box('slat', (.86, .03, .022), ch, (0, hy0 - .035, .79 + i * .06), e, .008)
    for s in (-1, 1):
        box('hlb', (.24, .05, .24), ch, (s * .63, hy0 - .005, 1.0), e, .03); ball('hl', .092, mat('headlamp', (.95, .95, .9), .05, emit=1.2, coat=1), e, (s * .63, hy0 - .025, 1.0), (1, .4, 1))
        lathe('fend', [(.50, -.16), (.60, -.15), (.63, -.05), (.63, .10), (.60, .16)], bk, e, (0, 0, 0), 48) if False else None
        F_ = []; V_ = []
        for i in range(17):
            a = R(-8 + 196 * i / 16)
            for x, r in ((.80, .56), (1.14, .60), (1.17, .56)): V_.append((s * x, hy0 + .70 + r * math.cos(a), .48 + r * math.sin(a)))
        mesh('fender', V_, [(i * 3 + k, i * 3 + k + 1, i * 3 + k + 4, i * 3 + k + 3) for i in range(16) for k in range(2)], ye, e).modifiers.new('s', 'SOLIDIFY').thickness = .02
        tube('mirror', [[((s * .95, Y1 - .02, 2.1), 1), ((s * 1.42, Y1 - .28, 2.08), 1), ((s * 1.42, Y1 - .28, 1.55), 1), ((s * .95, Y1 - .02, 1.60), 1)]], .012, bk, e); box('mir', (.20, .05, .34), bk, (s * 1.42, Y1 - .28, 1.85), e, .03); box('mirg', (.17, .004, .30), ch, (s * 1.42, Y1 - .253, 1.85), e, .001)
        text('MIDNIGHT  VALLEY  SCHOOL', .17, bk, (s * (W + .032), 1.0, SILL - .30 - .02), (R(90), 0, R(90) * s), e, .001) if ('left' if s > 0 else 'right') not in skip else None
        arch(box('skirt', (.02, L_, .06), bk, (s * W, my, .60), e, .005), s * W, Y2 - 1.95)
    box('bumperf', (2.25, .12, .24), bk, (0, hy0 - .10, .62), e, .03)
    # folding door on the right
    d0 = Y1 + .06
    for k in (0, 1):
        dd = empty('leaf', (-W, d0 + .02 + k * .45, 0), e); dd.rotation_euler = (0, 0, R((78, -78)[k]) if door_open else 0); dd.location.x = -W - (.0 if not door_open else 0)
        box('leaff', (.03, .43, .50), ye, (0, .215, .92), dd, .01)
        for y in (.02, .41): box('leafs', (.03, .04, 1.62), bk, (0, y, 1.55), dd, .008)
        for z in (1.18, 1.76, 2.34): box('leafh', (.03, .43, .045), bk, (0, .215, z), dd, .008)
        g = box('leafg', (.004, .36, 1.14), gl, (0, .215, 1.76), dd, 0); g.visible_shadow = False
    wheels = [wheel(s * .98, y, e, s) for s in (-1, 1) for y in (hy0 + .70, Y2 - 1.95)]
    for s in (-1, 1):                                                        # rear wheel wells: black liner and lip
        tube('lip', [[((s * (W + .012), Y2 - 1.95 + .625 * math.cos(R(a)), .50 + .625 * math.sin(R(a))), 1) for a in range(-12, 193, 12)]], .016, bk, e); box('well', (.02, 1.3, .60), bk, (s * .78, Y2 - 1.95, .80), e, 0); box('wellt', (.42, 1.26, .02), bk, (s * .99, Y2 - 1.95, 1.13), e, 0) if False else None
    box('under', (1.9, L_ + 1.0, .30), bk, (0, my - .4, .66), e, .02)
    if inside:
        v = mat('vinyl', (.018, .040, .10), .46, bump=.14, bump_scale=240, coat=.12)
        for r in range(ROWS):
            for s in (-1, 1):
                if (s, r) not in nobench: bench(s, row_y(r), e, v)
        box('dash', (2.2, .35, .28), mat('dash', (.06, .06, .065), .6), (0, Y1 + .20, 1.50), e, .05)
    return e, wheels


def countryside(y0=-60, y1=60, seed=4, near=6.5):
    """Road, verge, trees and hedges on both sides; slide the returned root along +Y to drive."""
    e = empty('land'); rnd = random.Random(seed); road = mat('asphalt', (.075, .075, .08), .9, bump=.5, bump_scale=90); gr = mat('grass', (.085, .16, .03), .95, bump=.9, bump_scale=30); ln = mat('line', (.75, .60, .12), .7); wl = mat('wline', (.8, .8, .78), .7)
    L_ = y1 - y0; c = (y0 + y1) / 2; box('road', (8.4, L_, .04), road, (1.8, c, -.02), e, 0); box('verge', (240, L_, .02), gr, (0, c, -.045), e, 0)
    for s in (-1, 1): box('yl', (.11, L_, .006), ln, (1.8 + s * .10, c, .003), e, 0)
    for x in (-2.1, 5.7): box('wl', (.11, L_, .006), wl, (x, c, .003), e, 0)
    leaf = [mat(f'leaf{i}', q, .75, sss=.15) for i, q in enumerate(((.060, .125, .020), (.105, .165, .030), (.045, .10, .028)))]; tr = mat('trunk', (.075, .050, .032), .9, bump=.8, bump_scale=30)
    protos = [tree(i, leaf[i % 3], tr) for i in range(3)]
    y = y0
    while y < y1:
        for s in (-1, 1):
            for lane in (0, 1):
                p = protos[rnd.randrange(3)]; x = (-near if s < 0 else near + 2.6) + s * (lane * rnd.uniform(5, 14) + rnd.uniform(0, 1.6)); k = rnd.uniform(.75, 1.35); yy = y + rnd.uniform(-2, 2); a = rnd.uniform(0, 6.3)
                for o in p: q = bpy.data.objects.new('tree', o.data); bpy.context.scene.collection.objects.link(q); q.parent = e; q.location = (x, yy, -.05); q.scale = (k, k, k * rnd.uniform(.9, 1.15)); q.rotation_euler = (0, 0, a)
        y += 5.2
    for p in protos:
        for o in p: o.hide_render = o.hide_viewport = True
    return e


def tree(seed, leaf, trunk):
    """Trunk with a crown made of thousands of small leaf cards, as shareable meshes."""
    rnd = random.Random(seed + 11); blobs = [(Vector((rnd.uniform(-1.1, 1.1), rnd.uniform(-1.1, 1.1), 3.1 + rnd.uniform(-.7, 1.9))), rnd.uniform(.75, 1.25)) for _ in range(9)]; V_, F = [], []
    for _ in range(20000):
        c, r = blobs[rnd.randrange(9)]; d = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(); p = c + d * r * rnd.uniform(.72, 1.05); u = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized(); w = u.cross(d + Vector((.01, .3, .2))).normalized(); z = rnd.uniform(.032, .062); i = len(V_); V_ += [p - u * z, p + w * z * .55, p + u * z, p - w * z * .55]; F.append((i, i + 1, i + 2, i + 3))
    crown = mesh('crown', V_, F, leaf, smooth=False)
    st = [[((0, 0, 0), 2.0), ((.04, .02, 1.2), 1.5), ((0, .05, 2.6), 1.1), ((.1, 0, 3.8), .5)]] + [[((0, .03, 1.9), .8), (tuple(b[0] * .6 + Vector((0, 0, 1.0))), .6), (tuple(b[0]), .25)] for b in blobs[:6]]
    t = tube('trunk', st, .085, trunk); return crown, t


def tufts(e, x0, x1, y0, y1, n=26000, seed=6, h=(.05, .17)):
    """Real grass blades for the ground close to the camera."""
    rnd = random.Random(seed); V_, F = [], []
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1); a = rnd.uniform(0, 6.3); l = rnd.uniform(*h) * (1.5 if noise.noise((x * .8, y * .8, 0)) > .12 else .8); d = Vector((math.cos(a), math.sin(a), 0)); w = Vector((-d.y, d.x, 0)) * rnd.uniform(.003, .006); b = Vector((x, y, -.035)); m = b + d * l * .22 + Vector((0, 0, l * .62)); t = b + d * l * rnd.uniform(.4, .8) + Vector((0, 0, l)); i = len(V_); V_ += [b - w, b + w, m + w * .8, m - w * .8, t]; F += [(i, i + 1, i + 2, i + 3), (i + 3, i + 2, i + 4)]
    return mesh('tufts', V_, F, mat('blade', (.10, .19, .035), .7, sss=.1), e, smooth=False)


def cabin_light(k=1.0, sides=(-1, 1)):
    """Daylight pouring through each window."""
    for s in sides:
        for r in range(0, ROWS, 2): o = light('AREA', (s * (W - .06), row_y(r) + .3, 2.1), 17 * k, (1, .95, .87) if s > 0 else (.86, .93, 1), .62, (0, row_y(r) + .3, 1.7)); o.visible_camera = o.visible_glossy = False
    o = light('AREA', (0, row_y(2), TOP - .10), 12 * k, (1, .97, .92), 1.6, (0, row_y(2), 1)); o.visible_camera = o.visible_glossy = False
