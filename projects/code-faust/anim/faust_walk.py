"""Faust walk cycle generator (in place, 24 fps).

Run on the working copy:
    blender -b ~/dev/Blender/Faust-Walk.blend --python faust_walk.py
Set FAUST_PREVIEW_DIR to also render side/iso preview frames (not saved to the .blend).

Conventions (armature space): character faces -Y, left side is +X, Z is up.
Rotations are applied about WORLD axes at each bone head, parents first, so they
compose by simple addition. About +X: legs/arms swing backward, spine leans forward,
feet pitch toes-down. Feet are solved with an analytic two-bone IK per frame, so a
planted foot keeps one fixed ground contact (heel -> flat -> ball roll-over).
"""
import bpy, math, os
from mathutils import Matrix, Vector

# ---- parameters -----------------------------------------------------------
N = 26                      # frames per cycle (two steps); keys 1..N+1, last == first
FPS = 24
ST = 0.62                   # stance fraction of one foot's cycle
TR = 0.66                   # ground travel of a planted foot during stance (m)
LIFT = 0.07                 # swing foot clearance (m)
A_STRIKE, A_TOEOFF = -10.0, 28.0   # foot pitch at heel strike / toe-off (deg, toes-down +)
HEEL = (-0.065, -0.104)     # (forward, up) of heel contact relative to ankle
BALL = (0.122, -0.104)      # ball-of-foot contact
BOB_TOP, BOB_DIP = -0.004, 0.040   # hip height delta at passing / extra dip at double support
PELVIS_YAW, PELVIS_ROLL = 4.0, 3.0
LEAN = dict(Spine=3.0, Chest=3.0, Neck=-2.0, Head=-3.0)
ARM_ADD = 23.0              # bring A-pose arms down toward vertical
SWING_L, SWING_R = 20.0, 12.0      # human arm / heavier mechanical arm
ACTION = 'Faust_Walk'
# ---------------------------------------------------------------------------

rig = bpy.data.objects['Faust_Rig']
arm = rig.data
sc = bpy.context.scene
order = [b.name for b in arm.bones]          # parents precede children
AX = {'x': (1, 0, 0), 'y': (0, 1, 0), 'z': (0, 0, 1)}
rad = math.radians
sm = lambda t: (lambda t: t * t * (3 - 2 * t))(max(0.0, min(1.0, t)))


def update():
    bpy.context.view_layer.update()


def rotw(name, axis, deg):
    pb = rig.pose.bones[name]
    h = pb.head.copy()
    M = Matrix.Translation(h) @ Matrix.Rotation(rad(deg), 4, AX[axis]) @ Matrix.Translation(-h)
    pb.matrix = M @ pb.matrix
    update()


def reset():
    for pb in rig.pose.bones:
        pb.rotation_mode = 'QUATERNION'
        pb.location = (0, 0, 0)
        pb.rotation_quaternion = (1, 0, 0, 0)
    update()


def rest_angle(bone):
    d = bone.tail_local - bone.head_local
    return math.atan2(d.y, -d.z)             # from straight down, +y positive


def contact_xf(p, a):
    pf, pz = p
    return (pf * math.cos(a) + pz * math.sin(a), -pf * math.sin(a) + pz * math.cos(a))


aS, aT = rad(A_STRIKE), rad(A_TOEOFF)
fH_s, _ = contact_xf(HEEL, aS)
fB_t, _ = contact_xf(BALL, aT)
SOLE = BALL[0] - HEEL[0]
HH0 = 0.5 * (TR - SOLE + fH_s + fB_t)        # heel ground position at strike (symmetric reach)
V_FRAME = TR / (ST * N)                      # ground speed, m per frame


def stance(u):
    """ankle (forward, height, pitch rad) for stance fraction u in [0,1]"""
    if u < 0.18:
        a = aS * (1 - sm(u / 0.18))
    elif u < 0.55:
        a = 0.0
    else:
        a = aT * ((u - 0.55) / 0.45) ** 1.6
    if u < 0.55:
        fc = HH0 - TR * u
        cf, cz = contact_xf(HEEL, a)
    else:
        fc = (HH0 - TR * 0.55 + SOLE) - TR * (u - 0.55)
        cf, cz = contact_xf(BALL, a)
    return fc - cf, -cz, a


def foot(p):
    """ankle (forward, height, pitch) for foot phase p in [0,1): 0 = heel strike"""
    if p < ST:
        return stance(p / ST)
    w = (p - ST) / (1 - ST)
    f0, z0, a0 = stance(1.0)
    f1, z1, a1 = stance(0.0)
    nsw = (1 - ST) * N
    m = -V_FRAME * nsw * 0.6                 # keep drifting back a little at both ends
    h00, h10, h01, h11 = 2*w**3-3*w**2+1, w**3-2*w**2+w, -2*w**3+3*w**2, w**3-w**2
    f = h00 * f0 + h10 * m + h01 * f1 + h11 * m
    z = z0 + (z1 - z0) * sm(w) + LIFT * math.sin(math.pi * w ** 0.85)
    a = a1 + (a0 - a1) * (1 - sm(w)) ** 1.2
    return f, z, a


L1 = (arm.bones['LeftLowerLeg'].head_local - arm.bones['LeftUpperLeg'].head_local).length
L2 = (arm.bones['LeftFoot'].head_local - arm.bones['LeftLowerLeg'].head_local).length
TH_R = rest_angle(arm.bones['LeftUpperLeg'])
SH_R = rest_angle(arm.bones['LeftLowerLeg'])
clamped = 0


