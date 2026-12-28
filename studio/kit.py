"""Midnight Tales - reusable Blender kit: materials, props and cartoon characters.
Units are metres, Z is up, characters face -Y."""
import bpy, math, random
from mathutils import Vector, Matrix, Euler
from mathutils.bvhtree import BVHTree

R = math.radians


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def mat(name, color, rough=0.6, metal=0.0, emit=0.0, sss=0.0, bump=0.0, bump_scale=200, coat=0.0):
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    c = (*color, 1)
    b.inputs['Base Color'].default_value = c
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if sss:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.03, 0.012, 0.008)
        b.inputs['Subsurface Scale'].default_value = 1.0
    if emit:
        b.inputs['Emission Color'].default_value = c
        b.inputs['Emission Strength'].default_value = emit
    if bump:
        n = nt.nodes.new('ShaderNodeTexNoise')
        n.inputs['Scale'].default_value = bump_scale
        bp = nt.nodes.new('ShaderNodeBump')
        bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.004
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
        nt.links.new(n.outputs[0], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def pane(name, tint=(.88, .94, .93), low=.03, high=.75):
    """Thin window glass on a flat sheet, correct from both sides."""
    m = bpy.data.materials.get(name)
    if m:
        return m
    m = mat(name, tint, .03)
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    out = next(n for n in N if n.type == 'OUTPUT_MATERIAL')
    mx, tr, gs, lw, pw, ma = (N.new('ShaderNode' + t) for t in ('MixShader', 'BsdfTransparent', 'BsdfGlossy', 'LayerWeight', 'Math', 'Math'))
    tr.inputs[0].default_value = (*tint, 1)
    gs.inputs['Roughness'].default_value = .02
    pw.operation, ma.operation = 'POWER', 'MULTIPLY_ADD'
    lw.inputs[0].default_value = .5
    pw.inputs[1].default_value = 5
    ma.inputs[1].default_value, ma.inputs[2].default_value = high, low
    L.new(lw.outputs['Facing'], pw.inputs[0]); L.new(pw.outputs[0], ma.inputs[0]); L.new(ma.outputs[0], mx.inputs[0])
    L.new(tr.outputs[0], mx.inputs[1]); L.new(gs.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], out.inputs[0])
    return m


def link(ob, parent=None, material=None):
    bpy.context.scene.collection.objects.link(ob)
    if parent:
        ob.parent = parent
    if material:
        ob.data.materials.append(material)
    return ob


def empty(name, loc=(0, 0, 0), parent=None):
    e = link(bpy.data.objects.new(name, None), parent)
    e.location = loc
    return e


def mesh(name, verts, faces, material=None, parent=None, loc=(0, 0, 0), smooth=True, subsurf=0):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces)
    me.update()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    ob = link(bpy.data.objects.new(name, me), parent, material)
    ob.location = loc
    if subsurf:
        s = ob.modifiers.new('sub', 'SUBSURF')
        s.levels = s.render_levels = subsurf
    return ob


def lathe(name, profile, material, parent=None, loc=(0, 0, 0), seg=32, sy=1.0, warp=None, subsurf=1):
    """Revolve [(radius, z)...] round Z; sy squashes depth, warp edits each vertex."""
    vs, fs = [], []
    for r, z in profile:
        for i in range(seg):
            a = 2 * math.pi * i / seg
            v = Vector((r * math.cos(a), r * math.sin(a) * sy, z))
            vs.append(warp(v) if warp else v)
    n = len(profile)
    for j in range(n - 1):
        for i in range(seg):
            k = (i + 1) % seg
            fs.append((j * seg + i, j * seg + k, (j + 1) * seg + k, (j + 1) * seg + i))
    fs.append(tuple(reversed(range(seg))))
    fs.append(tuple((n - 1) * seg + i for i in range(seg)))
    return mesh(name, vs, fs, material, parent, loc, subsurf=subsurf)


def ball(name, r, material, parent=None, loc=(0, 0, 0), scale=(1, 1, 1), half=False, warp=None, seg=32):
    rings = 16
    top = [(max(math.cos(t), 0.0005) * r, math.sin(t) * r) for t in
           [(-math.pi / 2 if not half else 0) + (math.pi if not half else math.pi / 2) * i / rings for i in range(rings + 1)]]
    ob = lathe(name, top, material, parent, loc, seg, 1.0, warp, 0)
    ob.scale = scale
    return ob


