"""Classroom set. Students face -Y (the board). Milo sits at (0,0), Jake right behind him."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE, os.path.join(HERE, '..')]
from sets import *
import props
ROW = 1.60; COL = 1.45; WL, WR, FRONT, BACK = -3.6, 3.6, -4.2, 5.4


def pic_mat(name, path, rough=.8, double=False):
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, (1, 1, 1), rough); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(path, check_existing=True); out = t.outputs[0]
    if double:                                   # blank back side
        g = nt.nodes.new('ShaderNodeNewGeometry'); mx = nt.nodes.new('ShaderNodeMixRGB'); mx.inputs[2].default_value = (.80, .79, .75, 1)
        nt.links.new(g.outputs['Backfacing'], mx.inputs[0]); nt.links.new(out, mx.inputs[1]); out = mx.outputs[0]
    nt.links.new(out, b.inputs['Base Color']); return m


def uvgrid(name, pts, uvs, nx, material, parent=None):
    """Grid of points row by row with its UVs."""
    ny = len(pts) // nx; f = [(j * nx + i, j * nx + i + 1, (j + 1) * nx + i + 1, (j + 1) * nx + i) for j in range(ny - 1) for i in range(nx - 1)]
    ob = mesh(name, pts, f, material, parent); uv = ob.data.uv_layers.new(name='uv')
    for l in ob.data.loops: uv.data[l.index].uv = uvs[l.vertex_index]
    return ob


def picture_plane(name, path, w, h, loc, rot, rough=.8):
    o = uvgrid(name, [(-w / 2, -h / 2, 0), (w / 2, -h / 2, 0), (-w / 2, h / 2, 0), (w / 2, h / 2, 0)], [(0, 0), (1, 0), (0, 1), (1, 1)], 2, pic_mat(name, path, rough)); o.location = loc; o.rotation_euler = [R(v) for v in rot]; return o


PW, PH = .21, .297


class Sheet:
    """An A4 page made of two halves (.L, .R) that meet along a jagged tear. Local x right, y up, +z printed side."""
    def __init__(self, name, path, bend=.012, seed=3, crumple=.0):
        rnd = random.Random(seed); m = pic_mat('sheet_' + os.path.basename(path), path, .75, True); ny, nx = 61, 13
        tear, x = [], 0.0
        for j in range(ny): x = max(-.012, min(.012, x + rnd.uniform(-.0042, .0042))); tear.append(x)
        self.half = {}
        for s in ('L', 'R'):
            P, U = [], []
            for j in range(ny):
                y = PH * (j / (ny - 1) - .5); a, b = (-PW / 2, tear[j]) if s == 'L' else (tear[j], PW / 2)
                for i in range(nx):
                    q = a + (b - a) * i / (nx - 1); z = bend * (math.cos(q / PW * math.pi) - 1) + crumple * math.sin(q * 60 + y * 23) * math.sin(y * 31 - q * 17)
                    P.append((q, y, z)); U.append((q / PW + .5, y / PH + .5))
            self.half[s] = uvgrid(f'{name}_{s}', P, U, nx, m); self.half[s].rotation_mode = 'QUATERNION'
        self.L, self.R = self.half['L'], self.half['R']

    def key(self, frame, M, half=None):
        """Place the page (or one half) with a world matrix at a frame."""
        for s in (half or 'LR'):
            o = self.half[s]; l, q, _ = M.decompose()
            if frame != getattr(o, '_f', None) and o.animation_data and q.dot(o.rotation_quaternion) < 0: q.negate()
            o.location, o.rotation_quaternion = l, q; o.keyframe_insert('location', frame=frame); o.keyframe_insert('rotation_quaternion', frame=frame)


def page(pos, up, normal):
    """World matrix of a page from its centre, page-up direction and printed-side normal."""
    n = Vector(normal).normalized(); u = Vector(up); u = (u - n * u.dot(n)).normalized(); r_ = u.cross(n)
    m = Matrix((r_, u, n)).transposed().to_4x4(); m.translation = Vector(pos); return m


def desk(x, y):
    top = planks('desktop', (.42, .24, .105), 2.2, .34); st = mat('dsteel', (.10, .11, .13), .35, .8); e = empty('desk', (x, y, 0))
    box('top', (.76, .50, .030), top, (0, -.50, .745), e, .010); box('edge', (.70, .44, .05), st, (0, -.50, .705), e, .008)
    for sx in (-.33, .33):
        for sy in (-.70, -.30): tube('leg', [[((sx, sy, .70), 1), ((sx * 1.04, sy, .35), 1), ((sx * 1.06, sy, .01), 1)]], .014, st, e)
        tube('bar', [[((sx, -.70, .16), 1), ((sx, -.5, .16), 1), ((sx, -.30, .16), 1)]], .010, st, e)
    c = mat('chair', (.05, .16, .34), .42, coat=.15)
    box('seat', (.42, .42, .025), c, (0, .02, .452), e, .012); box('backr', (.40, .022, .26), c, (0, .275, .80), e, .011, (R(-8), 0, 0))
    for sx in (-.185, .185):
        tube('cl', [[((sx, .22, .01), 1), ((sx, .22, .45), 1), ((sx, .29, .90), 1)]], .011, st, e); tube('cf', [[((sx, -.17, .01), 1), ((sx, -.16, .2), 1), ((sx, -.15, .44), 1)]], .011, st, e)
    return e


def books(x, y, z, n, seed, parent=None):
    rnd = random.Random(seed); cols = [(.45, .06, .05), (.05, .15, .35), (.60, .38, .07), (.06, .26, .14), (.55, .52, .44), (.25, .09, .28)]
    for i in range(n):
        w = rnd.uniform(.022, .048); h = rnd.uniform(.19, .27); k = rnd.randrange(6)
        box('bk', (w, .17, h), mat(f'bk{k}', cols[k], .6), (x + w / 2, y, z + h / 2), parent, .003, (0, R(rnd.choice([0, 0, 0, 4])), 0)); x += w + .002


def room(empty_desks=(), seats=((-1, 0), (0, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (-1, 2), (0, 2), (1, 2)), detail=True):
    wall = plaster('cwall', (.60, .57, .47)); low = plaster('clow', (.085, .20, .23), .45); tr = mat('trim', (.62, .59, .54), .5); D = BACK - FRONT; my = (BACK + FRONT) / 2
    box('floor', (7.4, D, .04), planks('cfloor', (.30, .20, .115), 6, .28), (0, my, -.02), bevel=0); box('ceil', (7.4, D, .1), mat('cceil', (.74, .73, .70), .95), (0, my, 3.05), bevel=0)
    for i in range(13): box('tg', (7.2, .022, .012), mat('tgrid', (.60, .60, .58), .6), (0, FRONT + .12 + i * .78, 2.995), bevel=0)
    for i in range(10): box('tg', (.022, D, .012), mat('tgrid', (.60, .60, .58), .6), (-3.5 + i * .78, my, 2.993), bevel=0)
    for y, s in ((FRONT, 1), (BACK, -1)): box('wy', (7.4, .1, 3.1), wall, (0, y - .05 * s, 1.5), bevel=0); box('wl', (7.2, .02, 1.0), low, (0, y + .01 * s, .5), bevel=0); box('rail', (7.2, .05, .05), tr, (0, y + .02 * s, 1.02), bevel=.01)
    box('wr', (.1, D, 3.1), wall, (WR + .05, my, 1.5), bevel=0); box('wrl', (.02, D, 1.0), low, (WR - .01, my, .5), bevel=0); box('rail', (.05, D, .05), tr, (WR - .02, my, 1.02), bevel=.01)
    # window wall: piers between four tall windows
    box('sill', (.1, D, .95), low, (WL - .05, my, .475), bevel=0); box('lint', (.1, D, .45), wall, (WL - .05, my, 2.85), bevel=0)
    ys = [FRONT + 1.2 + i * 2.4 for i in range(4)]; edges = [FRONT] + [v for y in ys for v in (y - .85, y + .85)] + [BACK]
    for a, b in zip(edges[::2], edges[1::2]): box('pier', (.1, b - a, 1.7), wall, (WL - .05, (a + b) / 2, 1.8), bevel=0)
    for y in ys:
        box('ledge', (.24, 1.86, .04), tr, (WL + .05, y, .96), bevel=.01)
        for dy in (-.85, 0, .85): box('wf', (.07, .055, 1.7), tr, (WL - .03, y + dy, 1.80), bevel=.008)
        for z in (.98, 1.95, 2.63): box('wf', (.07, 1.7, .055), tr, (WL - .03, y, z), bevel=.008)
        light('AREA', (WL + .06, y, 1.8), 58, (1, .90, .76), 1.5, (0, y, 1.0)).visible_camera = False
    s = light('SUN', (0, 0, 5), 11, (1, .78, .52), .02); s.rotation_euler = (Vector((1, .32, -.72))).to_track_quat('-Z', 'Y').to_euler()
    for y in (-2.4, .6, 3.4):
        for x in (-1.5, 1.5): box('neon', (.28, 1.25, .05), mat('neon', (1, .96, .88), .8, emit=3.2), (x, y, 2.98), bevel=.01)
    for y in (-1.6, 2.6): light('AREA', (0, y, 2.9), 34, (.93, .95, 1), 2.6, (0, y, 0)).visible_camera = False
    # board wall
    picture_plane('board', props.board(), 3.2, 1.2, (0, FRONT + .045, 1.80), (90, 0, 180), .85)
    wood = mat('bwood', (.28, .13, .055), .45, coat=.2)
    for dx, dz, a, b in ((0, .63, 3.36, .08), (0, -.63, 3.36, .08), (-1.64, 0, .08, 1.3), (1.64, 0, .08, 1.3)): box('bf', (a, .06, b), wood, (dx, FRONT + (.036 if dx else .04), 1.80 + dz), bevel=.01)
    box('tray', (3.0, .11, .025), wood, (0, FRONT + .10, 1.13), bevel=.006)
    for i, x in enumerate((-.6, -.5, .7)): tube('chalk', [[((x, FRONT + .11, 1.150), 1), ((x + .03, FRONT + .11, 1.150), 1), ((x + .07, FRONT + .11, 1.150), 1)]], .006, mat(f'chalk{i%2}', ((.9, .9, .86), (.9, .7, .25))[i % 2], .9))
    lathe('clock', [(.01, 0), (.17, 0), (.18, .02), (.165, .035), (.16, .02), (.01, .02)], mat('clk', (.85, .84, .80), .5), None, (2.35, FRONT + .01, 2.42), 48, subsurf=0).rotation_euler = (R(-90), 0, 0)
    for a, l in ((60, .09), (-30, .13)): box('hand', (.012, .008, l), mat('ink', (.02, .02, .025), .5), (2.35 + math.sin(R(a)) * l / 2, FRONT + .045, 2.42 + math.cos(R(a)) * l / 2), bevel=0, rot=(0, R(a), 0))
    # door at the front of the right wall
    door((WR - .04, -2.7, 0), -90, (.36, .17, .07))
    for i, (x, y, rz) in enumerate(((WR - .02, .2, -90), (WR - .02, 1.5, -90), (-2.6, FRONT + .02, 180), (WR - .02, 3.0, -90))): picture_plane(f'poster{i}', props.poster(i), .66, .92, (x, y, 1.78), (90, 0, rz))
    for i, x in enumerate((-2.2, -.9, .4, 1.7)): picture_plane(f'pback{i}', props.poster((i + 1) % 4), .60, .84, (x, BACK - .02, 2.12), (90, 0, 0))
    # back shelf
    for z in (.03, .50, .97): box('sh', (5.6, .34, .035), wood, (-.4, BACK - .19, z), bevel=.006)
    for i in range(7): box('sv', (.035, .34, .97), wood, (-3.18 + i * .925, BACK - .19, .5), bevel=.006)
    if detail:
        for i in range(6):
            for z in (.05, .52): books(-3.12 + i * .925, BACK - .20, z, 12 + (i * 5 + int(z * 9)) % 9, i * 7 + int(z * 10))
        ball('globe', .17, mat('globe', (.04, .20, .42), .35, coat=.5), None, (1.4, BACK - .2, 1.24)); lathe('gst', [(.01, 0), (.10, 0), (.10, .02), (.015, .04), (.012, .10)], wood, None, (1.4, BACK - .2, .99))
        model('DiffuseTransmissionPlant', (-3.05, FRONT + .55, 0), 40, 1.05, ('firefly',)); model('DiffuseTransmissionPlant', (3.0, BACK - .9, 0), 200, 1.2, ('firefly',))
    # teacher's desk, left of the board
    box('tt', (1.5, .7, .04), wood, (-1.75, -3.0, .77), bevel=.01); box('tb', (1.4, .6, .7), wood, (-1.75, -3.0, .37), bevel=.01); books(-2.4, -3.05, .79, 6, 3)
    ball('apple', .042, mat('apple', (.55, .02, .02), .25, coat=.6), None, (-1.35, -2.85, .832))
    for c, r_ in seats: desk(c * COL, r_ * ROW)
    outdoors()
    if detail: clutter(seats)


def plaster(name, tone, rough=.82):
    """Painted wall: roller texture, soft stains, scuffs near the floor."""
    m = bpy.data.materials.get(name)
    if m: return m
    m = mat(name, tone, rough, bump=.35, bump_scale=230); nt = m.node_tree; N, L = nt.nodes, nt.links; b = next(n for n in N if n.type == 'BSDF_PRINCIPLED')
    g = N.new('ShaderNodeNewGeometry'); n = N.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.7; n.inputs['Detail'].default_value = 8; n.inputs['Roughness'].default_value = .65; L.new(g.outputs['Position'], n.inputs['Vector'])
    z = N.new('ShaderNodeSeparateXYZ'); L.new(g.outputs['Position'], z.inputs[0]); lo = N.new('ShaderNodeMapRange'); L.new(z.outputs[2], lo.inputs[0]); lo.inputs[1].default_value = 0; lo.inputs[2].default_value = .5; lo.inputs[3].default_value = .72; lo.inputs[4].default_value = 1
    r_ = N.new('ShaderNodeMapRange'); L.new(n.outputs[0], r_.inputs[0]); r_.inputs[1].default_value = .3; r_.inputs[2].default_value = .7; r_.inputs[3].default_value = .86; r_.inputs[4].default_value = 1.07
    k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; L.new(lo.outputs[0], k.inputs[0]); L.new(r_.outputs[0], k.inputs[1]); v = N.new('ShaderNodeVectorMath'); v.operation = 'SCALE'; v.inputs[0].default_value = tone; L.new(k.outputs[0], v.inputs['Scale']); L.new(v.outputs[0], b.inputs['Base Color']); return m


def outdoors():
    w = bpy.data.worlds.new('w'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; b = next(n for n in nt.nodes if n.type == 'BACKGROUND')
    e = nt.nodes.new('ShaderNodeTexEnvironment'); e.image = bpy.data.images.load(os.path.join(HERE, '..', 'build', 'park.exr')); mp = nt.nodes.new('ShaderNodeMapping'); tc = nt.nodes.new('ShaderNodeTexCoord'); mp.inputs['Rotation'].default_value = (0, 0, R(35))
    nt.links.new(tc.outputs['Generated'], mp.inputs[0]); nt.links.new(mp.outputs[0], e.inputs[0]); nt.links.new(e.outputs[0], b.inputs[0]); b.inputs[1].default_value = 1.6; w.cycles.sampling_method = 'NONE'


def backpack(x, y, col, yaw=0, k=0):
    e = empty('pack', (x, y, 0)); e.rotation_euler = (R(-9), 0, R(yaw)); m = mat(f'pk{k}', col, .85, bump=.6, bump_scale=900); d = mat('pkd', (.02, .02, .025), .7)
    sq = lambda w, dp: (lambda v: Vector((math.copysign(abs(v.x / w) ** .55 * w, v.x), math.copysign(abs(v.y / dp) ** .6 * dp, v.y), v.z)))
    lathe('pb', [(.02, 0), (.145, .005), (.155, .08), (.150, .26), (.125, .37), (.07, .42), (.005, .43)], m, e, sy=.62, warp=sq(.155, .1)); o = lathe('pp', [(.01, 0), (.10, .005), (.108, .06), (.10, .15), (.07, .19), (.005, .20)], m, e, (0, -.075, .03), sy=.45, warp=sq(.108, .05))
    tube('zip', [[((-.10, -.128, .16), 1), ((0, -.135, .215), 1), ((.10, -.128, .16), 1)]], .0035, d, e); tube('hd', [[((-.03, .04, .42), 1), ((0, .04, .475), 1), ((.03, .04, .42), 1)]], .007, d, e)
    for s in (-1, 1): tube('st', [[((s * .06, .09, .38), 1), ((s * .09, .15, .25), 1), ((s * .10, .10, .05), 1)]], .014, m, e)


def clutter(seats):
    """Everything a used classroom has lying around."""
    rnd = random.Random(12); cols = [(.30, .03, .03), (.03, .07, .20), (.02, .02, .025), (.04, .16, .09), (.40, .20, .03), (.12, .04, .16)]
    st = mat('steel', (.6, .6, .6), .25, 1)
    for i, (c, r_) in enumerate(seats):
        x, y = c * COL, r_ * ROW
        if (c, r_) != (0, 0): backpack(x + rnd.choice((-.50, .50)), y - .18, cols[i % 6], rnd.uniform(-40, 40), i % 6)
        side = rnd.choice((-1, 1)); bx = x + side * .30
        if i % 3 != 1:
            wb = mat(f'bot{i%3}', ((.05, .25, .50), (.5, .5, .5), (.02, .30, .25))[i % 3], .25, .6, coat=.4); lathe('bottle', [(.001, 0), (.030, .001), (.032, .01), (.032, .145), (.024, .165), (.019, .17), (.019, .195), (.001, .197)], wb, None, (bx, y - .66, .760), 32); lathe('cap', [(.001, 0), (.0215, 0), (.0215, .026), (.001, .028)], mat('pkd', (.02, .02, .025), .7), None, (bx, y - .66, .946), 32)
        box('eraser', (.045, .020, .012), mat('eras', (.80, .78, .76), .8), (x - side * .28, y - .60, .767), bevel=.003, rot=(0, 0, rnd.uniform(-1, 1))); box('ersl', (.026, .0206, .0126), mat('ersl', (.05, .15, .45), .6), (x - side * .28, y - .60, .767), bevel=.003, rot=(0, 0, 0)) if False else None
        a = rnd.uniform(-.4, .4); box('pen2', (.0075, .14, .0075), mat(f'pen{i%3}', cols[(i + 1) % 6], .35, coat=.4), (x - side * .32, y - .45, .765), bevel=.003, rot=(0, 0, a))
    # radiators under the windows
    rad = mat('rad', (.62, .61, .57), .4)
    for wy in (FRONT + 1.2, FRONT + 3.6, FRONT + 6.0, FRONT + 8.4):
        for i in range(18): box('fin', (.075, .050, .56), rad, (WL + .09, wy - .60 + i * .07, .45), bevel=.018)
        for z in (.22, .68): tube('rp', [[((WL + .09, wy - .66, z), 1), ((WL + .09, wy, z), 1), ((WL + .09, wy + .68, z), 1)]], .018, rad)
        # half-drawn roller blind
        box('blind', (.012, 1.66, .42), mat('blind', (.72, .66, .52), .9, bump=.4, bump_scale=700), (WL + .035, wy, 2.42), bevel=0); tube('bb', [[((WL + .035, wy - .83, 2.205), 1), ((WL + .035, wy, 2.205), 1), ((WL + .035, wy + .83, 2.205), 1)]], .012, rad)
    # plants and jars on the sills
    for i, y in enumerate((-2.6, -.2, .5, 2.3, 4.4)):
        lathe('pot', [(.001, 0), (.045, 0), (.062, .10), (.056, .10), (.050, .085), (.001, .085)], mat(f'pot{i%2}', ((.42, .15, .07), (.70, .68, .62))[i % 2], .8), None, (WL + .08, y, .98), 32); vs, fs = [], []
        for _ in range(130):
            an, el = rnd.uniform(0, 6.3), rnd.uniform(.25, 1.45); d = Vector((math.cos(an) * math.cos(el), math.sin(an) * math.cos(el), math.sin(el))); L_ = rnd.uniform(.07, .19); s_ = d.cross(Vector((0, 0, 1))).normalized() * .010; o_ = Vector((WL + .09, y, 1.065)); n = len(vs); vs += [o_, o_ + d * L_ * .5 + s_, o_ + d * L_ - Vector((0, 0, .02)), o_ + d * L_ * .5 - s_]; fs.append((n, n + 1, n + 2, n + 3))
        mesh('leaf', vs, fs, mat('leafy', (.05, .17, .035), .45), smooth=False)
    # cork board with pinned pages on the right wall
    cy_ = 2.25; box('cork', (.02, 1.0, .78), mat('cork', (.36, .20, .09), .95, bump=1, bump_scale=400), (WR - .01, cy_, 1.72), bevel=0) if False else None
    pc = [(.80, .79, .74), (.85, .72, .30), (.45, .66, .78), (.82, .50, .45), (.62, .76, .52)]
    for i in range(16):
        x, z = -3.0 + (i % 8) * .80 + rnd.uniform(-.08, .08), 1.36 + (i // 8) * .28 + rnd.uniform(-.03, .03); box('pin', (.21, .003, .15), mat(f'pp{i%5}', pc[i % 5], .8), (x, BACK - .012, z), bevel=0, rot=(0, R(rnd.uniform(-5, 5)), 0)); ball('tack', .007, mat(f'tk{i%3}', cols[i % 3], .3), None, (x, BACK - .018, z + .065))
    # back shelf top, bin, sockets, switch
    for i, x in enumerate((-2.9, -2.2, -1.1, .3, .75)):
        n = 3 + i % 3
        for k in range(n): box('stk', (.21 + rnd.uniform(-.02, .02), .27, .028), mat(f'bk{(i + k) % 6}', cols[(i + k) % 6], .6), (x, BACK - .19, 1.003 + k * .029), bevel=.003, rot=(0, 0, rnd.uniform(-.2, .2)))
    lathe('bin', [(.001, .01), (.12, .01), (.15, .34), (.158, .345), (.146, .34), (.118, .03), (.001, .03)], mat('bin', (.05, .06, .07), .5), None, (2.75, FRONT + .35, 0), 40)
    for x, y, yw in ((-2.95, BACK - .006, 0), (1.95, BACK - .006, 0)): box('sock', (.085, .010, .085), mat('trimw', (.75, .74, .70), .4), (x, y, .30), bevel=.004)
    box('switch', (.010, .085, .085), mat('trimw', (.75, .74, .70), .4), (WR - .006, -1.95, 1.25), bevel=.004)
