"""Close-ups of paper grips. usage: handtest.py OUT.png side_offset z_offset 'gripdict'"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from room import *; from cast import *
OUT, w, z, G = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), eval(sys.argv[4]); who = sys.argv[5] if len(sys.argv) > 5 else 'Male_Adult_03'
sc = reset(); a = hero() if who == 'milo' else Actor('a', who); a.play('m_idle_neutral_01', 1, 0, 4, 1); C = Vector((0, -.42, 1.28)); s = Sheet('p', props.paint('Jake'), .004); M = page(C, (0, 0, 1), (0, -1, 0))
for h, x in (('L', -.05), ('R', .05)): s.key(1, M @ Matrix.Translation((x, 0, 0)), h)
for side, sx in (('R', -1), ('L', 1)): a.reach(side, lambda f: (C + Vector((sx * (.05 + w), -z, -.03)), (-sx, 0, .22), (0, 1, 0), 1), range(1, 4), (sx * .3, .2, -1)); a.grip(side, G)
world((.6, .62, .68), .8); light('AREA', (-1.2, -2, 2.4), 70, (1, .92, .8), .8, C)
light('AREA', (1.5, 1, 2.2), 50, (.8, .9, 1), .8, C)
r = sc.render; r.engine = 'CYCLES'; sc.cycles.samples = 12; sc.cycles.use_denoising = True; r.threads_mode = 'FIXED'; r.threads = 1; r.resolution_x, r.resolution_y = 380, 340; sc.frame_set(2)
for i, (l, t) in enumerate((((.0, -1.15, 1.32), C), ((-.30, -.80, 1.36), C + Vector((-.17, 0, 0))), ((-.10, -.17, 1.46), C + Vector((-.13, 0, -.01))))):
    c = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', c)); sc.camera = o; c.lens = (45, 45, 22)[i]; c.clip_start = .02; o.location = l; o.rotation_euler = (Vector(t) - Vector(l)).to_track_quat('-Z', 'Y').to_euler(); r.filepath = f'{OUT}_{i}.png'
    c.clip_start = .10 if i == 2 else .02
    bpy.ops.render.render(write_still=True)