def box(name, size, material, loc=(0, 0, 0), parent=None, bevel=0.01, rot=(0, 0, 0)):
    x, y, z = (s / 2 for s in size)
    v = [(a, b, c) for a in (-x, x) for b in (-y, y) for c in (-z, z)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    ob = mesh(name, v, f, material, parent, loc, smooth=False)
    ob.rotation_euler = rot
    if bevel:
        b = ob.modifiers.new('bev', 'BEVEL')
        b.width = min(bevel, min(size) * 0.45)
        b.segments = 4
        ob.data.polygons.foreach_set('use_smooth', [True] * 6)
        w = ob.modifiers.new('wn', 'WEIGHTED_NORMAL')
        w.keep_sharp = False
    return ob


def tube(name, strands, radius, material, parent=None, res=4):
    """strands: list of [(point, radius_factor)...]"""
    cu = bpy.data.curves.new(name, 'CURVE')
    cu.dimensions = '3D'
    cu.bevel_depth = radius
    cu.bevel_resolution = res
    cu.use_fill_caps = True
    for st in strands:
        sp = cu.splines.new('NURBS')
        sp.points.add(len(st) - 1)
        for p, (co, rf) in zip(sp.points, st):
            p.co = (*co, 1)
            p.radius = rf
        sp.order_u = 3
        sp.use_endpoint_u = True
        sp.resolution_u = 8
        sp.use_smooth = True
    return link(bpy.data.objects.new(name, cu), parent, material)


def text(s, size, material, loc, rot=(R(90), 0, 0), parent=None, extrude=0.002):
    cu = bpy.data.curves.new('txt', 'FONT')
    cu.body = s
    cu.size = size
    cu.align_x = 'CENTER'
    cu.align_y = 'CENTER'
    cu.extrude = extrude
    ob = link(bpy.data.objects.new('txt', cu), parent, material)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def moon_shape(name, r, material, parent, loc, rot=(0, 0, 0), depth=0.004):
    outer = [(r * math.cos(a), 0, r * math.sin(a)) for a in [R(50 + 260 * i / 24) for i in range(25)]]
    p0, p1 = Vector(outer[-1]), Vector(outer[0])
    inner = []
    c = Vector((r * 0.50, 0, 0))
    a0 = math.atan2(p0.z - c.z, p0.x - c.x)
    a1 = math.atan2(p1.z - c.z, p1.x - c.x)
    a0 = a0 % (2 * math.pi)
    a1 = a1 % (2 * math.pi)
    ri = (p0 - c).length
    for i in range(1, 24):
        a = a0 + (a1 - a0) * i / 24
        inner.append((c.x + ri * math.cos(a), 0, c.z + ri * math.sin(a)))
    n, m = len(outer), len(inner)
    pts = outer + inner
    # strip between the outer arc and the (reversed) inner arc
    inn = [0] + [n + m - 1 - i for i in range(m)] + [n - 1]
    fs = [(i, i + 1, inn[i + 1], inn[i]) for i in range(n - 1)]
    fs = [tuple(dict.fromkeys(f)) for f in fs]
    ob = mesh(name, pts, fs, material, parent, loc, smooth=False)
    ob.rotation_euler = rot
    s = ob.modifiers.new('sol', 'SOLIDIFY')
    s.thickness = depth
    s.offset = 0
    return ob


class Character:
    """Stylised cartoon person. All pose methods take a frame and insert keys."""

    def __init__(self, name, skin, top, pants, shoes, hair, iris, streak=None, seed=1,
                 hood=True, cap=None, hair_len=1.0, slim=1.0, ears=1.0):
        self.name = name
        n = name
        rnd = random.Random(seed)
        self.root = empty(n + '_root')
        self.hips = empty(n + '_hips', (0, 0, 0.66), self.root)
        self.chest = empty(n + '_chest', (0, 0, 0.04), self.hips)
        self.neck = empty(n + '_neck', (0, 0, 0.47), self.chest)
        self.head = empty(n + '_head', (0, -0.005, 0.27), self.neck)
        self.skin = skin

        # torso, neck, hips
        prof = [(0.05, -0.07), (0.150, -0.065), (0.163, -0.03), (0.158, 0.03), (0.160, 0.12), (0.172, 0.25),
                (0.176, 0.34), (0.150, 0.41), (0.095, 0.455), (0.065, 0.475), (0.04, 0.48)]
        lathe(n + '_torso', [(r * slim, z) for r, z in prof], top, self.chest, sy=0.74, subsurf=2)
        lathe(n + '_hem', [(0.150 * slim, -0.085), (0.165 * slim, -0.08), (0.168 * slim, -0.055), (0.165 * slim, -0.035), (0.150 * slim, -0.03)],
              top, self.chest, sy=0.76, subsurf=2)
        lathe(n + '_neckm', [(0.055, 0.42), (0.052, 0.50), (0.058, 0.60)], skin, self.chest, subsurf=1)
        ball(n + '_pelvis', 0.152 * slim, pants, self.hips, (0, 0, -0.015), (1, 0.76, 0.72))

        if hood:
            tube(n + '_hood', [[(( .125*math.cos(a)), 0.02 + .105 * math.sin(a), .435 + .035 * math.sin(a)), 1 + .45 * max(0, math.sin(a))]
                               for a in [R(-90 + 360 * i / 20) for i in range(21)]] and
                 [[(((.118 * math.cos(a)), 0.01 + .100 * math.sin(a), .440 + .035 * math.sin(a)), 1 + .6 * max(0, math.sin(a)))
                   for a in [R(-90 + 372 * i / 24) for i in range(25)]]], 0.038, top, self.chest, 6)
            cord = mat('cord', (0.9, 0.87, 0.8), 0.8)
            for s in (-1, 1):
                tube(n + '_cord', [[((s * .035, -.115, .425), 1), ((s * .042, -.145, .37), 1), ((s * .040, -.140, .29), 1)]], 0.0055, cord, self.chest)
            # kangaroo pocket
            pk = box(n + '_pocket', (0.17, 0.03, 0.10), top, (0, -0.112 * 1.0, 0.045), self.chest, 0.014)
            pk.scale = (slim, 1, 1)

        self._head(n, skin, hair, iris, streak, rnd, cap, hair_len, ears)

        # limbs: NURBS tubes whose control points are keyframed
        self.arm, self.hand, self.cuff = {}, {}, {}
        self.leg, self.foot = {}, {}
        for s, k in ((-1, 'R'), (1, 'L')):
            self.arm[k] = tube(f'{n}_arm{k}', [[((0, 0, 0), rf)] * 1 + [((0, 0, 0), rf)] for rf in (1,)] and
                               [[((s * .2, 0, .3 - .05 * i), rf) for i, rf in enumerate((1.05, 1.22, 1.12, 1.02, 1.0, .92))]],
                               0.050 * (0.6 + 0.4 * slim), top, self.chest, 8)
            self.hand[k] = self._hand(f'{n}_hand{k}', s)
            cu = lathe(f'{n}_cuff{k}', [(.034, -.022), (.044, -.018), (.047, 0), (.044, .018), (.034, .022)], top, self.hand[k], (0, 0, .045), subsurf=1)
            self.cuff[k] = cu
            self.leg[k] = tube(f'{n}_leg{k}', [[((s * .08, 0, .6 - .1 * i), rf) for i, rf in enumerate((1.22, 1.12, 1.0, .95, .98))]],
                               0.066 * (0.6 + 0.4 * slim), pants, self.root, 8)
            self.foot[k] = self._shoe(f'{n}_foot{k}', shoes)
        self.stand(1)
        self.arms_rest(1)

    # ---------- construction ----------
    def _head(self, n, skin, hair, iris, streak, rnd, cap, hair_len, ears):
        def shape(v):
            z = v.z / 0.25
            v = v.copy()
            k = 1.0
            if z < 0:                       # taper to a soft chin
                k = 1 - 0.26 * (-z) ** 1.6
            v.x *= k
            v.y *= 1 - 0.10 * max(0, -z) ** 2
            if z < 0:                       # fuller cheeks
                v.x *= 1 + 0.07 * math.exp(-((z + .35) / .22) ** 2)
            if v.y < 0:
                v.y *= 0.93
            return v
        hd = ball(n + '_skull', 0.25, skin, self.head, warp=shape, scale=(0.94, 0.96, 1.0), seg=48)
        sub = hd.modifiers.new('s', 'SUBSURF')
        sub.levels = sub.render_levels = 1
        vs = [Vector((v.co.x * .94, v.co.y * .96, v.co.z)) for v in hd.data.vertices]
        bvh = BVHTree.FromPolygons(vs, [tuple(p.vertices) for p in hd.data.polygons])

        def surf(x, z):
            hit = bvh.ray_cast(Vector((x, -1, z)), Vector((0, 1, 0)))
            return hit[0].y
        self.surf = surf

        white = mat('eyewhite', (0.93, 0.93, 0.95), 0.12, coat=0.6)
        black = mat('pupil', (0.004, 0.004, 0.006), 0.08, coat=1)
        brow = hair
        self.eye, self.lid, self.lowlid, self.brow = {}, {}, {}, {}
        for s, k in ((-1, 'R'), (1, 'L')):
            ex, ez, er = s * 0.088, -0.005, 0.060
            ey = surf(ex, ez) + 0.034
            sock = empty(f'{n}_sock{k}', (ex, ey, ez), self.head)
            sock.rotation_euler = (0, 0, s * R(9))
            sock.scale = (1.0, 0.94, 1.12)
            e = self.eye[k] = empty(f'{n}_eye{k}', (0, 0, 0), sock)
            ball(f'{n}_eb{k}', er, white, e)
            for r_, d_, m_ in ((0.0300, 0.0535, iris), (0.0165, 0.0580, black)):
                ball(f'{n}_ir{k}', r_, m_, e, (0, -d_, 0), (1, 0.26, 1))
            ball(f'{n}_glint{k}', 0.0062, mat('glint', (1, 1, 1), 0.2, emit=2.5), e, (-0.010, -0.0628, 0.012), (1, .4, 1))
            lid = self.lid[k] = empty(f'{n}_lid{k}', (0, 0, 0), sock)
            ball(f'{n}_lidm{k}', er * 1.075, skin, lid, half=True)
            low = self.lowlid[k] = empty(f'{n}_low{k}', (0, 0, 0), sock)
            lm = ball(f'{n}_lowm{k}', er * 1.03, skin, low, half=True)
            lm.rotation_euler = (R(180), 0, 0)
            # brow: thick tapered stroke, pivoting at its centre
            bx, bz = s * 0.092, 0.092
            b = self.brow[k] = empty(f'{n}_brow{k}', (bx, surf(bx, bz) - 0.006, bz), self.head)
            pts = []
            for i in range(6):
                t = i / 5
                x = s * (-0.045 + 0.095 * t)
                z = 0.014 * math.sin(math.pi * t) - 0.006 * t
                y = surf(bx + x, bz + z) - surf(bx, bz)
                pts.append(((x, y, z), 1.0 - 0.55 * t))
            tube(f'{n}_browm{k}', [pts], 0.0135, brow, b)
            # ear
            ear = ball(f'{n}_ear{k}', 0.052, skin, self.head, (s * 0.232, 0.018, -0.020), (0.42 * ears, 0.72, 1.08))
            ear.rotation_euler = (0, s * R(12), s * R(-22))
            ball(f'{n}_earin{k}', 0.030, mat('earin', (0.55, 0.23, 0.17), .6), self.head, (s * (0.247 + .006 * ears), 0.006, -0.018), (0.3, 0.62, 1.0))
        ball(n + '_nose', 0.026, skin, self.head, (0, surf(0, -0.062) - 0.010, -0.062), (1.05, 1.0, 0.85))

        # mouth: cavity + teeth + tongue, scaled to open/close; lip line follows the face
        mz = -0.135
        self.mouth = empty(n + '_mouth', (0, surf(0, mz) + 0.004, mz), self.head)
        cav = ball(n + '_cav', 0.05, mat('mouthin', (0.10, 0.008, 0.012), .5), self.mouth, (0, 0, 0), (1, .32, 1))
        ball(n + '_teeth', 0.040, mat('teeth', (0.92, 0.9, 0.84), .2), self.mouth, (0, -0.0055, 0.026), (1, .32, .38))
        ball(n + '_tongue', 0.028, mat('tongue', (0.62, 0.12, 0.13), .4), self.mouth, (0, -0.0055, -0.028), (1, .34, .5))
        self.smile = {}
        for kind, bend in (('smile', 1), ('frown', -1)):
            pts = []
            for i in range(9):
                t = -1 + i / 4
                x = 0.062 * t
                z = mz + bend * 0.024 * (t * t - 0.4)
                pts.append(((x, surf(x, z) - 0.001, z), 0.45 + 0.55 * (1 - t * t)))
            o = tube(f'{n}_{kind}', [pts], 0.0065, mat('lipline', (0.16, 0.03, 0.03), .6), self.head)
            self.smile[kind] = o

        # hair clumps
        self.hair_obs = []
        capm = ball(n + '_scalp', 0.25, hair, self.head, warp=shape, scale=(0.965, 0.985, 1.015), seg=48)
        import bmesh
        bm = bmesh.new()
        bm.from_mesh(capm.data)

        def hairy(d):
            # hairline height as a function of how far forward the direction points
            f = -d.y
            line = 0.60 if f > 0.45 else (0.60 - (0.45 - f) * 1.15 if f > -0.3 else -0.45)
            return d.z > max(line, -0.45)
        dead = [v for v in bm.verts if not hairy(v.co.normalized())]
        bmesh.ops.delete(bm, geom=dead, context='VERTS')
        bm.to_mesh(capm.data)
        bm.free()
        main, silver = [], []
        N = 420
        for i in range(N):
            z = 1 - 2 * (i + .5) / N
            a = i * 2.399963
            rr = math.sqrt(1 - z * z)
            d = Vector((rr * math.cos(a), rr * math.sin(a), z))
            if not hairy(d) or (cap and d.z > 0.35):
                continue
            base = Vector((d.x * .235, d.y * .24, d.z * .25))
            crown = Vector((0.02, 0.09, 0.98)).normalized()
            flow = (d - crown * d.dot(crown))
            flow = flow.normalized() if flow.length > 1e-3 else Vector((0, -1, 0))
            flow += Vector((rnd.uniform(-.55, .55), rnd.uniform(-.45, .45), rnd.uniform(-.15, .35)))
            L = hair_len * rnd.uniform(0.075, 0.115) * (0.75 if d.z < 0.1 else 1.05)
            lift = rnd.uniform(0.05, 0.55) * (1 if d.z > .2 else .45)
            p1 = base + d * 0.028 * hair_len + flow * L * .35
            p2 = base + d * (0.028 + 0.040 * lift) * hair_len + flow * L * .8
            p3 = p2 + flow * L * .22 + Vector((0, 0, -0.045 * hair_len)) - d * 0.004
            st = [(base * .95, .9), (p1, 1.2), (p2, .95), (p3, .12)]
            is_silver = streak and 0.10 < d.x < 0.42 and d.y < -0.25 and d.z > .5
            (silver if is_silver else main).append(st)
        if main:
            self.hair_obs.append(tube(n + '_hair', main, 0.021, hair, self.head, 3))
        if silver:
            self.hair_obs.append(tube(n + '_streak', silver, 0.022, streak, self.head, 3))
        if cap:
            c = ball(n + '_cap', 0.262, cap, self.head, (0, 0.004, 0.052), (0.97, 1.0, 0.92), half=True, seg=48)
            c.rotation_euler = (R(-6), 0, 0)
            vis = lathe(n + '_visor', [(0.001, .010), (.10, .010), (.158, .004), (.162, -.002), (.158, -.006), (.10, -.002), (.001, -.002)],
                        cap, self.head, (0, -0.205, 0.075), sy=1.05, subsurf=1)
            vis.rotation_euler = (R(16), 0, 0); vis.scale = (1.12, 1.0, 1.6)
            ball(n + '_btn', 0.014, cap, self.head, (0, 0.03, 0.292), (1, 1, .6))

    def _hand(self, name, s):
        """Local frame: -Z points along the fingers, thumb toward -Y, palm toward -X*s."""
        h = empty(name, parent=self.chest)
        ball(name + '_palm', 0.040, self.skin, h, (0, 0, 0), (0.62, 0.95, 1.05))
        st = []
        for i in range(4):
            y = -0.026 + 0.0175 * i
            l = (0.052, 0.060, 0.056, 0.044)[i]
            st.append([((0, y, -.018), 1), ((0, y * 1.08, -.03 - l * .45), 1.02), ((-s * .012, y * 1.08, -.03 - l * .85), .95), ((-s * .024, y * 1.05, -.028 - l), .75)])
        st.append([((0, -.022, .008), 1.1), ((-s * .010, -.046, -.010), 1.1), ((-s * .016, -.054, -.034), .85)])
        tube(name + '_fing', st, 0.0112, self.skin, h, 5)
        return h

    def _shoe(self, name, shoes):
        f = empty(name, parent=self.root)
        sole = mat('sole', (0.88, 0.86, 0.82), .6)
        b = ball(name + '_up', 0.072, shoes, f, (0, -0.045, 0.045), (0.86, 1.65, 0.82))
        ball(name + '_ank', 0.058, shoes, f, (0, 0.022, 0.068), (0.92, 1.0, 0.85))
        lathe(name + '_sole', [(.055, -.012), (.068, -.010), (.071, .004), (.068, .018), (.055, .020)], sole, f, (0, -0.045, 0.012), sy=1.72, subsurf=1)
        for i in range(3):
            tube(name + '_lace', [[((-.024, -.052 - .022 * i, .101 - .006 * i), 1), ((0, -.054 - .022 * i, .108 - .006 * i), 1), ((.024, -.052 - .022 * i, .101 - .006 * i), 1)]], .0045, sole, f)
        return f

    # ---------- posing ----------
    @staticmethod
    def _pts(ob, pts, frame):
        for p, co in zip(ob.data.splines[0].points, pts):
            p.co = (*co, 1)
            p.keyframe_insert('co', frame=frame)

    @staticmethod
    def key(ob, frame, loc=None, rot=None, scale=None):
        if loc is not None:
            ob.location = loc
            ob.keyframe_insert('location', frame=frame)
        if rot is not None:
            ob.rotation_euler = [R(a) for a in rot]
            ob.keyframe_insert('rotation_euler', frame=frame)
        if scale is not None:
            ob.scale = scale
            ob.keyframe_insert('scale', frame=frame)

    def set_arm(self, k, elbow, hand, rot, frame):
        s = -1 if k == 'R' else 1
        sh = Vector((s * 0.085, 0.0, 0.372))
        el, ha = Vector(elbow), Vector(hand)
        h = self.hand[k]
        q = Euler([R(a) for a in rot])
        wrist = ha + q.to_matrix() @ Vector((0, 0, 0.045))
        self._pts(self.arm[k], [sh, Vector((s * .165, 0, .358)), sh.lerp(el, .62) + Vector((s * .022, 0, .0)), el, el.lerp(wrist, .55), wrist], frame)
        self.key(h, frame, ha, rot)

    def arms_rest(self, frame):
        for s, k in ((-1, 'R'), (1, 'L')):
            self.set_arm(k, (s * .235, .02, .19), (s * .245, -.03, -.03), (-8, s * -6, 0), frame)

    def stand(self, frame, spread=0.085):
        self.key(self.hips, frame, (0, 0, 0.66))
        for s, k in ((-1, 'R'), (1, 'L')):
            self._pts(self.leg[k], [(s * .075, 0, .66), (s * .082, -.005, .50), (s * spread, -.012, .34), (s * spread, 0, .18), (s * spread, .015, .085)], frame)
            self.key(self.foot[k], frame, (s * spread, 0, 0), (0, 0, s * 12))

    def sit(self, frame, seat=0.46):
        self.key(self.hips, frame, (0, 0, seat + 0.10))
        z = seat + 0.09
        for s, k in ((-1, 'R'), (1, 'L')):
            self._pts(self.leg[k], [(s * .075, 0, z), (s * .10, -.20, z + .015), (s * .125, -.41, z + .03), (s * .125, -.42, z - .22), (s * .125, -.38, .09)], frame)
            self.key(self.foot[k], frame, (s * .125, -.40, 0), (0, 0, s * 10))

    def look(self, frame, head=(0, 0, 0), eyes=(0, 0)):
        """head: pitch, roll, yaw in degrees; eyes: pitch, yaw."""
        self.key(self.neck, frame, rot=head)
        for k in 'RL':
            self.key(self.eye[k], frame, rot=(eyes[0], 0, eyes[1]))

    def face(self, frame, lid=0.72, low=0.9, brow_up=0.0, brow_tilt=0.0, mouth=(1, .05), line=None, interp=True):
        """lid: 1 wide open .. 0 shut; brow_tilt > 0 worried, < 0 angry; mouth: width, height."""
        for s, k in ((-1, 'R'), (1, 'L')):
            self.key(self.lid[k], frame, rot=(38 - 88 * lid, 0, 0))
            self.key(self.lowlid[k], frame, rot=(62 * low, 0, 0))
            b = self.brow[k]
            base = b.get('base')
            if base is None:
                b['base'] = b.location.z
                base = b['base']
            self.key(b, frame, (b.location.x, b.location.y, base + brow_up), (0, s * brow_tilt, 0))
        w, h = mouth
        vis = line is None
        self.key(self.mouth, frame, scale=(w, 1, h) if vis else (.01, .01, .01))
        for kind, o in self.smile.items():
            v = kind == line
            o.hide_render = not v
            o.keyframe_insert('hide_render', frame=frame)
