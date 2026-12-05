"""Faust model revision: hair locks and both hands.

    blender -b <copy of Faust-Body_Textured.blend> --python faust_rev_hair_hands.py
Set FAUST_PREVIEW_DIR to also render close-ups (not saved into the .blend).

- Hair: keeps the scalp cap, removes the pebble/spike islands, adds swept-back
  tapered locks (dark, grey temples, white forelock on the character's right).
- Left hand: palm, four jointed fingers and thumb in a relaxed pose, palm facing
  the body (thumb forward). Replaces the box palm and stick fingers.
- Right hand: mechanical version with brass phalanx shells and dark joints.
New UVs point at flat regions of the existing atlases, so no texture is repainted.
All new vertices are weighted to Head / LeftHand / RightHand.
"""
import bpy, bmesh, math, os, random
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

random.seed(11)
rig = bpy.data.objects['Faust_Rig']


# ---------------------------------------------------------------- textures
def tex_arrays(mat_name):
    out = {}
    for nd in bpy.data.materials[mat_name].node_tree.nodes:
        if nd.type == 'TEX_IMAGE' and nd.image:
            for kind in ('BaseColor', 'Normal'):
                if kind in nd.image.filepath:
                    img = nd.image
                    w, h = img.size
                    a = np.empty(w * h * 4, dtype=np.float32)
                    img.pixels.foreach_get(a)
                    out[kind] = a.reshape(h, w, 4)[:, :, :3]
    return out['BaseColor'], out['Normal']


def windows(mat_name, pred, want=6):
    """flat square atlas regions whose mean colour satisfies pred -> [(u0, v0, size)]"""
    base, nrm = tex_arrays(mat_name)
    h, w, _ = base.shape
    for win in (48, 36, 26, 18, 12):
        cands = []
        for y in range(0, h - win, 6):
            for x in range(0, w - win, 6):
                b = base[y:y + win, x:x + win]
                if b.sum(axis=2).min() < 0.06:          # touches the black background
                    continue
                m = b.reshape(-1, 3).mean(axis=0)
                if not pred(m):
                    continue
                sd = b.reshape(-1, 3).std(axis=0).max()
                nsd = nrm[y:y + win, x:x + win].reshape(-1, 3).std(axis=0).max()
                cands.append((sd + nsd, x, y))
        cands.sort()
        picked = []
        for sc, x, y in cands:
            if all(abs(x - px) > win or abs(y - py) > win for _, px, py in picked):
                picked.append((sc, x, y))
            if len(picked) >= want:
                break
        if picked:
            return [(x / w, y / h, win / w) for _, x, y in picked]
    raise RuntimeError('no atlas window for ' + mat_name)


lum = lambda m: float(m.mean())
W_HAIR_DARK = windows('M_Faust_Hair', lambda m: lum(m) < 0.30)
W_HAIR_GREY = windows('M_Faust_Hair', lambda m: 0.36 < lum(m) < 0.66)
W_HAIR_WHITE = windows('M_Faust_Hair', lambda m: lum(m) > 0.72, want=3)
W_SKIN = windows('M_Faust_Body', lambda m: lum(m) > 0.4)
W_BRASS = windows('M_Faust_Mech', lambda m: m[0] > 0.65 and m[2] < 0.7 * m[0])
W_DARK = windows('M_Faust_Mech', lambda m: 0.08 < lum(m) < 0.36 and abs(m[0] - m[2]) < 0.08)
print('REV windows', len(W_HAIR_DARK), len(W_HAIR_GREY), len(W_HAIR_WHITE), len(W_SKIN), len(W_BRASS), len(W_DARK))


