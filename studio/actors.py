"""Load Microsoft Rocketbox avatars (MIT licence) and restyle them.
Set ROCKETBOX to the clone of https://github.com/microsoft/Microsoft-Rocketbox"""
import bpy, re, os, glob, math, subprocess, tempfile, io, contextlib, random
from mathutils import Vector, Matrix, Quaternion, Euler
RB = os.environ.get('ROCKETBOX', '/home/user/microsoft/microsoft-rocketbox')


def _fbx(path):
    before = set(bpy.data.objects)
    with contextlib.redirect_stdout(io.StringIO()):
        bpy.ops.import_scene.fbx(filepath=path)
    return [o for o in bpy.data.objects if o not in before]


def _material(name, base, skin=False, alpha=False):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')

    def img(suffix, raw):
        p = next((q for q in (f'{base}_{suffix}.png', f'{base}_{suffix}.tga', f'{base}_{suffix}_a.tga') if os.path.exists(q)), '')
        if not p:
            return None
        t = N.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(p, check_existing=True)
        if raw:
            t.image.colorspace_settings.name = 'Non-Color'
        t.name = suffix
        return t
    c, n, s = img('color', False), img('normal', True), img('specular', True)
    L.new(c.outputs['Color'], b.inputs['Base Color'])
    if skin:                                     # the mouth interior sits in one corner of the head texture: lift it
        uv = N.new('ShaderNodeUVMap'); sp = N.new('ShaderNodeSeparateXYZ'); L.new(uv.outputs[0], sp.inputs[0])
        u, v = N.new('ShaderNodeMath'), N.new('ShaderNodeMath'); u.operation = v.operation = 'LESS_THAN'; L.new(sp.outputs[0], u.inputs[0]); L.new(sp.outputs[1], v.inputs[0]); u.inputs[1].default_value = .20; v.inputs[1].default_value = .42
        ma = N.new('ShaderNodeMath'); ma.operation = 'MULTIPLY_ADD'; k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L.new(u.outputs[0], k.inputs[0]); L.new(v.outputs[0], k.inputs[1]); L.new(k.outputs[0], ma.inputs[0]); ma.inputs[1].default_value = 1.6; ma.inputs[2].default_value = 1
        g = N.new('ShaderNodeVectorMath'); g.operation = 'SCALE'; L.new(c.outputs['Color'], g.inputs[0]); L.new(ma.outputs[0], g.inputs['Scale']); L.new(g.outputs[0], b.inputs['Base Color'])
    if alpha:
        lp = N.new('ShaderNodeLightPath'); inv = N.new('ShaderNodeMath'); inv.operation = 'MULTIPLY_ADD'; inv.inputs[1].default_value = -.85; inv.inputs[2].default_value = 1
        al = N.new('ShaderNodeMath'); al.operation = 'MULTIPLY'; L.new(lp.outputs['Is Shadow Ray'], inv.inputs[0]); L.new(inv.outputs[0], al.inputs[0]); L.new(c.outputs['Alpha'], al.inputs[1])
        L.new(al.outputs[0], b.inputs['Alpha'])                 # hair cards barely shade the scalp under them
        b.inputs['Roughness'].default_value = .5
    if n:
        nm = N.new('ShaderNodeNormalMap')
        nm.inputs['Strength'].default_value = 1.0
        L.new(n.outputs['Color'], nm.inputs['Color'])
        L.new(nm.outputs['Normal'], b.inputs['Normal'])
    if s:
        mr = N.new('ShaderNodeMapRange')
        mr.inputs['To Min'].default_value = .78 if skin else .92
        mr.inputs['To Max'].default_value = .30 if skin else .45
        L.new(s.outputs['Color'], mr.inputs['Value'])
        L.new(mr.outputs['Result'], b.inputs['Roughness'])
    if skin:
        def m2(op, x, y, z=None):
            q = N.new('ShaderNodeMath'); q.operation = op
            for i_, v_ in enumerate((x, y) if z is None else (x, y, z)):
                if isinstance(v_, (int, float)): q.inputs[i_].default_value = v_
                else: L.new(v_, q.inputs[i_])
            return q.outputs[0]
        uv2 = N.new('ShaderNodeUVMap'); xy = N.new('ShaderNodeSeparateXYZ'); L.new(uv2.outputs[0], xy.inputs[0])
        eye = m2('MULTIPLY', m2('MULTIPLY', m2('GREATER_THAN', xy.outputs[0], .20), m2('LESS_THAN', xy.outputs[0], .36)), m2('LESS_THAN', xy.outputs[1], .17)); face = m2('GREATER_THAN', xy.outputs[1], .30)
        L.new(m2('MULTIPLY', face, .22), b.inputs['Subsurface Weight'])
        b.inputs['Subsurface Radius'].default_value = (.0090, .0032, .0016); b.inputs['Subsurface Scale'].default_value = 1
        # pores and fine creases
        nz = N.new('ShaderNodeTexVoronoi'); nz.inputs['Scale'].default_value = 420; L.new(uv2.outputs[0], nz.inputs['Vector']); n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 160; n2.inputs['Detail'].default_value = 6; L.new(uv2.outputs[0], n2.inputs['Vector'])
        hgt = m2('MULTIPLY_ADD', nz.outputs['Distance'], .7, n2.outputs[0]); bp = N.new('ShaderNodeBump'); bp.inputs['Distance'].default_value = .0011; L.new(m2('MULTIPLY', face, .34), bp.inputs['Strength']); L.new(hgt, bp.inputs['Height'])
        if n: L.new(nm.outputs['Normal'], bp.inputs['Normal'])
        L.new(bp.outputs['Normal'], b.inputs['Normal'])
        # wet eyes, uneven skin shine
        ro = m2('MULTIPLY_ADD', m2('SUBTRACT', n2.outputs[0], .5), .30, mr.outputs['Result'] if s else .5); L.new(m2('ADD', m2('MULTIPLY', eye, .04), m2('MULTIPLY', m2('SUBTRACT', 1, eye), ro)), b.inputs['Roughness'])
        L.new(eye, b.inputs['Coat Weight']); b.inputs['Coat Roughness'].default_value = .01
    return m


