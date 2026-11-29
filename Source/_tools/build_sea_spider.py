# Giant sea spider (Pycnogonida, e.g. Colossendeis), 2026-11-23.  Own rig + SS_Idle / SS_Walk / SS_Search / SS_Attack / SS_Hit.
# Real animal: tiny slender trunk, 8 very long jointed legs (deep-sea species span ~70 cm), a long proboscis that
# pierces prey, an ocular tubercle with 4 eyes; deep-sea species are bright orange-red.
# Game version: leg span ~4 m, trunk held ~0.9 m above the floor, knees arching up to ~1.45 m.
# Pivot = ground under the trunk (z = 0), faces -Y (proboscis forward).  Crawler (CharacterMovement Walking).
# exec after mk.py, rig.py, horror.py, horror2.py, build_monster_motion_v5.py
import random
random.seed(97)
MAT_TAG = "SsX"
col = get_col("SeaSpider", clear=True)
for nm in ("SeaSpider_Rig", "SK_SeaSpider_Body"):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o, do_unlink=True)


def _m(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)
M_shell, M_joint, M_spine, M_eye, M_mouth = _m("M_SsX_Shell"), _m("M_SsX_Joint"), _m("M_SsX_Spine"), _m("M_SsX_Eye"), _m("M_SsX_Mouth")

BZ = 0.9                                                  # trunk height
PAIRS = [(-0.2, 48), (-0.07, 16), (0.07, -16), (0.2, -48)]   # (y of the lateral process, azimuth: + = forward)
JOINTS = [(0.12, BZ), (0.3, BZ + 0.05), (0.95, 1.45), (1.7, 0.55), (2.02, 0.0)]   # (outward r, z) along a leg


def leg_dir(side, az):
    a = math.radians(az); return Vector((side * math.cos(a), -math.sin(a), 0))


def leg_pt(side, y, az, r, z):
    return Vector((0, y, 0)) + leg_dir(side, az) * r + Vector((0, 0, z))


# ---------------- armature ----------------
bones = [("ss_root", (0, 0, 0), (0, 0.3, 0), None, False),
         ("ss_body", (0, 0.28, BZ), (0, -0.26, BZ), "ss_root", True),
         ("ss_prob_1", (0, -0.26, BZ), (0, -0.52, BZ - 0.04), "ss_body", True),
         ("ss_prob_2", (0, -0.52, BZ - 0.04), (0, -0.8, BZ - 0.1), "ss_prob_1", True),
         ("ss_abd", (0, 0.28, BZ), (0, 0.5, BZ + 0.08), "ss_body", True)]
for side, sx in (("l", 1), ("r", -1)):
    bones.append((f"ss_palp_{side}", (sx * 0.05, -0.24, BZ + 0.03), (sx * 0.14, -0.46, BZ + 0.06), "ss_body", True))
LEGS = []                                                   # (side_sign, pair, az, [4 bone names])
for side, sx in (("L", 1), ("R", -1)):
    for p, (y, az) in enumerate(PAIRS):
        pts = [leg_pt(sx, y, az, r, z) for r, z in JOINTS]
        names = []
        for k in range(4):
            nm = f"ss_leg{side}{p + 1}_{k + 1}"
            bones.append((nm, tuple(pts[k]), tuple(pts[k + 1]), names[-1] if names else "ss_body", True)); names.append(nm)
        LEGS.append((sx, p, az, names, pts))
rig = make_armature(col, "SeaSpider_Rig", bones, (0, 0, 0))

# ---------------- trunk, lateral processes, proboscis, ocular tubercle, abdomen ----------------
parts = []


def add(name, bm_, material):
    o_ = finish(col, name, bm_, material); parts.append(o_); return o_


trunk = tube([Vector((0, y, BZ + 0.01 * math.sin(y * 20))) for y in [0.3 - 0.58 * i / 30 for i in range(31)]],
             lambda u: 0.07 + 0.012 * abs(math.sin(u * math.pi * 4)), up=(0, 0, 1), sides=18)
body = finish(col, "SK_SeaSpider_Body", trunk, M_shell)
for sx, p, az, names, pts in LEGS:                               # lateral processes (trunk -> leg base)
    add(f"ss_proc_{sx}_{p}", tube([Vector((0, pts[0].y, BZ)), pts[0] + (pts[0] - Vector((0, pts[0].y, BZ))) * 0.2], lambda u: 0.058 - 0.01 * u, up=(0, 0, 1), sides=14), M_shell)
