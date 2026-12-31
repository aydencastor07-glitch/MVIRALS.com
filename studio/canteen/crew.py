"""Cast of the canteen story: the cook, the headmaster, the police officer and the kids."""
import os, sys, math, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [os.path.join(HERE, '..')]
from kit import *
from actors import Actor, RB
import cast, groom
from cast import hero, mate, jake, emma, tyler, smooth, _paint, glasses
from mathutils import kdtree, Matrix
import numpy as np


def front(a, x, z):
    """First point of the actor's own body seen from the front (world space), whatever else stands in the scene."""
    e = a.mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()); inv = e.matrix_world.inverted(); o = inv @ Vector((x, -1.2, z)); d = (inv.to_3x3() @ Vector((0, 1, 0))).normalized(); hit, p, n, _ = e.ray_cast(o, d); return hit, e.matrix_world @ p, (e.matrix_world.to_3x3() @ n).normalized()


def blur(q, r):
    from PIL import Image, ImageFilter
    return np.asarray(Image.fromarray((q.clip(0, 1) * 255).astype('uint8')).filter(ImageFilter.GaussianBlur(r))).astype(np.float32) / 255


def cloth_panel(a, name, half, z0, z1, m, lift=.010, nx=25, nz=41, thick=.0035):
    """Hang a panel of cloth on the front of a body: drape it over the rest pose, then borrow the body's skinning."""
    bpy.context.view_layer.update(); me = a.mesh.data; mw = a.mesh.matrix_world; P = [mw @ v.co for v in me.vertices]; kt = kdtree.KDTree(len(P)); [kt.insert(p, i) for i, p in enumerate(P)]; kt.balance()
    dg = bpy.context.evaluated_depsgraph_get(); Y = np.full((nz, nx), np.nan); X = np.zeros((nz, nx)); Z = np.zeros((nz, nx))
    for j in range(nz):
        z = z0 + (z1 - z0) * j / (nz - 1); w = half(z)
        for i in range(nx):
            x = w * (2 * i / (nx - 1) - 1); X[j, i], Z[j, i] = x, z; hit, p, n = front(a, x, z)
            if hit and p.y < .12: Y[j, i] = p.y
    Y = np.where(np.isnan(Y), np.nanmax(Y), Y)
    for j in range(nz):                                   # cloth bridges hollows (convex across the width), then hangs straight down
        y = Y[j]
        for i in range(nx):
            for l in range(i):
                for r_ in range(i + 1, nx): u = (i - l) / (r_ - l); y[i] = min(y[i], y[l] * (1 - u) + y[r_] * u) if True else 0
        Y[j] = y
    for j in range(nz - 2, -1, -1):
        if Z[j, 0] < 1.02: Y[j] = np.minimum(Y[j], Y[j + 1] + .010 * (1.02 - Z[j, 0]))
    for _ in range(3): Y[1:-1] = (Y[:-2] + 2 * Y[1:-1] + Y[2:]) / 4; Y[:, 1:-1] = (Y[:, :-2] + 2 * Y[:, 1:-1] + Y[:, 2:]) / 4
    low = np.clip((.95 - Z) / .4, 0, 1); Y += low * .007 * np.sin(X * 55 + 1.2) - lift - .035 * low - .006 * np.clip(np.abs(X) / .2, 0, 1) ** 3; V_ = [(X[j, i], Y[j, i], Z[j, i]) for j in range(nz) for i in range(nx)]
    o = mesh(a.name + name, V_, [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(nz - 1) for i in range(nx - 1)], m); gn = {g.index: g.name for g in a.mesh.vertex_groups}; vg = {}
    for k, p in enumerate(V_):
        W = {}
        for _, i, d in kt.find_n(Vector(p), 6):
            for g in me.vertices[i].groups:
                n = gn[g.group]
                if any(s in n for s in ('Hand', 'Finger', 'Forearm', 'UpperArm', 'Clavicle')): n = 'Bip01 Spine2' if 'Bip01 Spine2' in a.arm.data.bones else 'Bip01 Spine1'
                if p[2] < 1.0 and ('Calf' in n or 'Thigh' in n):                       # the skirt follows both thighs, never the shins
                    kk = max(0, min(1, .5 + p[0] / .22)); q = g.weight / (d + .01)
                    for sd, u in (('L', kk), ('R', 1 - kk)): W[f'Bip01 {sd} Thigh'] = W.get(f'Bip01 {sd} Thigh', 0) + q * u * .8
                    W['Bip01 Pelvis'] = W.get('Bip01 Pelvis', 0) + q * .2; continue
                W[n] = W.get(n, 0) + g.weight / (d + .01)
        t = sum(W.values())
        for n, w in W.items():
            if n not in vg: vg[n] = o.vertex_groups.new(name=n)
            vg[n].add([k], w / t, 'REPLACE')
    w = o.matrix_world.copy(); o.parent = a.arm; o.matrix_world = w; am = o.modifiers.new('rig', 'ARMATURE'); am.object = a.arm; am.use_deform_preserve_volume = True; s = o.modifiers.new('t', 'SOLIDIFY'); s.thickness = thick; s.offset = 1; sb = o.modifiers.new('sub', 'SUBSURF'); sb.levels = sb.render_levels = 1; return o


