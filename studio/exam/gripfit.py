"""Fit a page grip numerically: skin of each finger rests on the page without crossing it. usage: gripfit.py AVATAR|milo HAND_OFFSET"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from room import *; from cast import *
import numpy as np
who = sys.argv[1]; Z = float(sys.argv[2]); W0 = .175
sc = reset(); a = hero() if who == 'milo' else Actor('a', who); a.play('m_idle_neutral_01', 1, 0, 2, 1); C = Vector((0, -.42, 1.28))
a.reach('R', lambda f: (C + Vector((-W0, -Z, -.03)), (1, 0, .22), (0, 1, 0), 1), range(1, 3), (-.3, .2, -1)); sc.frame_set(1)
for k in a.mesh.data.shape_keys.key_blocks: k.value = 0
vg = {g.index: g.name for g in a.mesh.vertex_groups}; own = {}
for v in a.mesh.data.vertices:
    g = max(v.groups, key=lambda g: g.weight, default=None)
    if g and 'R Finger' in vg[g.group]: own.setdefault(vg[g.group].split('Finger')[1], []).append(v.index)
def skin():
    bpy.context.view_layer.update(); e = a.mesh.evaluated_get(bpy.context.evaluated_depsgraph_get()); mw = e.matrix_world; out = {}
    co = np.empty(len(e.data.vertices) * 3); e.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3) @ np.array(mw.to_3x3()).T + np.array(mw.translation)
    return {k: co[v] for k, v in own.items()}
def test(G):
    a.grip('R', G, 1); return skin()
# y smaller = viewer side. finger i must satisfy max(y) of its last two joints just under the page (C.y - .001)
best = {}
for i in range(1, 5):
    score = None
    for b in range(-8, 32, 4):
        for m in (2, 8, 14, 20):
            s = test({i: (b, m, m * .6)}); gap = C.y - .0012 - max(s[f'{i}{j}'][:, 1].max() for j in (1, 2)); tip = C.y - s[f'{i}2'][:, 1].max(); base = C.y - s[f'{i}1'][:, 1].max()
            sc_ = abs(tip - .0015) + max(0, -gap) * 6 + abs(m - 11) * .00008
            if score is None or sc_ < score: score = sc_; best[i] = (b, m, m * .6); info = (round(gap, 4), round(tip, 4), round(base, 4))
    print('finger', i, best[i], info, flush=True)
score = None
for o in range(40, 136, 12):
    for b in (-40, -20, 0, 20):
        for m in (-10, 10, 30, 50):
            G = dict(best); G[0] = (o, b, m); s = test(G); t = s['02']; gap = t[:, 1].min() - C.y - .0012; x = t[:, 0].mean() - (C.x - .105); z = t[:, 2].mean() - s['12'][:, 2].mean()
            sc_ = abs(gap) * 2 + max(0, -gap) * 6 + max(0, .022 - x) * 1.5 + abs(z) * .25 + max(0, -(s['01'][s['01'][:, 0] > C.x - .105][:, 1].min() - C.y) if (s['01'][:, 0] > C.x - .105).any() else 0) * 3
            if score is None or sc_ < score: score = sc_; best[0] = (o, b, m); info = (round(gap, 4), round(x, 4), round(z, 4))
print('thumb', best[0], info); print('GRIP', who, best)
print('Z', Z, 'score', round(score, 4))