prob = tube(catmull([Vector((0, -0.24, BZ)), Vector((0, -0.42, BZ - 0.02)), Vector((0, -0.62, BZ - 0.06)), Vector((0, -0.8, BZ - 0.1))], 8),
            lambda u: 0.07 + 0.03 * math.sin(math.pi * min(1.0, u * 1.3)) - 0.035 * u, up=(0, 0, 1), sides=18)
add("ss_proboscis", prob, M_shell)
for k in range(3):                                               # tri-radiate lips at the proboscis tip
    a = k / 3 * math.tau + math.pi / 2
    add(f"ss_lip_{k}", uvsphere(1.0, T(0.025 * math.cos(a), -0.81, BZ - 0.1 + 0.025 * math.sin(a)) @ Matrix.Diagonal((0.02, 0.015, 0.02, 1)), 10, 6), M_mouth)
add("ss_tubercle", lathe([(0.0, 0.0), (0.04, 0.0), (0.03, 0.06), (0.012, 0.1), (0.0, 0.105)], 16, T(0, -0.18, BZ + 0.05)), M_shell)
for k in range(4):
    a = (k + 0.5) / 4 * math.tau
    add(f"ss_eye_{k}", uvsphere(0.011, T(0.026 * math.cos(a), -0.18 + 0.026 * math.sin(a), BZ + 0.12), 10, 6), M_eye)
add("ss_abdomen", tube([Vector((0, 0.28, BZ)), Vector((0, 0.4, BZ + 0.04)), Vector((0, 0.5, BZ + 0.08))], lambda u: 0.045 * (1 - 0.6 * u), up=(0, 0, 1), sides=12), M_shell)
for side, sx in (("l", 1), ("r", -1)):
    add(f"ss_palpm_{side}", tube(catmull([Vector((sx * 0.05, -0.24, BZ + 0.03)), Vector((sx * 0.11, -0.36, BZ + 0.07)), Vector((sx * 0.14, -0.46, BZ + 0.06))], 6),
                                  lambda u: 0.014 * (1 - 0.5 * u), up=(0, 0, 1), sides=8), M_joint)
bpy.ops.object.select_all(action="DESELECT")
for o_ in [body] + parts: o_.select_set(True)
bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
subdivide_displace(body, levels=0, lumps=0.004, lump_scale=8, wrinkle=0.0015, wrinkle_scale=60, seed=2)
body.parent = rig; body.matrix_parent_inverse = Matrix.Identity(4); bpy.context.view_layer.update()
distance_weights(body, rig, ["ss_body", "ss_prob_1", "ss_prob_2", "ss_abd", "ss_palp_l", "ss_palp_r"], falloff=3.0, top=2)

# ---------------- legs: knobbly jointed tubes with spines and a terminal claw ----------------
for sx, p, az, names, pts in LEGS:
    path = catmull(pts, 14)
    n = len(path)
    seglen = [0.0]
    for a_, b_ in zip(path, path[1:]): seglen.append(seglen[-1] + (b_ - a_).length)
    Ltot = seglen[-1]
    jfr = []
    acc = 0.0
    for a_, b_ in zip(pts, pts[1:]): acc += (b_ - a_).length; jfr.append(acc)
    def rad(u, jfr=jfr, Ltot=Ltot):
        d = u * Ltot
        r = 0.052 - 0.034 * u ** 1.2
        for jd in jfr[:-1]:
            r += 0.016 * math.exp(-((d - jd) / 0.045) ** 2)          # joint knobs
        if u > 0.96: r *= max(0.25, (1 - u) / 0.04)
        return r
    leg = tube(path, rad, up=(0, 0, 1), sides=12)
    for k in range(9):                                            # spines along femur / tibia
        t_ = 0.25 + 0.55 * k / 8; i = int(t_ * (n - 1))
        d_ = (path[min(n - 1, i + 1)] - path[i]).normalized()
        out = (d_.cross(Vector((0, 0, 1))) * (1 if k % 2 else -1) + Vector((0, 0, 0.6))).normalized()
        sp = needle(0.006, 0.05 + 0.02 * random.random(), (0, 0, 0), 0, 0, 0.25, segs=4)
        xf(sp, T(*(path[i] + out * rad(t_) * 0.8)) @ out.to_track_quat("Z", "Y").to_matrix().to_4x4())
        tmp = bpy.data.meshes.new("_s"); sp.to_mesh(tmp); sp.free(); leg.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    claw = needle(0.007, 0.07, (0, 0, 0), 0, 0, 0.6, segs=5)
    dd = (pts[4] - pts[3]).normalized()
    xf(claw, T(*(pts[4] - dd * 0.02)) @ dd.to_track_quat("Z", "Y").to_matrix().to_4x4())
    tmp = bpy.data.meshes.new("_c"); claw.to_mesh(tmp); claw.free(); leg.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    o_ = finish(col, "_leg", leg, M_shell)
    o_.parent = rig; o_.matrix_parent_inverse = Matrix.Identity(4); bpy.context.view_layer.update()
    distance_weights(o_, rig, names, falloff=3.0, top=2)
    base = pts[0].copy()
    blend_region(o_, "ss_body", lambda c, b=base: max(0.0, min(1.0, 1 - (c - b).length / 0.1)))
    bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); o_.select_set(True)
    bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