# ---------------------------------------------------------------- geometry
class Builder:
    def __init__(self, obj, keep=None):
        self.obj = obj
        self.bm = bmesh.new()
        self.bm.from_mesh(obj.data)
        self.uv = self.bm.loops.layers.uv.verify()
        self.dl = self.bm.verts.layers.deform.verify()
        if keep is not None:
            self._prune(keep)
        self.new_faces = []

    def _prune(self, keep):
        bm = self.bm
        seen, kill = set(), []
        for v in bm.verts:
            if v.index in seen:
                continue
            st, comp = [v], []
            while st:
                x = st.pop()
                if x.index in seen:
                    continue
                seen.add(x.index)
                comp.append(x)
                st.extend(e.other_vert(x) for e in x.link_edges)
            if not keep(comp):
                kill.extend(comp)
        bmesh.ops.delete(bm, geom=kill, context='VERTS')

    def gi(self, name):
        vg = self.obj.vertex_groups.get(name) or self.obj.vertex_groups.new(name=name)
        return vg.index

    def loft(self, rings, win, weights, tip=None, cap_start=True, cap_end=True):
        """rings: list of equal-length point lists. weights: {group: w} or fn(ring_index)."""
        bm, n, m = self.bm, len(rings[0]), len(rings)
        u0, v0, sz = win
        pad = sz * 0.12
        span = sz - 2 * pad
        rows = m + (1 if tip is not None else 0)

        def wt(i):
            return weights(i) if callable(weights) else weights

        def mk(p, i):
            v = bm.verts.new(p)
            for g, w in wt(i).items():
                v[self.dl][self.gi(g)] = w
            return v

        def setuv(face, coords):
            for loop, (a, b) in zip(face.loops, coords):
                loop[self.uv].uv = (u0 + pad + a * span, v0 + pad + b * span)

        vr = [[mk(p, i) for p in ring] for i, ring in enumerate(rings)]
        for i in range(m - 1):
            for j in range(n):
                k = (j + 1) % n
                f = bm.faces.new((vr[i][j], vr[i][k], vr[i + 1][k], vr[i + 1][j]))
                setuv(f, [(j / n, i / (rows - 1)), ((j + 1) / n, i / (rows - 1)),
                          ((j + 1) / n, (i + 1) / (rows - 1)), (j / n, (i + 1) / (rows - 1))])
                self.new_faces.append(f)
        if tip is not None:
            tv = mk(tip, m)
            for j in range(n):
                k = (j + 1) % n
                f = bm.faces.new((vr[-1][j], vr[-1][k], tv))
                setuv(f, [(j / n, (m - 1) / (rows - 1)), ((j + 1) / n, (m - 1) / (rows - 1)), ((j + .5) / n, 1)])
                self.new_faces.append(f)
        for flag, ring in ((cap_start, vr[0]), (cap_end and tip is None, vr[-1])):
            if flag:
                f = bm.faces.new(ring)
                setuv(f, [(0.5 + 0.3 * math.cos(6.283 * j / n), 0.5 + 0.3 * math.sin(6.283 * j / n)) for j in range(n)])
                self.new_faces.append(f)

    def finish(self, sharp_deg=None):
        bm = self.bm
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        for f in bm.faces:
            f.smooth = True
        if sharp_deg is not None:
            lim = math.radians(sharp_deg)
            for e in bm.edges:
                if len(e.link_faces) == 2:
                    e.smooth = e.calc_face_angle(0.0) < lim
        bm.to_mesh(self.obj.data)
        self.obj.data.update()
        n = len(bm.verts)
        bm.free()
        return n


def ring(c, a, b, ra, rb, n, expo=2.0, phase=0.0):
    e = 2.0 / expo
    pts = []
    for j in range(n):
        t = 2 * math.pi * (j + phase) / n
        ct, st = math.cos(t), math.sin(t)
        pts.append(c + a * (ra * math.copysign(abs(ct) ** e, ct)) + b * (rb * math.copysign(abs(st) ** e, st)))
    return pts


def bend(d, target, deg):
    perp = target - d * target.dot(d)
    if perp.length < 1e-6:
        return d.copy(), perp
    perp.normalize()
    a = math.radians(deg)
    return (d * math.cos(a) + perp * math.sin(a)).normalized(), perp


def chain(base, d0, target, lens, flex):
    """joint positions and per-segment directions; flex[i] applied before segment i"""
    J, D, d = [base.copy()], [], d0.normalized()
    for L, fx in zip(lens, flex):
        d, _ = bend(d, target, fx)
        D.append(d)
        J.append(J[-1] + d * L)
    return J, D


def frame(d, target):
    b = target - d * target.dot(d)
    b.normalize()
    return d.cross(b).normalized(), b          # (side axis, bend-plane axis)


# ---------------------------------------------------------------- hands
def hand_frame(side):
    sx = 1.0 if side == 'Left' else -1.0
    bone = rig.data.bones[side + 'Hand']
    O = bone.head_local.copy()
    U = (bone.tail_local - bone.head_local).normalized()
    V = Vector((0, -1, 0))                      # thumb side: forward
    Wb = (-sx) * U.cross(V)                     # back of the hand (away from the body)
    Wb.normalize()
    return O, U, V, Wb


