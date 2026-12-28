"""The recurring cast of Midnight Tales."""
import os, subprocess, sys
from kit import *
from actors import Actor, RB
import groom, math
HERE = os.path.dirname(os.path.abspath(__file__))


def hero(name='milo'):
    """Milo: 25, shaved head, purple hoodie with a moon badge."""
    out = f'{HERE}/build/milo_head'; os.makedirs(f'{HERE}/build', exist_ok=True)
    if not os.path.exists(out + '_color.png'):
        subprocess.run([sys.executable, f'{HERE}/shave.py', f'{RB}/Assets/Avatars/Adults/Male_Adult_07/Textures/m013_head', out], check=True)
    a = Actor(name, 'Male_Adult_20')
    a.swap_head(Actor(name + '_h', 'Male_Adult_07'), out)
    a.round_skull()
    a.outfit((.24, .06, .62), (1.0, .70, .10), skin_gain=(.86, .70, .56))
    groom.grow(a, 'young', 60000, top=.0014, side=.0014, back=.0014, depth=.0004, comb=(0, -.2, .3), clump=.05, tone=(.05, .035, .028), radius=.000055, seed=5)      # freshly shaved stubble
    return a


def courier(name='guy'):
    """The pizza guy: red track jacket and a matching cap."""
    import bmesh
    g = Actor(name, 'Male_Adult_10')
    eye = g.arm.matrix_world @ g.arm.pose.bones['Bip01 REye'].head
    mw = g.mesh.matrix_world
    top = [mw @ v.co for v in g.mesh.data.vertices if (mw @ v.co).z > eye.z + .045]
    rx = max(abs(p.x) for p in top) + .004
    y0, y1 = min(p.y for p in top) - .004, max(p.y for p in top) + .005
    cy, ry, cz = (y0 + y1) / 2, (y1 - y0) / 2, eye.z + .046
    rz = max(p.z for p in top) - cz + .004
    red = mat('capred', (.42, .012, .012), .8, bump=.25, bump_scale=900)
    cap = ball('cap', .1, red, None, (0, cy, cz), (rx * 10, ry * 10, min(rz, .112) * 10), half=True, seg=48,
               warp=lambda v: v * (1 + .10 * math.sin(math.pi * min(1, max(0, v.z / .1)))))
    band = lathe('band', [(.0985, -.016), (.1015, -.016), (.1015, .006), (.0985, .006)], red, None, (0, cy, cz), 48, 1.0, subsurf=0); band.scale = (rx * 10, ry * 10, 1)
    vis = lathe('visor', [(.001, .004), (.070, .003), (.080, 0), (.070, -.002), (.001, -.001)], red, None, (0, y0 + .022, cz - .006), 48, 1.0)
    vis.scale = (rx * 11.4, 1.0, 1); vis.rotation_euler = (R(14), 0, 0)
    lab = text('PIZZA', .036, mat('capw', (.85, .83, .78), .7), (0, y0 - .003, cz + .040), (R(74), 0, 0), extrude=.0015)
    for o in (cap, band, vis, lab): g.attach(o)
    bm = bmesh.new(); bm.from_mesh(g.mesh.data)
    oi = [i for i, m in enumerate(g.mesh.data.materials) if m == g.mats['opacity']][0]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == oi and (mw @ f.calc_center_median()).z > eye.z + .035], context='FACES')
    bm.to_mesh(g.mesh.data); bm.free()
    return g


def teacher(name='prof'):
    """Mr. Hale: grey hair, tweed jacket. The scalp paint is lifted to match his hair cards."""
    import numpy as np
    from PIL import Image
    p = Actor(name, 'Male_Adult_03'); out = f'{HERE}/build/teacher_head.png'; t = p.mats['head'].node_tree.nodes['color']
    if not os.path.exists(out):
        im = Image.open(bpy.path.abspath(t.image.filepath)).convert('RGB'); a = np.asarray(im).astype(float) / 255; h, w, _ = a.shape; y, x = np.mgrid[0:h, 0:w] / h
        sat = a.max(2) - a.min(2); m = np.clip((.62 - y) / .10, 0, 1) * np.clip((.30 - sat) / .10, 0, 1) * np.clip((np.hypot(x - .5, (y - .30) * .9) - .16) / .05, 0, 1)
        a = a * (1 - m[..., None]) + (a * .45 + np.array([.66, .58, .52]) * .55) * m[..., None]; Image.fromarray((a * 255).clip(0, 255).astype('uint8')).save(out)
    t.image = bpy.data.images.load(out, check_existing=True); smooth(p)
    groom.grow(p, 'receding', 34000, top=.021, side=.010, back=.013, comb=(.45, .95, -.20), clump=.70, thin=.10, tone=(.34, .32, .30), radius=.000085); return p


def smooth(a):
    m = a.mesh.modifiers.new('sub', 'SUBSURF'); m.levels = m.render_levels = 1; return a


