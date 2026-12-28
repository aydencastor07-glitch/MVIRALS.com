"""Props for the school-trip story: envelope of cash, banknotes, Milo's backpack, phone, desk drawer."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..', 'exam'), os.path.join(HERE, '..')]
from room import *
from mathutils import Quaternion, Euler
import props
from PIL import Image, ImageDraw, ImageFont, ImageFilter
B = os.path.join(HERE, '..', 'build'); HAND = f'{B}/caveat.ttf'; SANS = '/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf'; SERIF = '/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf'
if not os.path.exists(SERIF): SERIF = SANS


def art_envelope():
    out = f'{B}/envelope.png'
    if os.path.exists(out): return out
    im = Image.new('RGB', (1410, 720), (214, 172, 108)); d = ImageDraw.Draw(im); rnd = random.Random(4)
    for _ in range(9000): x, y = rnd.randrange(1410), rnd.randrange(720); c = rnd.randrange(-10, 10); d.line((x, y, x + rnd.randrange(14), y + rnd.randrange(-2, 3)), fill=(214 + c, 172 + c, 108 + c))
    ink = (22, 24, 60); d.text((705, 250), 'SCHOOL TRIP', font=ImageFont.truetype(HAND, 260), fill=ink, anchor='mm', stroke_width=7, stroke_fill=ink); d.text((705, 520), '$500', font=ImageFont.truetype(HAND, 290), fill=(150, 18, 22), anchor='mm', stroke_width=8, stroke_fill=(150, 18, 22))
    d.line((420, 630, 1000, 618), fill=(150, 18, 22), width=9); im.save(out); return out


def art_board():
    out = f'{B}/board_trip.png'
    if os.path.exists(out): return out
    im = Image.new('RGB', (1800, 675), (28, 62, 48)); rnd = random.Random(5); sm = Image.new('L', im.size, 0); q = ImageDraw.Draw(sm)
    for _ in range(26): x, y = rnd.randint(0, 1800), rnd.randint(0, 675); q.line((x, y, x + rnd.randint(200, 600), y + rnd.randint(-60, 60)), fill=26, width=70)
    im.paste((170, 190, 180), (0, 0), sm.filter(ImageFilter.GaussianBlur(28))); d = ImageDraw.Draw(im); f = lambda z: ImageFont.truetype(HAND, z); c, g = (232, 236, 226), (240, 205, 110)
    d.text((900, 170), 'SCHOOL TRIP', font=f(230), fill=c, anchor='mm', stroke_width=3); d.line((440, 290, 1360, 282), fill=g, width=8)
    d.text((900, 400), 'This Friday - bus leaves at 8:00', font=f(110), fill=c, anchor='mm', stroke_width=1); d.text((900, 550), '$500 saved!', font=f(120), fill=g, anchor='mm', stroke_width=2); im.save(out); return out


props.board = art_board


def art_bill():
    """An invented banknote, clearly not real currency."""
    out = f'{B}/bill.png'
    if os.path.exists(out): return out
    im = Image.new('RGB', (1040, 440), (196, 212, 180)); d = ImageDraw.Draw(im); g, k = (44, 92, 62), (28, 58, 42); rnd = random.Random(2)
    for i in range(0, 1040, 7): d.line([(i + 9 * math.sin(y / 19), y) for y in range(0, 441, 8)], fill=(178, 200, 164), width=2)
    for q in (14, 26, 36): d.rectangle((q, q, 1040 - q, 440 - q), outline=g, width=5 if q == 14 else 2)
    d.ellipse((390, 70, 650, 370), fill=(214, 224, 200), outline=g, width=8); d.ellipse((445, 130, 595, 280), fill=k); d.ellipse((485, 115, 630, 260), fill=(214, 224, 200))
    f = lambda s: ImageFont.truetype(SERIF, s); d.text((520, 325), 'MIDNIGHT', font=f(26), fill=k, anchor='mm')
    for x, y in ((130, 105), (910, 105), (130, 335), (910, 335)): d.text((x, y), '20', font=f(104), fill=k, anchor='mm')
    d.text((250, 220), 'TWENTY', font=f(44), fill=g, anchor='mm'); d.text((790, 220), 'TWENTY', font=f(44), fill=g, anchor='mm'); im.save(out); return out


def set_key(o, frame, M):
    """Key a world matrix without quaternion flips."""
    o.rotation_mode = 'QUATERNION'; l, q, _ = M.decompose()
    if o.animation_data and q.dot(o.rotation_quaternion) < 0: q.negate()
    o.location, o.rotation_quaternion = l, q; o.keyframe_insert('location', frame=frame); o.keyframe_insert('rotation_quaternion', frame=frame)


BW, BH = .156, .066


def bill(name, bend=.01, parent=None, seed=0):
    rnd = random.Random(seed); P, U = [], []; c = rnd.uniform(-1, 1)
    for j in range(4):
        for i in range(11): u, v = i / 10 - .5, j / 3 - .5; P.append((u * BW, v * BH, bend * (1 - (2 * u) ** 2) + bend * .5 * c * math.sin(u * 7) + bend * .5 * v)); U.append((u + .5, v + .5))
    o = uvgrid(name, P, U, 11, pic_mat('billm', art_bill(), .85), parent); return o


EW, EH = .235, .120


def envelope(name='env', peek=5):
    """Fat paper envelope, local x right, y up, +z written side; notes stick out of the open top."""
    e = empty(name); m = pic_mat('envm', art_envelope(), .82); pl = mat('envback', (.64, .43, .20), .85, bump=.2, bump_scale=300); nx, ny = 13, 7
    bul = lambda u, v: .0075 * (1 - (2 * u) ** 4) * (1 - max(0, (abs(v) - .30) / .2) ** 2 * (1 if v < 0 else .35))
    for s, mt in ((1, m), (-1, pl)):
        P = [((i / (nx - 1) - .5) * EW, (j / (ny - 1) - .5) * EH, s * (bul(i / (nx - 1) - .5, j / (ny - 1) - .5) + .0004)) for j in range(ny) for i in range(nx)]
        uvgrid(name + '_f', P, [(i / (nx - 1), j / (ny - 1)) for j in range(ny) for i in range(nx)], nx, mt, e)
    P = [(x * EW, EH / 2 + y, -.006 - z) for x, y, z in ((-.5, 0, 0), (.5, 0, 0), (-.32, .030, .010), (.32, .030, .010), (-.10, .052, .024), (.10, .052, .024))]; mesh(name + '_flap', P, [(0, 1, 3, 2), (2, 3, 5, 4)], pl, e)
    rnd = random.Random(7)
    for i in range(peek): b = bill(f'{name}_b{i}', .003, e, i); b.location = (rnd.uniform(-.02, .02), .040 + rnd.uniform(0, .016), -.004 + i * .002); b.rotation_euler = (0, 0, rnd.uniform(-.09, .09))
    return e


def scatter(n, rest, t0=None, src=None, fps=24, f0=0, f1=0, seed=1, spread=.55):
    """Loose notes. rest(i, rnd) -> (x, y, z). With t0 they burst out of src(frame) and flutter down."""
    rnd = random.Random(seed); out = []
    for i in range(n):
        b = bill(f'loose{i}', rnd.uniform(.004, .013), None, i + 20); p = Vector(rest(i, rnd)) + Vector((0, 0, .0006 * i)); yaw = rnd.uniform(0, 6.3); R1 = Euler((rnd.uniform(-.05, .05), rnd.uniform(-.05, .05), yaw)).to_quaternion(); out.append(b)
        if t0 is None: b.location = p; b.rotation_euler = R1.to_euler(); continue
        a = t0 + i * .022 + rnd.uniform(0, .05); d = rnd.uniform(.42, .62) + max(0, .75 - p.z) * .35; ax = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, .4))).normalized(); sp = rnd.uniform(5, 11) * rnd.choice((-1, 1)); jx = rnd.uniform(-.05, .05)
        for f in range(f0 - 2, f1 + 3):
            u = max(0, min(1, (f / fps - a) / d)); s0 = Vector(src(f)) + Vector((jx, 0, -.02)); xy = 1 - (1 - u) ** 1.7; z = s0.z + (p.z - s0.z) * u ** 1.55 + .05 * math.sin(math.pi * u); q = Vector((s0.x + (p.x - s0.x) * xy + .03 * math.sin(u * 9 + i) * (1 - u), s0.y + (p.y - s0.y) * xy, z))
            M = (R1 @ Quaternion(ax, sp * (1 - u) ** 1.3 * .8)).to_matrix().to_4x4(); M.translation = q; set_key(b, f, M); b.hide_render = f / fps < a; b.keyframe_insert('hide_render', frame=f)
    return out


def sack(name, prof, material, parent, loc, sy, wx, dp, top_open):
    import bmesh
    sq = lambda v: Vector((math.copysign(abs(v.x / wx) ** .55 * wx, v.x), math.copysign(abs(v.y / dp) ** .60 * dp, v.y), v.z))
    o = lathe(name, prof, material, parent, loc, 48, sy, sq, 1)
    if top_open:
        bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if len(f.verts) > 4 and f.calc_center_median().z > .1], context='FACES'); bm.to_mesh(o.data); bm.free(); s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = .006; s.offset = -1
    return o


PH_ = .43


def milopack(is_open=True):
    """Purple backpack with the moon badge. Stands on z=0, front pocket toward -Y; mouth at z=.40 when open."""
    e = empty('milopack'); m = mat('mpack', (.115, .040, .235), .82, bump=.55, bump_scale=1100); d = mat('pkd', (.02, .02, .025), .7); g = mat('mgold', (.95, .60, .10), .45); lt = mat('mpack2', (.060, .020, .125), .85, bump=.55, bump_scale=1100); r_ = .155
    body = [(.03, 0), (.135, .004), (.150, .05), (.155, .16), (.152, .28), (.146, .36), (.142, .40)] + ([] if is_open else [(.125, .435), (.075, .455), (.01, .46)])
    sack('mp_body', body, m, e, (0, 0, 0), .60, .155, .093, is_open); sack('mp_base', [(.03, -.002), (.139, .001), (.1535, .045), (.1575, .085), (.150, .086)], lt, e, (0, 0, 0), .605, .158, .0955, False)
    sack('mp_pocket', [(.02, .02), (.105, .024), (.116, .06), (.116, .17), (.100, .205), (.03, .215)], m, e, (0, -.075, .02), .42, .116, .050, False)
    ring = lambda w, dp, z, n=40: [((math.copysign(abs(math.cos(a)) ** .55, math.cos(a)) * w, math.copysign(abs(math.sin(a)) ** .60, math.sin(a)) * dp, z), 1) for a in [2 * math.pi * i / n for i in range(n + 1)]]
    if is_open:
        tube('mp_zip', [ring(.1435, .0862, .400)], .0048, d, e); tube('mp_teeth', [ring(.1420, .0845, .4045)], .0022, mat('zipm', (.62, .58, .50), .3, 1), e)
        P = [(x * .138 * (1 - .10 * t * t), .083 + .088 * math.sin(t * 1.9) * .9, .40 + .10 * math.sin(t * 2.6)) for t in (0, .25, .5, .75, 1) for x in (-1, -.5, 0, .5, 1)]; o = mesh('mp_lid', P, [(j * 5 + i, j * 5 + i + 1, (j + 1) * 5 + i + 1, (j + 1) * 5 + i) for j in range(4) for i in range(4)], m, e, subsurf=1); o.modifiers.new('t', 'SOLIDIFY').thickness = .006
    else: tube('mp_zip', [ring(.140, .084, .412)], .0045, d, e); tube('mp_hd', [[((-.03, .05, .445), 1), ((0, .055, .50), 1), ((.03, .05, .445), 1)]], .007, d, e)
    tube('mp_pz', [[((-.108, -.106, .172), 1), ((-.05, -.122, .200), 1), ((.05, -.122, .200), 1), ((.108, -.106, .172), 1)]], .0036, d, e); box('mp_pull', (.006, .004, .026), g, (.07, -.126, .184), e, .0015)
    moon_shape('mp_moon', .036, g, e, (0, -.1275, .115), (0, R(-20), 0), .004)
    for s in (-1, 1): tube('mp_side', [[((s * .150, -.02, .02), 1), ((s * .160, -.02, .14), 1), ((s * .1515, -.02, .27), 1)]], .0045, d, e); tube('mp_strap', [[((s * .055, .080, .385), 1), ((s * .078, .125, .27), 1), ((s * .085, .115, .12), 1), ((s * .095, .085, .035), 1)]], .015, lt, e) if is_open else None
    return e


def wear(a, clearance=.135):
    """Put the closed backpack on a standing actor: bag pinned to the upper spine, straps wrapped on the clothes."""
    sc = bpy.context.scene; bpy.context.view_layer.update(); mw = a.arm.matrix_world; nk = mw @ a.arm.pose.bones['Bip01 Neck'].head; dep = bpy.context.evaluated_depsgraph_get(); ob = a.mesh.evaluated_get(dep); inv = ob.matrix_world.inverted(); fw = (a.root.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized(); lf = Vector((0, 0, 1)).cross(-fw).normalized()
    def skin(o, d):
        ok, p, n, _ = ob.ray_cast(inv @ o, (inv.to_3x3() @ d).normalized()); return (ob.matrix_world @ p, (ob.matrix_world.to_3x3() @ n).normalized()) if ok else (None, None)
    bk, _ = skin(nk - Vector((0, 0, .17)) - fw * .6, fw); p = milopack(False); p.rotation_euler = (0, 0, math.atan2(fw.x, -fw.y) + math.pi); p.location = Vector((nk.x, nk.y, 0)) + (bk - nk).project(fw) - fw * .098 + Vector((0, 0, nk.z - .47)); bpy.context.view_layer.update(); a.attach(p, 'Bip01 Spine2')
    lt = mat('mpack2', (.060, .020, .125), .85); ln = mesh_strips = []
    for s in (-1, 1):
        pts = []
        side = lf * s * .098; axis = nk + side - Vector((0, 0, .15))
        for k in range(15):                                                 # sweep over the shoulder, back to front, then under the arm
            an = math.radians(-65 + k * 15.5); dr = (fw * math.sin(an) + Vector((0, 0, 1)) * math.cos(an)); hit, n = skin(axis + dr * .5 + side * .15 * (k / 14), -dr)
            if hit: pts.append(hit + n * .007)
        if len(pts) < 5: continue
        V_, F = [], []
        for i, q in enumerate(pts): t = (pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]).normalized(); V_ += [q - lf * .021, q + lf * .021]; F += [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2)] if i < len(pts) - 1 else []
        o = mesh('strap', V_, F, lt, subsurf=1); o.modifiers.new('t', 'SOLIDIFY').thickness = .009; a.attach(o, 'Bip01 Spine2')
    return p


def phone(screen=None, name='phone', glow=1.6):
    """Local x right, y up, +z = screen."""
    e = empty(name); box('ph_b', (.076, .158, .0085), mat('phbody', (.05, .055, .07), .28, .6, coat=.5), (0, 0, 0), e, .0036); box('ph_g', (.072, .154, .001), mat('phglass', (.004, .004, .005), .06, coat=1), (0, 0, .0043), e, 0)
    box('ph_cam', (.030, .032, .0022), mat('phcam', (.03, .032, .04), .3, .5), (-.018, .056, -.0050), e, .0009); [ball('ph_l', .0062, mat('phlens', (.004, .004, .008), .05, coat=1), e, (-.024 + .013 * i, .062 - .012 * i, -.0062), (1, 1, .3)) for i in (0, 1)]
    if screen:
        o = picture_plane(name + '_scr', screen, .070, .1245 if False else .150, (0, 0, .00495), (0, 0, 0), .2); o.parent = e; b = next(n for n in o.data.materials[0].node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); L = o.data.materials[0].node_tree.links; src = b.inputs['Base Color'].links[0].from_socket; L.new(src, b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = glow; b.inputs['Base Color'].links and L.remove(b.inputs['Base Color'].links[0]); b.inputs['Base Color'].default_value = (.01, .01, .01, 1)
    return e


DX, DY = -1.75, -3.31                                                    # drawer front of the teacher's desk, opens toward -Y


def drawer():
    """Drawer unit; move the returned empty along -Y."""
    w = mat('bwood', (.28, .13, .055), .45, coat=.2); li = mat('dliner', (.30, .20, .11), .7); br = mat('brass', (.75, .50, .20), .28, 1); e = empty('drawer', (DX, DY, 0))
    box('dfront', (.56, .022, .17), w, (0, -.011, .655), e, .006); box('dbot', (.52, .34, .008), li, (0, .17, .590), e, 0)
    for s in (-1, 1): box('dside', (.012, .34, .12), li, (s * .26, .17, .645), e, .002)
    ball('dknob', .017, br, e, (0, -.036, .665)); lathe('dstem', [(.012, 0), (.007, .010), (.007, .02)], br, e, (0, -.022, .665)).rotation_euler = (R(90), 0, 0)
    for i, (x, c) in enumerate(((-.20, (.55, .04, .04)), (-.17, (.04, .12, .40)), (-.145, (.02, .02, .025)))): tube('dpen', [[((x, .05, .599), 1), ((x + .01, .13, .599), 1), ((x + .015, .20, .599), 1)]], .0042, mat(f'dpen{i}', c, .35, coat=.4), e)
    box('dpad', (.10, .10, .012), mat('dpad', (.90, .78, .25), .8), (.19, .24, .60), e, .001); return e