FINGERS = [  # name, v offset, base u, length, radius, splay deg, flex degs
    ('index', 0.0315, 0.088, 0.080, 0.0108, 5.0, (10, 16, 12)),
    ('middle', 0.0105, 0.091, 0.089, 0.0110, 1.0, (12, 18, 13)),
    ('ring', -0.0105, 0.087, 0.082, 0.0104, -4.0, (14, 20, 14)),
    ('pinky', -0.0305, 0.080, 0.065, 0.0093, -9.0, (16, 24, 16)),
]


def organic_digit(B, win, grp, base, d0, target, lens, flex, r0, r1, n=8):
    J, D = chain(base, d0, target, lens, flex)
    total = sum(lens)
    rings, acc = [], 0.0

    def add(p, d, r, flat=0.90):
        a, b = frame(d, target)
        rings.append(ring(p, a, b, r, r * flat, n))

    rr = lambda s: r0 + (r1 - r0) * s
    for i, L in enumerate(lens):
        dj = D[i] if i == 0 else (D[i - 1] + D[i]).normalized()
        add(J[i], dj, rr(acc / total) * (1.0 if i == 0 else 1.07))
        if i < len(lens) - 1:
            add(J[i] + D[i] * L * 0.5, D[i], rr((acc + L * 0.5) / total) * 0.96)
        else:
            add(J[i] + D[i] * L * 0.45, D[i], rr((acc + L * 0.45) / total))
            add(J[i] + D[i] * L * 0.80, D[i], r1 * 0.92)
            add(J[i] + D[i] * L * 0.95, D[i], r1 * 0.55)
        acc += L
    B.loft(rings, win, {grp: 1.0}, tip=J[-1] + D[-1] * (r1 * 0.12), cap_start=True)


def build_human_hand(B, side):
    O, U, V, Wb = hand_frame(side)
    grp, low = side + 'Hand', side + 'LowerArm'
    P = lambda u, v, w: O + U * u + V * v + Wb * w
    palm = [(-0.016, 0.0250, 0.0210, 0.0, 0.0), (0.008, 0.0270, 0.0198, 0.001, 0.0),
            (0.036, 0.0400, 0.0175, 0.003, 0.0), (0.064, 0.0450, 0.0155, 0.001, 0.0005),
            (0.084, 0.0440, 0.0130, 0.0, 0.001), (0.092, 0.0390, 0.0095, 0.0, 0.001)]
    rings = [ring(P(u, vo, wo), V, Wb, hw, ht, 12, expo=2.7) for u, hw, ht, vo, wo in palm]
    B.loft(rings, random.choice(W_SKIN), lambda i: {low: 0.6, grp: 0.4} if i == 0 else {grp: 1.0})
    for _, vo, bu, L, r, splay, flex in FINGERS:
        d0, _ = bend(U, V, splay)
        organic_digit(B, random.choice(W_SKIN), grp, P(bu - 0.006, vo, 0.0005), d0, -Wb,
                      (L * 0.44, L * 0.31, L * 0.25), flex, r, r * 0.80)
    d0 = (U * 0.50 + V * 0.78 - Wb * 0.36).normalized()
    organic_digit(B, random.choice(W_SKIN), grp, P(0.014, 0.018, -0.005), d0, (U - Wb * 0.25).normalized(),
                  (0.042, 0.034, 0.028), (0, 16, 14), 0.0150, 0.0092, n=8)


def mech_digit(B, grp, base, d0, target, lens, flex, r):
    J, D = chain(base, d0, target, lens, flex)
    for i, L in enumerate(lens):
        a, b = frame(D[i], target)
        g = r * 0.55
        last = i == len(lens) - 1
        p0, p1 = J[i] + D[i] * g, J[i + 1] - D[i] * (0.0 if last else g)
        prof = [(0.0, 0.70), (0.14, 1.0), (0.80, 0.90), (1.0, 0.62)] if last else [(0.0, 0.72), (0.14, 1.0), (0.86, 0.95), (1.0, 0.72)]
        rk = r * (1.0 - 0.07 * i)
        rings = [ring(p0.lerp(p1, t), a, b, rk * k, rk * k * 0.92, 8, expo=3.2, phase=0.5) for t, k in prof]
        B.loft(rings, random.choice(W_BRASS), {grp: 1.0})
        # dark hinge barrel across the joint
        hr = rk * 0.80
        barrel = [ring(J[i] + a * s * rk * 0.98, D[i], b, hr, hr, 8) for s in (-1.0, 1.0)]
        B.loft(barrel, random.choice(W_DARK), {grp: 1.0})


