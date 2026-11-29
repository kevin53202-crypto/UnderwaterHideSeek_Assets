# Giant crown-of-thorns starfish (Acanthaster), 2026-11-23.  Own rig + SF_Idle / SF_Walk / SF_Search / SF_Attack / SF_Hit.
# Real animal: 13-21 arms, body covered in long venomous spines (purple / red with pale tips), rows of orange tube feet
# underneath; glides over the reef on its tube feet with the arm tips raised, and smothers prey by arching over it
# and everting its stomach.
# Game version: 15 arms, ~3 m across.  Pivot = ground under the disc centre (z = 0); arm 1 points forward (-Y).
# exec after mk.py, rig.py, horror.py, horror2.py, build_monster_motion_v5.py
import random
random.seed(167)
MAT_TAG = "SfX"
col = get_col("GiantStarfish", clear=True)
for nm in ("GiantStarfish_Rig", "SK_GiantStarfish_Body"):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o, do_unlink=True)


def _m(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)
M_skin, M_spine, M_feet, M_madre = _m("M_SfX_Skin"), _m("M_SfX_Spine"), _m("M_SfX_Feet"), _m("M_SfX_Madreporite")
NARM, NB_ = 15, 4
R_DISC, R_TIP = 0.5, 1.5
Zv = Vector((0, 0, 1))


def arm_dir(i):
    a = -math.pi / 2 + i / NARM * math.tau                         # arm 0 toward -Y
    return Vector((math.cos(a), math.sin(a), 0))


def arm_pt(i, r):
    u = (r - R_DISC * 0.6) / (R_TIP - R_DISC * 0.6)
    z = 0.2 - 0.17 * max(0.0, u) ** 0.8 + 0.04 * math.sin(math.pi * max(0.0, min(1.0, u)))   # arches, then tips touch down
    return arm_dir(i) * r + Vector((0, 0, z))


# ---------------- armature ----------------
bones = [("sf_root", (0, 0, 0), (0, 0.3, 0), None, False), ("sf_disc", (0, 0, 0.12), (0, -0.3, 0.16), "sf_root", True)]
ARMS = []
for i in range(NARM):
    rs = [R_DISC * 0.6 + (R_TIP - R_DISC * 0.6) * j / NB_ for j in range(NB_ + 1)]
    names = []
    for j in range(NB_):
        nm = f"sf_arm{i + 1:02d}_{j + 1}"
        bones.append((nm, tuple(arm_pt(i, rs[j])), tuple(arm_pt(i, rs[j + 1])), names[-1] if names else "sf_disc", True)); names.append(nm)
    ARMS.append(names)
rig = make_armature(col, "GiantStarfish_Rig", bones, (0, 0, 0))

# ---------------- disc + arms (one mesh: disc dome, flattened tapering arms) ----------------
disc = lathe([(0.0, 0.3), (0.2, 0.29), (0.38, 0.25), (0.55, 0.17), (0.6, 0.06), (0.55, 0.0), (0.0, 0.0)], 60)
body = finish(col, "SK_GiantStarfish_Body", disc, M_skin)
parts = []


def add(name, bm_, material):
    o_ = finish(col, name, bm_, material); parts.append(o_); return o_


for i in range(NARM):
    d = arm_dir(i); side = Zv.cross(d)
    N = 40; SIDES = 16
    bm = bmesh.new(); rings = []
    for k in range(N):
        u = k / (N - 1); r = R_DISC * 0.55 + (R_TIP - R_DISC * 0.55) * u
        c = arm_pt(i, r)
        w = 0.15 * (1 - u) ** 0.7 + 0.025; h = w * 0.62
        ring = []
        for s in range(SIDES):
            a = s / SIDES * math.tau
            lump = 1 + 0.06 * math.sin(k * 1.7 + s * 2.3 + i)
            ring.append(bm.verts.new(c + side * math.cos(a) * w * lump + Zv * (math.sin(a) * h * lump * (1.0 if math.sin(a) > 0 else 0.55))))
        rings.append(ring)
    for k in range(N - 1):
        for s in range(SIDES):
            bm.faces.new((rings[k][s], rings[k][(s + 1) % SIDES], rings[k + 1][(s + 1) % SIDES], rings[k + 1][s]))
    bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
    add(f"sf_armm_{i}", bm, M_skin)