mod = body.modifiers.new("Armature", "ARMATURE"); mod.object = rig


# ---------------- shaders ----------------
def shell_shader(mat):
    nb = NB(mat)
    sep = nb.n("ShaderNodeSeparateXYZ"); nb.L(nb.obj, sep.inputs[0])
    mott = nb.noise(6.0, 6, 0.6)
    c = nb.ramp(mott.outputs["Fac"], [(0.3, (0.42, 0.07, 0.02)), (0.55, (0.62, 0.16, 0.03)), (0.75, (0.5, 0.1, 0.03))]).outputs[0]
    pores = nb_map(nb, nb.voronoi(140.0, "F1").outputs["Distance"], 0.05, 0.15, 1.0, 0.0)
    c = nb.mix(c, (0.2, 0.03, 0.01), nb.math("MULTIPLY", pores, 0.5))
    low = nb_map(nb, sep.outputs["Z"], 0.25, 0.0)                     # pale worn leg tips
    c = nb.mix(c, (0.75, 0.55, 0.42), nb.math("MULTIPLY", low, 0.55))
    grime = nb_map(nb, nb.noise(2.0, 4).outputs["Fac"], 0.55, 0.7)
    c = nb.mix(c, (0.12, 0.05, 0.03), nb.math("MULTIPLY", grime, 0.45))
    h = nb.math("ADD", nb.math("MULTIPLY", mott.outputs["Fac"], 0.4), nb.math("MULTIPLY", pores, -0.5), clamp=False)
    nb_finish_full(nb, c, 0.38, h, bump=0.4, dist=0.004, spec=0.55)
    mat.diffuse_color = (0.55, 0.12, 0.03, 1)


shell_shader(M_shell)
simple_shader(M_joint, (0.7, 0.3, 0.1), 0.4, noise_scale=40, var=0.3, bump=0.2)
simple_shader(M_spine, (0.85, 0.7, 0.55), 0.3, noise_scale=60, var=0.2)
simple_shader(M_eye, (0.01, 0.01, 0.01), 0.05, var=0.1, emit=(0.3, 0.05, 0.02), emit_strength=0.5)
flesh_shader(M_mouth, (0.25, 0.04, 0.03))
for m_ in bpy.data.materials:
    if m_.name.startswith("M_SsX_"): m_.use_fake_user = True

# ---------------- animation ----------------
Zv = Vector((0, 0, 1))


def leg_rot(R, sx, names, az, sweep, lift, knee=0.0, curl=0.0):
    """sweep: about +Z (+ = toward the back for both sides), lift: raise the whole leg, knee: bend at femur/tibia
    (+ = knee higher / foot pulled in), curl: tarsus curls inward."""
    o = leg_dir(sx, az); la = o.cross(Zv)               # + rotation about la lifts the leg
    back = Vector((0, 1, 0))
    sgn = 1.0 if o.cross(back).z > 0 else -1.0          # sign so that + sweep moves the leg toward +Y (back)
    R[names[0]] = wq(rig, names[0], Zv, sgn * sweep) @ wq(rig, names[0], la, lift)
    R[names[1]] = wq(rig, names[1], la, knee)
    R[names[2]] = wq(rig, names[2], la, -1.3 * knee)
    R[names[3]] = wq(rig, names[3], la, -curl + 0.3 * knee)


