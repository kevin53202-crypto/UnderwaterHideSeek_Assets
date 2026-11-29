# Bobbit worm (Eunice aphroditois), 2026-11-23.  Own rig + BW_Idle (ambush) / BW_Attack (strike) / BW_Search / BW_Hit / BW_Swim.
# Real animal: polychaete up to 3 m, buried in the sediment with only the head out; 5 antennae sense prey, then a
# lightning strike with scissor-like mandibles drags the prey into the burrow.  Iridescent purple / bronze, banded.
# Game version: 5 m long (0.86 m above the ground in the rest pose), body radius ~12 cm.
# Pivot = burrow mouth on the ground (z = 0).  Rest pose: head straight up (+Z), the rest of the body straight down the
# burrow (-Z).  Emerging / retracting = sliding the whole worm along the vertical burrow (root Z), so the buried part
# always stays inside the hole.  BW_Swim lays the worm horizontal (head toward -Y).  Mouth faces -Y.
# exec after mk.py, rig.py, horror.py, horror2.py, build_monster_motion_v5.py
import random
random.seed(83)
MAT_TAG = "BwX"
col = get_col("BobbitWorm", clear=True)
for nm in ("BobbitWorm_Rig", "SK_BobbitWorm_Body"):
    o = bpy.data.objects.get(nm)
    if o: bpy.data.objects.remove(o, do_unlink=True)


def _m(name):
    return bpy.data.materials.get(name) or bpy.data.materials.new(name)
M_body, M_para, M_jaw, M_ant, M_eye = _m("M_BwX_Body"), _m("M_BwX_Para"), _m("M_BwX_Jaw"), _m("M_BwX_Antenna"), _m("M_BwX_Eye")

TOP, BOT = 0.86, -4.15                         # head tip / tail tip (z)
L = TOP - BOT


def radius(s):                                 # s = distance from the head tip (m)
    if s < 0.28: r = 0.01 + 0.115 * math.sin(0.5 * math.pi * s / 0.28) ** 0.45      # rounded head (prostomium)
    elif s < 3.6: r = 0.125 - 0.004 * (s - 0.28)
    else: r = 0.112 * (1 - (s - 3.6) / (L - 3.6)) ** 0.7 + 0.012
    return r


# ---------------- armature ----------------
NF, NBK = 6, 14
bones = [("bw_root", (0, 0, 0), (0, 0.3, 0), None, False)]
FRONT, BACK = [], []
zs = [0.72 * k / NF for k in range(NF + 1)]
for k in range(NF):
    nm = f"bw_f{k + 1:02d}"; bones.append((nm, (0, 0, zs[k]), (0, 0, zs[k + 1]), FRONT[-1] if FRONT else "bw_root", True)); FRONT.append(nm)
bones.append(("bw_head", (0, 0, 0.72), (0, 0, TOP), FRONT[-1], True))
for side, sx in (("l", 1), ("r", -1)):
    bones.append((f"bw_jaw_{side}", (sx * 0.03, -0.085, 0.75), (sx * 0.012, -0.13, 0.93), "bw_head", True))
ANT = []
for k, (x, tilt) in enumerate(((-0.05, -1.0), (-0.025, -0.5), (0.0, 0.0), (0.025, 0.5), (0.05, 1.0))):
    base = Vector((x, 0.0, TOP - 0.015)); d = Vector((0.35 * tilt, 0.12, 1.0)).normalized()
    a1 = f"bw_ant{k + 1}_1"; a2 = f"bw_ant{k + 1}_2"
    L1 = 0.17 if k == 2 else 0.14
    bones += [(a1, tuple(base), tuple(base + d * L1), "bw_head", True),
              (a2, tuple(base + d * L1), tuple(base + d * L1 + (d + Vector((0.15 * tilt, 0.25, 0))).normalized() * L1), a1, True)]
    ANT.append((a1, a2))
zb = [BOT * (k / NBK) ** 1.0 for k in range(NBK + 1)]
for k in range(NBK):
    nm = f"bw_b{k + 1:02d}"; bones.append((nm, (0, 0, zb[k]), (0, 0, zb[k + 1]), BACK[-1] if BACK else "bw_root", True)); BACK.append(nm)
