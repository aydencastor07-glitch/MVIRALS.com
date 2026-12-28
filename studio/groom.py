"""Real strand hair for Rocketbox heads: grown from the scalp, coloured from the head texture, pinned to the head bone."""
import bpy, math, random
import numpy as np
from mathutils import Vector, noise

# hairline: lowest hair height above the eyes (m) by angle round the head, 0 = face, 180 = back
LINE = dict(young=[(0, .058), (30, .058), (48, .046), (62, .030), (76, -.012), (86, -.012), (92, .024), (112, .022), (124, -.020), (150, -.062), (180, -.070)],
            receding=[(0, .098), (22, .092), (40, .068), (58, .040), (74, -.006), (86, -.008), (92, .026), (112, .024), (124, -.020), (150, -.060), (180, -.066)],
            twin=[(0, .076), (26, .073), (46, .056), (62, .032), (76, -.012), (86, -.012), (92, .024), (112, .022), (124, -.020), (150, -.062), (180, -.070)])


def strand_material(name, rough=.34):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    a = nt.nodes.new('ShaderNodeAttribute'); a.attribute_name = 'tone'; nt.links.new(a.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough; b.inputs['Specular IOR Level'].default_value = .55; b.inputs['Transmission Weight'].default_value = 0; b.inputs['Sheen Weight'].default_value = .25; b.inputs['Sheen Roughness'].default_value = .4
    return m


def grow(a, line='young', count=24000, top=.034, side=.009, back=.014, comb=(0, -.35, .55), clump=.45, tone=None, radius=.000050, seed=1, thin=0.0, depth=.0012):
    import bmesh; from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); mob = getattr(a, 'head_mesh', None) or a.mesh; me = mob.data; mw = mob.matrix_world.copy()
    eye = (a.arm.matrix_world @ a.arm.data.bones['Bip01 REye'].matrix_local.translation + a.arm.matrix_world @ a.arm.data.bones['Bip01 LEye'].matrix_local.translation) / 2
    hi = {i for i, m in enumerate(me.materials) if m == a.mats['head']}; img = a.mats['head'].node_tree.nodes['color'].image; W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    if a.mats.get('opacity') in list(me.materials):                                   # drop the flat hair cards, keep the eyelashes
        oi = [i for i, m in enumerate(me.materials) if m == a.mats['opacity']][0]; bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == oi and ((mw @ f.calc_center_median()).z > eye.z + .022 or (mw @ f.calc_center_median()).y > eye.y + .05)], context='FACES'); bm.to_mesh(me); bm.free()
    N3 = mw.to_3x3().normalized(); zs = [mw @ v.co for v in me.vertices]; head = [p for p in zs if p.z > eye.z + .03]; cy = (min(p.y for p in head) + max(p.y for p in head)) / 2; ztop = max(p.z for p in head)
    uv = me.uv_layers.active.data; L = LINE[line]; tris, area = [], []; me.calc_loop_triangles()

    def low(p):
        an = math.degrees(math.atan2(abs(p.x), -(p.y - cy)))
        for (a0, z0), (a1, z1) in zip(L, L[1:]):
            if an <= a1: return z0 + (z1 - z0) * (an - a0) / (a1 - a0)
        return L[-1][1]
    for t in me.loop_triangles:
        if t.material_index not in hi: continue
        P = [zs[i] for i in t.vertices]; c = (P[0] + P[1] + P[2]) / 3
        if c.z - eye.z < -.085 or c.z - eye.z < low(c) - .02 or c.y < eye.y - .03 + .0: continue
        tris.append((P, [N3 @ me.vertices[i].normal for i in t.vertices], [uv[l].uv.copy() for l in t.loops])); area.append((P[1] - P[0]).cross(P[2] - P[0]).length)
    ev = mob.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); bvh = BVHTree.FromPolygons([mw @ v.co for v in em.vertices], [tuple(q.vertices) for q in em.polygons]); ev.to_mesh_clear()      # the smoothed skin really rendered
    rnd = random.Random(seed); pick = rnd.choices(range(len(tris)), weights=area, k=int(count * 1.5)); pos, tones, rad = [], [], []; K = 7; comb = Vector(comb)
    for i in pick:
        if len(tones) >= count: break
        P, Nn, U = tris[i]; r1, r2 = math.sqrt(rnd.random()), rnd.random(); w = (1 - r1, r1 * (1 - r2), r1 * r2); p = P[0] * w[0] + P[1] * w[1] + P[2] * w[2]; n = (Nn[0] * w[0] + Nn[1] * w[1] + Nn[2] * w[2]).normalized(); hit = bvh.find_nearest(p, .02); p = hit[0] if hit[0] else p; h = p.z - eye.z
        edge = h - low(p) + noise.noise(p * 90) * .004
        if edge < 0 or rnd.random() > edge / .010 + .05: continue
        q = max(0, min(1, (p.z - eye.z - .058) / max(.01, ztop - eye.z - .075))); bk = max(0, min(1, (p.y - cy) / .07)); ln = (side + (back - side) * bk) * (1 - q) + top * q
        if thin and rnd.random() < thin * q: continue
        ln *= rnd.uniform(.72, 1.08) * (min(1, edge / .025) * .5 + .5); u = U[0] * w[0] + U[1] * w[1] + U[2] * w[2]; col = px[int(u.y * H) % H, int(u.x * W) % W, :3].copy()
        if tone is not None: col = np.array(tone) * (.55 + .9 * rnd.random()) * (.8 + .4 * noise.noise(p * 60))
        else: col = col * rnd.uniform(.75, 1.3)
        cl = Vector((noise.noise(p * 75 + Vector((7, 0, 0))), noise.noise(p * 75 + Vector((0, 9, 0))), noise.noise(p * 75 + Vector((0, 0, 5))))) * clump
        lie = 1 - .55 * q; flat = Vector((0, .15 * (1 - bk), -1)); flat = flat - n * flat.dot(n); g = comb - n * comb.dot(n) * .3; d = n * (.45 + .55 * q) + (flat * lie * (1 - q) + g * q) + cl * (.35 + q) + Vector((rnd.gauss(0, .10), rnd.gauss(0, .10), rnd.gauss(0, .10))); d.normalize(); bend = (comb * q + flat * (1 - q)) * .7 + cl * .8; x = p - n * depth; stp = ln / (K - 1)
        for k in range(K): pos.append(x); rad.append(radius * (1 - .75 * (k / (K - 1)) ** 2)); d = (d + bend * (1.1 / K) - Vector((0, 0, .10 / K))).normalized(); x = x + d * stp
        tones.append((*np.clip(col, .004, 1), 1))
    hc = bpy.data.hair_curves.new(a.name + '_hair'); hc.add_curves([K] * len(tones)); hc.position_data.foreach_set('vector', np.array([tuple(v) for v in pos], np.float32).ravel())
    at = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(rad, np.float32)); ca = hc.attributes.new('tone', 'FLOAT_COLOR', 'CURVE'); ca.data.foreach_set('color', np.array(tones, np.float32).ravel())
    ob = bpy.data.objects.new(a.name + '_hair', hc); bpy.context.scene.collection.objects.link(ob); hc.materials.append(strand_material(a.name + '_strand')); a.attach(ob); return ob


