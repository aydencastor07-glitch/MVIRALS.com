"""School canteen set, food and paper props. Milo sits at (0,0) facing -Y: table, aisle, then the serving counter and the cook."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'exam'), os.path.join(HERE, '..')]
from room import *
import props
from PIL import Image, ImageDraw, ImageFont, ImageFilter
B = os.path.join(HERE, '..', 'build'); HAND = f'{B}/caveat.ttf'; SANS = props.SANS
X0, X1, Y0, Y1, H = -6.4, 6.4, -5.2, 7.8, 3.4
TOP = .762                                  # table surface
SEATX = (-.78, 0, .78); OPP = -1.25        # three seats a side; the far side sits at y - 1.25 looking back
TABLES = [(c * 3.7, r * 2.75) for r in (0, 1, 2) for c in (-1, 0, 1)]
BOARD = (3.45, Y0 + .06, 1.78); BW_, BH_ = 1.95, 1.42; DOOR = (X1, -2.25)


# ------------------------------------------------------------ painted things
def _cache(name, fn):
    out = f'{B}/{name}.png'
    if not os.path.exists(out): fn().save(out)
    return out


def _hand(d, xy, t, s, col, w=2, anchor='mm'): d.text(xy, t, font=ImageFont.truetype(HAND, s), fill=col, anchor=anchor, stroke_width=w, stroke_fill=col)


def art_menu():
    def f():
        im = Image.new('RGB', (1950, 1420), (30, 34, 36)); rnd = random.Random(5); sm = Image.new('L', im.size, 0); q = ImageDraw.Draw(sm)
        for _ in range(34): x, y = rnd.randint(0, 1950), rnd.randint(0, 1420); q.line((x, y, x + rnd.randint(200, 700), y + rnd.randint(-80, 80)), fill=24, width=80)
        im.paste((170, 178, 180), (0, 0), sm.filter(ImageFilter.GaussianBlur(30))); d = ImageDraw.Draw(im); c, y_, r_ = (236, 238, 230), (246, 208, 92), (240, 130, 110)
        _hand(d, (975, 170), "TODAY'S MENU", 270, y_, 6); d.line((330, 300, 1620, 288), fill=y_, width=9)
        for i, (a, b) in enumerate((('Spaghetti', '2.50'), ('Mash and peas', '2.00'), ('Tomato soup', '1.80'))): _hand(d, (190, 440 + i * 165), a, 190, c, 4, 'lm'); _hand(d, (1760, 440 + i * 165), b, 180, c, 3, 'rm')
        d.line((190, 930, 1760, 942), fill=(150, 155, 155), width=5); _hand(d, (975, 1075), "EAT WELL!", 230, r_, 6); _hand(d, (975, 1285), "DON'T BE LATE.", 215, c, 5); return im
    return _cache('canteen_menu', f)


def _paper(w, h, tone, seed, fibre=5000):
    im = Image.new('RGB', (w, h), tone); d = ImageDraw.Draw(im); rnd = random.Random(seed)
    for _ in range(fibre): x, y = rnd.randrange(w), rnd.randrange(h); c = rnd.randrange(-7, 7); d.line((x, y, x + rnd.randrange(12), y + rnd.randrange(-3, 4)), fill=tuple(t + c for t in tone))
    return im, d


def art_note():
    def f():
        im, d = _paper(1100, 780, (241, 236, 220), 3); s = Image.new('L', im.size, 0); q = ImageDraw.Draw(s); q.line((550, 0, 550, 780), fill=60, width=16); im.paste((150, 145, 130), (0, 0), s.filter(ImageFilter.GaussianBlur(9)))          # the fold
        k = (22, 24, 34); _hand(d, (550, 190), "DON'T EAT.", 262, k, 7); _hand(d, (550, 420), "HE'S WATCHING", 178, k, 6); _hand(d, (550, 620), "YOU.", 285, (168, 18, 20), 8); d.line((400, 735, 712, 722), fill=(168, 18, 20), width=10); return im
    return _cache('canteen_note', f)


def art_deed():
    def f():
        im, d = _paper(1240, 1600, (244, 242, 234), 8); k = (26, 28, 36); F = lambda s: ImageFont.truetype(SANS, s); g = (120, 124, 134)
        d.rectangle((50, 50, 1190, 1550), outline=k, width=6); d.text((620, 170), 'LAND SALE', font=F(150), fill=k, anchor='mm'); d.text((620, 300), 'SCHOOL GROUNDS', font=F(82), fill=(168, 18, 20), anchor='mm')
        rnd = random.Random(2)
        for i in range(9):
            x = 130
            while x < 1040: w = rnd.randint(40, 150); d.rectangle((x, 420 + i * 58, min(1110, x + w), 436 + i * 58), fill=g); x += w + 22
        d.text((130, 1010), 'PRICE', font=F(66), fill=k); d.text((1110, 1010), '$4,000,000', font=F(84), fill=k, anchor='ra'); d.line((130, 1330, 760, 1330), fill=k, width=5); d.text((130, 1350), 'The Headmaster', font=F(46), fill=k); _hand(d, (430, 1240), 'R. Grimshaw', 190, (24, 44, 150), 4)
        st = Image.new('L', (430, 210), 0); q = ImageDraw.Draw(st); q.rounded_rectangle((10, 10, 420, 200), 24, outline=255, width=14); q.text((215, 105), 'SOLD', font=F(130), fill=255, anchor='mm'); st = st.rotate(14, expand=True, resample=Image.BICUBIC); im.paste((190, 20, 24), (740, 1170), st); return im
    return _cache('canteen_deed', f)


def art_banner(t, bg, fg, name):
    def f():
        im = Image.new('RGB', (2400, 420), bg); d = ImageDraw.Draw(im); d.text((1200, 210), t, font=ImageFont.truetype(SANS, 220), fill=fg, anchor='mm'); return im
    return _cache(name, f)


# ------------------------------------------------------------ materials
def checker(name, a, b, size=.42, rough=.22):
    """Waxed vinyl tiles with seams, scuffs and uneven shine."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, a, rough); nt = m.node_tree; N, L = nt.nodes, nt.links; bs = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); g = N.new('ShaderNodeNewGeometry')
    c = N.new('ShaderNodeTexChecker'); c.inputs['Scale'].default_value = 1 / size; c.inputs[1].default_value = (*a, 1); c.inputs[2].default_value = (*b, 1); sh = N.new('ShaderNodeVectorMath'); sh.inputs[1].default_value = (.007, .013, .11); L.new(g.outputs['Position'], sh.inputs[0]); L.new(sh.outputs[0], c.inputs[0])
    n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.9; n.inputs['Detail'].default_value = 9; n.inputs['Roughness'].default_value = .7; L.new(g.outputs['Position'], n.inputs['Vector']); mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = .3; mr.inputs[2].default_value = .7; mr.inputs[3].default_value = .80; mr.inputs[4].default_value = 1.08; L.new(n.outputs[0], mr.inputs[0])
    v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; L.new(c.outputs[0], v.inputs[0]); L.new(mr.outputs[0], v.inputs['Scale']); L.new(v.outputs[0], bs.inputs['Base Color']); r_ = N.new('ShaderNodeMapRange'); r_.inputs[1].default_value = .35; r_.inputs[2].default_value = .65; r_.inputs[3].default_value = rough + .16; r_.inputs[4].default_value = rough - .06; L.new(n.outputs[0], r_.inputs[0]); L.new(r_.outputs[0], bs.inputs['Roughness']); return m