def build_mech_hand(B, side):
    O, U, V, Wb = hand_frame(side)
    grp = side + 'Hand'
    P = lambda u, v, w: O + U * u + V * v + Wb * w
    core = [(-0.004, 0.0250, 0.0150), (0.020, 0.0350, 0.0155), (0.070, 0.0415, 0.0145), (0.094, 0.0405, 0.0125)]
    B.loft([ring(P(u, 0.001, -0.001), V, Wb, hw, ht, 12, expo=3.4) for u, hw, ht in core], random.choice(W_DARK), {grp: 1.0})
    plate = [(0.004, 0.0265, 0.0105), (0.030, 0.0375, 0.0110), (0.066, 0.0435, 0.0105), (0.088, 0.0425, 0.0095)]
    B.loft([ring(P(u, 0.001, 0.0085), V, Wb, hw, ht, 12, expo=4.5) for u, hw, ht in plate], random.choice(W_BRASS), {grp: 1.0})
    for _, vo, bu, L, r, splay, flex in FINGERS:
        d0, _ = bend(U, V, splay)
        mech_digit(B, grp, P(bu, vo, 0.0005), d0, -Wb, (L * 0.44, L * 0.31, L * 0.25), flex, r * 1.10)
    d0 = (U * 0.50 + V * 0.78 - Wb * 0.36).normalized()
    mech_digit(B, grp, P(0.020, 0.024, -0.004), d0, (U - Wb * 0.25).normalized(), (0.038, 0.034, 0.028), (0, 16, 14), 0.0128)


# ---------------------------------------------------------------- hair
def build_hair(B):
    cap = BVHTree.FromBMesh(B.bm)
    C = Vector((0.0, 0.005, 1.655))

    def surf(p):
        d = (p - C).normalized()
        loc, nrm, _, _ = cap.ray_cast(C, d)
        if loc is None:
            return None
        if nrm.dot(d) < 0:
            nrm = -nrm
        return loc, nrm.normalized()

    def lock(theta, phi, L, w0, lift, flick, win, bias):
        th, ph = math.radians(theta), math.radians(phi)
        hit = surf(C + Vector((math.sin(th) * math.cos(ph), -math.cos(th) * math.cos(ph), math.sin(ph))))
        if hit is None:
            return False
        q, n = hit
        K = 6
        cs, ns = [], []
        for i in range(K + 1):
            s = i / K
            wb = min(1.0, max(0.0, (n.y - 0.25) / 0.5))
            wb = wb * wb * (3 - 2 * wb)
            g = Vector((0, 1, 0.30)).lerp(Vector((0, 0.25, -1.0)), wb)
            g = g + n.cross(g) * bias
            f = g - n * g.dot(n)
            f = f.normalized() if f.length > 1e-5 else Vector((0, 1, 0))
            h = -0.004 + lift * (1 - (1 - s) ** 2) + flick * s ** 3
            cs.append(q + n * h)
            ns.append(n.copy())
            nxt = surf(q + f * (L / K))
            if nxt is None:
                q = q + f * (L / K)
            else:
                q, n = nxt
        rings = []
        for i in range(K):
            s = i / K
            t = (cs[i + 1] - cs[max(i - 1, 0)]).normalized()
            a = ns[i].cross(t)
            a = a.normalized() if a.length > 1e-5 else Vector((1, 0, 0))
            b = t.cross(a).normalized()
            w = w0 * (0.32 + 0.68 * math.sin(math.pi * min(s / 0.3, 1.0) / 2)) * (1 - s) ** 0.50
            rings.append(ring(cs[i], a, b, w * 0.5, w * 0.17, 6))
        B.loft(rings, win, {'Head': 1.0}, tip=cs[K], cap_start=True)
        return True

    def rim(theta):
        """lowest elevation (deg) at which the cap is still hit for this azimuth"""
        th, last = math.radians(theta), 80.0
        for ph in range(80, -70, -2):
            r = math.radians(ph)
            if surf(C + Vector((math.sin(th) * math.cos(r), -math.cos(th) * math.cos(r), math.sin(r)))) is None:
                break
            last = ph
        return last

    spec = []                                    # theta, phi, L, w0, lift, flick, kind
    for th in (-54, -36, -18, 0, 18, 36, 54):
        spec.append((th, rim(th) + 5, 0.125, 0.048, 0.036, 0.006, 'front'))
    for th in (-45, -27, -9, 9, 27, 45):
        spec.append((th, rim(th) + 22, 0.118, 0.047, 0.030, 0.008, 'front'))
    for th in (-72, -36, 0, 36, 72):
        spec.append((th, 64, 0.110, 0.046, 0.022, 0.012, 'top'))
    for th in (-100, 20, 140):
        spec.append((th, 82, 0.100, 0.044, 0.018, 0.014, 'top'))
    for sgn in (-1, 1):
        for th in (70, 88, 106):
            for dp in (7, 26):
                spec.append((sgn * th, rim(sgn * th) + dp, 0.092, 0.042, 0.010, 0.014, 'side'))
    for th in (126, 148, 170, -168, -146, -124):
        spec.append((th, rim(th) + 34, 0.088, 0.042, 0.014, 0.026, 'back'))
    for th in (136, 160, -176, -152, -130):
        spec.append((th, rim(th) + 58, 0.090, 0.042, 0.016, 0.026, 'back'))
    for th in (150, 180, -150):
        spec.append((th, rim(th) + 78, 0.090, 0.044, 0.016, 0.022, 'back'))
    for th in (134, 157, 180, -157, -134):
        spec.append((th, rim(th) + 9, 0.062, 0.036, 0.006, 0.020, 'nape'))
    made = 0
    for th, ph, L, w0, lift, flick, kind in spec:
        if kind == 'front' and -40 <= th <= -10:
            win = random.choice(W_HAIR_WHITE)
        elif (kind == 'side' and abs(th) <= 70) or (kind == 'front' and th > 30) or random.random() < 0.16:
            win = random.choice(W_HAIR_GREY)
        else:
            win = random.choice(W_HAIR_DARK)
        made += lock(th + random.uniform(-4, 4), ph + random.uniform(-3, 3), L * random.uniform(0.86, 1.14),
                     w0 * random.uniform(0.9, 1.1), lift, flick * random.uniform(0.7, 1.3), win,
                     random.uniform(-0.30, 0.30))
    return made