rig = make_armature(col, "BobbitWorm_Rig", bones, (0, 0, 0))

# ---------------- body: annulated tube, dorso-ventrally flattened ----------------
N = 360
path = [Vector((0, 0, TOP - L * i / (N - 1))) for i in range(N)]
bm = bmesh.new(); rings = []; SIDES = 20
for i, p in enumerate(path):
    s = L * i / (N - 1); r = radius(s)
    ann = 1 - 0.07 * abs(math.sin(math.pi * s / 0.045)) ** 3 if s > 0.2 else 1.0     # segment grooves
    ring = []
    for k in range(SIDES):
        a = k / SIDES * math.tau
        x = math.cos(a) * r * ann; y = math.sin(a) * r * ann * 0.82
        if s < 0.12: y -= 0.02 * (1 - s / 0.12)                                       # head slightly toward the mouth side
        ring.append(bm.verts.new((p.x + x, p.y + y, p.z)))
    rings.append(ring)
for i in range(N - 1):
    for k in range(SIDES):
        bm.faces.new((rings[i][k], rings[i][(k + 1) % SIDES], rings[i + 1][(k + 1) % SIDES], rings[i + 1][k]))
bm.faces.new(list(reversed(rings[0]))); bm.faces.new(rings[-1])
body = finish(col, "SK_BobbitWorm_Body", bm, M_body)
subdivide_displace(body, levels=0, lumps=0.004, lump_scale=8, wrinkle=0.0015, wrinkle_scale=80, seed=3)
parts = []


def add(name, bm_, material):
    o_ = finish(col, name, bm_, material); parts.append(o_); return o_


# parapodia: a fleshy lobe + bristle tuft on both sides of every segment
para = bmesh.new(); brist = bmesh.new()
s = 0.24
while s < L - 0.15:
    z = TOP - s; r = radius(s)
    for sx in (-1, 1):
        lobe = uvsphere(1.0, T(sx * (r + 0.012), 0.004, z) @ Matrix.Diagonal((0.024 * r / 0.12 + 0.006, 0.012, 0.016, 1)), 8, 5)
        tmp = bpy.data.meshes.new("_p"); lobe.to_mesh(tmp); lobe.free(); para.from_mesh(tmp); bpy.data.meshes.remove(tmp)
        for j in range(2):
            nd = needle(0.0018, 0.035 * (r / 0.12) + 0.01, (0, 0, 0), 0, 0, 0.2, segs=3)
            xf(nd, T(sx * (r + 0.028), 0.0 + 0.008 * (j - 0.5), z - 0.004 * j) @ RY(sx * (80 + 10 * j)) @ RX(15 * (j - 0.5)))
            tmp = bpy.data.meshes.new("_b"); nd.to_mesh(tmp); nd.free(); brist.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    s += 0.045
add("bw_parapodia", para, M_para); add("bw_bristles", brist, M_ant)
bpy.ops.object.select_all(action="DESELECT")
for o_ in [body] + parts: o_.select_set(True)
bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
body.parent = rig; body.matrix_parent_inverse = Matrix.Identity(4); bpy.context.view_layer.update()
distance_weights(body, rig, FRONT + ["bw_head"] + BACK, falloff=3.0, top=2)

# head parts (rigid): eyes, 5 striped antennae (2 bones each), 2 serrated scissor mandibles
for sx in (-1, 1):
    rigid_bm_to_group(body, uvsphere(0.012, T(sx * 0.04, -0.045, 0.82), 10, 6), M_eye, "bw_head")
for (a1, a2) in ANT:
    b1, b2 = rig.data.bones[a1], rig.data.bones[a2]
    pts = catmull([b1.head_local, b1.tail_local, b2.tail_local], 8)
    ant = tube(pts, lambda u: 0.008 * (1 - 0.75 * u) + 0.0015, up=(0, 1, 0), sides=8)
    o_ = finish(col, "_ant", ant, M_ant); o_.parent = rig; o_.matrix_parent_inverse = Matrix.Identity(4); bpy.context.view_layer.update()
    distance_weights(o_, rig, [a1, a2], falloff=3.0, top=2)
    bpy.ops.object.select_all(action="DESELECT"); body.select_set(True); o_.select_set(True)
    bpy.context.view_layer.objects.active = body; bpy.ops.object.join()
