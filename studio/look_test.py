"""Look-dev stills for Milo and the delivery guy. usage: look_test.py OUTDIR [W H samples]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import *; from actors import *; import livingroom
OUT = os.path.abspath(sys.argv[1]); W, H, SPP = [int(x) for x in sys.argv[2:5]] if len(sys.argv) > 4 else (450, 800, 24)
only = sys.argv[5] if len(sys.argv) > 5 else 'ABC'
sc = reset(); sc.render.fps = 30; livingroom.build(sc)

milo = Actor('milo', 'Male_Adult_20')
milo.recolor((.20, .055, .52), .90, 1.62, .60)
milo.grow_hair((.012, .009, .012), streak=(.75, .77, .84))
guy = Actor('guy', 'Male_Adult_10')
# cap, fitted to the head in rest pose then pinned to the head bone
eye = guy.arm.matrix_world @ guy.arm.pose.bones['Bip01 REye'].head
red = mat('capred', (.42, .012, .012), .8, bump=.25, bump_scale=900)
cx, cy_, cz = 0, eye.y + .085, eye.z + .040
cap = ball('cap', .1, red, None, (cx, cy_, cz), (.92, 1.14, .98), half=True, seg=48)
band = lathe('band', [(.098, -.018), (.1012, -.018), (.1012, .004), (.098, .004)], red, None, (cx, cy_, cz), 48, 1.0, subsurf=0); band.scale = (.92, 1.14, 1)
vis = lathe('visor', [(.001, .004), (.070, .003), (.083, 0), (.070, -.001), (.001, 0)], red, None, (cx, cy_ - .108, cz - .008), 48, 1.0)
vis.scale = (.98, .98, 1); vis.rotation_euler = (R(12), 0, 0)
lab = text('PIZZA', .034, mat('capw', (.85, .83, .78), .7), (cx, cy_ - .108, cz + .042), (R(68), 0, 0), extrude=.0012)
for o in (cap, band, vis, lab): guy.attach(o)
# drop hair cards that would poke through the cap
import bmesh
bm = bmesh.new(); bm.from_mesh(guy.mesh.data); oi = list(guy.mats).index('opacity')
mw = guy.mesh.matrix_world
bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == oi and (mw @ f.calc_center_median()).z > eye.z + .045], context='FACES')
bm.to_mesh(guy.mesh.data); bm.free()

milo.play('m_cell_phone_textmessage'); guy.play('m_sit_chair_idle_neutral_01')
milo.root.location = (-.10, -.45, 0); guy.root.location = (.22, 1.32, .0)
sc.frame_set(20); bpy.context.view_layer.update()
for a in (milo, guy):
    pb = a.arm.pose.bones; mw = a.arm.matrix_world
    print(a.name, {b: tuple(round(c, 2) for c in mw @ pb['Bip01 ' + b].head) for b in ('Pelvis', 'Head', 'R Hand', 'L Hand', 'R Finger1', 'R Finger0', 'R Calf', 'R Foot')})

# ---------- stills ----------
bpy.ops.object.select_all(action='DESELECT')
cd = bpy.data.cameras.new('cam'); cam = link(bpy.data.objects.new('cam', cd)); sc.camera = cam
cd.sensor_fit = 'VERTICAL'; cd.dof.use_dof = True; cd.dof.aperture_fstop = 3.2
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles
cy.samples = SPP; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .04; cy.use_denoising = True
cy.max_bounces = 5; cy.diffuse_bounces = 2; cy.glossy_bounces = 2; cy.transparent_max_bounces = 8; cy.sample_clamp_indirect = 4
r.use_persistent_data = True; r.resolution_x, r.resolution_y = W, H
sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .45
hp = lambda a: a.arm.matrix_world @ a.arm.pose.bones['Bip01 Head'].head + Vector((0, 0, .08))
import time
SH = {'A': (lambda: (hp(milo) + Vector((.42, -1.45, .02)), hp(milo) + Vector((.13, 0, -.17)), 40), dict(MouthSmile=.35)),
      'B': (lambda: (hp(milo) + Vector((.10, -.72, .0)), hp(milo) + Vector((.02, 0, -.02)), 45), dict(JawOpen=.45, EyeWide=1, BrowInnerUp=1, BrowOuterUp=.6, MouthStretch=.4)),
      'C': (lambda: (hp(guy) + Vector((-.10, -1.05, .0)), hp(guy) + Vector((0, 0, -.14)), 42), {})}
guy.face(1, MouthSmile=1, EyeWide=.55, BrowDown=.5, MouthDimple=.4)
for k in only:
    fn, ex = SH[k]
    for n in list(milo.keys): n.value = 0
    milo.face(20, **ex); sc.frame_set(20); bpy.context.view_layer.update()
    loc, tgt, lens = fn()
    cam.location = loc; cam.rotation_euler = (tgt - loc).to_track_quat('-Z', 'Y').to_euler(); cd.lens = lens
    cd.dof.focus_distance = (tgt - loc).length - .06
    t = time.time(); r.filepath = f'{OUT}/{k}.png'; bpy.ops.render.render(write_still=True); print(k, round(time.time() - t, 1))