def bob(a, count=26000, tone=(.10, .050, .026), end=-.135, fringe=.020, radius=.00007, seed=2, skirt=.008):
    """Chin-length bob with a fringe. Strands fall from a centre crown, slide over the skull and hang; `end` / `fringe` are heights from the eyes."""
    import bmesh; from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); mob = getattr(a, 'head_mesh', None) or a.mesh; me = mob.data; mw = mob.matrix_world.copy()
    eye = (a.arm.matrix_world @ a.arm.data.bones['Bip01 REye'].matrix_local.translation + a.arm.matrix_world @ a.arm.data.bones['Bip01 LEye'].matrix_local.translation) / 2
    hi = {i for i, m in enumerate(me.materials) if m == a.mats['head']}
    if a.mats.get('opacity') in list(me.materials):                      # only the eyelashes stay
        oi = {i for i, m in enumerate(me.materials) if m == a.mats['opacity']}; bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in oi and not (abs((mw @ f.calc_center_median()).z - eye.z) < .014 and (mw @ f.calc_center_median()).y < eye.y + .012)], context='FACES'); bm.to_mesh(me); bm.free()
    P = [mw @ v.co for v in me.vertices]; me.calc_loop_triangles(); tr = [t for t in me.loop_triangles if t.material_index in hi]; bvh = BVHTree.FromPolygons(P, [tuple(t.vertices) for t in tr])
    top = max(p.z for p in P); H = [p for p in P if p.z > eye.z + .03]; y0, y1 = min(p.y for p in H), max(p.y for p in H); cy = (y0 + y1) / 2; hr = max(abs(p.x) for p in H); crown = Vector((0, cy + .012, top))
    T, W = [], []
    for t in tr:
        q = [P[i] for i in t.vertices]; c = (q[0] + q[1] + q[2]) / 3; an = math.degrees(math.atan2(abs(c.x), -(c.y - cy))); low = .066 if an < 40 else .066 - (an - 40) * .0014 if an < 80 else .012 - (an - 80) * .0009
        if c.z - eye.z > low: T.append(q); W.append((q[1] - q[0]).cross(q[2] - q[0]).length)
    rnd = random.Random(seed); K = 16; pos, rad, col = [], [], []
    for q in rnd.choices(T, weights=W, k=count):
        r1, r2 = math.sqrt(rnd.random()), rnd.random(); p = q[0] * (1 - r1) + q[1] * r1 * (1 - r2) + q[2] * r1 * r2; an = math.degrees(math.atan2(p.x, -(p.y - cy))); h = (p.z - eye.z) / (top - eye.z)
        front = abs(an) < 50 + rnd.gauss(0, 3) and p.y < cy - .015; lift = .0025 + skirt * rnd.random() ** .8 * (.45 + .55 * h); lock = noise.noise(Vector((an * .11, h * 3, seed))); lift += lock * .0035
        zend = eye.z + (fringe + abs(an) * -.00012 + lock * .006 + rnd.gauss(0, .0022) if front else end + lock * .012 + rnd.gauss(0, .005) + .012 * max(0, 1 - abs(abs(an) - 90) / 60))
        out = Vector((p.x - crown.x, p.y - crown.y, 0)); out = out.normalized() if out.length > 1e-4 else Vector((0, -1, 0))
        if front: out = Vector((p.x / hr * .55, -1, 0)).normalized()
        elif p.y < cy + .02: out = (out + Vector((math.copysign(1.1, p.x or 1), .25, 0))).normalized()
        n = bvh.find_nearest(p)[1]; x = p - n * .001; tg = out - n * out.dot(n); d = (n * .22 + tg * 1.0 + Vector((0, 0, -.25))).normalized(); L = 0; path = [x.copy()]; stp = .0085
        for _ in range(70):
            d = (d * .74 + Vector((0, 0, -1)) * .26 + out * .015 * (1 if x.z > eye.z + .07 else 0)).normalized(); x = x + d * stp; near = bvh.find_nearest(x, .09)
            if near[0] is not None:
                v = x - near[0]; dist = v.length if v.dot(near[1]) > 0 else -v.length; want = min(lift, .002 + len(path) * .0018)
                if dist < want: x = near[0] + near[1] * want; d = (x - path[-1]).normalized()
                elif not front and dist > want + .002 and x.z > eye.z - .03: x = x.lerp(near[0] + near[1] * want, .45); d = (x - path[-1]).normalized()
            if not front and x.z < eye.z - .03:                             # hang straight below the ears, tips turn in
                t = (eye.z - .03 - x.z) / .11; c2 = Vector((0, cy, 0)); rr = Vector((x.x, x.y - cy, 0)); want = hr + .006 + lift * .6 - .010 * max(0, t - .45); rl = rr.length
                if abs(math.degrees(math.atan2(x.x, -(x.y - cy)))) > 52: rr = rr.normalized() * (rl * .6 + want * .4); x.x, x.y = rr.x, rr.y + cy
            path.append(x.copy())
            if x.z < zend: break
        # keep the face clear
        if not front: path = [Vector((math.copysign(max(abs(v.x), hr * .90), v.x), v.y, v.z)) if v.y < cy - .035 and v.z < eye.z + .035 else v for v in path]
        m_ = len(path) - 1
        for k in range(K): f = k / (K - 1) * m_; i = min(int(f), m_ - 1); pos.append(path[i].lerp(path[i + 1], f - i)); rad.append(radius * (1 - .6 * (k / (K - 1)) ** 3))
        g = rnd.uniform(.7, 1.35) * (1 + .35 * lock); col.append((*[min(1, c * g) for c in tone], 1))
    hc = bpy.data.hair_curves.new(a.name + '_hair'); hc.add_curves([K] * len(col)); hc.position_data.foreach_set('vector', np.array([tuple(v) for v in pos], np.float32).ravel())
    at = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(rad, np.float32)); ca = hc.attributes.new('tone', 'FLOAT_COLOR', 'CURVE'); ca.data.foreach_set('color', np.array(col, np.float32).ravel())
    ob = bpy.data.objects.new(a.name + '_hair', hc); bpy.context.scene.collection.objects.link(ob); hc.materials.append(strand_material(a.name + '_strand', .30)); a.attach(ob); return ob


