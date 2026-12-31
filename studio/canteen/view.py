"""Look at the set or the cast. usage: view.py OUT.png x,y,z,tx,ty,tz,lens [--res 360] [--spp 16] [--nodetail]"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [HERE]
from hall import *
import argparse
ap = argparse.ArgumentParser(); ap.add_argument('out'); ap.add_argument('cams', nargs='+'); ap.add_argument('--res', type=int, default=360); ap.add_argument('--spp', type=int, default=16); ap.add_argument('--threads', type=int, default=2); A = ap.parse_args()
sc = reset(); import time; t = time.time(); hall(); print('built', time.time() - t, len(bpy.data.objects), flush=True)
e = setting('spag', 0); e.location = (0, -.45, TOP); e.rotation_euler = (0, 0, math.pi)
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.samples = A.spp; cy.use_denoising = True; cy.max_bounces = 5; cy.transparent_max_bounces = 40; cy.sample_clamp_indirect = 4; r.use_persistent_data = True; r.threads_mode = 'FIXED'; r.threads = A.threads; r.resolution_x, r.resolution_y = A.res, A.res * 16 // 9; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
for i, c in enumerate(A.cams):
    v = [float(q) for q in c.lstrip('c').split(',')]; d = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', d)); sc.camera = o; d.sensor_fit = 'VERTICAL'; d.clip_start = .02; d.lens = v[6]; o.location = v[:3]; o.rotation_euler = (Vector(v[3:6]) - Vector(v[:3])).to_track_quat('-Z', 'Y').to_euler(); r.filepath = A.out.replace('.png', f'_{i}.png'); q = time.time(); bpy.ops.render.render(write_still=True); print(i, time.time() - q, flush=True)
