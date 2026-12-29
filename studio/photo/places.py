"""Episode 3 sets: a wet shopping street at dusk, and Claire's house (porch + hallway in one piece)."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'exam'), os.path.join(HERE, '..')]
from room import *
from kit import pane
import bus
B = os.path.join(HERE, '..', 'build')


# ---------------------------------------------------------------- materials
def nodes(m):
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); return nt, nt.nodes, nt.links, b


def wall_uv(N, L):
    """(x + y, z) coordinates so a flat pattern runs along any upright wall."""
    tc = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); a = N.new('ShaderNodeMath'); c = N.new('ShaderNodeCombineXYZ')
    g = N.new('ShaderNodeNewGeometry'); L.new(g.outputs['Position'], s.inputs[0]); L.new(s.outputs[0], a.inputs[0]); L.new(s.outputs[1], a.inputs[1]); L.new(a.outputs[0], c.inputs[0]); L.new(s.outputs[2], c.inputs[1]); return c.outputs[0]


def brick(name, tone, mortar=(.30, .28, .26), w=.215, h=.072):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, tone, .85); nt, N, L, b = nodes(m); uv = wall_uv(N, L); br = N.new('ShaderNodeTexBrick'); L.new(uv, br.inputs['Vector'])
    for k, v in (('Scale', 1), ('Mortar Size', .006), ('Mortar Smooth', .3), ('Brick Width', w), ('Row Height', h), ('Bias', -.1)): br.inputs[k].default_value = v
    br.inputs['Color1'].default_value = (*[c * .62 for c in tone], 1); br.inputs['Color2'].default_value = (*[c * 1.25 for c in tone], 1); br.inputs['Mortar'].default_value = (*mortar, 1)
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 8; L.new(uv, n.inputs['Vector']); mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .55; mr.inputs['To Max'].default_value = 1.4; L.new(n.outputs[0], mr.inputs[0])
    v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; L.new(br.outputs['Color'], v.inputs[0]); L.new(mr.outputs[0], v.inputs['Scale']); L.new(v.outputs[0], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.invert = True; bp.inputs['Strength'].default_value = .8; bp.inputs['Distance'].default_value = .006; L.new(br.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m


def wet(name, tone, slabs=None, puddle=.52):
    """Ground just after the rain: dark damp stone or asphalt with mirror-like puddles."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, tone, .4); nt, N, L, b = nodes(m); g = N.new('ShaderNodeNewGeometry'); P = g.outputs['Position']
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .75; n.inputs['Detail'].default_value = 5; n.inputs['Roughness'].default_value = .55; L.new(P, n.inputs['Vector'])
    pu = N.new('ShaderNodeMapRange'); pu.interpolation_type = 'SMOOTHSTEP'; pu.inputs[1].default_value = puddle; pu.inputs[2].default_value = puddle + .07; L.new(n.outputs[0], pu.inputs[0])
    f = N.new('ShaderNodeTexNoise'); f.inputs['Scale'].default_value = 130; f.inputs['Detail'].default_value = 4; L.new(P, f.inputs['Vector']); base = f.outputs[0]; col = None
    if slabs:
        br = N.new('ShaderNodeTexBrick'); br.offset = .5; L.new(P, br.inputs['Vector'])
        for k, v in (('Scale', 1), ('Mortar Size', .007), ('Brick Width', slabs[0]), ('Row Height', slabs[1])): br.inputs[k].default_value = v
        br.inputs['Color1'].default_value = (*[c * .8 for c in tone], 1); br.inputs['Color2'].default_value = (*[c * 1.15 for c in tone], 1); br.inputs['Mortar'].default_value = (*[c * .25 for c in tone], 1); col = br.outputs['Color']
        h = N.new('ShaderNodeMath'); h.operation = 'MULTIPLY_ADD'; h.inputs[1].default_value = -2.5; L.new(br.outputs['Fac'], h.inputs[0]); L.new(f.outputs[0], h.inputs[2]); base = h.outputs[0]
    mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .55; mr.inputs['To Max'].default_value = 1.35; L.new(f.outputs[0], mr.inputs[0]); v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs[0].default_value = tone; L.new(mr.outputs[0], v.inputs['Scale'])
    if col: L.new(col, v.inputs[0])
    dk = N.new('ShaderNodeMixRGB'); L.new(pu.outputs[0], dk.inputs[0]); L.new(v.outputs[0], dk.inputs[1]); dk.inputs[2].default_value = (*[c * .35 for c in tone], 1); L.new(dk.outputs[0], b.inputs['Base Color'])
    ro = N.new('ShaderNodeMapRange'); ro.inputs['To Min'].default_value = .20; ro.inputs['To Max'].default_value = .012; L.new(pu.outputs[0], ro.inputs[0]); L.new(ro.outputs[0], b.inputs['Roughness'])
    st = N.new('ShaderNodeMapRange'); st.inputs['To Min'].default_value = .55; st.inputs['To Max'].default_value = .0; L.new(pu.outputs[0], st.inputs[0]); bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .004; L.new(st.outputs[0], bp.inputs['Strength']); L.new(base, bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal'])
    b.inputs['Specular IOR Level'].default_value = .9; L.new(pu.outputs[0], b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = .01; b.inputs['Coat IOR'].default_value = 1.7; return m


def siding(name='clap', tone=(.50, .56, .60), h=.135):
    """Painted clapboards: a sawtooth profile in the normal, soft dirt in the colour."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, tone, .6); nt, N, L, b = nodes(m); g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], s.inputs[0])
    d = N.new('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = h; L.new(s.outputs[2], d.inputs[0]); f = N.new('ShaderNodeMath'); f.operation = 'FRACT'; L.new(d.outputs[0], f.inputs[0])
    e = N.new('ShaderNodeMapRange'); e.inputs[1].default_value = .90; e.inputs[2].default_value = .985; e.inputs[3].default_value = 1; e.inputs[4].default_value = .28; L.new(f.outputs[0], e.inputs[0])
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2; n.inputs['Detail'].default_value = 8; L.new(g.outputs['Position'], n.inputs['Vector']); mr = N.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = .82; mr.inputs['To Max'].default_value = 1.12; L.new(n.outputs[0], mr.inputs[0]); k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L.new(e.outputs[0], k.inputs[0]); L.new(mr.outputs[0], k.inputs[1])
    v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs[0].default_value = tone; L.new(k.outputs[0], v.inputs['Scale']); L.new(v.outputs[0], b.inputs['Base Color'])
    bp = N.new('ShaderNodeBump'); bp.invert = True; bp.inputs['Strength'].default_value = .9; bp.inputs['Distance'].default_value = .02; L.new(f.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m


def wallpaper(name, a, c, w=.16):
    """Soft vertical stripes."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, a, .85); nt, N, L, b = nodes(m); uv = wall_uv(N, L); s = N.new('ShaderNodeSeparateXYZ'); L.new(uv, s.inputs[0]); d = N.new('ShaderNodeMath'); d.operation = 'DIVIDE'; d.inputs[1].default_value = w; L.new(s.outputs[0], d.inputs[0]); f = N.new('ShaderNodeMath'); f.operation = 'FRACT'; L.new(d.outputs[0], f.inputs[0]); g = N.new('ShaderNodeMath'); g.operation = 'GREATER_THAN'; g.inputs[1].default_value = .5; L.new(f.outputs[0], g.inputs[0])
    mx = N.new('ShaderNodeMixRGB'); mx.inputs[1].default_value = (*a, 1); mx.inputs[2].default_value = (*c, 1); L.new(g.outputs[0], mx.inputs[0]); L.new(mx.outputs[0], b.inputs['Base Color']); return m


def dusk(k=1.0, low=(.62, .30, .20), mid=(.20, .20, .36), top=(.030, .060, .17)):
    """Blue hour: warm band on the horizon, deep blue overhead."""
    w = bpy.data.worlds.new('dusk'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; N, L = nt.nodes, nt.links; b = next(n for n in N if n.type == 'BACKGROUND')
    tc = N.new('ShaderNodeTexCoord'); s = N.new('ShaderNodeSeparateXYZ'); L.new(tc.outputs['Generated'], s.inputs[0]); r = N.new('ShaderNodeValToRGB'); e = r.color_ramp.elements; e[0].position, e[0].color = 0, (*low, 1); e[1].position, e[1].color = .75, (*top, 1); q = e.new(.18); q.color = (*mid, 1)
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 2.6; n.inputs['Detail'].default_value = 7; mp = N.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 4.5); L.new(tc.outputs['Generated'], mp.inputs[0]); L.new(mp.outputs[0], n.inputs['Vector']); a = N.new('ShaderNodeMath'); a.operation = 'MULTIPLY_ADD'; a.inputs[1].default_value = -.22; L.new(n.outputs[0], a.inputs[0])
    z = N.new('ShaderNodeMath'); z.operation = 'ADD'; z.inputs[1].default_value = .11; L.new(s.outputs[2], z.inputs[0]); L.new(z.outputs[0], a.inputs[2]); L.new(a.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs[0]); b.inputs[1].default_value = k


# ---------------------------------------------------------------- the street
def shopfront(x, w, sign, paint, brk, inside, seed, awn=None):
    """One building, front at y = 0, pavement on -Y. inside = 'cafe' | 'books' | 'flowers'."""
    rnd = random.Random(seed); pt = mat(f'shop{seed}', paint, .35, coat=.3); tr = mat('stone', (.46, .43, .38), .8, bump=.3, bump_scale=60); gl = pane('shopglass', low=.06, high=.8); H = 3.15; dx = x + (w / 2 - .85) * (1 if seed % 2 else -1); wall = mat('shopin', (.52, .40, .27), .8)
    for s in (-1, 1): box('pil', (.26, .22, H), pt, (x + s * (w / 2 - .13), .02, H / 2), bevel=.012); box('pbase', (.32, .28, .30), pt, (x + s * (w / 2 - .13), .02, .15), bevel=.012)
    box('fascia', (w, .24, .56), pt, (x, 0, H + .22), bevel=.012); box('corn', (w + .06, .36, .09), pt, (x, -.03, H + .54), bevel=.02); text(sign, .34, mat('gilt', (.95, .74, .36), .3, .7, emit=.55), (x, -.135, H + .21), extrude=.012)
    wx0, wx1 = (x - w / 2 + .26, dx - .52) if dx > x else (dx + .52, x + w / 2 - .26); wc, ww = (wx0 + wx1) / 2, wx1 - wx0
    box('stall', (ww, .16, .52), pt, (wc, .02, .26), bevel=.012); box('stp', (ww - .3, .03, .30), pt, (wc, -.07, .27), bevel=.01); box('cill', (ww, .24, .05), pt, (wc, 0, .54), bevel=.01)
    pn = mesh('shopwin', [(wx0, .03, .56), (wx1, .03, .56), (wx1, .03, H - .04), (wx0, .03, H - .04)], [(0, 1, 2, 3)], gl, smooth=False); pn.visible_shadow = False
    for f in (0, 1 / 2, 1): box('mull', (.055, .09, H - .56), pt, (wx0 + ww * f, .02, .56 + (H - .56) / 2), bevel=.01)
    box('trans', (ww, .08, .05), pt, (wc, .02, 2.55), bevel=.01)
    # recessed door
    box('dj', (.07, .5, H), pt, (dx - .48, .22, H / 2), bevel=.01); box('dj', (.07, .5, H), pt, (dx + .48, .22, H / 2), bevel=.01)
    for z, h_ in ((.32, .60), (2.32, .10)): box('dr', (.88, .05, h_), pt, (dx, .42, z), bevel=.01)
    for s in (-.40, .40): box('ds', (.09, .05, 2.3), pt, (dx + s, .42, 1.2), bevel=.01)
    dg = mesh('doorglass', [(dx - .36, .42, .6), (dx + .36, .42, .6), (dx + .36, .42, H), (dx - .36, .42, H)], [(0, 1, 2, 3)], gl, smooth=False); dg.visible_shadow = False
    tube('pull', [[((dx + .30, .36, .95), 1), ((dx + .30, .35, 1.15), 1), ((dx + .30, .36, 1.35), 1)]], .012, mat('brass', (.75, .50, .20), .28, 1))
    # the room behind
    box('sb', (w, .1, 3.4), wall, (x, 3.2, 1.7), bevel=0); box('sf', (w, 3.2, .06), planks('oak', (.24, .115, .05)), (x, 1.65, .02), bevel=0); box('sc', (w, 3.2, .06), mat('shopceil', (.5, .46, .40), .9), (x, 1.65, 3.2), bevel=0)
    for s in (-1, 1): box('ss', (.06, 3.2, 3.3), wall, (x + s * (w / 2 - .03), 1.65, 1.65), bevel=0)
    wd = planks('shelfw', (.20, .105, .05), 3)
    cols = [(.55, .10, .08), (.10, .22, .42), (.75, .60, .25), (.12, .32, .20), (.60, .55, .48), (.35, .12, .30), (.80, .36, .12)]
    for z in ([.75, 1.2, 1.65, 2.1, 2.55] if inside != 'flowers' else [.6, 1.3, 2.0]):
        box('shelf', (w - .3, .30, .035), wd, (x, 2.98, z), bevel=.004); q = x - w / 2 + .25
        while q < x + w / 2 - .3:
            if inside == 'books': t = rnd.uniform(.025, .055); h_ = rnd.uniform(.22, .33); box('bk', (t, .20, h_), mat(f'bk{rnd.randrange(7)}', cols[rnd.randrange(7)], .7), (q, 2.95, z + .02 + h_ / 2), bevel=.002, rot=(0, rnd.choice((0, 0, 0, .12)), 0)); q += t + .006 + (rnd.random() < .06) * .15
            elif inside == 'cafe': k = rnd.randrange(3); r_ = rnd.uniform(.035, .055); h_ = rnd.uniform(.10, .28); lathe('jar', [(r_, 0), (r_, h_ * .65), (r_ * (.5 if k else 1), h_ * .82), (r_ * (.5 if k else 1), h_)], mat(f'jar{rnd.randrange(5)}', ((.42, .20, .07), (.75, .72, .64), (.10, .22, .14), (.55, .32, .12), (.16, .09, .05))[rnd.randrange(5)], .25), None, (q, 2.95, z + .02), 14); q += r_ * 2 + rnd.uniform(.03, .12)
            else: pot(q, 2.92, z + .02, rnd.uniform(.7, 1.0), rnd.randrange(99)); q += rnd.uniform(.26, .42)
    for s in (-1, 1): frame(x + s * (w / 2 - .075), 1.2, 1.95, .62, .84, -90 * s, None, cols[(seed + s) % 7]); frame(x + s * (w / 2 - .075), 2.15, 1.75, .44, .58, -90 * s, None, cols[(seed + 2 * s + 3) % 7])
    if inside == 'cafe':
        box('counter', (w * .55, .55, 1.02), wd, (x - .3, 2.1, .53), bevel=.02); box('ctop', (w * .57, .62, .05), mat('marble', (.75, .73, .70), .15), (x - .3, 2.1, 1.06), bevel=.01)
        for tx in (wc - ww * .22, wc + ww * .25):
            lathe('ttop', [(.01, 0), (.30, 0), (.30, .03), (.01, .03)], wd, None, (tx, .85, .74), subsurf=0); tube('tleg', [[((tx, .85, 0), 1.6), ((tx, .85, .4), 1), ((tx, .85, .74), 1.4)]], .02, mat('iron', (.03, .03, .035), .5, .7)); lathe('mug', [(.03, 0), (.036, .08), (.032, .08), (.028, .01)], mat('mugw', (.85, .82, .76), .2), None, (tx + .08, .80, .77), 18)
        for i in range(3):
            lx = x + (i - 1) * w * .27; tube('cord', [[((lx, 1.35, 3.2), 1), ((lx, 1.35, 2.7), 1), ((lx, 1.35, 2.42), 1)]], .005, mat('iron', (0, 0, 0))); lathe('pend', [(.03, .20), (.05, .17), (.15, 0), (.145, 0), (.045, .16)], mat('penda', (.10, .25, .22), .3, coat=.4), None, (lx, 1.35, 2.24), subsurf=0); ball('pb', .045, mat('pbulb', (1, .72, .40), .5, emit=18), None, (lx, 1.35, 2.25))
    elif inside == 'books':
        for i in range(4): bx = wx0 + ww * (i + .5) / 4; h_ = .05 * (2 + i % 3); [box('st', (.26, .19, .045), mat(f'bk{(i * 3 + j) % 7}', (0, 0, 0), .7), (bx, .42, .60 + j * .047), bevel=.004, rot=(0, 0, rnd.uniform(-.3, .3))) for j in range(2 + i % 3)]; box('face', (.21, .025, .30), mat(f'bk{(i * 2 + 1) % 7}', (0, 0, 0), .7), (bx, .56, .60 + .047 * (2 + i % 3) + .15), bevel=.003, rot=(-.15, 0, 0))
        box('wboard', (ww, .75, .05), wd, (wc, .45, .55), bevel=.01)
    else:
        box('wboard', (ww, .75, .05), wd, (wc, .45, .55), bevel=.01); [pot(wx0 + ww * (i + .5) / 5, .45, .58, 1.1, 30 + i) for i in range(5)]
    o = light('AREA', (x, 1.5, 3.1), 95, (1, .83, .62), 1.8, (x, 1.3, 0)); o.visible_camera = o.visible_glossy = False; o = light('AREA', (wc, .10, 2.9), 60, (1, .83, .62), 1.2, (wc, -2.4, 0)); o.visible_camera = o.visible_glossy = False
    # upper floors
    U = 6.6; fl = brick(brk[0], brk[1])
    n = max(2, round(w / 1.6)); step = w / n; ow, oh = .92, 1.55
    for r_ in range(2):
        z0 = H + .58 + r_ * 3.0; box('band', (w, .30, .45), fl, (x, .15, z0 + .225), bevel=0); box('band', (w, .30, 1.0), fl, (x, .15, z0 + 2.5), bevel=0)
        for i in range(n + 1): a = x - w / 2 + i * step; l, r2 = max(x - w / 2, a - (step - ow) / 2), min(x + w / 2, a + (step - ow) / 2); box('pier', (r2 - l, .30, oh), fl, ((l + r2) / 2, .15, z0 + .45 + oh / 2), bevel=0)
        for i in range(n):
            c = x - w / 2 + (i + .5) * step; zc = z0 + .45 + oh / 2; lit = rnd.random() < .5
            box('sill', (ow + .16, .16, .07), tr, (c, -.03, zc - oh / 2 - .03), bevel=.01); box('lint', (ow + .22, .07, .20), tr, (c, -.02, zc + oh / 2 + .09), bevel=.01)
            wp = mat('sash', (.62, .60, .55), .5)
            for s in (-1, 1): box('sv', (.06, .07, oh), wp, (c + s * (ow / 2 - .03), .16, zc), bevel=.006)
            for z in (-oh / 2 + .03, 0, oh / 2 - .03): box('sh', (ow, .07, .055), wp, (c, .16, zc + z), bevel=.006)
            pane_ = mesh('ug', [(c - ow / 2, .18, zc - oh / 2), (c + ow / 2, .18, zc - oh / 2), (c + ow / 2, .18, zc + oh / 2), (c - ow / 2, .18, zc + oh / 2)], [(0, 1, 2, 3)], gl, smooth=False)
            box('glow', (ow, .02, oh), mat('homelit', (1, .62, .28), .9, emit=.85) if lit else mat('homedark', (.02, .025, .035), .4), (c, .42, zc), bevel=0)
            for s in (-1, 1): box('cur', (.24, .05, oh), mat('curt', (.70, .55, .38), .9, bump=.6, bump_scale=40), (c + s * .33, .30, zc), bevel=.02)
    box('top', (w + .1, .5, .22), tr, (x, .02, H + .58 + 6.05), bevel=.04)
    if awn:                                              # striped canvas awning
        ns = round(w / .28); a = mat('awna', awn, .85, bump=.3, bump_scale=400); c2 = mat('awnb', (.80, .76, .66), .85, bump=.3, bump_scale=400); zt, zb, d = H - .02, H - .62, 1.05
        for i in range(ns):
            u0, u1 = x - w / 2 + w * i / ns, x - w / 2 + w * (i + 1) / ns; um = (u0 + u1) / 2; P = [(u0, -.12, zt), (u1, -.12, zt), (u0, -d, zb), (u1, -d, zb), (u0, -d, zb - .15), (u0 + (u1 - u0) * .25, -d, zb - .20), (um, -d, zb - .215), (u0 + (u1 - u0) * .75, -d, zb - .20), (u1, -d, zb - .15)]
            mesh('awn', P, [(0, 2, 3, 1), (2, 4, 5, 6, 7, 8, 3)], a if i % 2 else c2, smooth=False)


def pot(x, y, z, k=1.0, seed=0):
    """Leafy plant in a terracotta pot."""
    rnd = random.Random(seed); r_ = .062 * k; lathe('pot', [(r_ * .7, 0), (r_, r_ * 1.7), (r_ * 1.12, r_ * 1.72), (r_ * 1.12, r_ * 2.05), (r_ * .95, r_ * 2.0)], mat('terra', (.42, .17, .08), .85, bump=.3, bump_scale=90), None, (x, y, z), 20, subsurf=0)
    lv = mat(f'pleaf{seed % 3}', ((.06, .17, .035), (.10, .22, .05), (.045, .13, .05))[seed % 3], .5, sss=.1); V_, F = [], []; c = Vector((x, y, z + r_ * 1.9))
    for i in range(70):
        a = rnd.uniform(0, 6.283); t = rnd.uniform(.15, 1.25); L_ = rnd.uniform(.10, .22) * k; d = Vector((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t))); s = Vector((-math.sin(a), math.cos(a), 0)) * .016 * k; m = c + d * L_ * .55; e = c + d * L_ - Vector((0, 0, .25 * L_ * t)); n = len(V_); V_ += [c, m - s, m + s, e]; F += [(n, n + 1, n + 3, n + 2)]
    mesh('pleaves', V_, F, lv)
    if seed % 2:
        fc = mat(f'petal{seed % 5}', ((.80, .16, .22), (.85, .62, .12), (.78, .74, .70), (.60, .22, .60), (.85, .34, .12))[seed % 5], .6, sss=.2)
        for i in range(9): a, t = rnd.uniform(0, 6.283), rnd.uniform(0, .9); ball('fl', .017 * k, fc, None, c + Vector((math.cos(a) * math.sin(t), math.sin(a) * math.sin(t), math.cos(t))) * .19 * k, (1, 1, .6), seg=8)


def lamppost(x, y):
    ir = mat('iron', (.03, .03, .035), .5, .7); lathe('lp', [(.14, 0), (.15, .10), (.09, .22), (.075, .60), (.05, .70), (.042, 3.3), (.06, 3.36), (.03, 3.45)], ir, None, (x, y, 0), 20)
    lathe('lh', [(.10, 0), (.17, .42), (.02, .62), (.015, .70)], ir, None, (x, y, 3.92 - .05), 6, subsurf=0); lathe('lg', [(.08, 0), (.155, .42)], mat('lampglass', (1, .76, .46), .5, emit=9), None, (x, y, 3.46), 6, subsurf=0).visible_shadow = False; o = light('POINT', (x, y, 3.66), 170, (1, .72, .42), .14); o.visible_glossy = False; o.visible_camera = False


def street(seed=3, lights=True):
    """Shops along y = 0 facing -Y; pavement y -3.2 .. 0, kerb, road, far pavement and facades. Milo walks along X around (0, -1.5)."""
    box('pave', (46, 3.2, .16), wet('paving', (.17, .165, .16), (.60, .60), .47), (0, -1.6, -.08), bevel=0); box('kerb', (46, .16, .17), wet('kerbs', (.22, .215, .21), (1.0, 9), .60), (0, -3.28, -.083), bevel=.02)
    box('road', (46, 6.6, .02), wet('tarmac', (.050, .050, .056), None, .44), (0, -6.66, -.16), bevel=0); box('kerb', (46, .16, .17), mat('kerbs', (0, 0, 0)), (0, -10.04, -.083), bevel=.02); box('pave', (46, 3.0, .16), mat('paving', (0, 0, 0)), (0, -11.6, -.08), bevel=0)
    for i in range(-7, 8): box('dash', (1.5, .11, .004), mat('roadpaint', (.55, .54, .50), .5), (i * 3.1, -6.66, -.147), bevel=0)
    red, tan, dk = ('brred', (.30, .095, .060)), ('brtan', (.36, .24, .15)), ('brdk', (.17, .080, .060))
    shopfront(0, 5.4, 'Corner Books', (.035, .10, .085), red, 'books', 3, None); shopfront(5.5, 5.4, 'LUNA CAFE', (.16, .035, .035), tan, 'cafe', 4, (.34, .045, .05)); shopfront(-5.5, 5.4, 'Bloom & Co', (.10, .13, .20), tan, 'flowers', 5, (.06, .20, .15)); shopfront(11.0, 5.4, 'Bakery', (.30, .20, .08), dk, 'cafe', 6, None); shopfront(-11.0, 5.4, 'Records', (.12, .05, .14), red, 'books', 7, (.20, .09, .24))
    # far side: simple facades with lit windows, only seen soft and distant
    rnd = random.Random(seed)
    for i, bx in enumerate((-15, -9, -3, 3, 9, 15)):
        k = (red, dk, tan)[i % 3]; h_ = rnd.uniform(8.5, 11.5); box('far', (5.95, .4, h_), brick(*k), (bx, -13.3, h_ / 2), bevel=0); box('farshop', (5.2, .05, 2.3), mat('farlit', (1, .62, .32), .9, emit=.8), (bx, -13.09, 1.45), bevel=0); box('farf', (5.95, .2, .6), mat(f'shop{3 + i % 5}', (0, 0, 0)), (bx, -13.05, 2.95), bevel=.02)
        for j in range(5): box('fm', (.08, .1, 2.5), mat(f'shop{3 + i % 5}', (0, 0, 0)), (bx - 2.6 + j * 1.3, -13.04, 1.4), bevel=.01)
        for r_ in range(2):
            for j in range(3):
                lit = rnd.random() < .55; box('fw', (1.0, .05, 1.5), mat('homelit', (1, .62, .28), .9, emit=.85) if lit else mat('homedark', (.02, .025, .035), .4), (bx - 1.9 + j * 1.9, -13.08, 4.6 + r_ * 3), bevel=0); box('fs', (1.2, .16, .08), mat('stone', (0, 0, 0)), (bx - 1.9 + j * 1.9, -13.04, 3.80 + r_ * 3), bevel=.01); box('fb', (1.0, .04, .05), mat('sash', (.62, .60, .55), .5), (bx - 1.9 + j * 1.9, -13.04, 4.6 + r_ * 3), bevel=0)
    for s in (-1, 1):
        box('endb', (.4, 20, 9.5), brick(*(tan if s > 0 else red)), (s * 23, -5, 4.75), bevel=0)
        for y in range(-13, 4, 2):
            for z in (1.6, 4.6, 7.4): box('ew', (.05, 1.0, 1.5), mat('homelit', (1, .62, .28), .9, emit=.85) if rnd.random() < .5 else mat('homedark', (.02, .025, .035), .4), (s * 22.78, y, z), bevel=0); box('es', (.16, 1.2, .08), mat('stone', (0, 0, 0)), (s * 22.76, y, z - .8), bevel=.01)
    leaf = [mat(f'leaf{i}', q, .7, sss=.15) for i, q in enumerate(((.060, .125, .020), (.13, .12, .022)))]; tk = mat('trunk', (.075, .050, .032), .9, bump=.8, bump_scale=30)
    for i, (tx, ty) in enumerate(((-8.4, -2.6), (8.3, -2.6), (-3.2, -10.7), (6.0, -10.7))):
        for o in bus.tree(i, leaf[i % 2], tk): o.location = (tx, ty, 0); o.scale = (.95, .95, 1.05); o.rotation_euler = (0, 0, i * 1.7)
        box('pit', (1.0, 1.0, .02), mat('soil', (.05, .035, .022), .95, bump=1, bump_scale=40), (tx, ty, .004), bevel=.004)
    for lx, ly in ((-3.0, -2.75), (3.4, -2.75), (-7, -10.5), (1.5, -10.5), (9.5, -2.75)): lamppost(lx, ly)
    # bench, bin, planters, parked cars
    wd = planks('benchw', (.24, .13, .065), 9, .45); ir = mat('iron', (0, 0, 0))
    for j in range(4): box('bs', (1.6, .085, .03), wd, (6.4, -2.50 + j * .10, .45), bevel=.006)
    for j in range(3): box('bb', (1.6, .025, .085), wd, (6.4, -2.58 - j * .02, .58 + j * .11), bevel=.006, rot=(R(10), 0, 0))
    for s in (-.7, .7): tube('bl', [[((6.4 + s, -2.62, .9), 1), ((6.4 + s, -2.55, .45), 1), ((6.4 + s, -2.5, 0), 1)], [((6.4 + s, -2.55, .43), 1), ((6.4 + s, -2.3, .43), 1), ((6.4 + s, -2.16, 0), 1)]], .018, ir)
    lathe('bin', [(.19, 0), (.21, .04), (.22, .78), (.24, .80), (.24, .88), (.10, .96), (.01, .97)], ir, None, (-4.4, -2.8, 0), 24)
    for px, s in ((-2.35, 11), (2.45, 13)): lathe('tub', [(.15, 0), (.22, .36), (.24, .37), (.24, .42), (.20, .41)], mat('tub', (.10, .10, .11), .6), None, (px, -.32, 0), 24, subsurf=0); pot(px, -.32, .28, 2.0, s); pot(px + .06, -.34, .28, 2.2, s + 1)
    model('CarConcept', (-6.0, -4.55, -.15), 90); model('CarConcept', (13.0, -4.55, -.15), 90)
    dusk(.75)
    if lights:
        o = light('AREA', (-7, -9, 7), 260, (.45, .56, 1), 4, (0, -1.5, 1)); o.visible_glossy = o.visible_camera = False


# ---------------------------------------------------------------- Claire's house
DOOR = (.20, .045, .040)


def house(ajar=0.0, photos=(), outside=True):
    """Front door at the origin. Porch on -Y, hallway on +Y (x -1.05 .. 1.35, y 0 .. 6.2). Returns the door hinge; key its z rotation to open (positive = inwards)."""
    tr = mat('trimw', (.74, .72, .67), .45); sd = siding(); wp = wallpaper('paper', (.50, .47, .36), (.56, .53, .42)); wn = mat('wains', (.68, .66, .60), .45); oak = planks('hallfloor', (.27, .14, .065), 8, .30); T = .16
    hd = 2.16
    # front wall, clapboards outside and paper inside
    def wall(x0, x1, z0, z1):
        box('fw', (x1 - x0, T * .5, z1 - z0), sd, ((x0 + x1) / 2, -T * .25, (z0 + z1) / 2), bevel=0); box('fi', (x1 - x0, T * .5, z1 - z0), wp, ((x0 + x1) / 2, T * .25, (z0 + z1) / 2), bevel=0)
    wall(-6, -2.75, -.5, 6.2); wall(-1.55, -.56, -.5, 3.2); wall(.56, 1.75, -.5, 3.2); wall(-.56, .56, hd, 3.2); wall(-2.75, -1.55, -.5, .75); wall(-2.75, -1.55, 2.25, 3.2); wall(2.95, 6, -.5, 6.2); wall(1.75, 2.95, -.5, .75); wall(1.75, 2.95, 2.25, 3.2); wall(-2.75, 2.95, 3.2, 6.2)
    for s in (-1, 1): box('jamb', (.085, T + .05, hd), tr, (s * .515, 0, hd / 2), bevel=.01); box('cas', (.13, .035, hd + .10), tr, (s * .60, -T / 2 - .012, hd / 2 + .02), bevel=.01); box('casi', (.11, .03, hd + .06), tr, (s * .60, T / 2 + .012, hd / 2 + .02), bevel=.01)
    box('jt', (1.128, T + .058, .06), tr, (0, 0, hd - .02), bevel=.01); box('hc', (1.44, .06, .17), tr, (0, -T / 2 - .02, hd + .13), bevel=.012); box('hcap', (1.56, .12, .04), tr, (0, -T / 2 - .04, hd + .235), bevel=.012); box('hci', (1.36, .035, .12), tr, (0, T / 2 + .012, hd + .10), bevel=.012); box('sillp', (.98, .26, .035), mat('thresh', (.22, .12, .06), .4), (0, 0, .012), bevel=.008)
    # door leaf: hinge on the visitor's right, opens inwards
    h = empty('hinge', (.465, .035, 0)); dm = mat('doorp', DOOR, .30, coat=.45); br = mat('brass', (.75, .50, .20), .28, 1)
    for x_, z_, w_, hh in ((-.465, .20, .92, .34), (-.465, 1.06, .92, .16), (-.465, 2.05, .92, .14)): box('rail', (w_, .045, hh), dm, (x_, 0, z_), h, .004)
    for x_ in (-.06, -.465, -.87): box('stile', (.12, .044, 2.08), dm, (x_, 0, 1.07), h, .004)
    for x_ in (-.262, -.668):
        box('pan', (.28, .020, .62), dm, (x_, 0, .675), h, .004); box('panr', (.20, .036, .52), dm, (x_, 0, .675), h, .012); g_ = box('lite', (.285, .012, .85), mat('frost', (.88, .80, .62), .55, sss=.3), (x_, 0, 1.56), h, 0); g_.data.materials[0] = frosted()
    for y in (-.062, .062): ball('knob', .030, br, h, (-.865, y, 1.02)); lathe('rose', [(.032, 0), (.034, .006), (.012, .012), (.012, .03)], br, h, (-.865, y * .38, 1.02), subsurf=0).rotation_euler = (R(90 if y < 0 else -90), 0, 0)
    box('esc', (.03, .050, .07), br, (-.865, 0, 1.14), h, .004); box('slot', (.24, .052, .055), br, (-.465, 0, 1.055), h, .006); h.rotation_euler = (0, 0, R(-ajar))
    # bell
    box('bell', (.055, .016, .10), br, (-.72, -T / 2 - .010, 1.22), bevel=.006); ball('btn', .014, mat('btn', (.95, .85, .62), .4, emit=.8), None, (-.72, -T / 2 - .020, 1.22), (1, .5, 1)); box('num', (.20, .014, .13), mat('numb', (.03, .035, .05), .4), (.80, -T / 2 - .010, 1.66), bevel=.006); text('24', .10, br, (.80, -T / 2 - .020, 1.655), extrude=.004)
    # windows
    lit = glowing('roomlit', (1, .60, .28), .62)
    for wx in (-2.15, 2.35):
        box('glow', (1.2, .02, 1.5), lit, (wx, .75, 1.5), bevel=0); gp = mesh('hg', [(wx - .6, -.02, .75), (wx + .6, -.02, .75), (wx + .6, -.02, 2.25), (wx - .6, -.02, 2.25)], [(0, 1, 2, 3)], pane('shopglass', low=.06, high=.8), smooth=False); gp.visible_shadow = False
        for s in (-1, 1): box('wj', (.13, .05, 1.62), tr, (wx + s * .64, -T / 2 - .012, 1.5), bevel=.01); box('sash', (.05, .06, 1.5), tr, (wx + s * .575, -.03, 1.5), bevel=.006); tube('drape', [[((wx + s * (.30 + .06 * i), .22 + .03 * (i % 2), 2.30), 1), ((wx + s * (.36 + .05 * i), .22, 1.5), 1), ((wx + s * (.42 + .04 * i), .22 + .02 * (i % 2), .70), 1.1)] for i in range(6)], .036, mat('drape', (.62, .42, .30), .9, bump=.3, bump_scale=200))
        for z in (.78, 1.5, 2.22): box('wsh', (1.2, .06, .05), tr, (wx, -.03, z), bevel=.006)
        box('wh', (1.44, .06, .15), tr, (wx, -T / 2 - .012, 2.35), bevel=.01); box('ws', (1.5, .15, .06), tr, (wx, -T / 2 - .05, .70), bevel=.01); o = light('AREA', (wx, -.15, 1.6), 20, (1, .68, .38), 1.0, (wx, -3, 0)); o.visible_camera = o.visible_glossy = False
    hall(wp, wn, tr, oak, br, photos)
    if outside: porch(tr, br)
    return h


def glowing(name, col, k):
    """A lit room behind curtains: brighter in the middle, darker toward floor and ceiling."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, col, .9, emit=k); nt, N, L, b = nodes(m); g = N.new('ShaderNodeNewGeometry'); s = N.new('ShaderNodeTexNoise'); s.inputs['Scale'].default_value = 1.6; s.inputs['Detail'].default_value = 2; L.new(g.outputs['Position'], s.inputs['Vector']); mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .32; mr.inputs[2].default_value = .68; mr.inputs[3].default_value = k * .25; mr.inputs[4].default_value = k * 1.7; L.new(s.outputs[0], mr.inputs[0]); L.new(mr.outputs[0], b.inputs['Emission Strength']); return m


def frosted():
    """Obscured door glass, softly lit from the hall."""
    m = bpy.data.materials.get('frosted')
    if m: return m
    m = mat('frosted', (.90, .84, .72), .45); nt, N, L, b = nodes(m); b.inputs['Transmission Weight'].default_value = .85; b.inputs['IOR'].default_value = 1.2; v = N.new('ShaderNodeTexVoronoi'); v.inputs['Scale'].default_value = 60; tc = N.new('ShaderNodeTexCoord'); L.new(tc.outputs['Object'], v.inputs['Vector']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .004; L.new(v.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m


def porch(tr, br):
    deck = planks('deck', (.22, .20, .185), 8, .38); st = wet('path', (.20, .19, .18), (.7, .7), .55); PZ = 0
    box('deck', (5.6, 1.9, .10), deck, (.1, -1.03, -.06), bevel=.01); box('skirtp', (5.6, .05, .34), tr, (.1, -1.98, -.28), bevel=.01)
    for i in range(2): box('step', (1.7, .32, .15), deck, (0, -2.12 - i * .30, -.13 - i * .16), bevel=.012)
    box('mat', (.80, .48, .018), mat('coir', (.20, .125, .060), 1, bump=1, bump_scale=300), (0, -.42, .0), bevel=.004); text('WELCOME', .115, mat('matink', (.035, .028, .022), 1), (0, -.42, .0095), (0, 0, 0), extrude=.0005)
    for x in (-2.55, -1.0, 1.0, 2.75): box('post', (.13, .13, 2.55), tr, (x, -1.88, 1.27), bevel=.012); box('pcap', (.19, .19, .07), tr, (x, -1.88, 2.44), bevel=.012); box('pb', (.17, .17, .16), tr, (x, -1.88, .07), bevel=.012)
    for a, b_ in ((-2.55, -1.0), (1.0, 2.75)):
        for z in (.18, .86): box('rl', (b_ - a, .06, .055), tr, ((a + b_) / 2, -1.88, z), bevel=.01)
        n = round((b_ - a) / .125)
        for i in range(1, n): box('bal', (.032, .032, .66), tr, (a + (b_ - a) * i / n, -1.88, .52), bevel=.004)
    box('proof', (6.2, 2.4, .09), planks('proofc', (.62, .62, .60), 9, .6), (.1, -1.10, 2.72), bevel=.01); box('gut', (6.3, .12, .20), tr, (.1, -2.22, 2.66), bevel=.02); box('pshing', (6.4, 2.7, .08), brick('shing', (.075, .068, .072), (.02, .02, .02), .30, .16), (.1, -1.15, 3.05), rot=(R(14), 0, 0), bevel=.01)
    tube('chain', [[((0, -1.05, 2.68), 1), ((0, -1.05, 2.55), 1), ((0, -1.05, 2.44), 1)]], .006, br); lathe('lant', [(.02, .24), (.085, .20), (.075, .19), (.075, .02), (.085, 0), (.02, -.02)], mat('lantg', (1, .74, .42), .5, emit=7), None, (0, -1.05, 2.20), 6, subsurf=0).visible_shadow = False
    for k, a in enumerate(range(0, 360, 60)): tube('lb', [[((.082 * math.cos(R(a)), -1.05 + .082 * math.sin(R(a)), 2.20), 1), ((.082 * math.cos(R(a)), -1.05 + .082 * math.sin(R(a)), 2.3), 1), ((.082 * math.cos(R(a)), -1.05 + .082 * math.sin(R(a)), 2.40), 1)]], .005, mat('iron', (.03, .03, .035), .5, .7))
    o = light('POINT', (0, -1.05, 2.14), 44, (1, .84, .64), .10); o.visible_camera = o.visible_glossy = False
    for x, s, k in ((-.98, 5, 2.3), (1.05, 9, 2.6), (1.45, 12, 1.8), (-1.42, 21, 1.7)): pot(x, -.42, -.005, k, s)
    # rocking chair replaced by a simple bench under the window
    wd = planks('benchw', (.24, .13, .065), 9, .45)
    for j in range(4): box('pbs', (1.15, .085, .03), wd, (-2.05, -.62 + j * .10, .45), bevel=.006)
    for sx in (-.5, .5): box('pbl', (.05, .38, .43), wd, (-2.05 + sx, -.47, .215), bevel=.006)
    box('cush', (.42, .14, .36), mat('cush', (.46, .13, .10), .95, bump=.6, bump_scale=300), (-2.3, -.30, .64), bevel=.06, rot=(R(-14), 0, .1))
    box('path', (1.7, 9, .10), st, (0, -6.95, -.50), bevel=.01); box('lawn', (60, 30, .1), mat('lawn', (.045, .095, .025), .95, bump=1, bump_scale=45), (0, -14, -.53), bevel=0)
    e = empty('gr', (0, 0, -.44)); bus.tufts(e, -5, -.9, -7, -2.0, 15000, 6); bus.tufts(e, .9, 5, -7, -2.0, 15000, 8)
    mat('tleaf', (.055, .12, .035), .6, sss=.1)
    for i in range(11): x = -5.6 + i * 1.12; (abs(x) > 1.0) and bush(x, -2.55, .42 + .08 * (i % 3), i)
    leaf = mat('leaf0', (.060, .125, .020), .7, sss=.15); tk = mat('trunk', (.075, .050, .032), .9, bump=.8, bump_scale=30)
    for i, (tx, ty) in enumerate(((-5.2, -6.0), (5.8, -7.5), (-9, -17), (3.5, -19), (10, -16), (-3, -21))):
        for o in bus.tree(i, leaf, tk): o.location = (tx, ty, -.5); o.scale = (1.15, 1.15, 1.2); o.rotation_euler = (0, 0, i * 1.3)
    # neighbours across the road, for the view from inside
    box('road', (60, 6, .02), wet('tarmac', (.050, .050, .056), None, .50), (0, -14.5, -.46), bevel=0)
    for i, (x, c) in enumerate(((-9, (.42, .36, .28)), (0.5, (.30, .36, .38)), (10, (.45, .42, .40)))):
        box('nh', (7, 5, 3.4), siding(f'clapn{i}', c), (x, -24, 1.2), bevel=0); mesh('nr', [(x - 3.9, -20.9, 2.8), (x + 3.9, -20.9, 2.8), (x + 3.9, -24, 5.0), (x - 3.9, -24, 5.0), (x - 3.9, -27, 2.8), (x + 3.9, -27, 2.8)], [(0, 1, 2, 3), (3, 2, 5, 4)], mat('nroof', (.075, .068, .072), .9), smooth=False)
        for wx in (-2, 2): box('nw', (1.2, .04, 1.2), mat('homelit', (1, .62, .28), .9, emit=.85), (x + wx, -21.48, 1.4), bevel=0)
        box('nd', (.95, .05, 2.0), mat('nd', (.12, .07, .05), .5), (x, -21.47, .6), bevel=0)
    lamppost(-3.6, -11.2); dusk(.75); o = light('AREA', (5, -9, 6), 170, (.45, .56, 1), 4, (0, -1, 1)); o.visible_glossy = o.visible_camera = False


def frame(x, y, z, w, h_, yaw, path=None, col=(.4, .3, .2)):
    """Photo in a wooden frame with a mount. yaw 0 looks to -Y."""
    e = empty('frm', (x, y, z)); e.rotation_euler = (0, 0, R(yaw)); fm = mat('framew', (.16, .080, .038), .35, coat=.3)
    for s in (-1, 1): box('fv', (.025, .028, h_ - .048), fm, (s * (w / 2 - .012), 0, 0), e, .005); box('fh', (w, .028, .025), fm, (0, 0, s * (h_ / 2 - .012)), e, .005)
    box('mnt', (w - .03, .010, h_ - .03), mat('mount', (.80, .77, .70), .9), (0, .006, 0), e, 0)
    if path:
        p = uvgrid('ph', [(-w / 2 + .055, -.001, -h_ / 2 + .055), (w / 2 - .055, -.001, -h_ / 2 + .055), (-w / 2 + .055, -.001, h_ / 2 - .055), (w / 2 - .055, -.001, h_ / 2 - .055)], [(0, 0), (1, 0), (0, 1), (1, 1)], 2, pic_mat('ph_' + os.path.basename(path), path, .5), e)
    else: box('art', (w - .11, .006, h_ - .11), mat(f'art{col}', col, .8, bump=.4, bump_scale=30), (0, .001, 0), e, 0)
    return e


def hall(wp, wn, tr, oak, br, photos):
    X0, X1, Y1_, H = -1.05, 1.35, 6.2, 2.68; cw = mat('hceil', (.74, .71, .65), .9)
    box('hf', (X1 - X0, Y1_, .04), oak, ((X0 + X1) / 2, Y1_ / 2, -.021), bevel=0).rotation_euler = (0, 0, 0); box('hcl', (X1 - X0 + .2, Y1_, .1), cw, ((X0 + X1) / 2, Y1_ / 2, H + .05), bevel=0)
    # right wall solid, left wall opens on the living room between y 2.6 and 4.2
    runs = [(X1, 0, Y1_, 1), (X0, 0, 2.6, -1), (X0, 4.2, Y1_, -1)]
    for x, a, b_, s in runs:
        L_ = b_ - a; c = (a + b_) / 2; box('hw', (.1, L_, H), wp, (x + s * .05, c, H / 2), bevel=0); box('wn', (.022, L_, .88), wn, (x - s * .008, c, .46), bevel=0); box('wr', (.045, L_, .055), wn, (x - s * .016, c, .92), bevel=.012); box('sk', (.035, L_, .15), wn, (x - s * .016, c, .075), bevel=.01); box('cr', (.09, L_, .10), cw, (x - s * .035, c, H - .05), bevel=.03)
        n = max(1, round(L_ / .62))
        for i in range(n):
            q = a + (i + .5) * L_ / n; w_ = L_ / n - .16
            for d in (-1, 1): box('pf', (.014, .022, .52), wn, (x - s * .023, q + d * w_ / 2, .50), bevel=.005)
            for z in (.25, .75): box('pf', (.014, w_, .022), wn, (x - s * .023, q, z), bevel=.005)
    box('hot', (.1, 1.6, .45), wp, (X0 - .05, 3.4, H - .22), bevel=0)
    for y in (2.6, 4.2): box('oc', (.16, .10, 2.3), tr, (X0 - .02, y, 1.15), bevel=.01)
    box('och', (.176, 1.8, .13), tr, (X0 - .02, 3.4, 2.28), bevel=.01)
    # end wall with a window and a glowing doorway to the kitchen
    box('ew', (.62, .1, H), wp, (X0 + .31, Y1_, H / 2), bevel=0); box('ew', (.86, .1, H), wp, (X1 - .43, Y1_, H / 2), bevel=0); box('ewt', (.92, .1, .55), wp, (.03, Y1_, H - .275), bevel=0)
    for x in (-.45, .53): box('ec', (.10, .16, 2.18), tr, (x, Y1_ - .02, 1.09), bevel=.01)
    box('ect', (1.16, .176, .12), tr, (.04, Y1_ - .02, 2.2), bevel=.01)
    # kitchen beyond, softly seen
    box('kf', (4, 3, .04), oak, (0, 7.7, -.021), bevel=0); box('kb', (4, .1, 2.7), mat('kwall', (.58, .52, .38), .9), (0, 9.1, 1.35), bevel=0); box('kc', (2.6, .55, .90), mat('kcab', (.22, .32, .30), .5), (.1, 8.75, .45), bevel=.01); box('kt', (2.7, .60, .04), planks('shelfw', (.20, .105, .05), 3), (.1, 8.74, .92), bevel=.006); box('ku', (2.4, .32, .60), mat('kcab', (0, 0, 0)), (.1, 8.9, 1.80), bevel=.01); lathe('ket', [(.09, 0), (.10, .06), (.05, .16), (.02, .18)], mat('kettle', (.55, .08, .06), .25, coat=.5), None, (.05, 8.7, .94), 24)
    o = light('AREA', (0, 7.9, 2.55), 52, (1, .88, .72), 1.2, (0, 7.6, 0)); o.visible_camera = o.visible_glossy = False
    # living room glimpsed through the opening
    box('lf', (3.4, 4, .04), oak, (-2.8, 3.4, -.022), bevel=0); box('lb', (.1, 4, 2.7), mat('lwall', (.30, .36, .34), .9), (-4.4, 3.4, 1.35), bevel=0); [box('ls', (3.4, .1, 2.7), mat('lwall', (0, 0, 0)), (-2.8, y, 1.35), bevel=0) for y in (1.4, 5.4)]; box('lc', (3.4, 4, .1), cw, (-2.8, 3.4, H + .05), bevel=0); model('SheenWoodLeatherSofa', (-3.7, 3.4, 0), 90, .80); lamp((-3.9, 4.9, 0), .8); frame(-4.33, 3.4, 1.65, .8, .6, 90, None, (.42, .28, .14)); o = light('AREA', (-2.7, 3.4, 2.5), 46, (1, .86, .66), 1.2, (-2.7, 3.4, 0)); o.visible_camera = o.visible_glossy = False
    # runner, console with lamp and bowl, mirror, coats, photos
    rc = [(1.0, (.26, .050, .050)), (.88, (.56, .42, .26)), (.80, (.22, .040, .048))]
    for i, (w_, c) in enumerate(rc): box('runner', (w_ * .85, 4.6 - (1 - w_) * .9, .010 + .001 * i), mat(f'run{i}', c, .98, bump=.9, bump_scale=170), (.12, 3.1, .004 + .0005 * i), bevel=.003)
    wd = planks('console', (.20, .095, .045), 3, .3); cy = 1.75; cx = X1 - .20
    box('ct', (.36, 1.05, .035), wd, (cx, cy, .80), bevel=.008); box('cf', (.31, .98, .11), wd, (cx, cy, .73), bevel=.006)
    for sx in (-.13, .13):
        for sy in (-.46, .46): tube('cl', [[((cx + sx, cy + sy, .70), 1.3), ((cx + sx, cy + sy, .35), 1), ((cx + sx, cy + sy, 0), .7)]], .020, wd)
    lathe('lb', [(.06, 0), (.065, .015), (.03, .04), (.055, .12), (.06, .17), (.02, .25), (.012, .30)], mat('ceram', (.16, .28, .32), .2, coat=.5), None, (cx + .02, cy + .33, .82), 28); lathe('ls', [(.13, 0), (.085, .17)], mat('lshade', (1, .70, .40), .8, emit=2.1), None, (cx + .02, cy + .33, 1.10), 32, subsurf=0).visible_shadow = False; o = light('POINT', (cx + .02, cy + .33, 1.17), 15, (1, .68, .38), .07); o.visible_camera = o.visible_glossy = False
    lathe('bowl', [(.03, 0), (.09, .045), (.085, .045), (.02, .008)], mat('bowl', (.70, .62, .48), .3), None, (cx, cy - .12, .82), 24); pot(cx + .02, cy - .36, .82, 1.0, 7)
    mr = mat('mirror', (.92, .92, .92), .02, 1); m_ = lathe('mir', [(.001, 0), (.29, 0), (.29, .004), (.001, .004)], mr, None, (X1 - .012, cy, 1.62), 48, subsurf=0); m_.rotation_euler = (0, R(-90), 0); tor = tube('mfr', [[((X1 - .018, cy + .30 * math.cos(R(a)), 1.62 + .30 * math.sin(R(a))), 1) for a in range(0, 372, 12)]], .017, br)
    # coat rail on the left, near the door
    box('rail', (.025, 1.0, .11), wd, (X0 + .022, 1.35, 1.72), bevel=.008)
    for i, c in enumerate(((.10, .13, .20), None, (.36, .22, .08), None)):
        y = .98 + i * .25; tube('hook', [[((X0 + .03, y, 1.73), 1), ((X0 + .085, y, 1.69), 1), ((X0 + .095, y, 1.75), 1)]], .007, br)
        if c: coat(X0 + .10, y, 1.70, c, i)
    for x, y in ((X0 + .17, .95), (X0 + .17, 1.12)): shoe(x, y, (.10, .06, .04)); 
    P = list(photos); spots = [(X1 - .02, 3.0, 1.62, .40, .50, -90), (X1 - .02, 3.62, 1.70, .34, .28, -90), (X1 - .02, 4.35, 1.62, .46, .36, -90), (X0 + .02, 2.12, 1.62, .34, .42, 90), (X0 + .02, 4.9, 1.62, .42, .52, 90), (.96, Y1_ - .07, 1.6, .34, .42, 0)]
    for i, (x, y, z, w_, h_, yaw) in enumerate(spots): frame(x, y, z, w_, h_, yaw, P[(i // 2) % len(P)] if P and i % 2 == 0 else None, ((.42, .28, .14), (.16, .24, .30), (.30, .18, .14))[i % 3])
    lathe('hl', [(.02, .06), (.12, .05), (.16, 0), (.10, -.05), (.01, -.07)], mat('hlamp', (1, .80, .56), .8, emit=3.4), None, (.12, 2.2, H - .07), 32, subsurf=0).visible_shadow = False
    for y, e_ in ((1.2, 26), (3.6, 30), (5.2, 18)): o = light('AREA', (.12, y, H - .12), e_ * 1.15, (1, .89, .74), .7, (.12, y, 0)); o.visible_camera = o.visible_glossy = False


def coat(x, y, z, col, seed):
    m = mat(f'coat{seed}', col, .95, bump=.5, bump_scale=260)
    lathe('coat', [(.015, .02), (.05, -.03), (.15, -.12), (.17, -.28), (.155, -.55), (.18, -.92), (.15, -.925)], m, None, (x, y, z), 40, warp=lambda v: Vector((v.x * .42 * (1 + .22 * math.sin(math.atan2(v.y, v.x) * 7 + v.z * 3)), v.y * (1 + .05 * math.sin(v.z * 9 + seed)), v.z)))
    for s in (-1, 1): tube('slv', [[((x, y + s * .11, z - .10), 1), ((x + .03, y + s * .185, z - .40), .95), ((x + .035, y + s * .17, z - .72), .8)]], .052, m)


def shoe(x, y, col):
    m = mat('shoel', col, .35, coat=.3); mesh_ = ball('shoe', .05, m, None, (x, y, .045), (2.6, .82, .9)); box('sole', (.27, .088, .018), mat('soler', (.05, .045, .04), .8), (x, y, .009), bevel=.008); return mesh_