bpy.ops.object.select_all(action="DESELECT")
for o_ in [body] + parts: o_.select_set(True)
bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
subdivide_displace(body, levels=0, lumps=0.01, lump_scale=5, wrinkle=0.003, wrinkle_scale=40, seed=6)
body.parent = rig; body.matrix_parent_inverse = Matrix.Identity(4); bpy.context.view_layer.update()
distance_weights(body, rig, ["sf_disc"] + [b for a in ARMS for b in a], falloff=3.0, top=2)
blend_region(body, "sf_disc", lambda c: max(0.0, min(1.0, 1 - (math.hypot(c.x, c.y) - 0.35) / 0.2)))

# spines (venomous, long, pointing up-out), tube feet (underside), madreporite
spines = bmesh.new(); feet = bmesh.new()
for i in range(NARM):
    d = arm_dir(i); side = Zv.cross(d)
    for k in range(22):
        u = (k + 0.5) / 22; r = R_DISC * 0.6 + (R_TIP - R_DISC * 0.6) * u
        c = arm_pt(i, r); w = 0.15 * (1 - u) ** 0.7 + 0.025
        for lat in (-1, 0, 1):
            if lat == 0 and k % 2: continue
            n = (Zv * 1.0 + side * lat * 0.9 + d * 0.15).normalized()
            p = c + side * lat * w * 0.75 + Zv * w * 0.55 * (1 if lat == 0 else 0.55)
            L = (0.17 * (1 - 0.5 * u) + 0.03) * random.uniform(0.75, 1.15)
            sp = needle(0.012 * (1 - 0.4 * u), L, (0, 0, 0), 0, 0, 0.2, segs=4)
            xf(sp, T(*p) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4())
            tmp = bpy.data.meshes.new("_s"); sp.to_mesh(tmp); sp.free(); spines.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        for lat in (-1, 1):                                            # two rows of tube feet in the ambulacral groove
            fp = c + side * lat * w * 0.28 - Zv * w * 0.3
            ft = cyl(0.012, 0.05, 8, (0, 0, 0), T(*(fp - Zv * 0.02)))
            tmp = bpy.data.meshes.new("_f"); ft.to_mesh(tmp); ft.free(); feet.from_mesh(tmp); bpy.data.meshes.remove(tmp)
for k in range(70):                                                    # spines on the disc
    a = random.uniform(0, math.tau); rr = math.sqrt(random.random()) * 0.5
    z = 0.3 - 0.13 * (rr / 0.55) ** 2 * 1.0
    p = Vector((rr * math.cos(a), rr * math.sin(a), z)); n = (Zv + Vector((math.cos(a), math.sin(a), 0)) * rr).normalized()
    sp = needle(0.013, random.uniform(0.12, 0.2), (0, 0, 0), 0, 0, 0.2, segs=4)
    xf(sp, T(*p) @ n.to_track_quat("Z", "Y").to_matrix().to_4x4())
    tmp = bpy.data.meshes.new("_s"); sp.to_mesh(tmp); sp.free(); spines.from_mesh(tmp); bpy.data.meshes.remove(tmp)
for bm_, mt, nmx in ((spines, M_spine, "_spines"), (feet, M_feet, "_feet")):
    o_ = finish(col, nmx, bm_, mt)
    o_.parent = rig; o_.matrix_parent_inverse = Matrix.Identity(4); bpy.context.view_layer.update()
    distance_weights(o_, rig, ["sf_disc"] + [b for a in ARMS for b in a], falloff=3.0, top=2)
    bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); o_.select_set(True)
    bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
