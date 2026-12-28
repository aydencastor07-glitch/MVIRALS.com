"""Set stills. usage: view.py street|house OUT_PREFIX [--res 540] [--spp 16] [--only 0,2] [--who]"""
import os, sys, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from places import *; import cast
ap = argparse.ArgumentParser(); ap.add_argument('place'); ap.add_argument('out'); ap.add_argument('--res', type=int, default=540); ap.add_argument('--spp', type=int, default=16); ap.add_argument('--only'); ap.add_argument('--who', action='store_true'); ap.add_argument('--threads', type=int, default=2); A = ap.parse_args()
sc = reset(); os.makedirs(os.path.dirname(os.path.abspath(A.out)), exist_ok=True); ph = [p for p in (f'{HERE}/../build/photo_leo.png',) if os.path.exists(p)]


def stand(f, x, y, yaw, clip, **fc): a = f(); a.play(clip, 1, 10, 2, 1); a.root.location = (x, y, 0); a.root.rotation_euler = (0, 0, R(yaw)); a.face(1, **fc); return a


if A.place == 'street':
    street(); A.who and stand(cast.hero, 0, -1.6, 40, 'm_idle_neutral_01', BrowInnerUp=1, EyeWide=.5)
    V_ = [((-3.7, -2.1, 1.35), (1.3, -1.5, 1.45), 27), ((1.7, -5.4, 1.45), (-.3, 0, 1.7), 26), ((3.4, -2.3, .75), (-1.5, -1.4, 1.35), 26), ((1.1, -2.95, 1.60), (0, -1.6, 1.52), 45)]
else:
    H_ = house(0 if not A.who else 78, ph)
    if A.who: stand(cast.hero, -.28 if A.only == '1' else 0, -.95, 180 if A.only != '1' else 165, 'm_idle_neutral_01', BrowInnerUp=1, EyeWide=.5); stand(cast.claire, .05, .62, 0, 'f_idle_neutral_01', BrowInnerUp=1.6, EyeWide=1.4, JawOpen=.4); stand(cast.leo, -.1, 3.3, 0, 'm_idle_neutral_02', EyeWide=.5)
    fl = light('AREA', (.5, -1.75, 1.95), 5, (1, .95, .9), .5, (0, .6, 1.5)); fl.visible_glossy = False
    V_ = [((-2.0, -7.4, 1.05), (.1, 0, 1.25), 32), ((.75, -2.45, 1.74), (0, .7, 1.48), 32), ((-.55, 2.1, 1.66), (.05, -1.2, 1.5), 32), ((.12, 1.75, 1.62), (-.08, 3.3, 1.50), 38)]
c = bpy.data.cameras.new('c'); o = link(bpy.data.objects.new('c', c)); sc.camera = o; c.sensor_fit = 'VERTICAL'; c.clip_start = .02
r = sc.render; r.engine = 'CYCLES'; cy = sc.cycles; cy.samples = A.spp; cy.use_denoising = True; cy.max_bounces = 6; cy.transparent_max_bounces = 12; cy.caustics_reflective = cy.caustics_refractive = False; cy.sample_clamp_indirect = 4; r.threads_mode = 'FIXED'; r.threads = A.threads; r.resolution_x = A.res; r.resolution_y = A.res * 16 // 9; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = .25
for i, (p, t, l) in enumerate(V_):
    if A.only and str(i) not in A.only.split(','): continue
    o.location = p; o.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler(); c.lens = l; r.filepath = f'{A.out}_{i}.png'; bpy.ops.render.render(write_still=True)