class Actor:
    def __init__(self, name, avatar, group='Adults'):
        d = f'{RB}/Assets/Avatars/{group}/{avatar}'
        obs = _fbx(f'{d}/Export/{avatar}_facial.fbx')
        self.name = name
        self.arm = next(o for o in obs if o.type == 'ARMATURE')
        self.mesh = next(o for o in obs if o.type == 'MESH')
        self.arm.name, self.mesh.name = name + '_rig', name
        for md in self.mesh.modifiers:
            if md.type == 'ARMATURE': md.use_deform_preserve_volume = True      # no candy-wrapper wrists
        self.root = bpy.data.objects.new(name + '_root', None)
        bpy.context.scene.collection.objects.link(self.root)
        self.arm.parent = self.root
        self.mats = {}
        for i, m in enumerate(self.mesh.data.materials):
            kind = m.name.split('.')[0].split('_')[-1]
            base = f"{d}/Textures/{m.name.split('.')[0].replace('_A_', '_')}"
            self.mats[kind] = self.mesh.data.materials[i] = _material(f'{name}_{kind}', base, kind == 'head', kind == 'opacity')
        self.mesh.data.polygons.foreach_set('use_smooth', [True] * len(self.mesh.data.polygons))
        self.keys = self.mesh.data.shape_keys.key_blocks
        self.arm.animation_data_clear()
        if self.mesh.data.shape_keys.animation_data:
            self.mesh.data.shape_keys.animation_data_clear()
        for k in list(self.keys):
            k.value = 0
            if k.name != 'Basis' and not k.name.startswith(('AK_', 'AA_')): self.mesh.shape_key_remove(k)
        self.keys = self.mesh.data.shape_keys.key_blocks

    # ---------- styling ----------
    def attach(self, ob, bone='Bip01 Head'):
        """Pin a world-placed object to a bone in its current pose."""
        bpy.context.view_layer.update()
        mw = ob.matrix_world.copy()
        pb = self.arm.pose.bones[bone]
        ob.parent, ob.parent_type, ob.parent_bone = self.arm, 'BONE', bone
        bpy.context.view_layer.update()
        base = self.arm.matrix_world @ pb.matrix @ Matrix.Translation((0, pb.length, 0))
        ob.matrix_parent_inverse = base.inverted()
        ob.matrix_basis = mw

    def swap_head(self, other, texture_base=None):
        """Wear another avatar's head (all Rocketbox adults share this rig). Consumes `other`."""
        import bmesh
        for a, keep in ((self, False), (other, True)):
            i = [j for j, m in enumerate(a.mesh.data.materials) if m == a.mats['head']][0]
            bm = bmesh.new(); bm.from_mesh(a.mesh.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index == i) != keep], context='FACES')
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS')
            bm.to_mesh(a.mesh.data); bm.free()
        h = self.head_mesh = other.mesh
        if texture_base:
            m = _material(self.name + '_skin', texture_base, True)
            for j in range(len(h.data.materials)): h.data.materials[j] = m
            self.mats['head'] = m
        else: self.mats['head'] = other.mats['head']
        if other.mats.get('opacity') in list(h.data.materials): self.mats['opacity'] = other.mats['opacity']
        mw = h.matrix_world.copy()
        h.parent = self.arm; h.matrix_world = mw
        for md in h.modifiers:
            if md.type == 'ARMATURE': md.object = self.arm; md.use_deform_preserve_volume = True
        sub = h.modifiers.new('sub', 'SUBSURF'); sub.levels = sub.render_levels = 1
        self.keys = h.data.shape_keys.key_blocks
        for o in (other.arm, other.root): bpy.data.objects.remove(o, do_unlink=True)

    def round_skull(self, height=.112, power=2.25):
        """Hair-shaped craniums look pointed once shaved: pull them onto a smooth superellipsoid."""
        h = self.head_mesh; me = h.data; mw = h.matrix_world; inv = mw.inverted()
        eye = self.arm.matrix_world @ self.arm.pose.bones['Bip01 REye'].head
        P = [mw @ v.co for v in me.vertices]
        ring = [p for p in P if abs(p.z - eye.z - .040) < .012]
        a = max(abs(p.x) for p in ring); y0, y1 = min(p.y for p in ring), max(p.y for p in ring)
        cy, b, z0 = (y0 + y1) / 2, (y1 - y0) / 2, eye.z + .030
        c = eye.z + height - z0
        delta = {}
        for i, p in enumerate(P):
            t = max(0, min(1, (p.z - eye.z - .034) / .034))
            if not t: continue
            t = t * t * (3 - 2 * t)
            d = Vector((p.x, p.y - cy, p.z - z0))
            k = (abs(d.x / a) ** power + abs(d.y / b) ** power + abs(d.z / c) ** power) ** (-1 / power)
            delta[i] = inv.to_3x3() @ (d * (k - 1) * t)
        for kb in me.shape_keys.key_blocks:
            for i, dv in delta.items(): kb.data[i].co += dv
        for i, dv in delta.items(): me.vertices[i].co += dv

    def outfit(self, cloth, emblem, skin_gain=(1, 1, 1), lum_max=.12, gain=9.0):
        """Hoodie dye + moon badge on the chest + hand tint, all in rest-pose space."""
        me = self.mesh.data
        at = me.attributes.new('rest', 'FLOAT_VECTOR', 'POINT')
        mw = self.mesh.matrix_world
        for v, d in zip(me.vertices, at.data): d.vector = mw @ v.co
        nt = self.mats['body'].node_tree; N, L = nt.nodes, nt.links
        b = next(n for n in N if n.type == 'BSDF_PRINCIPLED'); tex = N['color'].outputs['Color']

        def mth(op, a, c=0.0):
            n = N.new('ShaderNodeMath'); n.operation = op
            for i, v in enumerate((a, c)):
                if isinstance(v, (int, float)): n.inputs[i].default_value = v
                else: L.new(v, n.inputs[i])
            return n.outputs[0]

        def mix(f, a, c):
            n = N.new('ShaderNodeMixRGB'); L.new(f, n.inputs[0]); L.new(a, n.inputs[1])
            if isinstance(c, tuple): n.inputs[2].default_value = (*c, 1)
            else: L.new(c, n.inputs[2])
            return n.outputs[0]

        def tint(col, scale):
            n = N.new('ShaderNodeVectorMath'); n.operation = 'SCALE'; n.inputs[0].default_value = col
            if scale is not None: L.new(scale, n.inputs['Scale'])
            return n.outputs[0]
        at = N.new('ShaderNodeAttribute'); at.attribute_name = 'rest'
        sp = N.new('ShaderNodeSeparateXYZ'); L.new(at.outputs['Vector'], sp.inputs[0])
        x, y, z = sp.outputs
        bw = N.new('ShaderNodeRGBToBW'); L.new(tex, bw.inputs[0]); lum = bw.outputs[0]
        dark = mth('LESS_THAN', lum, lum_max); ax = mth('ABSOLUTE', x)
        zone = mth('MULTIPLY', mth('GREATER_THAN', z, .890), mth('LESS_THAN', ax, .50))
        arm = mth('GREATER_THAN', ax, .30)
        sk = N.new('ShaderNodeVectorMath'); sk.operation = 'MULTIPLY'; L.new(tex, sk.inputs[0]); sk.inputs[1].default_value = skin_gain
        c = mix(mth('MULTIPLY', arm, mth('SUBTRACT', 1.0, dark)), tex, sk.outputs[0])
        c = mix(mth('MULTIPLY', zone, dark), c, tint(cloth, mth('MULTIPLY', lum, gain)))
        # crescent = inside disc 1, outside disc 2
        cx, cz, rad = .078, 1.345, .034

        def disc(ox, oz, r_):
            dx, dz = mth('SUBTRACT', x, ox), mth('SUBTRACT', z, oz)
            return mth('LESS_THAN', mth('ADD', mth('MULTIPLY', dx, dx), mth('MULTIPLY', dz, dz)), r_ * r_)
        moon = mth('MULTIPLY', disc(cx, cz, rad), mth('SUBTRACT', 1.0, disc(cx + .016, cz + .008, rad * .82)))
        c = mix(mth('MULTIPLY', moon, mth('LESS_THAN', y, -.02)), c, emblem)
        L.new(c, b.inputs['Base Color'])

    # ---------- performance ----------
    def play(self, clip, start=1, offset=0, length=60, step=2, folder='static', adjust=None, speed=1.0, loop=False):
        """Bake a Rocketbox mocap clip onto this avatar, matching bone orientations
        because clips and avatars do not share a rest pose."""
        rel = f'Assets/Animations/all_animations_max_motextr_{folder}/{clip}.max.fbx'
        cache = os.path.join(tempfile.gettempdir(), 'rocketbox_anim'); os.makedirs(cache, exist_ok=True)
        fp = f'{cache}/{clip}.fbx'
        if not os.path.exists(fp):
            data = subprocess.run(['git', '-C', RB, 'show', f'HEAD:{rel}'], capture_output=True, check=True).stdout
            open(fp, 'wb').write(data)
        obs = _fbx(fp)
        src = next(o for o in obs if o.type == 'ARMATURE')
        sc, vl = bpy.context.scene, bpy.context.view_layer
        here = sc.frame_current
        bones = [b for b in self.arm.data.bones if b.name in src.pose.bones]   # parents come first
        rest = {b.name: (b.parent.matrix_local.inverted() @ b.matrix_local if b.parent else b.matrix_local.copy()) for b in self.arm.data.bones}
        self.arm.rotation_mode = 'QUATERNION'
        for pb in self.arm.pose.bones: pb.rotation_mode = 'QUATERNION'
        prev = {}
        adjust = adjust or {}
        kids = {b.name: ([b.parent.name] if b.parent else []) for b in self.arm.data.bones}

        def turn(name, fr):
            """Extra (pitch, yaw, roll) degrees in character space, inherited by child bones."""
            q = turn(kids[name][0], fr) if kids[name] else Quaternion()
            a = adjust.get(name.replace('Bip01 ', ''))
            if a:
                a = a(fr) if callable(a) else a
                q = q @ Euler([math.radians(v) for v in (a[0], a[2], a[1])]).to_quaternion()
            return q
        f0 = src.animation_data.action.frame_range[0] + offset; span = int(src.animation_data.action.frame_range[1] - src.animation_data.action.frame_range[0])
        if loop: sc.frame_set(int(f0 - offset)); stride = src.matrix_world @ src.pose.bones['Bip01 Pelvis'].head; sc.frame_set(int(f0 - offset + span)); stride = (src.matrix_world @ src.pose.bones['Bip01 Pelvis'].head) - stride; stride.z = 0
        for i in range(0, length + 1, step):
            u = offset + i * speed; laps = int(u // span) if loop else 0; at = f0 - offset + (u % span if loop else u)
            sc.frame_set(math.floor(at), subframe=at - math.floor(at)); vl.update()
            fr = start + i
            loc, rot, _ = src.matrix_world.decompose()
            if laps: loc = loc + stride * laps
            self.arm.location, self.arm.rotation_quaternion = loc, rot
            self.arm.keyframe_insert('location', frame=fr); self.arm.keyframe_insert('rotation_quaternion', frame=fr)
            M = {}
            for b in self.arm.data.bones:
                P = M[b.parent.name] if b.parent else Matrix()
                base = P @ rest[b.name]
                if b.name not in src.pose.bones:
                    M[b.name] = base
                    continue
                sm = src.pose.bones[b.name].matrix
                sq = sm.to_quaternion()
                if adjust: sq = rot.inverted() @ turn(b.name, fr) @ rot @ sq
                q = (base.to_quaternion().inverted() @ sq).normalized()
                if b.name in prev and q.dot(prev[b.name]) < 0: q.negate()
                prev[b.name] = q
                basis = q.to_matrix().to_4x4()
                pb = self.arm.pose.bones[b.name]
                if not b.parent:
                    basis = Matrix.Translation(base.inverted() @ sm.translation) @ basis
                    pb.location = basis.translation
                    pb.keyframe_insert('location', frame=fr)
                pb.rotation_quaternion = q
                pb.keyframe_insert('rotation_quaternion', frame=fr)
                M[b.name] = base @ basis
        for o in obs: bpy.data.objects.remove(o, do_unlink=True)
        sc.frame_set(here)

    # ---------- hands ----------
    def _axes(self, side):
        """Rest-pose finger direction and palm normal of a hand, armature space."""
        B = self.arm.data.bones; p = f'Bip01 {side} '
        h, m, i, l = (B[p + n].matrix_local.translation for n in ('Hand', 'Finger2', 'Finger1', 'Finger4'))
        f = (m - h).normalized(); k = i - l; k = (k - f * k.dot(f)).normalized(); n = f.cross(k)
        w = self.arm.matrix_world.to_3x3()
        if (w @ n).z > 0: n.negate()
        return f, n

    @staticmethod
    def _basis(f, n):
        f = Vector(f).normalized(); n = Vector(n); n = (n - f * n.dot(f)).normalized()
        return Matrix((f, n, f.cross(n))).transposed()

    def reach(self, side, target, frames, elbow=(0, 0, -1)):
        """Anatomical arm IK over baked keys: the elbow is a pure hinge, forearm rotation is shared with the wrist, and the
        elbow swings to wherever wrist bend and twist stay comfortable.
        target(frame) -> (wrist, finger_dir, palm_normal, weight) in world space."""
        sc = bpy.context.scene; here = sc.frame_current; pb = self.arm.pose.bones; B = self.arm.data.bones
        names = [f'Bip01 {side} ' + n for n in ('UpperArm', 'Forearm', 'Hand')]
        rest = [B[n].matrix_local for n in names]; rq = [(B[n].parent.matrix_local.inverted() @ B[n].matrix_local).to_quaternion() for n in names]
        R0 = self._basis(*self._axes(side)); X, HZ = Vector((1, 0, 0)), Vector((0, 0, -1)); sgn = -1 if side == 'R' else 1
        prev = {}; out = []; short = {}; last = None; worst = [0, 0, 0]; th0 = rq[1].angle if (rq[1] @ X).y < 0 else -rq[1].angle; miss = 0

        def twist(q):                                   # signed rotation of q about X, degrees, and the leftover bend
            t = Quaternion((q.w, q.x, 0, 0)); t = t.normalized() if t.magnitude > 1e-6 else Quaternion()
            an = math.degrees(2 * math.atan2(t.x, t.w)); an = (an + 180) % 360 - 180
            return an, math.degrees((q @ t.inverted()).angle) % 360
        for fr in frames:
            t = target(fr)
            if t is None or t[3] <= 0: continue
            sc.frame_set(int(fr)); bpy.context.view_layer.update()
            inv = self.arm.matrix_world.inverted(); r3 = inv.to_3x3().normalized()
            S, E, W = (pb[n].matrix.translation.copy() for n in names); par = pb[names[0]].parent.matrix.to_quaternion(); clip = [pb[n].rotation_quaternion.copy() for n in names]
            w = t[3]; T = inv @ Vector(t[0]); a, b = (E - S).length, (W - E).length; u = T - S
            short[fr] = (u.length - (a + b) * .995) * self.arm.matrix_world.to_scale().x if w > .99 else 0
            d = max(abs(a - b) * 1.02, min(u.length, (a + b) * .995)); u.normalize(); T = S + u * d
            ca = (a * a + d * d - b * b) / (2 * a * d); sa = math.sqrt(max(0, 1 - ca * ca))
            pole = r3 @ Vector(elbow); pole = (pole - u * pole.dot(u)).normalized(); sidev = u.cross(pole)
            qh = (r3 @ self._basis(t[1], t[2]) @ R0.transposed()).to_quaternion() @ rest[2].to_quaternion()

            def solve(psi):
                c, s_ = math.cos(math.radians(psi)), math.sin(math.radians(psi)); E2 = S + u * ca * a + (pole * c + sidev * s_) * sa * a
                x = (E2 - S).normalized(); f = (T - E2).normalized(); cth = max(-1, min(1, x.dot(f))); th = math.acos(cth)
                y = (x * cth - f) / max(1e-5, math.sin(th)); y = (y - x * y.dot(x)).normalized(); z = x.cross(y)
                uq = Matrix((x, y, z)).transposed().to_quaternion()
                bu = (par @ rq[0]).inverted() @ uq; bf = Quaternion(HZ, th - th0); fq = uq @ rq[1] @ bf; bh = (fq @ rq[2]).inverted() @ qh
                tw, bend = twist(bh); bend = min(bend, 360 - bend); ut, _ = twist(bu)
                cost = (tw / 70) ** 2 + max(0, abs(tw) - 85) ** 2 / 200 + (bend / 45) ** 2 + max(0, bend - 65) ** 2 / 200 + (ut / 110) ** 2 * .5 + (psi / 70) ** 2 * .6
                if getattr(self, 'human', False):               # a wrist bends far forward and back, but only a little sideways
                    hb = r3 @ self._basis(t[1], t[2]); dv = math.degrees(math.asin(max(-1, min(1, f.dot(hb.col[2]))))); fl = math.degrees(math.atan2(-f.dot(hb.col[1]), f.dot(hb.col[0]))); cost += max(0, abs(dv) - 12) ** 2 / 40 + max(0, abs(fl) - 45) ** 2 / 90
                if last is not None: cost += ((psi - last) / 14) ** 2
                return cost, bu, bf, bh, tw, bend
            c0 = 0 if last is None else last; best = min(range(-150, 151, 15), key=lambda p: solve(p)[0]) if last is None else min((c0 + k * 4 for k in range(-6, 7)), key=lambda p: solve(p)[0])
            for st in (5, 2, .7, .25): best = min((best + k * st for k in (-2, -1, 0, 1, 2)), key=lambda p: solve(p)[0])
            if getattr(self, 'human', False):                   # last resort: give way in the hand rather than break the wrist
                c, s_ = math.cos(math.radians(best)), math.sin(math.radians(best)); E2 = S + u * ca * a + (pole * c + sidev * s_) * sa * a; fa = (T - E2).normalized(); hb = r3 @ self._basis(t[1], t[2])
                dv = math.degrees(math.asin(max(-1, min(1, fa.dot(hb.col[2]))))); ex = math.copysign(max(0, abs(dv) - 20), dv); hb = Matrix.Rotation(math.radians(-ex), 3, hb.col[1]) @ hb if ex else hb
                fl = math.degrees(math.atan2(-fa.dot(hb.col[1]), fa.dot(hb.col[0]))); ey = math.copysign(max(0, abs(fl) - 58), fl); hb = Matrix.Rotation(math.radians(-ey), 3, hb.col[2]) @ hb if ey else hb
                if ex or ey: qh = (hb @ R0.transposed()).to_quaternion() @ rest[2].to_quaternion(); gave = max(getattr(self, '_gave', (0, 0)), (abs(ex) + abs(ey), int(fr))) if w > .8 else getattr(self, '_gave', (0, 0)); self._gave = gave
            last = best; _, bu, bf, bh, tw, bend = solve(best); worst = [max(worst[0], abs(tw)), max(worst[1], bend)] + [fr if w > .8 and bend >= worst[1] else worst[2]]
            fk = S + (par @ rq[0] @ bu) @ X * a; fk = fk + (par @ rq[0] @ bu @ rq[1] @ bf) @ X * b; miss = max(miss, (fk - T).length * self.arm.matrix_world.to_scale().x)
            k = Quaternion(X, math.radians(tw * .55)); bf2 = bf @ k; bh2 = rq[2].inverted() @ k.inverted() @ rq[2] @ bh
            res = []
            for n, q, c in zip(names, (bu, bf2, bh2), clip):
                q = q.normalized()
                if c.dot(q) < 0: q.negate()
                q = c.slerp(q, w)
                if n in prev and prev[n].dot(q) < 0: q.negate()
                prev[n] = q; res.append((n, q))
            out.append((fr, res))
        bad = {f: round(v, 3) for f, v in short.items() if v > .008}
        if bad: print(f'REACH {self.name} {side}: {len(bad)}/{len(short)} frames too far, worst', max(bad.values()), 'm at frame', max(bad, key=bad.get), flush=True)
        if miss > .002: print(f'MISS {self.name} {side}: {miss:.3f} m', flush=True)
        if worst[0] > 100 or worst[1] > 70: print(f'WRIST {self.name} {side}: twist {worst[0]:.0f} deg, bend {worst[1]:.0f} deg at frame {worst[2]}', flush=True)
        for fr, res in out:
            for n, q in res: pb[n].rotation_quaternion = q; pb[n].keyframe_insert('rotation_quaternion', frame=fr)
        sc.frame_set(here)

    def grip(self, side, curl, frame=None):
        """Finger pose, degrees. curl = one number, or {finger: number | (base, middle, tip)}, 0 = thumb.
        A thumb triple is (opposition, base flex, tip flex): opposition swings it to the palm side."""
        f0, n = self._axes(side); B = self.arm.data.bones; p = f'Bip01 {side} Finger'
        k = B[p + '1'].matrix_local.translation - B[p + '4'].matrix_local.translation; k = (k - f0 * k.dot(f0)).normalized()
        for i in range(5):
            c = curl.get(i, 0) if isinstance(curl, dict) else curl * (.45 if i == 0 else 1)
            c = c if isinstance(c, tuple) else ((0, c, c) if i == 0 else (c, c, c))
            d = (B[f'{p}{i}1'].matrix_local.translation - B[f'{p}{i}'].matrix_local.translation).normalized(); flex = d.cross(n).normalized()
            for j, tail in enumerate(('', '1', '2')):
                name = f'{p}{i}{tail}'
                if name not in B: continue
                pb = self.arm.pose.bones[name]; pb.rotation_mode = 'QUATERNION'; r3 = B[name].matrix_local.to_3x3().inverted()
                if i == 0: q = Quaternion(k.cross(n), math.radians(c[0])) @ Quaternion(flex, math.radians(c[1] * .5)) if j == 0 else Quaternion(flex, math.radians(c[j]))
                else: q = Quaternion(flex, math.radians(c[j]))
                pb.rotation_quaternion = q = Quaternion(r3 @ q.axis, q.angle)
                if frame is None:
                    for fc in self._curves():
                        if fc.data_path == f'pose.bones["{name}"].rotation_quaternion':
                            for kp in fc.keyframe_points: kp.co.y = kp.handle_left.y = kp.handle_right.y = q[fc.array_index]
                pb.keyframe_insert('rotation_quaternion', frame=frame if frame is not None else bpy.context.scene.frame_current)

    def _curves(self):
        ac = self.arm.animation_data.action
        if hasattr(ac, 'fcurves'): return list(ac.fcurves)
        return [fc for l in ac.layers for st in l.strips for bag in st.channelbags for fc in bag.fcurves]

    def face(self, frame, **vals):
        """Key ARKit blendshapes by short name, e.g. JawOpen=.6, EyeWide=1 (both sides)."""
        for k in self.keys:
            if not k.name.startswith('AK_') or 'EyeBlink' in k.name: continue
            short = k.name.split('_', 2)[2]
            v = vals.get(short, vals.get(short.replace('Left', '').replace('Right', ''), 0))
            if v or (k.id_data.animation_data and k.name in getattr(self, '_used', ())):
                self.__dict__.setdefault('_used', set())
                if k.name not in self._used:
                    self._used.add(k.name)
                    k.slider_max = 5
                    k.value = 0; k.keyframe_insert('value', frame=min(frame, 1))
                k.value = v; k.keyframe_insert('value', frame=frame)

    def blink(self, *frames):
        for k in self.keys:
            if 'EyeBlink' in k.name:
                for f in frames:
                    for d, v in ((-2, 0), (0, 1), (1, 1), (4, 0)):
                        k.value = v; k.keyframe_insert('value', frame=f + d)

    RULES = [('sh', 'CH'), ('ch', 'CH'), ('th', 'TH'), ('ph', 'FF'), ('ee', 'I'), ('ea', 'I'), ('oo', 'U'), ('ou', 'O'), ('ck', 'KK'), ('wh', 'U'), ('gh', None), ('ll', 'nn'), ('rr', 'RR'), ('tt', 'DD'), ('ss', 'SS'), ('ar', 'aa'),
             ('a', 'aa'), ('e', 'E'), ('i', 'I'), ('o', 'O'), ('u', 'U'), ('y', 'I'), ('b', 'PP'), ('p', 'PP'), ('m', 'PP'), ('f', 'FF'), ('v', 'FF'), ('t', 'DD'), ('d', 'DD'), ('l', 'nn'), ('n', 'nn'),
             ('k', 'KK'), ('c', 'KK'), ('g', 'KK'), ('q', 'KK'), ('x', 'KK'), ('s', 'SS'), ('z', 'SS'), ('j', 'CH'), ('r', 'RR'), ('w', 'U'), ('h', None)]

    def say(self, words, fps, strength=1.0):
        """Lip sync: words = [(text, start_s, end_s)] on the scene clock."""
        keys = {k.name.split('_')[-1]: k for k in self.keys if k.name.startswith('AA_VI')}
        ev = []
        for w, a, b in words:
            t = re.sub('[^a-z]', '', w.lower())
            if len(t) > 3 and t.endswith('e'): t = t[:-1]
            vs = []
            while t:
                for g, v in self.RULES:
                    if t.startswith(g):
                        if v and (not vs or vs[-1] != v): vs.append(v)
                        t = t[len(g):]; break
                else: t = t[1:]
            wt = [1.7 if v in ('aa', 'E', 'I', 'O', 'U') else 1 for v in vs]
            tot, at = sum(wt) or 1, a
            for v, q in zip(vs, wt):
                d = (b - a) * q / tot
                ev.append((v, at, at + d)); at += d
        for v, a, b in ev:
            k = keys[v]; k.slider_max = 5
            pad = min(.07, (b - a) * .7)
            amp = strength * (1.25 if v in ('aa', 'O', 'E') else 1.0)
            for t, x in ((a - pad, 0), ((a + b) / 2, amp), (b + pad, 0)):
                k.value = x; k.keyframe_insert('value', frame=t * fps)