rigid_bm_to_group(body, cyl(0.06, 0.02, 20, (0, 0, 0), T(0.18, 0.1, 0.285)), M_madre, "sf_disc")
mod = body.modifiers.new("Armature", "ARMATURE"); mod.object = rig


# ---------------- shaders ----------------
def star_skin(mat):
    nb = NB(mat)
    mott = nb.noise(4.0, 6, 0.6)
    c = nb.ramp(mott.outputs["Fac"], [(0.3, (0.22, 0.05, 0.12)), (0.55, (0.38, 0.1, 0.18)), (0.75, (0.3, 0.12, 0.22))]).outputs[0]
    plates = nb_map(nb, nb.voronoi(40.0, "F1").outputs["Distance"], 0.1, 0.3, 1.0, 0.0)
    c = nb.mix(c, (0.55, 0.22, 0.2), nb.math("MULTIPLY", plates, 0.35))
    pap = nb_map(nb, nb.voronoi(150.0, "F1").outputs["Distance"], 0.05, 0.15, 1.0, 0.0)
    c = nb.mix(c, (0.1, 0.02, 0.05), nb.math("MULTIPLY", pap, 0.5))
    h = nb.math("ADD", nb.math("MULTIPLY", plates, 0.5), nb.math("MULTIPLY", pap, -0.4), clamp=False)
    nb_finish_full(nb, c, 0.45, h, bump=0.5, dist=0.006, spec=0.4)
    mat.diffuse_color = (0.32, 0.08, 0.16, 1)


def spine_shader(mat):
    nb = NB(mat)
    sep = nb.n("ShaderNodeSeparateXYZ"); nb.L(nb.obj, sep.inputs[0])
    tip = nb_map(nb, sep.outputs["Z"], 0.28, 0.42)                    # pale yellow tips (higher = further up the spine)
    c = nb.mix((0.45, 0.12, 0.3), (0.95, 0.85, 0.45), tip)
    nb_finish_full(nb, c, 0.25, tip, bump=0.1, dist=0.002, spec=0.6)
    mat.diffuse_color = (0.6, 0.3, 0.4, 1)


star_skin(M_skin)
spine_shader(M_spine)
simple_shader(M_feet, (0.9, 0.45, 0.15), 0.3, noise_scale=40, var=0.3)
simple_shader(M_madre, (0.75, 0.6, 0.4), 0.4, noise_scale=120, var=0.5, bump=0.4)
for m_ in bpy.data.materials:
    if m_.name.startswith("M_SfX_"): m_.use_fake_user = True

# ---------------- animation ----------------
def arm_rot(R, i, lift, sway=0.0, tip_curl=0.0):
    """lift: raise the whole arm (+ up), distributed along the 4 segments; tip_curl: extra on the outer segments (+ up)."""
    d = arm_dir(i); la = d.cross(Zv)                                  # + rotation about la raises the arm
    for j, nm in enumerate(ARMS[i]):
        w = (0.4, 0.25, 0.2, 0.15)[j]
        R[nm] = wq(rig, nm, la, lift * w + tip_curl * (0.0, 0.15, 0.35, 0.5)[j]) @ wq(rig, nm, Zv, sway * w)


def front(i):                                                          # 1 for the arm pointing forward (-Y), ~0 at the back
    return max(0.0, arm_dir(i).dot(Vector((0, -1, 0))))


# SF_Walk: 72f (3 s) - glides on its tube feet: a ripple runs round the rim, forward arms raised and probing
c_ = Clip(rig, "SF_Walk", 72)
for f, t, _ in c_.frames():
    R = {}
    for i in range(NARM):
        ph = math.tau * (2 * t - i / NARM * 2)
        arm_rot(R, i, math.radians(6) * math.sin(ph) + math.radians(12) * front(i) ** 2, sway=math.radians(4) * math.sin(ph + 1),
                tip_curl=math.radians(18) * front(i) ** 3 + math.radians(6) * max(0.0, math.sin(ph)))
    R["sf_disc"] = wq(rig, "sf_disc", Y, math.radians(2) * math.sin(math.tau * t)) @ wq(rig, "sf_disc", X, math.radians(2) * math.sin(math.tau * t + 1))
    c_.key(f, R, "sf_root", (0, 0, 0.01 * math.sin(math.tau * 2 * t)))