def mate(name, avatar):
    """Classmate; the short-haired boys get strand hair too."""
    a = Actor(name, avatar); tone = {'Male_Adult_01': (.035, .022, .014), 'Male_Adult_10': (.012, .009, .008), 'Male_Adult_11': (.10, .055, .028)}.get(avatar)
    if tone: groom.grow(a, 'young', 16000, top=.030, side=.010, back=.014, comb=(-.4, -.7, .35), clump=.7, tone=tone, radius=.00010, seed=len(name) + int(name[-1]))
    return a


def jake(name='jake'):
    a = smooth(Actor(name, 'Male_Adult_16')); groom.grow(a, 'young', 42000, top=.027, side=.008, back=.012, comb=(.35, -.95, .22), clump=.75, tone=(.52, .34, .15), radius=.000062); return a


def glasses(a, metal=(.42, .30, .16), r=.0235, wire=.0013):
    """Thin round frames sized from the eyes, pinned to the head."""
    bpy.context.view_layer.update(); L_, R_ = (a.arm.matrix_world @ a.arm.data.bones[f'Bip01 {s}Eye'].matrix_local.translation for s in 'LR'); c = (L_ + R_) / 2; dx = abs(L_.x - R_.x) / 2 + .001; y = c.y - .030; z = c.z - .003
    m = mat(a.name + '_frame', metal, .22, 1); gl = pane('lens', (.97, .98, .98), .035, .6)
    st = []; lens = []
    for s in (-1, 1):
        ring = [(c.x + s * dx + r * math.cos(R(k * 15)), y + .006 * abs(math.cos(R(k * 15))) * (1 if s * math.cos(R(k * 15)) > 0 else 0), z + r * .94 * math.sin(R(k * 15))) for k in range(25)]; st.append([(p, 1) for p in ring]); lens.append(ring[:24])
        x0 = c.x + s * (dx + r); st.append([((x0 - s * .001, y + .005, z + .006), 1), ((x0 + s * .010, y + .012, z + .008), 1.1), ((c.x + s * .072, y + .050, z + .004), 1.1), ((c.x + s * .076, y + .095, z - .002), 1.1), ((c.x + s * .074, y + .118, z - .020), 1.1)])
    st.append([((c.x - dx + r - .001, y, z + .005), 1), ((c.x, y - .004, z + .010), 1), ((c.x + dx - r + .001, y, z + .005), 1)])
    ob = tube(a.name + '_glasses', st, wire, m); ln = mesh(a.name + '_lens', [p for q in lens for p in q], [tuple(range(24)), tuple(range(24, 48))], gl, smooth=False); ln.visible_shadow = False
    for o in (ob, ln): a.attach(o)
    return ob


def drop_island(a, at, reach=.012):
    """Delete a small loose piece of the mesh (piercing, stud...) around a rest-pose point."""
    import bmesh
    mw = a.mesh.matrix_world; bm = bmesh.new(); bm.from_mesh(a.mesh.data); seen = set(); dead = []
    for v in bm.verts:
        if v in seen: continue
        isl, st = [], [v]; seen.add(v)
        while st:
            q = st.pop(); isl.append(q)
            for e in q.link_edges:
                o = e.other_vert(q)
                if o not in seen: seen.add(o); st.append(o)
        if len(isl) < 200 and all((mw @ q.co - Vector(at)).length < reach for q in isl): dead += isl
    bmesh.ops.delete(bm, geom=dead, context='VERTS'); bm.to_mesh(a.mesh.data); bm.free()


def emma(name='emma'):
    """The quiet girl: fringe, round glasses, hoodie."""
    import numpy as np
    from PIL import Image
    a = smooth(Actor(name, 'Female_Adult_12')); out = f'{HERE}/build/emma_body.png'; t = a.mats['body'].node_tree.nodes['color']
    if not os.path.exists(out):                                         # black hoodie -> mustard, green and purple trims -> cream
        c = np.asarray(Image.open(bpy.path.abspath(t.image.filepath)).convert('RGB')).astype(np.float32) / 255; h = c.shape[0]; y, x = np.mgrid[0:h, 0:h] / h; lum = c.mean(2); sat = c.max(2) - c.min(2)
        zone = ((x > .315) & (x < .685) & (y < .84)) | ((y > .295) & (y < .487)) | ((y > .80) & (x > .27) & (x < .73)); skin = (c[..., 0] > c[..., 2] + .12) & (c[..., 0] > .35); trim = zone & (sat > .17) & ~skin; cloth = zone & ~trim & ~skin & (lum < .42)
        k = np.clip(lum / .135, .25, 2.1)[..., None] ** .75; new = np.array([.80, .53, .13], np.float32) * k * .86; c = np.where(cloth[..., None], new, c); c = np.where(trim[..., None], np.array([.88, .84, .74], np.float32) * np.clip(c.max(2) / .6, .5, 1.1)[..., None], c)
        Image.fromarray((c.clip(0, 1) * 255).astype('uint8')).save(out)
    t.image = bpy.data.images.load(out, check_existing=True); drop_island(a, (.015, -.051, 1.547)); groom.bob(a); glasses(a, r=.0205, wire=.0010); return a