def solve_leg(side, ankle):
    global clamped
    up, lo, ft = side + 'UpperLeg', side + 'LowerLeg', side + 'Foot'
    pb = rig.pose.bones[up]
    M = pb.bone.matrix_local.copy()
    M.translation = pb.head
    pb.matrix = M                           # drop the pelvis yaw/roll the thigh inherited
    update()
    hy, hz = pb.head.y, pb.head.z
    f, z, a = ankle
    dy, dz = -f - hy, hz - z
    d = math.hypot(dy, dz)
    if d > (L1 + L2) * 0.998:
        d = (L1 + L2) * 0.998
        clamped += 1
    cosb = max(-1.0, min(1.0, (d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2)))
    beta = math.acos(cosb)
    psi = math.atan2(dy, dz)
    delta = math.atan2(L2 * math.sin(beta), L1 + L2 * math.cos(beta))
    th1 = psi - delta
    th2 = th1 + beta
    rotw(up, 'x', math.degrees(th1 - TH_R))
    rotw(lo, 'x', math.degrees((th2 - SH_R) - (th1 - TH_R)))
    rotw(ft, 'x', math.degrees(a - (th2 - SH_R)))


LEG = {'LeftUpperLeg', 'LeftLowerLeg', 'LeftFoot', 'LeftToes',
       'RightUpperLeg', 'RightLowerLeg', 'RightFoot', 'RightToes'}


def build_frame(k):
    phi = (k % N) / N
    c, s = math.cos(2 * math.pi * phi), math.sin(2 * math.pi * phi)
    reset()
    # pelvis
    bob = BOB_TOP - BOB_DIP * (0.5 + 0.5 * math.cos(4 * math.pi * phi))
    pb = rig.pose.bones['Hips']
    pb.matrix = Matrix.Translation((0, 0, bob)) @ pb.matrix
    update()
    rotw('Hips', 'z', -PELVIS_YAW * c)
    rotw('Hips', 'y', -PELVIS_ROLL * s)
    # legs
    solve_leg('Left', foot(phi % 1.0))
    solve_leg('Right', foot((phi + 0.5) % 1.0))
    # upper body, parents first
    ops = {
        'Spine': [('z', 5 * c), ('y', 0.6 * PELVIS_ROLL * s), ('x', LEAN['Spine'])],
        'Chest': [('z', 4 * c), ('y', 0.4 * PELVIS_ROLL * s), ('x', LEAN['Chest'])],
        'Neck': [('z', -2 * c), ('x', LEAN['Neck'])],
        'Head': [('z', -3 * c), ('x', LEAN['Head'])],
        'LeftUpperArm': [('y', ARM_ADD), ('x', SWING_L * c)],
        'RightUpperArm': [('y', -ARM_ADD), ('x', -SWING_R * c)],
        'LeftLowerArm': [('x', -(8 + 16 * 0.5 * (1 - c)))],
        'RightLowerArm': [('x', -(18 + 8 * 0.5 * (1 + c)))],
    }
    for b in order:
        if b in LEG or b == 'Hips':
            continue
        for axis, deg in ops.get(b, []):
            rotw(b, axis, deg)


def main():
    global clamped
    if rig.animation_data is None:
        rig.animation_data_create()
    old = bpy.data.actions.get(ACTION)
    if old:
        rig.animation_data.action = None
        bpy.data.actions.remove(old)
    act = bpy.data.actions.new(ACTION)
    rig.animation_data.action = act
    for k in range(N + 1):
        frame = 1 + k
        build_frame(k)
        for pb in rig.pose.bones:
            pb.keyframe_insert('rotation_quaternion', frame=frame, group=pb.name)
            pb.keyframe_insert('location', frame=frame, group=pb.name)
    act.use_fake_user = True
    act.use_frame_range = True
    act.frame_start, act.frame_end = 1, N + 1
    act['fps'] = FPS
    act['loop'] = True
    act['duration_s'] = N / FPS
    act['cycle_length_m'] = TR / ST
    act['root_speed_mps'] = (TR / ST) / (N / FPS)
    act['note'] = 'In place. Frame N+1 equals frame 1 (loop seam). Heel strike L at frame 1, R at frame %d.' % (1 + N // 2)
    sc.render.fps = FPS
    sc.frame_start, sc.frame_end = 1, N + 1
    sc.frame_set(1)
    print('GEN legs L1=%.3f L2=%.3f clamped=%d cycle=%.3fm speed=%.3fm/s' %
          (L1, L2, clamped, TR / ST, (TR / ST) / (N / FPS)))
    bpy.ops.wm.save_mainfile()


main()

# ---- optional preview (after saving; not stored in the .blend) -------------
out = os.environ.get('FAUST_PREVIEW_DIR')
if out:
    os.makedirs(out, exist_ok=True)
    sc.render.engine = 'BLENDER_WORKBENCH'
    sc.display.shading.light = 'STUDIO'
    sc.display.shading.color_type = 'TEXTURE'
    sc.render.resolution_x, sc.render.resolution_y = 480, 600
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    sc.collection.objects.link(cam)
    sc.camera = cam
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 2.3
    bpy.ops.mesh.primitive_plane_add(size=3, location=(0, 0, -0.002))
    views = {'side': Vector((6, 0, 0.9)), 'iso': Vector((0, 0, 0.9)) + 6 * Vector(
        (math.cos(rad(55)) * 0.7071, -math.cos(rad(55)) * 0.7071, math.sin(rad(55))))}
    for f in range(1, N + 2):
        sc.frame_set(f)
        for name, loc in views.items():
            cam.location = loc
            cam.rotation_euler = (Vector((0, 0, 0.9)) - loc).to_track_quat('-Z', 'Y').to_euler()
            sc.render.filepath = '%s/%s_%02d.png' % (out, name, f)
            bpy.ops.render.render(write_still=True)
