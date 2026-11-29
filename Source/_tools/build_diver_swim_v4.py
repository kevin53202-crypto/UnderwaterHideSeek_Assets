# Diver swim animations v4 (2026-11-23) — rebuilds ONLY DV_SwimIdle / DV_Swim / DV_SwimFast (other DV_* stay from v3).
# exec after anim_kit.py.  User feedback on v3 (team game build): kick shape, body tilt/bob, floating arms, speed mismatch.
# Approach: no sparse key poses / noise layer. Every frame is computed from a cycle phase (deterministic, seamless loops):
#  - trunk dead level (pelvis pitched 90 deg, face down, slight head-up arch), head counter-rotates to look ahead
#  - arms solved ONCE by IK (hands tucked under the belly / along the hips when fleeing) and held fixed
#  - frog kick: glide -> heels up with fins flat -> ankles turn out -> sweep out & back -> legs snap together -> glide
#  - flutter kick: driven from the hip, knee bends at the top and whips straight on the down-kick, fins flex
# Loops are keyed 1..N+1 with frame N+1 == frame 1 (Unreal wraps last->first with no hitch).
# Natural forward speed of the cycles (match the CharacterMovement speed or the BlendSpace axis to these):
#   DV_SwimIdle 0 cm/s,  DV_Swim ~60 cm/s (48f = 2.0 s per kick),  DV_SwimFast ~150 cm/s (20f = 0.83 s per 2 kicks)
import math
V = Vector

# ---- SPEED: playback-speed multipliers baked into the clips (1.0 = as designed, 1.2 = 20 % faster, 0.8 = 20 % slower).
#      Change a number, then re-run:  blender -b --factory-startup Source/Diver.blend --python Source/_tools/dev/run_diver_swim.py -- --export
#      (and the same without --export on Source/DiveGear_Scene.blend).  The clip gets fewer / more frames; the motion is unchanged.
SPEED = {"DV_SwimIdle": 1.0, "DV_Idle_Vertical": 1.0, "DV_Idle_Stand": 1.0, "DV_Swim": 1.0, "DV_SwimFast": 1.0}


def frames_for(name, base):
    return max(8, int(round(base / SPEED.get(name, 1.0))))
TAU = math.tau
_rig_loc = rig.location.copy(); rig.location = (0, 0, 0); bpy.context.view_layer.update()


def side_r(rots):                     # right-hand rotation written with left-side conventions
    return [(ax, (-v if ax in ("Y", "Z", "T") else v)) for ax, v in rots]


def smooth(a, b, u):
    u = u * u * (3 - 2 * u)
    return a + (b - a) * u


