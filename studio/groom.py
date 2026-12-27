"""Real strand hair for Rocketbox heads: grown from the scalp, coloured from the head texture, pinned to the head bone."""
import bpy, math, random
import numpy as np
from mathutils import Vector, noise

# hairline: lowest hair height above the eyes (m) by angle round the head, 0 = face, 180 = back
LINE = dict(young=[(0, .058), (30, .058), (48, .046), (62, .030), (76, -.012), (86, -.012), (92, .024), (112, .022), (124, -.020), (150, -.062), (180, -.070)],
            receding=[(0, .098), (22, .092), (40, .068), (58, .040), (74, -.006), (86, -.008), (92, .026), (112, .024), (124, -.020), (150, -.060), (180, -.066)])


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