# ---------------------------------------------------------------- run
hair = bpy.data.objects['SM_Faust_Hair']
B = Builder(hair, keep=lambda comp: len(comp) >= 400)
locks = build_hair(B)
print('REV hair locks', locks, 'verts', B.finish())

arm = bpy.data.objects['SM_Faust_ArmL_Human']
B = Builder(arm, keep=lambda comp: len(comp) > 24)
build_human_hand(B, 'Left')
print('REV left arm verts', B.finish())

mh = bpy.data.objects['SM_Faust_ArmR_Mech_Hand']
B = Builder(mh, keep=lambda comp: False)
build_mech_hand(B, 'Right')
print('REV mech hand verts', B.finish(sharp_deg=38))

bpy.ops.wm.save_mainfile()

out = os.environ.get('FAUST_PREVIEW_DIR')
if out:
    os.makedirs(out, exist_ok=True)
    sc = bpy.context.scene
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.display.shading.show_cavity = True
    sc.render.resolution_x = sc.render.resolution_y = 640
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'

    def shot(name, tgt, dirv, scale):
        cam.data.ortho_scale = scale
        t = Vector(tgt)
        loc = t + Vector(dirv).normalized() * 5
        cam.location = loc
        cam.rotation_euler = (t - loc).to_track_quat('-Z', 'Y').to_euler()
        sc.render.filepath = '%s/%s.png' % (out, name)
        bpy.ops.render.render(write_still=True)

    H = (0, 0, 1.64)
    for nm, d in (('head_front', (0, -1, 0)), ('head_side', (1, 0, 0)), ('head_back', (0, 1, 0)),
                  ('head_top', (0, -0.3, 1)), ('head_34', (1, -1, 0.4)), ('head_34r', (-1, -1, 0.4))):
        shot(nm, H, d, 0.46)
    for s, sx in (('L', 1), ('R', -1)):
        c = (sx * 0.575, 0, 0.855)
        shot('hand%s_front' % s, c, (0, -1, 0), 0.30)
        shot('hand%s_out' % s, c, (sx * 0.814, 0, 0.581), 0.30)
        shot('hand%s_palm' % s, c, (-sx * 0.814, -0.3, -0.581), 0.30)
        shot('hand%s_34' % s, c, (sx * 0.6, -1, 0.5), 0.30)
    shot('full_front', (0, 0, 0.9), (0, -1, 0), 2.1)
    shot('full_iso', (0, 0, 0.9), (0.6, -0.6, 0.75), 2.1)
