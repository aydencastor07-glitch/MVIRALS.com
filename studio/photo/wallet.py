"""The wallet, the ID card and the photo that starts it all."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..', 'exam'), os.path.join(HERE, '..')]
from room import *
from PIL import Image, ImageDraw, ImageFont, ImageFilter
B = os.path.join(HERE, '..', 'build'); HAND = f'{B}/caveat.ttf'; SANS = f'{B}/caption.ttf'
PHW, PHH = .064, .089                                                 # a small print, portrait
CW, CH = .0856, .054


def art_front():
    """Leo's portrait as an old print: white border, soft fade, a crease across one corner."""
    out = f'{B}/print_front.png'
    if os.path.exists(out): return out
    im = Image.open(f'{B}/photo_leo.png').convert('RGB').resize((860, 1210)); w, h = 960, 1335; bg = Image.new('RGB', (w, h), (240, 235, 222)); im = Image.blend(im, Image.new('RGB', im.size, (236, 196, 150)), .07); bg.paste(im, (50, 50)); d = ImageDraw.Draw(bg, 'RGBA'); rnd = random.Random(3)
    x, y = 960, 240
    for i in range(40): nx, ny = x - 9 + rnd.randint(-2, 2), y - 6 + rnd.randint(-2, 2); d.line((x, y, nx, ny), fill=(250, 246, 236, 170), width=4); x, y = nx, ny
    for _ in range(26): x, y = rnd.randrange(w), rnd.randrange(h); d.line((x, y, x + rnd.randrange(-34, 34), y + rnd.randrange(-20, 20)), fill=(255, 250, 240, 60), width=2)
    bg.save(out); return out


def art_back():
    out = f'{B}/print_back.png'
    if os.path.exists(out): return out
    w, h = 960, 1335; im = Image.new('RGB', (w, h), (232, 224, 204)); d = ImageDraw.Draw(im); rnd = random.Random(8)
    for _ in range(14000): x, y = rnd.randrange(w), rnd.randrange(h); c = rnd.randrange(-7, 7); d.point((x, y), fill=(232 + c, 224 + c, 204 + c))
    st = Image.new('L', (w, h), 0); q = ImageDraw.Draw(st); q.ellipse((560, 900, 1100, 1420), outline=60, width=26); im.paste((186, 150, 98), (0, 0), st.filter(ImageFilter.GaussianBlur(7)))
    t = Image.new('L', (w, h), 0); q = ImageDraw.Draw(t); f = ImageFont.truetype(HAND, 330); q.text((w / 2, 500), 'Find', font=f, fill=235, anchor='mm', stroke_width=7, stroke_fill=235); q.text((w / 2 + 10, 770), 'him.', font=f, fill=235, anchor='mm', stroke_width=7, stroke_fill=235); q.line((250, 905, 720, 880), fill=225, width=12); t = t.rotate(5, center=(w / 2, 640)); im.paste((22, 30, 92), (0, 0), t); im.save(out); return out


def art_card():
    out = f'{B}/print_card.png'
    if os.path.exists(out): return out
    w, h = 1284, 810; im = Image.new('RGB', (w, h), (222, 232, 238)); d = ImageDraw.Draw(im)
    for i in range(0, w + h, 16): d.line((i, 0, i - h, h), fill=(212, 224, 233), width=3)
    d.rectangle((0, 0, w, 130), fill=(38, 74, 120)); f = lambda z: ImageFont.truetype(SANS, z); d.text((48, 66), 'MEMBER CARD', font=f(62), fill=(245, 245, 240), anchor='lm'); ink = (26, 32, 44); d.text((60, 215), 'NAME', font=f(34), fill=(95, 110, 130), anchor='lm'); d.text((60, 285), 'CLAIRE MORGAN', font=f(78), fill=ink, anchor='lm'); d.text((60, 415), 'ADDRESS', font=f(34), fill=(95, 110, 130), anchor='lm'); d.text((60, 495), '24 MAPLE STREET', font=f(92), fill=ink, anchor='lm')
    x = 60; rnd = random.Random(2)
    while x < 780: a = rnd.choice((4, 6, 10, 14)); d.rectangle((x, 640, x + a, 750), fill=ink); x += a + rnd.choice((5, 8, 12))
    im.save(out); return out


def card(name, w, h, front, back=None, parent=None, t=.0004, bend=0.0):
    """Two-sided printed card in local XY (x right, y up, +z front)."""
    e = empty(name, parent=parent); N_ = 13
    for s, path in ((1, front), (-1, back)):
        P = [(x * w, y * h, s * t / 2 + bend * (1 - (2 * y) ** 2)) for y in (-.5 + j / (N_ - 1) for j in range(N_)) for x in (-.5, -.25, 0, .25, .5)]; U = [((.5 + q[0] / w) if s > 0 else (.5 - q[0] / w), .5 + q[1] / h) for q in P]
        m = pic_mat('pr_' + os.path.basename(path), path, .34) if path else mat('cardback', (.85, .85, .82), .5); o = uvgrid(f'{name}{s}', P, U, 5, m, e); s < 0 and o.data.flip_normals()
    return e


