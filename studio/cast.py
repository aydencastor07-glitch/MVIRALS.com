"""The recurring cast of Midnight Tales."""
import os, subprocess, sys
from kit import *
from actors import Actor, RB
HERE = os.path.dirname(os.path.abspath(__file__))


def hero(name='milo'):
    """Milo: 25, shaved head, purple hoodie with a moon badge."""
    out = f'{HERE}/build/milo_head'; os.makedirs(f'{HERE}/build', exist_ok=True)
    if not os.path.exists(out + '_color.png'):
        subprocess.run([sys.executable, f'{HERE}/shave.py', f'{RB}/Assets/Avatars/Adults/Male_Adult_07/Textures/m013_head', out], check=True)
    a = Actor(name, 'Male_Adult_20')
    a.swap_head(Actor(name + '_h', 'Male_Adult_07'), out)
    a.round_skull()
    a.outfit((.24, .06, .62), (1.0, .70, .10), skin_gain=(.86, .70, .56))
    return a


def courier(name='guy'):
    """The pizza guy: red track jacket and a matching cap."""
    import bmesh
    g = Actor(name, 'Male_Adult_10')
    eye = g.arm.matrix_world @ g.arm.pose.bones['Bip01 REye'].head
    mw = g.mesh.matrix_world
    top = [mw @ v.co for v in g.mesh.data.vertices if (mw @ v.co).z > eye.z + .045]
    rx = max(abs(p.x) for p in top) + .004
    y0, y1 = min(p.y for p in top) - .004, max(p.y for p in top) + .005
    cy, ry, cz = (y0 + y1) / 2, (y1 - y0) / 2, eye.z + .046
    rz = max(p.z for p in top) - cz + .004
    red = mat('capred', (.42, .012, .012), .8, bump=.25, bump_scale=900)
    cap = ball('cap', .1, red, None, (0, cy, cz), (rx * 10, ry * 10, min(rz, .112) * 10), half=True, seg=48,
               warp=lambda v: v * (1 + .10 * math.sin(math.pi * min(1, max(0, v.z / .1)))))
    band = lathe('band', [(.0985, -.016), (.1015, -.016), (.1015, .006), (.0985, .006)], red, None, (0, cy, cz), 48, 1.0, subsurf=0); band.scale = (rx * 10, ry * 10, 1)
    vis = lathe('visor', [(.001, .004), (.070, .003), (.080, 0), (.070, -.002), (.001, -.001)], red, None, (0, y0 + .022, cz - .006), 48, 1.0)
    vis.scale = (rx * 11.4, 1.0, 1); vis.rotation_euler = (R(14), 0, 0)
    lab = text('PIZZA', .036, mat('capw', (.85, .83, .78), .7), (0, y0 - .003, cz + .040), (R(74), 0, 0), extrude=.0015)
    for o in (cap, band, vis, lab): g.attach(o)
    bm = bmesh.new(); bm.from_mesh(g.mesh.data)
    oi = [i for i, m in enumerate(g.mesh.data.materials) if m == g.mats['opacity']][0]
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index == oi and (mw @ f.calc_center_median()).z > eye.z + .035], context='FACES')
    bm.to_mesh(g.mesh.data); bm.free()
    return g


def teacher(name='prof'):
    """Mr. Hale: grey hair, tweed jacket. The scalp paint is lifted to match his hair cards."""
    import numpy as np
    from PIL import Image
    p = Actor(name, 'Male_Adult_03'); out = f'{HERE}/build/teacher_head.png'; t = p.mats['head'].node_tree.nodes['color']
    if not os.path.exists(out):
        im = Image.open(bpy.path.abspath(t.image.filepath)).convert('RGB'); a = np.asarray(im).astype(float) / 255; h, w, _ = a.shape; y, x = np.mgrid[0:h, 0:w] / h
        sat = a.max(2) - a.min(2); m = np.clip((.62 - y) / .10, 0, 1) * np.clip((.30 - sat) / .10, 0, 1) * np.clip((np.hypot(x - .5, (y - .30) * .9) - .16) / .05, 0, 1)
        a = a * (1 - m[..., None]) + (a * .45 + np.array([.66, .58, .52]) * .55) * m[..., None]; Image.fromarray((a * 255).clip(0, 255).astype('uint8')).save(out)
    t.image = bpy.data.images.load(out, check_existing=True)
    return p