GROUP_A = {("L", 0), ("R", 1), ("L", 2), ("R", 3)}      # alternating tetrapod gait


# SS_Walk: 48f (2 s) slow alternating-tetrapod gait with a slight metachronal lag, duty 0.7, stance feet planted
c_ = Clip(rig, "SS_Walk", 48)
SW, LF, DUTY = math.radians(13), math.radians(14), 0.7
for f, t, _ in c_.frames():
    R = {}
    for sx, p, az, names, pts in LEGS:
        side = "L" if sx > 0 else "R"
        ph = (t + (0.0 if (side, p) in GROUP_A else 0.5) + 0.06 * p) % 1.0
        if ph < DUTY: sw = -SW + 2 * SW * ph / DUTY; lf = 0.0; kn = 0.0
        else:
            q = (ph - DUTY) / (1 - DUTY); sw = SW - 2 * SW * ease(q); lf = LF * math.sin(math.pi * q); kn = math.radians(10) * math.sin(math.pi * q)
        leg_rot(R, sx, names, az, sw, lf, knee=kn, curl=math.radians(8) * math.sin(math.pi * max(0.0, (ph - DUTY) / (1 - DUTY))) if ph >= DUTY else 0.0)
    bob = math.sin(math.tau * 2 * t)
    R["ss_body"] = wq(rig, "ss_body", Y, math.radians(1.5) * math.sin(math.tau * t)) @ wq(rig, "ss_body", Z, math.radians(2) * math.sin(math.tau * t + 0.5))
    R["ss_prob_1"] = wq(rig, "ss_prob_1", X, math.radians(3) * math.sin(math.tau * 2 * t))
    for s_ in ("l", "r"):
        R[f"ss_palp_{s_}"] = wq(rig, f"ss_palp_{s_}", X, math.radians(10) * math.sin(math.tau * 2 * t + (0 if s_ == "l" else 2)))
    c_.key(f, R, "ss_root", (0, 0, 0.015 * bob))
c_.done()
# SS_Idle: 96f - standing, two single-leg taps, palps and proboscis twitch, slow body sway
c_ = Clip(rig, "SS_Idle", 96)
for f, t, _ in c_.frames():
    R = {}
    for sx, p, az, names, pts in LEGS:
        side = "L" if sx > 0 else "R"
        tap = bump(t, 0.3, 0.07) if (side, p) == ("L", 0) else bump(t, 0.72, 0.07) if (side, p) == ("R", 2) else 0.0
        leg_rot(R, sx, names, az, math.radians(3) * math.sin(math.tau * t + p), math.radians(18) * tap, knee=math.radians(12) * tap)
    R["ss_body"] = wq(rig, "ss_body", Z, math.radians(4) * math.sin(math.tau * t)) @ wq(rig, "ss_body", X, math.radians(2) * math.sin(math.tau * 2 * t))
    R["ss_prob_1"] = wq(rig, "ss_prob_1", Z, math.radians(6) * math.sin(math.tau * 2 * t + 1)) @ wq(rig, "ss_prob_1", X, math.radians(4) * math.sin(math.tau * 3 * t))
    for s_ in ("l", "r"):
        R[f"ss_palp_{s_}"] = wq(rig, f"ss_palp_{s_}", X, math.radians(16) * math.sin(math.tau * 3 * t + (0 if s_ == "l" else 1.7)))
    c_.key(f, R, "ss_root", (0, 0, 0.02 * math.sin(math.tau * 2 * t)))