c_.done()
# SF_Idle: 96f - arm tips slowly curl and uncurl out of phase, the disc breathes
c_ = Clip(rig, "SF_Idle", 96)
for f, t, _ in c_.frames():
    R = {}
    for i in range(NARM):
        arm_rot(R, i, math.radians(3) * math.sin(math.tau * t + i * 1.3), sway=math.radians(3) * math.sin(math.tau * t + i * 0.7),
                tip_curl=math.radians(14) * max(0.0, math.sin(math.tau * (t + i * 0.23))) ** 2)
    c_.key(f, R, "sf_root", (0, 0, 0.012 * math.sin(math.tau * 2 * t)))
c_.done()
# SF_Search: 96f - the front arms rise high and their tips wave, the star turns slowly to scan
c_ = Clip(rig, "SF_Search", 96)
for f, t, _ in c_.frames():
    R = {}
    for i in range(NARM):
        fr = front(i)
        arm_rot(R, i, math.radians(45) * fr ** 1.5 + math.radians(4) * math.sin(math.tau * 2 * t + i), sway=math.radians(10) * fr * math.sin(math.tau * 2 * t + i),
                tip_curl=math.radians(25) * fr * math.sin(math.tau * 3 * t + i))
    R["sf_disc"] = wq(rig, "sf_disc", Z, math.radians(12) * math.sin(math.tau * t))
    c_.key(f, R, "sf_root", (0, 0, 0.04))
c_.done()
# SF_Attack: 40f one-shot - arches up (1-10, disc rises 0.45 m, front arms reach up), surges ~0.9 m forward and slams down,
#            arms wrap down and in over the prey (SMOTHER @ 22), holds
c_ = Clip(rig, "SF_Attack", 40, loop=False)
for f, t, i in c_.frames():
    R = {}
    arch = ease(i / 10) * (1 - ease((i - 14) / 8))
    smother = ease((i - 14) / 8) * (1 - ease((i - 32) / 8))
    for a in range(NARM):
        fr = front(a)
        arm_rot(R, a, -math.radians(25) * arch * (1 - fr) + math.radians(70) * arch * fr - math.radians(30) * smother,
                tip_curl=-math.radians(55) * smother * (0.4 + 0.6 * fr))
    c_.key(f, R, "sf_root", (0, -0.9 * ease((i - 8) / 10) * (1 - 0.3 * ease((i - 30) / 10)), 0.45 * arch))
c_.done()
# SF_Hit: 30f one-shot - every arm curls up and in (defensive), the disc drops, slow recovery
c_ = Clip(rig, "SF_Hit", 30, loop=False)
for f, t, i in c_.frames():
    R = {}
    j_ = ease(i / 4) * (1 - ease((i - 8) / 20))
    for a in range(NARM):
        arm_rot(R, a, math.radians(25) * j_, sway=math.radians(6) * j_ * math.sin(a * 2.1), tip_curl=math.radians(70) * j_)
    c_.key(f, R, "sf_root", (0, 0.25 * ease(i / 5) * (1 - ease((i - 12) / 16)), -0.04 * j_))
c_.done()
_a = bpy.data.actions["SF_Walk"]; rig.animation_data.action = _a
if len(_a.slots): rig.animation_data.action_slot = _a.slots[0]

SF_INFO = {"tris": sum(len(p.vertices) - 2 for p in body.data.polygons), "bones": len(rig.data.bones),
           "unweighted": sum(1 for v in body.data.vertices if not v.groups), "mats": [m.name for m in body.data.materials],
           "dims": tuple(round(d, 2) for d in body.dimensions)}
print("SF_INFO", SF_INFO)
