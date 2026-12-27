"""Hero character sheet. usage: sheet.py OUTDIR [views]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from cast import *
OUT = os.path.abspath(sys.argv[1]); views = (sys.argv[2] if len(sys.argv) > 2 else 'front,side,full,happy,scared,angry').split(',')
sc = reset(); m = hero(); m.play('m_idle_neutral_01', length=4)
bg = mat('stage', (.10, .11, .17), .8)
box('floor', (12, 12, .02), bg, (0, 0, -.01), bevel=0); box('back', (12, .02, 6), bg, (0, 2.2, 3), bevel=0)
w = bpy.data.worlds.new('w'); sc.world = w
w.use_nodes = True; next(n for n in w.node_tree.nodes if n.type == 'BACKGROUND').inputs[0].default_value = (.10, .11, .15, 1)
for loc, e, c, s in (((1.5, -2.2, 2.5), 95, (1, .90, .80), 1.0), ((-2.2, -1.4, 1.7), 32, (.62, .72, 1), 1.4), ((-1.3, 1.6, 2.5), 110, (.55, .50, 1), .7), ((1.6, 1.5, 2.2), 60, (1, .75, .5), .6)):
    d = bpy.data.lights.new('l', 'AREA'); d.energy = e; d.color = c; d.size = s
    o = link(bpy.data.objects.new('l', d)); o.location = loc; o.rotation_euler = (Vector((0, 0, 1.45)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
cd = bpy.data.cameras.new('c'); cam = link(bpy.data.objects.new('c', cd)); sc.camera = cam; cd.sensor_fit = 'VERTICAL'
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.samples = 28; cy.use_denoising = True; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03
cy.max_bounces = 4; r.use_persistent_data = True; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .3
sc.frame_set(1); bpy.context.view_layer.update()
H = m.arm.matrix_world @ m.arm.pose.bones['Bip01 Head'].head + Vector((0, 0, .09))
V = {'front': ((.0, -1.15, .02), (0, 0, -.04), 60, (560, 700), {}), 'side': ((-.95, -.62, .05), (0, 0, -.04), 60, (560, 700), {}),
     'full': ((.9, -5.0, -.35), (0, 0, -.75), 62, (460, 700), {}),
     'happy': ((.32, -.95, .02), (0, 0, -.03), 60, (560, 560), dict(MouthSmile=1.5, JawOpen=.25, CheekSquint=1.2, EyeSquint=.5, BrowInnerUp=.5, MouthUpperUp=.5)),
     'scared': ((.32, -.95, .02), (0, 0, -.03), 60, (560, 560), dict(JawOpen=1.1, EyeWide=1.9, BrowInnerUp=1.8, BrowOuterUp=1.2, MouthStretch=.7)),
     'angry': ((.32, -.95, .02), (0, 0, -.03), 60, (560, 560), dict(BrowDown=1.8, NoseSneer=1.3, EyeSquint=.8, MouthFrown=1.3, MouthStretch=.6, JawOpen=.15))}
for v in views:
    loc, tgt, lens, res, ex = V[v]
    for k in m.keys: k.value = 0
    m.face(1, **ex); sc.frame_set(1)
    cam.location = H + Vector(loc); cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    r.resolution_x, r.resolution_y = res; r.filepath = f'{OUT}/{v}.png'; bpy.ops.render.render(write_still=True); print('OK', v)