def no_hair_cards(a):
    """Remove the body donor's own hair before it gets another head."""
    import bmesh
    if 'opacity' not in a.mats: return a
    i = [j for j, m in enumerate(a.mesh.data.materials) if m == a.mats['opacity']]; bm = bmesh.new(); bm.from_mesh(a.mesh.data); bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in i], context='FACES'); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bm.to_mesh(a.mesh.data); bm.free(); return a


def toque(a):
    """Pleated chef's hat."""
    eye = a.arm.matrix_world @ a.arm.pose.bones['Bip01 REye'].head; h = getattr(a, 'head_mesh', a.mesh); mw = h.matrix_world; top = [mw @ v.co for v in h.data.vertices if abs((mw @ v.co).z - eye.z - .065) < .02]
    rx = max(abs(p.x) for p in top) + .005; y0, y1 = min(p.y for p in top) - .005, max(p.y for p in top) + .005; cy, ry = (y0 + y1) / 2, (y1 - y0) / 2; c = mat('linen', (.86, .86, .84), .85, bump=.25, bump_scale=700)
    def pleat(v): q = math.atan2(v.y, v.x); k = max(0, min(1, (v.z - .055) / .05)); return Vector((v.x * (1 + .045 * k * math.cos(q * 22)), v.y * (1 + .045 * k * math.cos(q * 22)), v.z + .006 * k * math.sin(q * 3 + 1)))
    o = lathe('toque', [(.0995, 0), (.1005, 0), (.1005, .058), (.103, .064), (.118, .105), (.125, .145), (.108, .172), (.06, .182), (.001, .178)], c, None, (0, cy, eye.z + .052), 132, 1, pleat); o.scale = (rx * 10, ry * 10, 1.0); o.rotation_euler = (R(-7), 0, 0); a.attach(o); return o


def cook(name='cook'):
    """Grey beard, white shirt, apron, chef's hat."""
    a = no_hair_cards(Actor(name, 'Business_Male_06', 'Professions')); o = Actor(name + '_h', 'Male_Adult_05'); a.swap_head(o); m = mat('apron', (.055, .16, .175), .85, bump=.35, bump_scale=600)
    half = lambda z: .105 + .055 * max(0, min(1, (1.30 - z) / .10)) if z > 1.12 else .160 + .060 * max(0, min(1, (1.12 - z) / .10))
    a.apron = cloth_panel(a, '_apron', half, .52, 1.36, m)
    for s in (-1, 1):                                       # neck straps and waist ties, laid on the body
        bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); P = []
        for k in range(9):
            u = k / 8; hit, p, n = front(a, s * (.098 - .022 * u), 1.345 + .165 * u)
            if hit: P.append(((p.x, p.y - .003, p.z), 1))
        t = tube(a.name + '_strap', [P], .0065, m); a.attach(t, 'Bip01 Spine2')
    toque(a); return a


def headmaster(name='head'):
    """Sixty, bald on top, navy suit, thin glasses. .flush drives his skin from red with rage to white with fear."""
    a = no_hair_cards(Actor(name, 'Business_Male_02', 'Professions')); a.swap_head(Actor(name + '_h', 'Business_Male_07', 'Professions')); t = a.mats['body'].node_tree.nodes['color']
    glasses(a, (.05, .05, .055), r=.0215, wire=.0016); groom.grow(a, 'receding', 30000, top=.016, side=.012, back=.014, comb=(.3, .95, -.25), clump=.6, thin=.10, tone=(.42, .40, .38), radius=.000085, seed=4)
    nt = a.mats['head'].node_tree; N, L = nt.nodes, nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); src = b.inputs['Base Color'].links[0].from_socket; g = N.new('ShaderNodeVectorMath'); g.operation = 'MULTIPLY'; g.inputs[1].default_value = (1, 1, 1); L.new(src, g.inputs[0]); L.new(g.outputs[0], b.inputs['Base Color']); a.tone = g.inputs[1]; return a


