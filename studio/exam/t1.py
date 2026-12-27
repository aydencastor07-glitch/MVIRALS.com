import sys; sys.path.insert(0, sys.argv[1]); from room import *
sc = reset(); OUT = sys.argv[2]; which = sys.argv[3]
def cam(loc, tgt, lens):
    c = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', c)); sc.camera = o; c.sensor_fit = 'VERTICAL'; c.lens = lens; o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
if which == 'wide':
    room(); cam((1.9, -3.3, 1.75), (-.5, 1.2, .95), 26)
elif which == 'front':
    room(); cam((-.9, 4.2, 1.8), (.35, -2.5, 1.2), 26)
else:
    from cast import *
    t = Actor('prof', 'Male_Adult_03'); t.play('m_idle_angry_01', 1, 0, 4, 1)
    M = page((0, -.44, 1.28), (0, 0, 1), (0, -1, .15)); sh = Sheet('p', props.paint('Jake'))
    for s, x in (('L', -.06), ('R', .06)): sh.key(1, M @ Matrix.Translation((x, 0, 0)) @ Matrix.Rotation(R(8 if x < 0 else -8), 4, 'Z'), s)
    for side, sx in (('R', -1), ('L', 1)):
        # facing -Y: actor right hand is at -x
        t.reach(side, lambda f, sx=sx: (M @ Vector((sx * -1 * 0 + sx * (PW / 2 + .06 + .075), .0, .012)) if False else Vector((sx * (.165 + .075), -.42, 1.27)), (-sx, 0, .15), (0, -1, 0) if False else (0, 1, 0), 1), range(1, 4)); t.grip(side, 14)
    room(seats=()); cam((.0, -2.0, 1.35), (0, 0, 1.33), 50)
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 14; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 5; r.threads_mode = 'FIXED'; r.threads = 2; r.resolution_x, r.resolution_y = 450, 800
sc.view_settings.look = 'AgX - Medium High Contrast'; sc.frame_set(2); r.filepath = OUT; import time; q = time.time(); bpy.ops.render.render(write_still=True); print('TIME', time.time() - q)