def cyc_interp(keys, t):
    """keys: [(phase, {param: value})] sorted, phase in [0,1).  Cyclic non-uniform Catmull-Rom (cubic Hermite with
    finite-difference tangents): velocity is continuous through every key, so joints never stop at a key.
    (v4 used smoothstep per segment -> every joint halted at every key = the 'stutter' seen in game, fixed 2026-11-23.)"""
    n = len(keys)

    def K(j):                                   # key j on the unrolled cycle: (phase, values)
        return keys[j % n][0] + (j // n), keys[j % n][1]
    for i in range(n):
        p0, k0 = K(i); p1, k1 = K(i + 1)
        tt = t if t >= p0 else t + 1.0
        if p0 <= tt < p1:
            pm, km = K(i - 1); pp, kp = K(i + 2)
            h = p1 - p0; u = (tt - p0) / h
            h00 = 2 * u ** 3 - 3 * u ** 2 + 1; h10 = u ** 3 - 2 * u ** 2 + u; h01 = -2 * u ** 3 + 3 * u ** 2; h11 = u ** 3 - u ** 2
            out = {}
            for k in k0:
                m0 = (k1[k] - km[k]) / (p1 - pm) * h
                m1 = (kp[k] - k0[k]) / (pp - p0) * h
                out[k] = h00 * k0[k] + h10 * m0 + h01 * k1[k] + h11 * m1
            return out
    return dict(keys[0][1])


def leg(side, thX, thY, thZ, calf, footX, footZ, ball=0.0):
    """Left-side convention: thX + = leg up (toward the tank side when face down), thY - = leg out, thZ + = knee out,
    calf + = knee bend, footX 63 = fin in line with the shin (+ = fin tip toward the back), footZ + = toes out."""
    s = 1 if side == "l" else -1
    return {"thigh_" + side: [("Y", thY * s), ("X", thX), ("Z", thZ * s)],
            "calf_" + side: [("X", calf)],
            "foot_" + side: [("Z", footZ * s), ("X", footX)],
            "ball_" + side: [("X", ball)]}


def trunk(pitch=0.0, roll=0.0, yaw=0.0, breath=0.0, look=(0.0, 0.0), neck=-22, head=-30, z=0.0):
    """Level face-down trunk. pitch/roll/yaw small deviations (deg); head counter-rotates pitch so the eyes stay level."""
    return {"pelvis": [("X", 90 + pitch), ("Z", roll), ("Y", yaw), ("L", (0, 0, z))],
            "spine_01": [("X", -1)], "spine_02": [("X", -2 - 0.6 * breath), ("Z", -0.4 * roll)],
            "spine_03": [("X", -3 - 1.4 * breath), ("Z", -0.5 * roll)],
            "clavicle_l": [("Y", -1.2 * breath)], "clavicle_r": [("Y", 1.2 * breath)],
            "neck_01": [("X", neck - 0.4 * pitch + 0.6 * breath), ("Z", 0.3 * look[0])],
            "head": [("X", head - 0.6 * pitch + look[1]), ("Z", 0.7 * look[0] + 0.3 * roll)]}


def body_axes(bn):
    pb = rig.pose.bones[bn]
    R = pb.matrix.to_3x3() @ rest3(bn).inverted()
    return pb.matrix.translation.copy(), R @ V((1, 0, 0)), R @ V((0, -1, 0)), R @ V((0, 0, 1))   # pos, left, front(belly), up(head)


def solve_arms(base, place, guess, hand_l, hand_r):
    """IK once on the base pose -> constant arm quaternions. place(pos,left,front,up) -> (wrist_l, wrist_r)."""
    set_pose(merge(base, guess))
    p, left, front, up = body_axes("spine_01")
    wl, wr = place(p, left, front, up)
    _, res = solve_hands(merge(base, guess), {"l": (wl, None), "r": (wr, None)})
    arms = {bn: q.copy() for bn, q in res.items()}
    for bn, rots in merge(guess, {"hand_l": hand_l, "hand_r": hand_r}).items():
        if bn not in arms:
            arms[bn] = quat(bn, rots)
    return arms


def bake_cycle(name, N, pose_at, arms, loop=True):
    act = new_action(name)
    prev = {}
    for i in range(N + 1):
        spec = pose_at(i / N)
        arms_now = arms(i / N) if callable(arms) else arms
        for bn in BONES:
            pb = rig.pose.bones[bn]; pb.rotation_mode = "QUATERNION"
            q = arms_now[bn].copy() if bn in arms_now else quat(bn, spec.get(bn, []))
            if bn in arms_now and ("+" + bn) in spec:      # small additive motion on top of the IK-fixed arm
                q = q @ quat(bn, spec["+" + bn])
            if bn in prev and prev[bn].dot(q) < 0:
                q = -q
            prev[bn] = q.copy()
            pb.rotation_quaternion = q
            pb.keyframe_insert("rotation_quaternion", frame=1 + i)
        pb = rig.pose.bones["pelvis"]; pb.location = loc("pelvis", spec.get("pelvis", []))
        pb.keyframe_insert("location", frame=1 + i)
    for fc in fcurves(act):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    act.frame_range = (1, N + 1); act.use_frame_range = True
    if hasattr(act, "use_cyclic"):
        act.use_cyclic = loop
    return act


def bump(t, c, w):
    """Smooth cyclic pulse centred at phase c, half-width w (0..1)."""
    d = (t - c + 0.5) % 1.0 - 0.5
    return 0.5 * (1 + math.cos(math.pi * d / w)) if abs(d) < w else 0.0


# ---------------------------------------------------------------- arms
ARM_GUESS = sym({"clavicle_l": [("Z", -4)], "upperarm_l": [("Z", -45), ("Y", 70)], "lowerarm_l": [("Z", -100)]})
TUCK_HAND_L = [("Y", 10), ("T", -40)]
TUCK_HAND_R = side_r([("Y", 10), ("T", -40)])


def tuck(p, left, front, up):        # wrists just under the belly, ahead of the pelvis; left hand over the right wrist
    c = p + front * 0.17 + up * 0.10
    return c + left * 0.05 + up * 0.03, c - left * 0.06


def streamline(p, left, front, up):  # fleeing: arms back along the body, hands beside the hips
    return p + left * 0.23 + front * 0.04 - up * 0.02, p - left * 0.23 + front * 0.04 - up * 0.02


FROG_TRIM = dict(thX=2, thY=-10, thZ=14, calf=92, footX=-24, footZ=12)

def breath_curve(t, n=1):
    """Real breathing (n breaths per loop): inhale 38 % (rising), exhale 62 % (falling); 0 = empty, 1 = full lungs."""
    p = (t * n) % 1.0
    return ease_(p / 0.38) if p < 0.38 else 1.0 - ease_((p - 0.38) / 0.62)


def ease_(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def lagged(fn, t, lag):
    return fn((t - lag) % 1.0)


# ---------------------------------------------------------------- DV_SwimIdle (384f = 16 s loop): level hover, v4.2
# User 2026-11-23: "posture looks odd, moves too little, the loop is obvious".
#  - posture: real frog trim = hips flexed ~22 deg (knees a little below the body), knees ~105 deg, fins level behind
#  - behaviour (what divers actually do while hovering): lift the left wrist and read the dive computer, drift slowly
#    off-trim and correct it with the fins (a small double frog kick + single-leg sculls), look around at irregular times
#  - no visible repeat: 16 s loop, 4 breaths of different lengths, events at irregular times
N_IDLE = frames_for("DV_SwimIdle", 384)
arms_tuck = solve_arms(trunk(), tuck, ARM_GUESS, TUCK_HAND_L, TUCK_HAND_R)


def check_place(p, left, front, up):         # left wrist lifted in front of the mask (reading the computer); right stays
    return p + up * 0.68 + front * 0.17 + left * 0.03, tuck(p, left, front, up)[1]


arms_check = solve_arms(merge(trunk(look=(-8, -18))), check_place, ARM_GUESS,
                        [("Y", -10), ("T", 70)], TUCK_HAND_R)
HOVER_TRIM = dict(thX=-22, thY=-9, thZ=12, calf=105, footX=-13, footZ=10)
CHECK = (0.30, 0.075)                         # computer check: centre phase, half-width (~2.4 s)


def idle_arms(t):
    w = ease_(bump(t, *CHECK) * 1.6)
    out = {}
    for bn in set(arms_tuck) | set(arms_check):
        qa, qb = arms_tuck.get(bn), arms_check.get(bn)
        out[bn] = qa.slerp(qb, w) if (qa is not None and qb is not None and bn.endswith("_l")) else (qa or qb)
    return out


def idle_pose(t):
    tw = t + 0.035 * math.sin(TAU * t) + 0.012 * math.sin(TAU * 3 * t + 1)   # warped time -> uneven breath lengths
    b = breath_curve(tw, 4); br = 2 * b - 1
    buoy = lagged(lambda x: breath_curve(x + 0.035 * math.sin(TAU * x), 4), t, 0.03)
    chk = bump(t, *CHECK)
    # slow drift off trim (head sinks / body rolls), corrected by the fin kick at ~0.58
    drift = math.sin(TAU * t - 0.9)
    kick2 = bump(t, 0.58, 0.035)                                  # small double frog kick (both legs)
    sc = [(bump(t, 0.12, 0.03), "l"), (bump(t, 0.45, 0.028), "r"), (bump(t, 0.79, 0.03), "r"), (bump(t, 0.92, 0.025), "l")]
    look_y = 24 * bump(t, 0.07, 0.05) - 30 * bump(t, 0.50, 0.06) + 14 * bump(t, 0.70, 0.04) - 10 * bump(t, 0.88, 0.05) \
        + 4 * math.sin(TAU * 5 * t + 0.4)
    look_x = -14 * chk - 8 * bump(t, 0.64, 0.04) + 3 * math.sin(TAU * 3 * t + 1)
    spec = trunk(pitch=2.4 * drift - 1.4 * br - 3 * kick2, roll=2.2 * math.sin(TAU * t + 0.4) + 1.2 * math.sin(TAU * 3 * t),
                 yaw=3.5 * math.sin(TAU * t - 1) + 1.5 * math.sin(TAU * 2 * t + 0.3),
                 breath=br, look=(look_y * (1 - chk), look_x), z=0.03 * (buoy - 0.5) + 0.01 * drift)
    for side in ("l", "r"):
        s = sum(v for v, sd in sc if sd == side)
        p = dict(HOVER_TRIM)
        k = kick2
        p["calf"] += -16 * s - 45 * k + 3 * math.sin(TAU * 4 * t + (0 if side == "l" else 2))
        p["footX"] += 24 * s + 40 * k + 4 * math.sin(TAU * 4 * t + (1 if side == "l" else 3))
        p["thX"] += 5 * s + 14 * k; p["thY"] += -6 * k; p["footZ"] += 12 * k
        spec.update(leg(side, p["thX"], p["thY"], p["thZ"], p["calf"], p["footX"], p["footZ"], ball=10 * s + 12 * k))
    spec["+lowerarm_r"] = [("Z", -3 * math.sin(TAU * 3 * t + 1) + 8 * bump(t, 0.66, 0.04))]
    spec["+hand_r"] = [("Y", -4 * math.sin(TAU * 4 * t + 1)), ("T", 12 * bump(t, 0.66, 0.04))]
    spec["+lowerarm_l"] = [("Z", 3 * math.sin(TAU * 4 * t) * (1 - chk))]
    spec["+upperarm_l"] = [("Y", -2 * br)]; spec["+upperarm_r"] = [("Y", 2 * br)]
    return spec


bake_cycle("DV_SwimIdle", N_IDLE, idle_pose, idle_arms)

# ---------------------------------------------------------------- DV_Idle_Vertical (144f = 6 s loop): upright hover
# Body upright with a slight forward lean, slow alternating flutter "treading" with the fins (3 cycles), hands scull in
# a figure-8 at waist height, buoyancy bob with the breath, looks around.
def vertical_pose(t):
    b = breath_curve(t, 2); br = 2 * b - 1
    buoy = lagged(lambda x: breath_curve(x, 2), t, 0.05)
    ph = TAU * 3 * t                                         # 3 kick cycles (2 s each)
    look = 28 * math.sin(TAU * t + 0.3) + 6 * math.sin(TAU * 3 * t)
    spec = {"pelvis": [("X", 12 + 1.5 * math.sin(ph)), ("Y", 1.5 * math.sin(ph + 0.5)), ("L", (0, 0, 0.025 * (buoy - 0.5) + 0.006 * math.sin(2 * ph)))],
            "spine_01": [("X", -2)], "spine_02": [("X", -2 - 0.8 * br)], "spine_03": [("X", -2 - 1.6 * br), ("Z", -0.3 * look * 0.1)],
            "clavicle_l": [("Y", -2 * br)], "clavicle_r": [("Y", 2 * br)],
            "neck_01": [("X", -2 + 0.8 * br), ("Z", 0.3 * look)], "head": [("X", -6 + 3 * math.sin(TAU * 2 * t + 1)), ("Z", 0.7 * look)]}
    for side, off in (("l", 0.0), ("r", math.pi)):
        s = 1 if side == "l" else -1
        p = ph + off
        th = 8 + 11 * math.sin(p)                           # + = leg back
        knee = 22 + 22 * max(0.0, math.sin(p - 1.2)) ** 1.3  # knee bends as the leg comes forward
        foot = 46 + 14 * math.sin(p + 1.0)                   # fins flex against the water
        spec.update({"thigh_" + side: [("X", th), ("Y", -4 * s)], "calf_" + side: [("X", knee)],
                     "foot_" + side: [("X", foot)], "ball_" + side: [("X", 0.4 * (foot - 46))]})
        sw, pitch = math.sin(TAU * 4 * t + off * 0.2), math.cos(TAU * 4 * t + off * 0.2)
        spec.update({"clavicle_" + side: [("Y", -2 * br * s)],
                     "upperarm_" + side: [("Y", (70 + 3 * br) * s), ("Z", (-10 + 5 * sw) * s)],
                     "lowerarm_" + side: [("Z", (-62 + 14 * sw) * s)],
                     "hand_" + side: [("T", (-30 * pitch) * s), ("Y", 8 * s)]})
    return spec


bake_cycle("DV_Idle_Vertical", frames_for("DV_Idle_Vertical", 144), vertical_pose, {})


# ---------------------------------------------------------------- DV_Idle_Stand (192f = 8 s loop): standing on a floor
# Feet planted (fins on), weight shifts left -> right once per loop, relaxed arms swing slightly with the shift,
# breathing, looks around; the unloaded knee softens.
def stand_pose(t):
    b = breath_curve(t, 2); br = 2 * b - 1
    w = math.sin(TAU * t)                                    # + = weight on the left leg
    dx = 0.022 * w                                           # pelvis shift (m, +X = left)
    roll = -1.6 * w                                          # hip drops on the unloaded side
    th = math.degrees(math.asin(dx / 0.85))                  # thighs swing back under the hip so the feet stay put
    look = 30 * bump(t, 0.22, 0.12) - 24 * bump(t, 0.70, 0.12) + 5 * math.sin(TAU * 3 * t)
    spec = {"pelvis": [("Y", roll), ("Z", 2 * math.sin(TAU * t + 0.6)), ("L", (dx, 0, -0.004 * abs(w)))],
            "spine_01": [("Y", -0.5 * roll)], "spine_02": [("Y", -0.4 * roll), ("X", -0.8 * br)], "spine_03": [("Y", -0.3 * roll), ("X", -1.6 * br)],
            "clavicle_l": [("Y", -2.5 * br)], "clavicle_r": [("Y", 2.5 * br)],
            "neck_01": [("X", 1 + 0.8 * br), ("Z", 0.3 * look)], "head": [("Z", 0.7 * look), ("X", 2 * math.sin(TAU * 2 * t)), ("Y", 0.3 * roll)]}
    for side in ("l", "r"):
        s = 1 if side == "l" else -1
        unload = max(0.0, -w * s)                            # this leg carries less weight
        spec.update({"thigh_" + side: [("Y", th - roll), ("X", -3 * unload)], "calf_" + side: [("X", 7 * unload)],
                     "foot_" + side: [("X", -4 * unload), ("Y", -(th - roll) * 0.9)],
                     "upperarm_" + side: [("Y", (76 + 2 * br) * s), ("Z", (-5 + 3 * math.sin(TAU * t + 0.8 * s)) * s)],
                     "lowerarm_" + side: [("Z", (-14 - 3 * math.sin(TAU * t + s)) * s)],
                     "hand_" + side: [("T", -20 * s), ("Y", 6 * s)]})
    return spec


bake_cycle("DV_Idle_Stand", frames_for("DV_Idle_Stand", 192), stand_pose, {})

# ---------------------------------------------------------------- DV_Swim (48f loop): frog kick, 2.0 s per kick
N_SWIM = frames_for("DV_Swim", 48)
FROG = [   # phase: glide -> recovery -> turn -> power sweep -> snap together -> glide
    (0.00, dict(thX=-3,  thY=-3.5, thZ=6, calf=26,  footX=48, footZ=4)),    # recovery starts (continues the glide drift)
    (0.16, dict(thX=-5,  thY=-7,  thZ=10, calf=55,  footX=22, footZ=8)),
    (0.30, dict(thX=-10, thY=-11, thZ=18, calf=98,  footX=-22, footZ=18)),  # heels up, fins flat behind
    (0.39, dict(thX=-9,  thY=-17, thZ=24, calf=96,  footX=-32, footZ=42)),   # ankles turn out: blades face back
    (0.47, dict(thX=-2,  thY=-26, thZ=16, calf=58,  footX=-8, footZ=36)),   # sweep out and back
    (0.55, dict(thX=3,   thY=-10, thZ=5,  calf=16,  footX=48, footZ=10)),   # legs close
    (0.61, dict(thX=2,   thY=-1,  thZ=0,  calf=4,   footX=68, footZ=0)),    # full streamline
    (0.76, dict(thX=1,   thY=-1.5, thZ=1, calf=6,   footX=66, footZ=0)),    # glide: legs relax slowly (never fully still)
    (0.90, dict(thX=-1.5, thY=-2.5, thZ=4, calf=14, footX=58, footZ=3)),    # glide end: knees begin to soften
]


def swim_pose(t):
    p = cyc_interp(FROG, t)
    pn = cyc_interp(FROG, (t + 0.02) % 1.0)
    flex = max(-14, min(14, (pn["footX"] - p["footX"]) * 0.9))           # fin blade lags the ankle
    power = bump(t, 0.50, 0.10)
    spec = trunk(pitch=-1.2 * bump(t, 0.28, 0.14) + 0.8 * power,          # knees drop -> hips sink a touch; power -> level
                 breath=math.sin(TAU * t - 0.5) * 0.6, look=(0, -2.5 * power),
                 z=-0.006 * bump(t, 0.30, 0.15) + 0.004 * power)
    for side in ("l", "r"):
        spec.update(leg(side, p["thX"], p["thY"], p["thZ"], p["calf"], p["footX"], p["footZ"], ball=-flex))
    return spec


bake_cycle("DV_Swim", N_SWIM, swim_pose, arms_tuck)

# ---------------------------------------------------------------- DV_SwimFast (20f loop): flee, hip-driven flutter kick
N_FAST = frames_for("DV_SwimFast", 20)
arms_fast = solve_arms(trunk(neck=-26, head=-32), streamline,
                       sym({"clavicle_l": [("Z", 2)], "upperarm_l": [("Z", 10), ("Y", 80)], "lowerarm_l": [("Z", -10)]}),
                       [("Y", 6), ("T", -15)], side_r([("Y", 6), ("T", -15)]))


def flutter_leg(side, ph):
    th = 2 + 10 * math.sin(ph)                                               # + = leg up
    knee = 6 + 24 * max(0.0, math.cos(ph - math.radians(105))) ** 1.4    # bends at the top, whips straight on the down-kick
    v = -math.cos(ph - math.radians(30))                                 # > 0 while the leg drives down
    fin = 14 * v if v > 0 else 8 * v
    return leg(side, th, -3, 4, knee, 62 + fin, 4, ball=0.6 * fin)


def fast_pose(t):
    ph = TAU * t
    spec = trunk(pitch=0.7 * math.sin(2 * ph), roll=3.0 * math.sin(ph + 0.4), yaw=1.2 * math.sin(ph - 0.6),
                 neck=-26, head=-32, z=0.003 * math.sin(2 * ph))
    spec.update(flutter_leg("l", ph)); spec.update(flutter_leg("r", ph + math.pi))
    return spec


bake_cycle("DV_SwimFast", N_FAST, fast_pose, arms_fast)

# ---------------------------------------------------------------- tidy up
for e in [o for o in bpy.data.objects if o.name.startswith("_IKT_")]:
    bpy.data.objects.remove(e)
rig.location = _rig_loc
_a = bpy.data.actions["DV_SwimIdle"]; rig.animation_data.action = _a
if hasattr(rig.animation_data, "action_slot") and len(_a.slots):
    rig.animation_data.action_slot = _a.slots[0]
print("DV_SWIM_V4", [(a.name, tuple(a.frame_range)) for a in bpy.data.actions if a.name.startswith(("DV_Swim", "DV_Idle"))])
