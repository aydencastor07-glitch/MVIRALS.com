"""Fit a writing grip: thumb, index and middle pads close on a pencil that rests on the index knuckle. Prints GRIP and the pencil in hand space."""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from room import *; from cast import *
import random, time
sc = reset(); a = Actor('a', 'Male_Adult_20'); a.play('m_idle_neutral_01', 1, 0, 2, 1); a.mesh.hide_viewport = True; sc.frame_set(1); pb = a.arm.pose.bones; mw = a.arm.matrix_world
f0, n0 = a._axes('R'); hr = a.arm.data.bones['Bip01 R Hand'].matrix_local.to_3x3().inverted(); s = mw.to_scale().x
def pads():
    bpy.context.view_layer.update(); H = pb['Bip01 R Hand'].matrix; hi = H.to_3x3().normalized(); F, Np = (hi @ (hr @ f0)).normalized(), (hi @ (hr @ n0)).normalized(); K = {}
    for i in range(5):
        A, B = pb[f'Bip01 R Finger{i}1'].head, pb[f'Bip01 R Finger{i}2'].head; d = (B - A).normalized(); m = pb[f'Bip01 R Finger{i}2'].matrix.to_3x3() @ (a.arm.data.bones[f'Bip01 R Finger{i}2'].matrix_local.to_3x3().inverted() @ n0); d2 = (pb[f'Bip01 R Finger{i}2'].matrix.to_3x3() @ (a.arm.data.bones[f'Bip01 R Finger{i}2'].matrix_local.to_3x3().inverted() @ (a.arm.data.bones[f'Bip01 R Finger{i}2'].matrix_local.translation - a.arm.data.bones[f'Bip01 R Finger{i}1'].matrix_local.translation).normalized())).normalized()
        K[i] = (B + d2 * .016 / s, m.normalized(), d2)          # fingertip centre, pad normal, direction
    base = pb['Bip01 R Finger1'].head; side = (pb['Bip01 R Finger1'].head - pb['Bip01 R Finger4'].head).normalized(); return H, F, Np, K, base, side
T0 = dict(t=[55, 25, 25], i=[48, 42, 18], m=[55, 50, 22]); R0_ = {3: (62, 58, 28), 4: (66, 60, 28)}
def cost(p, full=False):
    G = {0: tuple(p['t']), 1: tuple(p['i']), 2: tuple(p['m']), **R0_}; a.grip('R', G, 1); H, F, Np, K, base, side = pads()
    I, Th, Mi = K[1][0], K[0][0], K[2][0]; P0 = (I + Th) / 2; Q = base + side * .017 / s - Np * .004 / s; ax = (Q - P0).normalized(); r_ = lambda c: ((c - P0) - ax * (c - P0).dot(ax)).length * s
    d = lambda v: v * 1000
    c = abs(d(r_(I)) - 11.5) + abs(d(r_(Th)) - 12.5) + abs(d(r_(Mi)) - 12) * .8 + max(0, 21 - d((I - Th).length * s)) * 1.2 + max(0, 17 - d((Mi - I).length * s)) + max(0, 19 - d((Mi - Th).length * s))
    c += abs(d((Th - P0).dot(ax) * s) - 3) * .5 + max(0, d((Mi - P0).dot(ax) * s) + 1) * .5 + max(0, .6 - ax.dot(-F)) * 10 + sum(abs(u - v) for k in 'tim' for u, v in zip(p[k], T0[k])) * .035
    if full:
        hi = (H.to_3x3().normalized()).transposed(); toF = lambda v: tuple(round(v.dot(w), 4) for w in (F, Np, F.cross(Np)))
        return c, G, toF((P0 - H.translation) * s), toF(ax), [round(d(r_(x)), 1) for x in (I, Th, Mi)]
    return c
rnd = random.Random(1); p = {k: list(v) for k, v in T0.items()}; best = cost(p); t = time.time(); st = 14
while time.time() - t < 45:
    q = {k: [x + rnd.gauss(0, st) * (rnd.random() < .5) for x in v] for k, v in p.items()}
    if any(x < -5 or x > 95 for v in (q['i'], q['m']) for x in v) or q['i'][2] > 45 or not -30 < q['t'][1] < 60 or not -25 < q['t'][2] < 70 or not -20 < q['t'][0] < 120: continue
    c = cost(q)
    if c < best: best, p = c, q
    st = max(1.5, st * .9985)
c, G, tip, ax, rr = cost(p, True); print('PEN cost', round(c, 2), 'dist mm', rr); print('PEN GRIP', {k: tuple(round(x) for x in v) for k, v in G.items()}); print('PEN point', tip, 'axis', ax)