FLUSH = dict(red=(1.14, .66, .60), normal=(1, 1, 1), white=(1.10, 1.16, 1.20))


def police(name='cop'):
    """Navy uniform; the foreign patches are painted over."""
    a = Actor(name, 'Police_Male_01', 'Professions'); t = a.mats['body'].node_tree.nodes['color']

    def navy(c, x, y, lum, sat):
        skin = (c[..., 0] > c[..., 2] + .05) & (y > .8); k = lum[..., None]; cloth = np.array([.13, .19, .36], np.float32) * (k / .42) ** 1.25
        return np.where((skin | (lum < .16))[..., None], c, cloth)
    t.image = _paint(t.image.filepath, 'cop_body', navy); h = a.mats['head'].node_tree.nodes['color']
    def cap(c, x, y, lum, sat): z = (c[..., 2] > c[..., 0] + .04)[..., None]; return np.where(z, np.array([.13, .19, .36], np.float32) * (lum[..., None] / .42) ** 1.25, c)
    h.image = _paint(h.image.filepath, 'cop_head', cap); a.keys[0]; w = mat('lett', (.85, .84, .80), .6)
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); hit, p, n = front(a, -.085, 1.375); q = (n if hit else Vector((0, -1, 0))).to_track_quat('Z', 'Y').to_euler(); o = text('POLICE', .024, w, tuple((p if hit else Vector((-.085, -.13, 1.375))) + n * .002), q, extrude=.0008); a.attach(o, 'Bip01 Spine2'); return a


def police2(name='cop'):
    """Second officer: same uniform, another face, no cap."""
    a = no_hair_cards(police(name)); o = Actor(name + '_h', 'Male_Adult_14'); a.swap_head(o); return a


KIDS = {'a': lambda n: tyler(n), 'b': lambda n: mate(n, 'Female_Adult_06'), 'c': lambda n: mate(n, 'Male_Adult_01'), 'd': lambda n: mate(n, 'Female_Adult_11'), 'e': lambda n: mate(n, 'Male_Adult_02'), 'f': lambda n: emma(n), 'g': lambda n: mate(n, 'Male_Adult_11'), 'h': lambda n: mate(n, 'Female_Adult_03'), 'i': lambda n: jake(n), 'j': lambda n: mate(n, 'Male_Adult_06'), 'k': lambda n: mate(n, 'Female_Adult_01'), 'l': lambda n: mate(n, 'Male_Adult_04')}


if __name__ == '__main__':
    out, names = sys.argv[1], sys.argv[2].split(','); sc = reset(); n = len(names); F = dict(cook=cook, head=headmaster, police=police, milo=hero, **KIDS)
    import sets
    for i, k in enumerate(names): a = F[k](f'{k}{i}'); a.play('m_idle_neutral_01', 1, 0, 8); a.root.location = ((i - (n - 1) / 2) * .8, 0, 0)
    sc.frame_set(4); sets.world((.5, .52, .55), .8); sets.light('AREA', (-1.5, -2.5, 2.8), 140, (1, .96, .9), 1.2, (0, 0, 1.4)); r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 24; sc.cycles.use_denoising = True; r.threads_mode = 'FIXED'; r.threads = 2
    z = float(sys.argv[3]) if len(sys.argv) > 3 else 1.2; w = float(sys.argv[4]) if len(sys.argv) > 4 else 1.15; r.resolution_x, r.resolution_y = 330 * n, int(330 * w / .8); c = bpy.data.cameras.new('c'); c.type = 'ORTHO'; c.ortho_scale = max(.8 * n, w); o = link(bpy.data.objects.new('c', c)); o.location = (0, -5, z); o.rotation_euler = (R(90), 0, 0); sc.camera = o; sc.view_settings.look = 'AgX - Medium High Contrast'; r.filepath = out; bpy.ops.render.render(write_still=True)