def swept(a, tie=(0, .105, -.035), count=42000, tone=(.17, .11, .07), grey=.15, length=.075, lift=.0032, radius=.00006, seed=3, dark=.30):
    """Hair pulled back into a low ponytail: strands start wherever the head texture is painted as hair and hug the skull toward `tie` (offset from the eyes).
    The avatar's own ponytail stays."""
    from mathutils.bvhtree import BVHTree
    bpy.context.view_layer.update(); mob = getattr(a, 'head_mesh', None) or a.mesh; me = mob.data; mw = mob.matrix_world.copy()
    eye = (a.arm.matrix_world @ a.arm.data.bones['Bip01 REye'].matrix_local.translation + a.arm.matrix_world @ a.arm.data.bones['Bip01 LEye'].matrix_local.translation) / 2; tie = eye + Vector(tie)
    hi = {i for i, m in enumerate(me.materials) if m == a.mats['head']}; img = a.mats['head'].node_tree.nodes['color'].image; W, H = img.size; px = np.empty(W * H * 4, np.float32); img.pixels.foreach_get(px); px = px.reshape(H, W, 4)
    ev = mob.evaluated_get(bpy.context.evaluated_depsgraph_get()); em = ev.to_mesh(); bvh = BVHTree.FromPolygons([mw @ v.co for v in em.vertices], [tuple(q.vertices) for q in em.polygons if q.material_index in hi]); ev.to_mesh_clear()
    P = [mw @ v.co for v in me.vertices]; uv = me.uv_layers.active.data; me.calc_loop_triangles(); T, wt = [], []
    for t in me.loop_triangles:
        q = [P[i] for i in t.vertices]; c = (q[0] + q[1] + q[2]) / 3
        if t.material_index in hi and c.z > eye.z - .05 and c.y > eye.y - .02: T.append((q, [uv[l].uv.copy() for l in t.loops])); wt.append((q[1] - q[0]).cross(q[2] - q[0]).length)
    rnd = random.Random(seed); K = 9; pos, rad, col = [], [], []
    for q, U in rnd.choices(T, weights=wt, k=count * 2):
        if len(col) >= count: break
        r1, r2 = math.sqrt(rnd.random()), rnd.random(); w = (1 - r1, r1 * (1 - r2), r1 * r2); p = q[0] * w[0] + q[1] * w[1] + q[2] * w[2]; u = U[0] * w[0] + U[1] * w[1] + U[2] * w[2]
        if u.y < .42 or px[int(u.y * H) % H, int(u.x * W) % W, :3].mean() > dark or (tie - p).length < .03: continue
        hit = bvh.find_nearest(p, .02)
        if not hit[0]: continue
        x = hit[0] - hit[1] * .0008; L = length * rnd.uniform(.6, 1.1); lock = noise.noise(p * 55); hgt = lift * (.35 + .9 * rnd.random()) * (1 + .5 * lock); wander = Vector((noise.noise(p * 40), 0, noise.noise(p * 40 + Vector((9, 0, 0))))) * .22; path = [x.copy()]
        for k in range(1, K):
            f = k / (K - 1); d = (tie - x); far = d.length; d = d.normalized() + wander * (1 - f) + Vector((0, 0, .35 * min(1, far / .12) * (1 - f))); x = x + d.normalized() * min(L / (K - 1), far * .5); h2 = bvh.find_nearest(x, .06)
            if h2[0]: x = h2[0] + h2[1] * (hgt * min(1, f * 2.2) * (1 - .35 * f))
            path.append(x.copy())
        for k, v in enumerate(path): pos.append(v); rad.append(radius * (1 - .7 * (k / (K - 1)) ** 2))
        g = rnd.uniform(.65, 1.35) * (1 + .4 * lock); temple = 1.8 if p.y < eye.y + .055 and p.z < eye.z + .07 else 1; col.append((*[c * g for c in ((.46, .43, .40) if rnd.random() < grey * temple else tone)], 1))
    hc = bpy.data.hair_curves.new(a.name + '_hair'); hc.add_curves([K] * len(col)); hc.position_data.foreach_set('vector', np.array([tuple(v) for v in pos], np.float32).ravel())
    at = hc.attributes.get('radius') or hc.attributes.new('radius', 'FLOAT', 'POINT'); at.data.foreach_set('value', np.array(rad, np.float32)); ca = hc.attributes.new('tone', 'FLOAT_COLOR', 'CURVE'); ca.data.foreach_set('color', np.array(col, np.float32).ravel())
    ob = bpy.data.objects.new(a.name + '_hair', hc); bpy.context.scene.collection.objects.link(ob); hc.materials.append(strand_material(a.name + '_strand', .32)); a.attach(ob); return ob