c_.done()
# SS_Search: 96f - the front pair rises and probes the water like antennae, body turns to scan
c_ = Clip(rig, "SS_Search", 96)
for f, t, _ in c_.frames():
    R = {}
    for sx, p, az, names, pts in LEGS:
        if p == 0:
            ph = math.tau * (2 * t) + (0 if sx > 0 else 1.6)
            leg_rot(R, sx, names, az, math.radians(18) * math.sin(ph), math.radians(55) + math.radians(12) * math.sin(ph * 1.5),
                    knee=-math.radians(25), curl=math.radians(15) * math.sin(ph + 1))
        else:
            leg_rot(R, sx, names, az, math.radians(2) * math.sin(math.tau * t + p), 0.0)
    R["ss_body"] = wq(rig, "ss_body", Z, math.radians(14) * math.sin(math.tau * t)) @ wq(rig, "ss_body", X, -math.radians(6))
    R["ss_prob_1"] = wq(rig, "ss_prob_1", X, -math.radians(8) + math.radians(5) * math.sin(math.tau * 2 * t))
    for s_ in ("l", "r"):
        R[f"ss_palp_{s_}"] = wq(rig, f"ss_palp_{s_}", X, math.radians(20) * math.sin(math.tau * 4 * t + (0 if s_ == "l" else 1)))
    c_.key(f, R, "ss_root", (0, 0, 0.05))
c_.done()
# SS_Attack: 36f one-shot - rears the front legs (1-9), lunges ~0.8 m forward, front legs sweep in to pin (12-16),
#            proboscis stabs down-forward (STAB @ 15), holds, releases
c_ = Clip(rig, "SS_Attack", 36, loop=False)
for f, t, i in c_.frames():
    R = {}
    rear = ease(i / 8) * (1 - ease((i - 10) / 5))
    pin = ease((i - 10) / 5) * (1 - ease((i - 26) / 10))
    stab = ease((i - 12) / 3) * (1 - ease((i - 22) / 10))
    for sx, p, az, names, pts in LEGS:
        if p == 0:
            leg_rot(R, sx, names, az, -math.radians(25) * rear + math.radians(10) * pin, math.radians(60) * rear - math.radians(10) * pin,
                    knee=-math.radians(20) * rear + math.radians(35) * pin, curl=math.radians(40) * pin)
        else:
            leg_rot(R, sx, names, az, math.radians(6) * rear * (1 if p > 1 else 0.5), 0.0, knee=-math.radians(8) * pin)
    R["ss_body"] = wq(rig, "ss_body", X, -math.radians(14) * rear + math.radians(16) * pin)
    R["ss_prob_1"] = wq(rig, "ss_prob_1", X, math.radians(25) * stab)
    R["ss_prob_2"] = wq(rig, "ss_prob_2", X, math.radians(15) * stab)
    c_.key(f, R, "ss_root", (0, -0.8 * ease((i - 8) / 7) * (1 - 0.3 * ease((i - 24) / 12)), 0.15 * rear - 0.12 * pin))
c_.done()
# SS_Hit: 30f one-shot - legs buckle, the trunk drops and jerks back, legs splay, slow recovery
c_ = Clip(rig, "SS_Hit", 30, loop=False)
for f, t, i in c_.frames():
    R = {}
    j_ = ease(i / 3) * (1 - ease((i - 6) / 20))
    for sx, p, az, names, pts in LEGS:
        jit = math.sin(i * 1.9 + p * 2 + sx) * j_
        leg_rot(R, sx, names, az, math.radians(6) * jit, -math.radians(10) * j_, knee=math.radians(22) * j_, curl=math.radians(25) * j_)
    R["ss_body"] = wq(rig, "ss_body", X, math.radians(10) * j_) @ wq(rig, "ss_body", Y, math.radians(8) * j_ * math.sin(i))
    R["ss_prob_1"] = wq(rig, "ss_prob_1", X, -math.radians(20) * j_)
    c_.key(f, R, "ss_root", (0, 0.35 * ease(i / 4) * (1 - ease((i - 10) / 18)), -0.18 * j_))
c_.done()
_a = bpy.data.actions["SS_Walk"]; rig.animation_data.action = _a
if len(_a.slots): rig.animation_data.action_slot = _a.slots[0]

SS_INFO = {"tris": sum(len(p.vertices) - 2 for p in body.data.polygons), "bones": len(rig.data.bones),
           "unweighted": sum(1 for v in body.data.vertices if not v.groups), "mats": [m.name for m in body.data.materials],
           "dims": tuple(round(d, 2) for d in body.dimensions)}
print("SS_INFO", SS_INFO)