for side, sx in (("l", 1), ("r", -1)):
    jb = rig.data.bones[f"bw_jaw_{side}"]
    h, t_ = jb.head_local, jb.tail_local
    mid = (h + t_) / 2 + Vector((sx * 0.03, -0.015, 0))
    pts = catmull([h, mid, t_], 10)
    jaw = strap(pts, (0, 1, 0), lambda u: 0.05 * (1 - u) ** 0.8 + 0.006, lambda u: 0.014 * (1 - 0.6 * u))
    for i in range(2, len(pts) - 2, 3):                                  # inner serration (teeth toward the other jaw)
        tooth = needle(0.0035, 0.018, (0, 0, 0), 0, 0, 0.3, segs=3)
        xf(tooth, T(*(pts[i] + Vector((-sx * 0.012, 0, 0)))) @ RY(-sx * 90))
        tmp = bpy.data.meshes.new("_t"); tooth.to_mesh(tmp); tooth.free(); jaw.from_mesh(tmp); bpy.data.meshes.remove(tmp)
    rigid_bm_to_group(body, jaw, M_jaw, f"bw_jaw_{side}")
rigid_bm_to_group(body, xf(cyl(0.05, 0.03, 16), T(0, -0.07, 0.755) @ RX(70)), M_jaw, "bw_head")       # maxillae plate
mod = body.modifiers.new("Armature", "ARMATURE"); mod.object = rig


# ---------------- shaders ----------------
def worm_skin(mat):
    nb = NB(mat)
    sep = nb.n("ShaderNodeSeparateXYZ"); nb.L(nb.obj, sep.inputs[0]); Zc = sep.outputs["Z"]; Yc = sep.outputs["Y"]
    seg = nb.math("ABSOLUTE", nb.math("SINE", nb.math("MULTIPLY", Zc, math.pi / 0.045, clamp=False), clamp=False))
    groove = nb_map(nb, seg, 0.0, 0.25, 1.0, 0.0)
    irid = nb.noise(2.5, 3, 0.5, distortion=1.5, vec=nb.mapping(scale=(4, 4, 0.6)))
    c = nb.ramp(irid.outputs["Fac"], [(0.25, (0.16, 0.05, 0.2)), (0.45, (0.3, 0.17, 0.06)), (0.62, (0.06, 0.16, 0.12)), (0.8, (0.22, 0.07, 0.22))]).outputs[0]
    band = nb_map(nb, nb.math("SINE", nb.math("MULTIPLY", Zc, 2.2, clamp=False), clamp=False), 0.6, 0.95)
    c = nb.mix(c, (0.04, 0.02, 0.03), nb.math("MULTIPLY", band, 0.55))
    belly = nb_map(nb, Yc, -0.02, -0.09)
    c = nb.mix(c, (0.32, 0.2, 0.17), nb.math("MULTIPLY", belly, 0.6))
    c = nb.mix(c, (0.02, 0.01, 0.015), nb.math("MULTIPLY", groove, 0.8))
    tipw = nb_map(nb, Zc, 0.74, 0.8)
    c = nb.mix(c, (0.35, 0.3, 0.26), nb.math("MULTIPLY", nb.math("MULTIPLY", tipw, nb_map(nb, nb.noise(30.0).outputs["Fac"], 0.5, 0.6)), 0.6))
    h = nb.math("ADD", nb.math("MULTIPLY", groove, -0.8), nb.math("MULTIPLY", nb.noise(60.0, 4).outputs["Fac"], 0.3), clamp=False)
    nb_finish_full(nb, c, 0.18, h, bump=0.35, dist=0.004, spec=0.85)
    mat.diffuse_color = (0.18, 0.08, 0.16, 1)