def tyler(name='tyler'):
    """The teacher's favourite: side parting, ironed shirt."""
    a = smooth(Actor(name, 'Male_Adult_08')); groom.grow(a, 'young', 42000, top=.026, side=.008, back=.011, comb=(-1.0, .12, -.05), clump=.28, tone=(.085, .045, .022), radius=.000065, seed=8); return a


# ---------------------------------------------------------------- episode 3: the photo in the wallet
def _paint(src, name, fn):
    """Cached repaint of a colour texture."""
    import numpy as np
    from PIL import Image
    out = f'{HERE}/build/{name}.png'
    if not os.path.exists(out):
        c = np.asarray(Image.open(bpy.path.abspath(src)).convert('RGB')).astype(np.float32) / 255; h = c.shape[0]; y, x = np.mgrid[0:h, 0:h] / h
        Image.fromarray((fn(c, x, y, c.mean(2), c.max(2) - c.min(2)).clip(0, 1) * 255).astype('uint8')).save(out)
    return bpy.data.images.load(out, check_existing=True)


def leo(name='leo'):
    """Milo's twin: the very same face, a full head of hair, denim jacket."""
    import numpy as np
    from PIL import Image, ImageFilter
    a = Actor(name, 'Male_Adult_12'); a.swap_head(Actor(name + '_h', 'Male_Adult_07'), f'{HERE}/build/milo_head'); a.round_skull()
    h = a.mats['head'].node_tree.nodes['color']; full = f'{RB}/Assets/Avatars/Adults/Male_Adult_07/Textures/m013_head_color.tga'

    def unshaved(c, x, y, lum, sat):                     # Milo's face and brows, with the original hair paint around them
        o = Image.open(full).convert('RGB').resize(c.shape[1::-1]); o = np.asarray(o).astype(np.float32) / 255
        z = ((o.mean(2) < lum * .80) & (y < .46) & ~((abs(x - .5) < .155) & (y > .125))).astype(np.float32); z = np.asarray(Image.fromarray((z * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(5))).astype(np.float32)[..., None] / 255
        return c * (1 - z) + o * z
    h.image = _paint(h.image.filepath, 'leo_head', unshaved)
    t = a.mats['body'].node_tree.nodes['color']

    def hands(c, x, y, lum, sat):                        # same skin as his brother, detail kept
        z = (y > .825) & ((x < .245) | (x > .755)) & (sat > .10)
        bl = lambda q: np.asarray(Image.fromarray((q * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(22))).astype(np.float32) / 255
        w = bl(z.astype(np.float32)) + 1e-3; k = (lum / np.maximum(.04, bl(lum * z) / w)).clip(.45, 1.6) ** .65; m = bl(z.astype(np.float32) * 1.0)[..., None]; m = np.where(z[..., None], 1.0, m * 0)
        return c * (1 - m) + np.array([.690, .455, .325], np.float32) * k[..., None] * m
    t.image = _paint(t.image.filepath, 'leo_body', hands)
    groom.grow(a, 'twin', 60000, top=.032, side=.011, back=.015, comb=(-.50, -.95, .20), clump=.62, tone=(.066, .038, .022), radius=.000072, seed=11); return a


def claire(name='claire'):
    """Leo's mother, 55: greying chestnut hair tied back, dusty rose jumper over a pale blouse."""
    import numpy as np
    a = smooth(Actor(name, 'Female_Adult_02')); t = a.mats['body'].node_tree.nodes['color']

    def wool(c, x, y, lum, sat):
        z = (((x > .335) & (x < .665) & (y < .765)) | ((y > .285) & (y < .52) & (x > .05) & (x < .95))) & (c[..., 2] < c[..., 0] + .004) & (lum > .25)
        return np.where(z[..., None], np.array([.66, .33, .31], np.float32) * (lum / .74)[..., None] ** 1.35, c)
    t.image = _paint(t.image.filepath, 'claire_body', wool)
    h = a.mats['head'].node_tree.nodes['color']; raw = h.image.filepath

    def silver(c, x, y, lum, sat):                      # scalp paint and ponytail follow the strands
        z = np.clip((.34 - lum) / .08, 0, 1) * (((y < .50) & ((x < .20) | (x > .80) | (y < .22))) | ((y > .62) & (x > .22)))
        return c * (1 - z[..., None]) + (c * 1.25 + np.array([.045, .042, .040], np.float32)) * z[..., None]
    h.image = _paint(raw, 'claire_head', silver); 
    m = a.mats['opacity'].node_tree; b = next(n for n in m.nodes if n.type == 'BSDF_PRINCIPLED'); g = m.nodes.new('ShaderNodeVectorMath'); g.operation = 'MULTIPLY_ADD'; g.inputs[1].default_value = (3.0, 2.7, 2.5); g.inputs[2].default_value = (.045, .036, .030); m.links.new(m.nodes['color'].outputs[0], g.inputs[0]); m.links.new(g.outputs[0], b.inputs['Base Color'])
    groom.swept(a, tone=(.150, .085, .048), grey=.10); return a