def tiles(name, tone, w=.20, h=.10, rough=.16):
    """Glazed wall tiles, running bond (object space x / z)."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, tone, rough, coat=.3); nt = m.node_tree; N, L = nt.nodes, nt.links; bs = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); g = N.new('ShaderNodeNewGeometry'); mp = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], mp.inputs[0]); cb = N.new('ShaderNodeCombineXYZ'); ad = N.new('ShaderNodeMath'); L.new(mp.outputs[0], ad.inputs[0]); L.new(mp.outputs[1], ad.inputs[1]); L.new(ad.outputs[0], cb.inputs[0]); L.new(mp.outputs[2], cb.inputs[1])
    br = N.new('ShaderNodeTexBrick'); L.new(cb.outputs[0], br.inputs['Vector'])
    for k, v in (('Scale', 1), ('Mortar Size', .003), ('Brick Width', w), ('Row Height', h)): br.inputs[k].default_value = v
    br.inputs['Color1'].default_value = (*tone, 1); br.inputs['Color2'].default_value = (*[c * .90 for c in tone], 1); br.inputs['Mortar'].default_value = (.32, .31, .29, 1); L.new(br.outputs[0], bs.inputs['Base Color']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .003; bp.invert = True; L.new(br.outputs['Fac'], bp.inputs['Height']); L.new(bp.outputs[0], bs.inputs['Normal']); return m


def steel(): return mat('inox', (.58, .59, .60), .24, 1, bump=.05, bump_scale=60)
def sauce(): return mat('sauce', (.50, .062, .012), .22, coat=.6, bump=.8, bump_scale=60)
def noodle(): return mat('noodle', (.72, .46, .15), .32, sss=.15, coat=.3)
def mashm(): return mat('mash', (.78, .66, .36), .55, sss=.2, bump=.9, bump_scale=70)
def peam(): return mat('pea', (.11, .30, .03), .30, sss=.15, coat=.4)
def china(): return mat('china', (.86, .85, .82), .14, coat=.7)
def meatm(): return mat('meat', (.13, .045, .018), .42, bump=1, bump_scale=130, coat=.3)


# ------------------------------------------------------------ food
def spaghetti(parent, r=.074, n=46, seed=1, h=.040, loc=(0, 0, 0)):
    rnd = random.Random(seed); st = []
    for _ in range(n):
        a = rnd.uniform(0, 6.28); q = rnd.uniform(.2, 1) ** .6 * r; w = rnd.uniform(.9, 2.6) * rnd.choice((-1, 1)); z = h * (1 - (q / r) ** 2) + .006; k = rnd.uniform(.4, 1.1)
        st.append([((loc[0] + math.cos(a + w * u) * q * (1 - .25 * k * u), loc[1] + math.sin(a + w * u) * q * (1 - .25 * k * u), loc[2] + max(.004, z + .010 * math.sin(u * 5 + a) + rnd.uniform(-.003, .003))), 1) for u in (0, .2, .4, .6, .8, 1)])
    return tube('spag', st, .0021, noodle(), parent, 2)


def lump(name, r, m, parent=None, loc=(0, 0, 0), sc_=(1, 1, .6), seed=1, amp=.22, seg=40):
    from mathutils import noise
    def w(v): d = v.normalized(); return v * (1 + amp * noise.noise(d * 2.1 + Vector((seed * 3.7, seed, 0))) * 1.6 + amp * .22 * noise.noise(d * 4.2 + Vector((0, seed * 1.3, 0))))
    return ball(name, r, m, parent, loc, sc_, warp=w, seg=seg)


def plate(kind, parent, seed=1, r=.118):
    lathe('plate', [(.001, 0), (r * .60, 0), (r * .64, .004), (r * .98, .017), (r, .020), (r * .97, .021), (r * .62, .008), (.001, .006)], china(), parent, seg=48)
    if kind == 'spag':
        spaghetti(parent, seed=seed, loc=(0, 0, .008)); lump('sc', .042, sauce(), parent, (.004, .002, .048), (1.15, 1.05, .36), seed)
        for i in range(3): lump('mb', .0145, meatm(), parent, (.020 * math.cos(i * 2.2 + seed), .020 * math.sin(i * 2.2 + seed), .062), (1, 1, .95), seed + i, .10, 16)
        for i in range(5): box('bas', (.009, .006, .001), mat('basil', (.05, .20, .03), .5), (.026 * math.cos(i * 1.7), .026 * math.sin(i * 1.7), .066 + .002 * (i % 2)), parent, 0, (.4 * i, .3, i))
    else:
        lump('ms', .048, mashm(), parent, (-.030, .020, .018), (1, .95, .62), seed); rnd = random.Random(seed)
        for i in range(46): a = rnd.uniform(0, 6.28); q = rnd.uniform(0, 1) ** .5 * .036; ball('pea', .0050, peam(), parent, (.040 + math.cos(a) * q, .026 + math.sin(a) * q, .0125 + (.0085 if q < .022 and i % 2 else 0)), seg=10)
        for i in range(2): tube('saus', [[((-.030 + .0 * i, -.052 - .024 * i, .024), .7), ((-.012, -.050 - .024 * i, .025), 1), ((.022, -.048 - .024 * i, .025), 1), ((.044, -.044 - .024 * i, .024), .7)]], .0115, mat('saus', (.24, .075, .025), .28, coat=.5, bump=.4, bump_scale=90), parent)
        lump('gr', .040, mat('gravy', (.10, .035, .012), .15, coat=.6), parent, (-.030, .018, .038), (.75, .7, .28), seed + 4)


def fork(parent=None, name='fork'):
    """Along +y from the handle end (0) to the tines (.19), bowl up (+z)."""
    e = empty(name, parent=parent); m = mat('cutl', (.70, .70, .71), .16, 1)
    P = [(-.0045, 0, 0), (.0045, 0, 0), (-.0055, .03, .001), (.0055, .03, .001), (-.0032, .09, .003), (.0032, .09, .003), (-.0035, .122, .0), (.0035, .122, .0), (-.0115, .138, -.003), (.0115, .138, -.003), (-.0120, .150, -.003), (.0120, .150, -.003)]; o = mesh('fh', P, [(i, i + 1, i + 3, i + 2) for i in range(0, 10, 2)], m, e, subsurf=2); s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = .0020; s.offset = 0
    for i in range(4): x = -.0100 + i * .00667; tube('tine', [[((x, .147, -.003), 1.2), ((x, .170, -.0005), 1), ((x * .96, .192, .007), .6)]], .0013, m, e, 3)
    return e


def tray(parent, col=(.06, .19, .36), w=.42, d=.32, k=0):
    """Moulded plastic canteen tray with a raised rim."""
    m = mat(f'tray{k}', col, .38, bump=.15, bump_scale=500); vs, fs = [], []; ring = [(.0, .003), (.90, .003), (.93, .005), (.985, .019), (1.0, .020), (1.0, .016), (.95, .0005), (.0, .0)]; n = 64
    for r, z in ring:
        for i in range(n):
            a = 2 * math.pi * i / n; c, s = math.cos(a), math.sin(a); u = (abs(c) ** 6 + abs(s) ** 6) ** (-1 / 6); q = r if r else .002; vs.append((c * u * q * w / 2, s * u * q * d / 2, z)) if r < .5 or True else None
    for j in range(len(ring) - 1):
        for i in range(n): k_ = (i + 1) % n; fs.append((j * n + i, j * n + k_, (j + 1) * n + k_, (j + 1) * n + i))
    return mesh('tray', vs, fs, m, parent)


def glass(parent, loc, fill=(.80, .83, .84), k=0):
    lathe('gl', [(.001, 0), (.028, 0), (.033, .105), (.0315, .105), (.0268, .005), (.001, .005)], mat('glassy', (.80, .86, .87), .05, coat=1), parent, loc, 28, subsurf=0) if False else None
    c = [(.72, .08, .06), (.10, .36, .55), (.86, .62, .10), (.80, .80, .78)][k % 4]; lathe('cup', [(.001, 0), (.029, 0), (.036, .096), (.0375, .098), (.034, .096), (.028, .008), (.001, .008)], mat(f'cup{k % 4}', c, .32, coat=.3), parent, loc, 28, subsurf=0); lathe('juice', [(.001, .078), (.0335, .078)], mat('juice', (.65, .27, .03), .08, coat=.6), parent, loc, 28, subsurf=0)


def noodles(parent, r=.03, n=7, seed=1):
    """A few limp strands lying on a surface (local z up)."""
    rnd = random.Random(seed); S_ = []
    for i in range(n):
        a, x, y, k = rnd.uniform(0, 6.3), rnd.uniform(-.7, .7) * r, rnd.uniform(-.7, .7) * r, rnd.uniform(-34, 34); P = []
        for j in range(8): P.append(((x, y, .005 + .0012 * (i % 5) + .002 * math.sin(j)), 1)); a += k * r * .30 + rnd.uniform(-.25, .25); x += math.cos(a) * r * .30; y += math.sin(a) * r * .30
        S_.append(P)
    return tube('nd', S_, .0021, noodle(), parent, 2)


def carton(parent, loc, yaw=0):
    e = empty('carton', loc, parent); e.rotation_euler = (0, 0, yaw); w = mat('cartonw', (.86, .87, .88), .45); box('cb', (.058, .058, .072), w, (0, 0, .036), e, .003); box('cbl', (.0586, .0586, .030), mat('cartonb', (.05, .22, .52), .45), (0, 0, .030), e, .003)
    mesh('ct', [(-.029, -.029, .072), (.029, -.029, .072), (.029, .029, .072), (-.029, .029, .072), (-.029, 0, .094), (.029, 0, .094)], [(0, 1, 5, 4), (2, 3, 4, 5), (1, 2, 5), (3, 0, 4)], w, e, smooth=False); box('cf', (.058, .004, .016), w, (0, 0, .101), e, .001)


def apple(parent, loc, r=.036, k=0):
    ball('apple', r, mat(f'apple{k}', ((.50, .02, .02), (.28, .42, .04))[k], .22, coat=.6), parent, loc, (1, 1, .92), warp=lambda v: v * (1 - .16 * math.exp(-((v.x ** 2 + v.y ** 2) ** .5 / (r * .35)) ** 2) * (1 if v.z > 0 else .6)), seg=28); tube('stem', [[((loc[0], loc[1], loc[2] + r * .74), 1), ((loc[0] + .002, loc[1], loc[2] + r * 1.0), 1), ((loc[0] + .006, loc[1], loc[2] + r * 1.18), 1)]], .0014, mat('stem', (.12, .06, .02), .8), parent)


def setting(kind='spag', k=0, parent=None, with_fork=True, with_plate=True):
    """A full lunch tray; local +y points away from the eater."""
    e = empty('setting', parent=parent); tray(e, [(.055, .17, .33), (.42, .06, .045), (.07, .25, .17), (.48, .30, .05)][k % 4], k=k % 4)
    if with_plate: p = empty('pl', (-.055, -.02, .004), e); plate(kind, p, seed=k + 1)
    glass(e, (.145, .085, .004), k=k); (carton if k % 2 else lambda q, l, y=0: apple(q, (l[0], l[1], .038), k=k % 2))(e, (.140, -.045, .004))
    if with_fork: f = fork(e); f.location = (.090, -.12, .008); f.rotation_euler = (0, 0, R(4))
    box('nap', (.09, .13, .003), mat('napkin', (.84, .83, .80), .95, bump=.6, bump_scale=300), (.146, .0, .006) if False else (-.155, .125, .006), e, 0, (0, 0, .2)); return e


_LIB = {}


def library():
    """Off-scene masters, reused as light instances everywhere."""
    if _LIB: return _LIB
    for k in range(4):
        c = bpy.data.collections.new(f'set{k}'); before = set(bpy.data.objects); setting('spag' if k % 2 == 0 else 'mash', k)
        for o in set(bpy.data.objects) - before: bpy.context.scene.collection.objects.unlink(o); c.objects.link(o)
        _LIB[k] = c
    return _LIB


def drop(k, loc, yaw=0):
    e = empty('inst', loc); e.instance_type = 'COLLECTION'; e.instance_collection = library()[k % 4]; e.rotation_euler = (0, 0, yaw); return e


# ------------------------------------------------------------ furniture
def table(x, y, serve=(), seed=0):
    """Long table and its two benches; serve = seat indices (0-2 near side, 3-5 far side) that get a tray."""
    e = empty('table', (x, y, 0)); top = mat('tabtop', (.66, .62, .53), .30, coat=.25, bump=.08, bump_scale=500); ed = mat('tabedge', (.05, .17, .30), .4); st = mat('tsteel', (.42, .43, .45), .3, .9); se = planks('bench', (.44, .25, .11), 5, .36)
    box('tt', (2.50, .75, .028), top, (0, -.625, TOP - .014), e, .010); box('te', (2.51, .76, .016), ed, (0, -.625, TOP - .022), e, .006)
    for sx in (-1.02, 1.02):
        tube('tl', [[((sx, -.38, .02), 1), ((sx, -.52, .35), 1), ((sx, -.42, .73), 1)], [((sx, -.87, .02), 1), ((sx, -.73, .35), 1), ((sx, -.83, .73), 1)], [((sx, -.36, .71), 1), ((sx, -.6, .71), 1), ((sx, -.89, .71), 1)]], .018, st, e)
    tube('tb', [[((-1.02, -.625, .36), 1), ((0, -.625, .36), 1), ((1.02, -.625, .36), 1)]], .014, st, e)
    for by in (.03, -1.28):
        box('bs', (2.45, .30, .035), se, (0, by, .445), e, .012)
        for sx in (-.95, .95): tube('bl', [[((sx, by - .11, .01), 1), ((sx, by - .10, .25), 1), ((sx, by - .09, .43), 1)], [((sx, by + .11, .01), 1), ((sx, by + .10, .25), 1), ((sx, by + .09, .43), 1)], [((sx, by - .1, .2), 1), ((sx, by, .2), 1), ((sx, by + .1, .2), 1)]], .013, st, e)
    rnd = random.Random(seed)
    for i in serve: far = i > 2; drop(rnd.randrange(4), (x + SEATX[i % 3] + rnd.uniform(-.02, .02), y + (-.80 if far else -.45), TOP), (math.pi if far else 0) + math.pi * 0 + rnd.uniform(-.05, .05) + math.pi)
    return e


def counter():
    """Steel serving line with hot wells, glass guard and heat lamps; the kitchen wall behind it."""
    s = steel(); xa, xb, yc = -3.4, 1.7, -3.55; L_ = xb - xa; cx = (xa + xb) / 2
    box('cbody', (L_, .62, .84), tiles('ctile', (.10, .33, .36), .15, .15), (cx, yc, .43), bevel=.01); box('ckick', (L_ + .02, .56, .10), mat('kick', (.03, .03, .035), .6), (cx, yc, .05), bevel=0); box('ctop', (L_ + .06, .16, .03), s, (cx, yc - .28, .875), bevel=.008); box('ctop', (L_ + .06, .14, .03), s, (cx, yc + .29, .875), bevel=.008)
    for z_, dy in ((.80, .42), (.80, .50), (.80, .58)): tube('rail', [[((xa, yc + dy, z_), 1), ((cx, yc + dy, z_), 1), ((xb, yc + dy, z_), 1)]], .012, s)
    for i in range(6): x = xa + .1 + i * (L_ - .2) / 5; box('br', (.02, .30, .03), s, (x, yc + .44, .775), bevel=.004)
    W = 6; w = L_ / W; rnd = random.Random(3)
    for i in range(W):
        x = xa + (i + .5) * w; box('div', (.05, .44, .03), s, (x - w / 2, yc, .875), bevel=.006); box('well', (w - .05, .43, .02), mat('wellin', (.30, .30, .31), .3, 1), (x, yc, .80), bevel=0)
        k = i % 5
        if k == 0: spaghetti(None, .30, 150, i, .05, (x, yc, .82)).scale = (1, 1, 1); lump('sc', .17, sauce(), None, (x, yc, .862), (1.2, .8, .16), i)
        elif k == 1:
            for j in range(260): ball('pea', .0062, peam(), None, (x + rnd.uniform(-.36, .36), yc + rnd.uniform(-.18, .18), .836 + rnd.uniform(0, .02)), seg=8)
            box('pb', (w - .08, .40, .03), mat('peabase', (.07, .20, .02), .5), (x, yc, .825), bevel=0)
        elif k == 2: [lump('mh', .13, mashm(), None, (x - .24 + j * .16, yc + .05 * (-1) ** j, .845), (1, 1.15, .42), j + 9, .3) for j in range(4)]
        elif k == 3:
            for j in range(22): xx, yy = x - .30 + (j % 8) * .085, yc - .12 + (j // 8) * .11; tube('saus', [[((xx - .035, yy, .84), .7), ((xx, yy + .006, .846), 1), ((xx + .035, yy, .84), .7)]], .016, mat('saus', (.24, .075, .025), .28, coat=.5, bump=.4, bump_scale=90), res=3)
        else: box('soup', (w - .08, .40, .03), mat('tsoup', (.48, .055, .015), .10, coat=.6), (x, yc, .84), bevel=.004)
    lad = tube('ladle', [[((1.18, yc + .02, .86), 1.6), ((1.16, yc - .08, .98), 1), ((1.12, yc - .26, 1.16), 1)]], .007, s)
    # glass guard on posts, shelf, lamps
    g = pane('guard', (.93, .97, .96), .045, .7)
    for x in (xa + .05, cx, xb - .05): tube('post', [[((x, yc + .26, .88), 1), ((x, yc + .26, 1.15), 1), ((x, yc + .20, 1.36), 1)]], .014, s)
    o = mesh('gg', [(xa + .05, yc + .275, 1.04), (xb - .05, yc + .275, 1.04), (xb - .05, yc + .19, 1.35), (xa + .05, yc + .19, 1.35)], [(0, 1, 2, 3)], g, smooth=False); o.visible_shadow = False; box('gs', (L_ - .06, .30, .014), s, (cx, yc + .06, 1.375), bevel=.004)
    for i in range(4): cup_ = lathe('pile', [(.001, 0), (.030, 0), (.038, .1), (.001, .1)], mat(f'cup{i % 4}', (.8, .8, .78), .3), None, (xa + .5 + i * .16, yc + .05, 1.383), 20, subsurf=0)
    for i in range(5):
        x = xa + .55 + i * (L_ - 1.1) / 4; cp = mat('copper', (.80, .33, .16), .22, 1); lathe('lampd', [(.018, .16), (.03, .15), (.10, .05), (.115, 0), (.108, 0), (.02, .13)], cp, None, (x, yc - .12, 1.72), 36); tube('wire', [[((x, yc - .12, 1.87), 1), ((x, yc - .12, 2.6), 1), ((x, yc - .12, H), 1)]], .005, mat('pkd', (.02, .02, .025), .7)); ball('bulb', .032, mat('hot', (1, .55, .22), .5, emit=14), None, (x, yc - .12, 1.745)); l = light('SPOT', (x, yc - .12, 1.71), 34, (1, .66, .36), .05, (x, yc - .10, .8)); l.data.spot_size = R(110); l.data.spot_blend = .8
    # kitchen wall
    y = Y0; box('splash', (L_ + 1.2, .02, 1.65), tiles('ktile', (.74, .75, .71)), (cx, y + .015, 1.72), bevel=0); box('kbench', (L_ + .9, .55, .90), s, (cx, y + .30, .45), bevel=.01)
    for z_ in (1.55, 2.0): box('kshelf', (L_ + .3, .28, .025), s, (cx, y + .16, z_), bevel=.004)
    for i in range(17):
        x = xa + .12 + i * .30; z_ = 1.565 if i % 2 else 2.015; r_ = rnd.uniform(.07, .115); hh = rnd.uniform(.10, .22)
        if i % 3: lathe('pot', [(.001, 0), (r_ * .95, 0), (r_, .01), (r_, hh), (r_ * 1.03, hh + .004), (r_ * .96, hh), (.001, hh * .9)], s, None, (x, y + .16, z_), 28); tube('ph', [[((x + r_, y + .16, z_ + hh * .8), 1), ((x + r_ + .035, y + .16, z_ + hh * .8), 1), ((x + r_, y + .16, z_ + hh * .55), 1)]], .006, s)
        else: [box('jar', (.075, .075, .15), mat(f'jar{(i + j) % 4}', [(.55, .30, .08), (.45, .06, .04), (.12, .28, .08), (.62, .55, .40)][(i + j) % 4], .35, coat=.3), (x - .08 + j * .085, y + .15, z_ + .075), bevel=.012) for j in range(3)]
    lathe('bigpot', [(.001, 0), (.20, 0), (.21, .01), (.21, .30), (.216, .305), (.20, .30), (.001, .28)], s, None, (-2.5, y + .32, .90), 40); lathe('bigpot', [(.001, 0), (.15, 0), (.16, .01), (.16, .20), (.166, .205), (.15, .20), (.001, .18)], s, None, (.7, y + .32, .90), 40)
    box('hood', (2.6, .75, .32), s, (cx - .3, y + .42, 2.62), bevel=.02); box('hood2', (1.0, .5, .8), s, (cx - .3, y + .3, 3.1), bevel=.02); light('AREA', (cx, y + .75, 2.44), 26, (.93, .97, 1), 1.4, (cx, y + .8, 0)).visible_camera = False


def doors(parent_name='ddoor'):
    """Double swing doors with round windows in the right wall; returns the two hinges (rotate about z)."""
    e = empty(parent_name, (DOOR[0] - .02, DOOR[1], 0)); e.rotation_euler = (0, 0, R(-90)); tr = mat('trim', (.62, .59, .54), .5); dm = mat('ddoor', (.055, .19, .27), .42, coat=.25); s = steel(); out = []
    for x in (-.98, .98): box('jamb', (.10, .20, 2.30), tr, (x, 0, 1.15), e, .012)
    box('hd', (2.06, .20, .12), tr, (0, 0, 2.32), e, .012)
    for sd in (-1, 1):
        h = empty('dh', (sd * .93, 0, 0), e); out.append(h); q = -sd; vs, fs = [], []; n = 48; w, hh = .925, 2.24; cx, cz, r_ = w / 2, 1.58, .17
        for y_ in (-.022, .022):                                       # leaf with a real round hole
            for i in range(n):
                a = 2 * math.pi * i / n; c_, s_ = math.cos(a), math.sin(a); tx = min((cx) / abs(c_) if abs(c_) > 1e-6 else 9, ((hh - cz) if s_ > 0 else (cz - .02)) / abs(s_) if abs(s_) > 1e-6 else 9); vs += [(q * (cx + c_ * r_), y_, cz + s_ * r_), (q * (cx + c_ * tx), y_, cz + s_ * tx)]
        for k in (0, 1):
            for i in range(n): j = (i + 1) % n; o = k * 2 * n; fs.append((o + 2 * i, o + 2 * i + 1, o + 2 * j + 1, o + 2 * j))
        for i in range(n): j = (i + 1) % n; fs += [(2 * i, 2 * j, 2 * n + 2 * j, 2 * n + 2 * i), (2 * i + 1, 2 * j + 1, 2 * n + 2 * j + 1, 2 * n + 2 * i + 1)]
        lf = mesh('leaf', vs, fs, dm, h, smooth=False); g = lathe('dg', [(.001, 0), (.17, 0)], pane('guard', (.93, .97, .96), .045, .7), h, (q * cx, 0, cz), 40, subsurf=0); g.rotation_euler = (R(90), 0, 0)
        for y_ in (-.026, .026): t = tube('dr', [[((q * cx + .178 * math.cos(R(a)), y_, cz + .178 * math.sin(R(a))), 1) for a in range(0, 361, 15)]], .012, s, h); box('push', (.09, .008, .34), s, (q * .83, y_, 1.08), h, .003); box('kickp', (.80, .006, .26), s, (q * cx, y_, .17), h, .003)
    return out


def hall(detail=True, serve='all', trays=True, food_on_floor=False):
    """The whole room. Returns the door hinges."""
    wall = plaster('kwall', (.70, .66, .54)); low = plaster('klow', (.80, .46, .09), .45); tr = mat('trim', (.62, .59, .54), .5); D = Y1 - Y0; W_ = X1 - X0; my = (Y0 + Y1) / 2
    box('floor', (W_ + .2, D + .2, .04), checker('kfloor', (.52, .50, .44), (.12, .27, .28)), (0, my, -.02), bevel=0); box('ceil', (W_ + .2, D + .2, .1), mat('cceil', (.74, .73, .70), .95), (0, my, H + .05), bevel=0)
    for i in range(18): box('tg', (W_, .022, .012), mat('tgrid', (.60, .60, .58), .6), (0, Y0 + .15 + i * .76, H - .005), bevel=0)
    for i in range(17): box('tg', (.022, D, .012), mat('tgrid', (.60, .60, .58), .6), (X0 + .1 + i * .78, my, H - .007), bevel=0)
    for y, s in ((Y0, 1), (Y1, -1)): box('wy', (W_, .1, H), wall, (0, y - .05 * s, H / 2), bevel=0); box('wl', (W_, .02, 1.05), low, (0, y + .008 * s, .525), bevel=0); box('rl', (W_, .04, .05), tr, (0, y + .02 * s, 1.07), bevel=.01)
    a, b = DOOR[1] - 1.0, DOOR[1] + 1.0                                # right wall, with the hole for the doors
    for p, q in ((Y0, a), (b, Y1)): box('wr', (.1, q - p, H), wall, (X1 + .05, (p + q) / 2, H / 2), bevel=0); box('wrl', (.02, q - p, 1.05), low, (X1 - .008, (p + q) / 2, .525), bevel=0); box('rl', (.04, q - p, .05), tr, (X1 - .02, (p + q) / 2, 1.07), bevel=.01)
    box('wrt', (.1, 2.0, H - 2.36), wall, (X1 + .05, DOOR[1], (H + 2.36) / 2), bevel=0); box('corr', (.1, 4.4, H), plaster('corrw', (.50, .56, .58)), (X1 + 2.6, DOOR[1], H / 2), bevel=0); box('corrf', (2.7, 4.4, .04), checker('kfloor', (.52, .50, .44), (.12, .27, .28)), (X1 + 1.35, DOOR[1], -.021), bevel=0); box('corrc', (2.7, 4.4, .05), mat('cceil', (.74, .73, .70), .95), (X1 + 1.35, DOOR[1], 2.8), bevel=0)
    for s in (-1, 1): box('corrs', (2.7, .1, H), plaster('corrw', (.50, .56, .58)), (X1 + 1.35, DOOR[1] + s * 2.2, H / 2), bevel=0)
    for i in range(5): box('lock', (.02, .40, 1.8), mat(f'lock{i % 2}', ((.45, .10, .05), (.38, .08, .045))[i % 2], .4, .3), (X1 + 2.53, DOOR[1] - .9 + i * .42, 1.0), bevel=.01)
    light('AREA', (X1 + 1.3, DOOR[1], 2.7), 60, (1, .95, .88), 1.4, (X1 + 1.3, DOOR[1], 0)).visible_camera = False
    # window wall on the left
    box('sill', (.1, D, 1.0), low, (X0 - .05, my, .5), bevel=0); box('lint', (.1, D, .55), wall, (X0 - .05, my, H - .275), bevel=0); ys = [Y0 + 1.5 + i * 2.5 for i in range(5)]; ed = [Y0] + [v for y in ys for v in (y - .95, y + .95)] + [Y1]
    for p, q in zip(ed[::2], ed[1::2]): box('pier', (.1, q - p, 1.9), wall, (X0 - .05, (p + q) / 2, 1.95), bevel=0)
    for y in ys:
        box('ledge', (.24, 2.05, .04), tr, (X0 + .05, y, 1.0), bevel=.01)
        for dy in (-.95, 0, .95): box('wf', (.07, .055, 1.85), tr, (X0 - .03, y + dy, 1.93), bevel=.008)
        for z in (1.03, 2.2, 2.83): box('wf', (.07, 1.9, .055), tr, (X0 - .03, y, z), bevel=.008)
        light('AREA', (X0 + .08, y, 1.95), 95, (1, .91, .78), 1.7, (0, y, 1.0)).visible_camera = False
    s = light('SUN', (0, 0, 5), 8, (1, .80, .56), .02); s.rotation_euler = (Vector((1, .28, -.52))).to_track_quat('-Z', 'Y').to_euler()
    for x in (-3.7, 0, 3.7):
        for y in (-1.9, 1.2, 4.4): lathe('pend', [(.02, .20), (.05, .19), (.20, .04), (.215, 0), (.205, 0), (.04, .16)], mat('pendm', (.70, .30, .04), .35, coat=.4), None, (x, y, 2.62), 40); tube('wire', [[((x, y, 2.8), 1), ((x, y, 3.1), 1), ((x, y, H), 1)]], .006, mat('pkd', (.02, .02, .025), .7)); ball('bulb', .055, mat('warm', (1, .82, .55), .5, emit=9), None, (x, y, 2.66)); light('POINT', (x, y, 2.58), 42, (1, .84, .62), .12)
    for y in (-1.4, 3.0): light('AREA', (0, y, H - .1), 85, (.95, .96, 1), 3.4, (0, y, 0)).visible_camera = False
    picture_plane('menu', art_menu(), BW_, BH_, BOARD, (90, 0, 0) if False else (90, 0, 180), .85); wood = mat('bwood', (.28, .13, .055), .45, coat=.2)
    for dx, dz, p, q in ((0, BH_ / 2 + .03, BW_ + .14, .07), (0, -BH_ / 2 - .03, BW_ + .14, .07), (-BW_ / 2 - .03, 0, .07, BH_), (BW_ / 2 + .03, 0, .07, BH_)): box('bf', (p, .06, q), wood, (BOARD[0] + dx, Y0 + .05, BOARD[2] + dz), bevel=.01)
    picture_plane('ban', art_banner('SCHOOL CANTEEN', (200, 118, 26), (255, 246, 226), 'canteen_banner'), 3.6, .63, (-.85, Y0 + .85, 2.98), (90, 0, 180), .8) if detail else None
    hg = doors(); counter(); outdoors()
    for x, y in TABLES: table(x, y, range(6) if trays and (x, y) != (0, 0) else ((3, 5, 0, 2) if trays else ()), seed=int(x * 3 + y * 7) + 40)
    if not detail: return hg
    for i, (x, y, rz) in enumerate(((X1 - .02, .6, -90), (X1 - .02, 2.0, -90), (X1 - .02, 3.4, -90), (X1 - .02, 4.8, -90), (-3.4, Y1 - .02, 0), (-1.2, Y1 - .02, 0), (1.2, Y1 - .02, 0), (3.4, Y1 - .02, 0))): picture_plane(f'poster{i % 4}_{i}', props.poster(i % 4), .84, 1.18, (x, y, 1.95), (90, 0, rz))
    lathe('clock', [(.01, 0), (.19, 0), (.20, .02), (.185, .035), (.18, .02), (.01, .02)], mat('clk', (.85, .84, .80), .5), None, (BOARD[0], Y0 + .01, 2.86), 48, subsurf=0).rotation_euler = (R(-90), 0, 0)
    for a_, l in ((5, .09), (-150, .13)): box('hand', (.012, .008, l), mat('ink', (.02, .02, .025), .5), (BOARD[0] + math.sin(R(a_)) * l / 2, Y0 + .048, 2.86 + math.cos(R(a_)) * l / 2), bevel=0, rot=(0, R(a_), 0))
    # drinks fridge, tray rack, bins
    box('frb', (.95, .62, 1.95), mat('fridge', (.62, .06, .05), .35, coat=.3), (-5.2, Y0 + .36, .98), bevel=.02); box('fri', (.80, .04, 1.45), mat('frin', (.80, .90, 1), .6, emit=1.6), (-5.2, Y0 + .66, 1.02), bevel=0)
    for z in range(5):
        for i in range(8): lathe('btl', [(.001, 0), (.032, 0), (.032, .14), (.014, .19), (.014, .21), (.001, .21)], mat(f'btl{(i + z) % 3}', [(.75, .30, .03), (.08, .35, .10), (.55, .04, .05)][(i + z) % 3], .25, coat=.4), None, (-5.53 + i * .094, Y0 + .72, .36 + z * .27), 16, subsurf=0)
        box('frs', (.80, .10, .012), steel(), (-5.2, Y0 + .72, .355 + z * .27), bevel=0)
    mesh('frg', [(-5.62, Y0 + .79, .28), (-4.78, Y0 + .79, .28), (-4.78, Y0 + .79, 1.76), (-5.62, Y0 + .79, 1.76)], [(0, 1, 2, 3)], pane('guard', (.93, .97, .96), .045, .7), smooth=False)
    for i in range(26): box('trs', (.42, .32, .012), mat(f'tray{i // 7 % 4}', [(.055, .17, .33), (.42, .06, .045), (.07, .25, .17), (.48, .30, .05)][i // 7 % 4], .38), (2.12, -3.55, .80 + i * .013), bevel=.005)
    box('trsb', (.52, .52, .79), steel(), (2.12, -3.55, .395), bevel=.012)
    for i, x in enumerate((4.9, 5.5)): lathe('bin', [(.001, .01), (.17, .01), (.21, .72), (.222, .73), (.205, .72), (.16, .03), (.001, .03)], mat(f'bin{i}', ((.05, .22, .10), (.05, .09, .20))[i], .45), None, (x, Y0 + .40, 0), 40)
    model('DiffuseTransmissionPlant', (5.7, 7.1, 0), 40, 1.3, ('firefly',)); model('DiffuseTransmissionPlant', (-5.8, -3.6, 0), 200, 1.15, ('firefly',))
    rnd = random.Random(8); cols = [(.30, .03, .03), (.03, .07, .20), (.02, .02, .025), (.04, .16, .09), (.40, .20, .03), (.12, .04, .16)]
    for i in range(9): x, y = rnd.choice(TABLES); s_ = rnd.choice((-1, 1)); backpack(x + s_ * 1.42 + rnd.uniform(-.05, .05), y + rnd.choice((.05, -1.25)), cols[i % 6], rnd.uniform(-60, 60), i % 6)
    fl = [(.62, .10, .08), (.88, .62, .10), (.10, .36, .55), (.20, .45, .18)]
    for i in range(44): u = i / 43; x = X0 + .2 + u * (W_ - .4); z = 3.18 - .16 * abs(math.sin(u * math.pi * 4)); mesh('flag', [(x - .10, 0, z), (x + .10, 0, z), (x, .01, z - .20)], [(0, 1, 2)], mat(f'fl{i % 4}', fl[i % 4], .8), loc=(0, 2.9, 0), smooth=False)
    return hg


# ------------------------------------------------------------ papers in the hand
def slip(name, path, w, h, bend=.004, fold=0.0, back=(.86, .84, .78)):
    """Sheet of paper centred at the origin, printed side +z; fold bends it along the vertical centre line."""
    P, U = [], []; nx, ny = 25, 15
    for j in range(ny):
        for i in range(nx): u, v = i / (nx - 1) - .5, j / (ny - 1) - .5; P.append((u * w * math.cos(fold), v * h, abs(u) * w * math.sin(fold) + bend * math.cos(v * 3.1) * (1 + .5 * math.sin(u * 5)))); U.append((u + .5, v + .5))
    return uvgrid(name, P, U, nx, pic_mat(name + '_m', path, .85, True))


NW, NH = .150, .106


def note(fold=.10): return slip('note', art_note(), NW, NH, .0015, fold)