def antenna_shader(mat):
    nb = NB(mat)
    sep = nb.n("ShaderNodeSeparateXYZ"); nb.L(nb.obj, sep.inputs[0])
    stripes = nb.math("GREATER_THAN", nb.math("SINE", nb.math("MULTIPLY", sep.outputs["Z"], 120.0, clamp=False), clamp=False), 0.0)
    c = nb.mix((0.02, 0.015, 0.015), (0.85, 0.82, 0.75), stripes)
    nb_finish_full(nb, c, 0.3, stripes, bump=0.1, dist=0.002, spec=0.5)
    mat.diffuse_color = (0.4, 0.4, 0.38, 1)


worm_skin(M_body)
antenna_shader(M_ant)
simple_shader(M_para, (0.3, 0.12, 0.2), 0.3, noise_scale=60, var=0.4, bump=0.2)
simple_shader(M_jaw, (0.06, 0.04, 0.03), 0.15, noise_scale=40, var=0.5, bump=0.2, veins=(15.0, (0.25, 0.15, 0.06), 0.5))
simple_shader(M_eye, (0.01, 0.01, 0.01), 0.05, var=0.1)
for m_ in bpy.data.materials:
    if m_.name.startswith("M_BwX_"): m_.use_fake_user = True

# ---------------- animation ----------------
SMID = {}
for nm in FRONT + ["bw_head"] + BACK:
    b = rig.data.bones[nm]; SMID[nm] = TOP - 0.5 * (b.head_local.z + b.tail_local.z)
PARENT = {nm: rig.data.bones[nm].parent.name for nm in SMID}


def body_rots(disp, R, center=0.0, fwd=None, side_axis=Y):
    """disp(s) -> lateral displacement in X (m); fwd(s) -> extra forward bend (rad, about X, + = toward -Y for the
    upright front part).  Converted to per-bone local rotations (absolute minus parent)."""
    h = 0.01
    ab = {nm: -math.atan((disp(s + h) - disp(s - h)) / (2 * h)) for nm, s in SMID.items()}
    mean = sum(ab.values()) / len(ab)
    ab = {k: v - center * mean for k, v in ab.items()}
    fb = {nm: (fwd(s) if fwd else 0.0) for nm, s in SMID.items()}
    for nm in SMID:
        p = PARENT[nm]
        R[nm] = wq(rig, nm, side_axis, ab[nm] - ab.get(p, 0.0)) @ wq(rig, nm, X, fb[nm] - fb.get(p, 0.0))


def antennae(R, t, amp, spread=0.0, fold=0.0):
    for k, (a1, a2) in enumerate(ANT):
        w = math.sin(math.tau * (t * 3 + k * 0.37)); w2 = math.sin(math.tau * (t * 3 - 0.12 + k * 0.37))
        R[a1] = wq(rig, a1, X, amp * w + fold) @ wq(rig, a1, Y, (k - 2) * spread)
        R[a2] = wq(rig, a2, X, amp * 1.3 * w2 + fold * 0.8)


def jaws(R, open_):
    for side, sx in (("l", 1), ("r", -1)):
        nm = f"bw_jaw_{side}"
        R[nm] = wq(rig, nm, Y, sx * open_) @ wq(rig, nm, X, -0.3 * open_)


def emerged_fwd(s, lean):                  # absolute forward lean: 0 at the burrow mouth -> `lean` at the head tip
    return lean * max(0.0, 1 - s / TOP) ** 0.8


# BW_Idle (ambush): 96f - head out, antennae constantly sensing, slow sway, jaws breathe, occasional micro-retract
c_ = Clip(rig, "BW_Idle", 96)
for f, t, _ in c_.frames():
    R = {}
    sway = lambda s: (0.04 * math.sin(math.tau * t) + 0.02 * math.sin(math.tau * 3 * t + 1)) * max(0.0, 1 - s / TOP) ** 2
    body_rots(sway, R, fwd=lambda s: emerged_fwd(s, math.radians(25) + math.radians(6) * math.sin(math.tau * 2 * t)))
    antennae(R, t, math.radians(14), spread=math.radians(8))
    jaws(R, math.radians(6) + math.radians(6) * max(0.0, math.sin(math.tau * 2 * t)) ** 2)
    R["bw_head"] = R["bw_head"] @ wq(rig, "bw_head", Z, math.radians(12) * math.sin(math.tau * t + 0.6))
    c_.key(f, R, "bw_root", (0, 0, -0.05 * bump(t, 0.6, 0.06)))