def leather():
    m = bpy.data.materials.get('leather')
    if m: return m
    m = mat('leather', (.115, .048, .022), .42, coat=.15); nt = m.node_tree; N, L = nt.nodes, nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); tc = N.new('ShaderNodeTexCoord'); v = N.new('ShaderNodeTexVoronoi'); v.feature = 'DISTANCE_TO_EDGE'; v.inputs['Scale'].default_value = 900; L.new(tc.outputs['Object'], v.inputs['Vector']); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 45; n.inputs['Detail'].default_value = 7; L.new(tc.outputs['Object'], n.inputs['Vector'])
    r_ = N.new('ShaderNodeValToRGB'); e = r_.color_ramp.elements; e[0].position, e[0].color = .3, (.060, .022, .010, 1); e[1].position, e[1].color = .75, (.21, .095, .042, 1); L.new(n.outputs[0], r_.inputs[0]); L.new(r_.outputs[0], b.inputs['Base Color']); bp = N.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .35; bp.inputs['Distance'].default_value = .0005; L.new(v.outputs[0], bp.inputs['Height']); L.new(bp.outputs[0], b.inputs['Normal']); return m


WW, WH, WT = .112, .094, .0055


def wallet(angle=0.0, name='wallet'):
    """Bifold wallet. Spine along local X at the origin; lower half toward -Y lies flat, upper half swings. angle 0 = open flat, 180 = shut.
    Returns (root, flap). The ID window and photo sit on the lower half, card slots on the upper one; inside faces +Z."""
    lt = leather(); th = mat('stitch', (.52, .33, .16), .8); dk = mat('lining', (.050, .022, .012), .7); root = empty(name); flap = empty(name + '_flap', (0, 0, 0), root); flap.rotation_euler = (R(angle), 0, 0)
    for s, e in ((-1, root), (1, flap)):
        c = s * (WH / 2 + .002); box('shell', (WW, WH, WT * .55), lt, (0, c, -WT * .3), e, .0022); box('inner', (WW - .006, WH - .006, .0012), dk, (0, c, .0002), e, .0005)
        for k in range(26): x = -WW / 2 + .006 + k * (WW - .012) / 25; box('st', (.0026, .0006, .0005), th, (x, c + s * (WH / 2 - .0040), .0011), e, 0)
        for x in (-WW / 2 + .004, WW / 2 - .004):
            for k in range(20): box('st', (.0006, .0026, .0005), th, (x, c - WH / 2 + .008 + k * (WH - .016) / 19, .0011), e, 0)
    tube(name + '_spine', [[((-WW / 2, 0, -WT * .45), 1), ((0, 0, -WT * .5), 1), ((WW / 2, 0, -WT * .45), 1)]], .0026, lt, root)
    cols = ((.12, .30, .55), (.70, .52, .18), (.55, .10, .12))
    for i in range(3):                                                     # cards peeking out of the slots
        y = WH - .012 - i * .017; box('cd', (CW, .040, .0008), mat(f'bank{i}', cols[i], .25, coat=.4), (0, y - .018, .0012 + i * .0009), flap, .0004); box('slot', (WW - .012, y - .012, .0010), lt, (0, (y - .012) / 2 + .003, .0018 + i * .0009), flap, .0005)
    box('pocket', (WW - .012, WH * .30, .0010), lt, (0, -WH + .004 + WH * .15, .0040), root, .0006)
    return root, flap


def put(e, pos, right, normal):
    """Place an object: its local +X and +Z in world space."""
    x = Vector(right).normalized(); n = Vector(normal); n = (n - x * n.dot(x)).normalized(); m = Matrix((x, n.cross(x), n)).transposed().to_4x4(); m.translation = Vector(pos); e.rotation_mode = 'QUATERNION'; e.location, e.rotation_quaternion, _ = m.decompose(); return m


if __name__ == '__main__':                                                # still life on the wet pavement: wallet.py OUT_PREFIX
    from places import street
    sc = reset(); street(); root, flap = wallet(28); put(root, (0, -2.0, .010), (1, .22, 0), (0, 0, 1)); F_, K_ = art_front(), art_back()
    a = card('front', PHW, PHH, F_, K_, bend=.002); put(a, (.012, -2.062, .0195), (.98, .16, 0), (0, -.10, 1)); b_ = card('back', PHW, PHH, F_, K_, bend=.002); put(b_, (.135, -2.03, .006), (-.97, .24, 0), (0, 0, -1)); k = card('id', CW, CH, art_card(), None); put(k, (-.125, -2.06, .003), (.93, -.30, 0), (0, 0, 1))
    c = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', c)); sc.camera = o; o.location = (.02, -2.36, .40); o.rotation_euler = (Vector((0, -2.03, .01)) - o.location).to_track_quat('-Z', 'Y').to_euler(); c.lens = 40; c.sensor_fit = 'VERTICAL'; c.clip_start = .01; light('AREA', (-.5, -2.5, .9), 5, (1, .86, .68), .5, (0, -2, 0))
    r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; r.threads_mode = 'FIXED'; r.threads = 2; r.resolution_x, r.resolution_y = 540, 960; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25; r.filepath = os.path.abspath(sys.argv[1]); bpy.ops.render.render(write_still=True)