c_.done()
# BW_Attack: 30f - anticipation (jaws gape, slight drop) 1-4, explosive strike 4-8 (emerges ~0.8 m, lunges forward
#            ~1.3 m), SNAP @ 8, drags back into the burrow 9-30
c_ = Clip(rig, "BW_Attack", 30, loop=False)
for f, t, i in c_.frames():
    R = {}
    gape = ease(i / 4) * (1 - ease((i - 7) / 1.5))
    strike = ease((i - 3) / 4.5) * (1 - ease((i - 9) / 16))
    body_rots(lambda s: 0.03 * math.sin(i) * max(0.0, 1 - s / 1.6) * strike, R,
              fwd=lambda s: emerged_fwd(s, math.radians(25) + math.radians(85) * strike))
    antennae(R, i / 30, math.radians(5), fold=math.radians(35) * strike)
    jaws(R, math.radians(55) * gape)
    c_.key(f, R, "bw_root", (0, 0, -0.08 * ease(i / 3) * (1 - strike) + 0.8 * strike - 0.25 * ease((i - 14) / 10) * (1 - ease((i - 24) / 6))))
c_.done()
# BW_Search: 96f - rises further out and sweeps the head around in a slow circle, antennae probing wide
c_ = Clip(rig, "BW_Search", 96)
for f, t, _ in c_.frames():
    R = {}
    ang = math.tau * t
    body_rots(lambda s: 0.22 * math.sin(ang) * max(0.0, 1 - s / 1.2) ** 1.5, R,
              fwd=lambda s: emerged_fwd(s, math.radians(30) + math.radians(28) * math.cos(ang)))
    antennae(R, t * 1.5, math.radians(20), spread=math.radians(14))
    jaws(R, math.radians(10) + math.radians(8) * math.sin(math.tau * 3 * t) ** 2)
    c_.key(f, R, "bw_root", (0, 0, 0.32 + 0.06 * math.sin(math.tau * 2 * t)))
c_.done()
# BW_Hit: 30f - snaps back into the burrow (0.75 m) in 4 frames, antennae fold, jaws shut, then re-emerges slowly
c_ = Clip(rig, "BW_Hit", 30, loop=False)
for f, t, i in c_.frames():
    R = {}
    back = ease(i / 3.5) * (1 - ease((i - 10) / 20))
    body_rots(lambda s: 0.05 * math.sin(i * 1.7) * back * max(0.0, 1 - s / TOP), R, fwd=lambda s: emerged_fwd(s, math.radians(25) * (1 - back)))
    antennae(R, i / 30, math.radians(6) * (1 - back), fold=math.radians(60) * back)
    jaws(R, 0.0)
    c_.key(f, R, "bw_root", (0, 0, -0.75 * back))
c_.done()
# BW_Swim: 48f - free-swimming (out of the burrow): horizontal, head toward -Y, anguilliform wave down the body
c_ = Clip(rig, "BW_Swim", 48)
for f, t, _ in c_.frames():
    R = {}
    A = lambda u: 0.08 * math.exp(2.0 * (u - 1.0))
    body_rots(lambda s: A(s / L) * L * math.sin(math.tau * (s / (0.6 * L) - t)), R, center=1.0)
    R["bw_root"] = wq(rig, "bw_root", X, math.radians(90))
    antennae(R, t, math.radians(10), fold=math.radians(-20))
    jaws(R, math.radians(4))
    c_.key(f, R, "bw_root", (0, 0, 0.6))
c_.done()
_a = bpy.data.actions["BW_Idle"]; rig.animation_data.action = _a
if len(_a.slots): rig.animation_data.action_slot = _a.slots[0]

BW_INFO = {"tris": sum(len(p.vertices) - 2 for p in body.data.polygons), "bones": len(rig.data.bones),
           "unweighted": sum(1 for v in body.data.vertices if not v.groups), "mats": [m.name for m in body.data.materials],
           "dims": tuple(round(d, 2) for d in body.dimensions)}
print("BW_INFO", BW_INFO)
