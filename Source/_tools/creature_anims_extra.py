# Extra clips for the new creatures (2026-11-23), added onto the rigs in Source/<Prefix>.blend (no rebuild / rebake):
#   BobbitWorm   : BW_Hidden (loop), BW_Emerge, BW_Alert, BW_Eat (loop), BW_Death
#   SeaSpider    : SS_Run (loop), SS_TurnL, SS_TurnR, SS_Alert, SS_Death
#   GiantStarfish: SF_Fast (loop), SF_TurnL, SF_TurnR, SF_Alert, SF_Eat (loop), SF_Death
# Turns rotate the root bone (root motion, 90 deg for the spider / 60 deg for the starfish) while the legs step / arms ripple.
# exec after mk.py, rig.py, horror.py, horror2.py, build_monster_motion_v5.py (Clip / wq / ease / bump).
# Run: blender -b --factory-startup Source/<Prefix>.blend --python Source/_tools/dev/run_creature_anims.py -- [--export]
import math
from mathutils import Vector
TAU = math.tau
Zv = Vector((0, 0, 1))
DONE_EXTRA = []


# ====================================================================== Bobbit worm
def bobbit_extra(rig):
    TOP = 0.86
    FRONT = sorted(b.name for b in rig.data.bones if b.name.startswith("bw_f"))
    BACK = sorted(b.name for b in rig.data.bones if b.name.startswith("bw_b"))
    ANT = [(f"bw_ant{k}_1", f"bw_ant{k}_2") for k in range(1, 6)]
    SMID = {nm: TOP - 0.5 * (rig.data.bones[nm].head_local.z + rig.data.bones[nm].tail_local.z) for nm in FRONT + ["bw_head"] + BACK}
    PARENT = {nm: rig.data.bones[nm].parent.name for nm in SMID}

    def body_rots(R, disp, fwd=None, center=0.0):
        h = 0.01
        ab = {nm: -math.atan((disp(s + h) - disp(s - h)) / (2 * h)) for nm, s in SMID.items()}
        mean = sum(ab.values()) / len(ab); ab = {k: v - center * mean for k, v in ab.items()}
        fb = {nm: (fwd(s) if fwd else 0.0) for nm, s in SMID.items()}
        for nm in SMID:
            p = PARENT[nm]
            R[nm] = wq(rig, nm, Y, ab[nm] - ab.get(p, 0.0)) @ wq(rig, nm, X, fb[nm] - fb.get(p, 0.0))

    def lean(lean_):
        return lambda s: lean_ * max(0.0, 1 - s / TOP) ** 0.8

    def antennae(R, t, amp, spread=0.0, fold=0.0):
        for k, (a1, a2) in enumerate(ANT):
            w = math.sin(TAU * (t * 3 + k * 0.37)); w2 = math.sin(TAU * (t * 3 - 0.12 + k * 0.37))
            R[a1] = wq(rig, a1, X, amp * w + fold) @ wq(rig, a1, Y, (k - 2) * spread)
            R[a2] = wq(rig, a2, X, amp * 1.3 * w2 + fold * 0.8)

    def jaws(R, open_):
        for side, sx in (("l", 1), ("r", -1)):
            R[f"bw_jaw_{side}"] = wq(rig, f"bw_jaw_{side}", Y, sx * open_) @ wq(rig, f"bw_jaw_{side}", X, -0.3 * open_)

    D = math.radians
    # BW_Hidden: 48f loop - fully inside the burrow, only the antenna tips poke out of the hole and twitch
    c = Clip(rig, "BW_Hidden", 48)
    for f, t, _ in c.frames():
        R = {}
        body_rots(R, lambda s: 0.0); antennae(R, t, D(10), spread=D(5)); jaws(R, 0.0)
        c.key(f, R, "bw_root", (0, 0, -0.98 + 0.03 * math.sin(TAU * 2 * t)))
    c.done()
    # BW_Emerge: 36f - slides up out of the burrow, antennae unfold, settles into the ambush lean (ends = BW_Idle start)
    c = Clip(rig, "BW_Emerge", 36, loop=False)
    for f, t, i in c.frames():
        R = {}
        up = ease(i / 28)
        body_rots(R, lambda s: 0.02 * math.sin(i * 0.6) * (1 - up) * max(0.0, 1 - s / TOP), fwd=lean(D(25) * ease((i - 18) / 16)))
        antennae(R, i / 36, D(10), spread=D(8) * up, fold=D(40) * (1 - ease((i - 10) / 16)))
        jaws(R, D(6) * ease((i - 24) / 10))
        c.key(f, R, "bw_root", (0, 0, -0.98 * (1 - up)))
    c.done()
    # BW_Alert: 24f - senses a diver: freezes, rises 0.12 m, antennae snap forward, head turns to the target, jaws part
    c = Clip(rig, "BW_Alert", 24, loop=False)
    for f, t, i in c.frames():
        R = {}
        a = ease(i / 4)
        body_rots(R, lambda s: 0.0, fwd=lean(D(25) + D(15) * a))
        antennae(R, 0.0, D(2), spread=D(4), fold=-D(20) * a)
        jaws(R, D(6) + D(12) * ease((i - 8) / 6))
        R["bw_head"] = R["bw_head"] @ wq(rig, "bw_head", Z, D(20) * ease((i - 4) / 8))
        c.key(f, R, "bw_root", (0, 0, 0.12 * a))
    c.done()
    # BW_Eat: 72f loop - prey held in the closed jaws: chewing, head jerks, rhythmic dragging into the burrow
    c = Clip(rig, "BW_Eat", 72)
    for f, t, _ in c.frames():
        R = {}
        tug = max(0.0, math.sin(TAU * 3 * t)) ** 2
        body_rots(R, lambda s: 0.05 * math.sin(TAU * 3 * t + 1) * max(0.0, 1 - s / TOP), fwd=lean(D(35) + D(10) * tug))
        antennae(R, t, D(6), fold=D(25))
        jaws(R, D(4) + D(8) * max(0.0, math.sin(TAU * 6 * t)) ** 3)
        R["bw_head"] = R["bw_head"] @ wq(rig, "bw_head", Z, D(12) * math.sin(TAU * 3 * t))
        c.key(f, R, "bw_root", (0, 0, -0.15 - 0.2 * tug))
    c.done()
    # BW_Death: 48f - convulses, then the front of the body flops forward over the burrow lip and lies limp
    c = Clip(rig, "BW_Death", 48, loop=False)
    for f, t, i in c.frames():
        R = {}
        conv = math.exp(-i / 8) * math.sin(i * 1.9)
        flop = ease((i - 10) / 20)
        body_rots(R, lambda s: 0.12 * conv * max(0.0, 1 - s / TOP), fwd=lean(D(25) + D(80) * flop))
        antennae(R, i / 48, D(15) * math.exp(-i / 10), fold=-D(30) * flop)
        jaws(R, D(30) * flop)
        c.key(f, R, "bw_root", (0, 0, 0.25 * flop))
    c.done()
    DONE_EXTRA.append("BobbitWorm")


# ====================================================================== Sea spider
def spider_extra(rig):
    PAIRS = [(-0.2, 48), (-0.07, 16), (0.07, -16), (0.2, -48)]

    def leg_dir(side, az):
        a = math.radians(az); return Vector((side * math.cos(a), -math.sin(a), 0))
    LEGS = [(sx, p, az, [f"ss_leg{side}{p + 1}_{k}" for k in range(1, 5)]) for side, sx in (("L", 1), ("R", -1)) for p, (y, az) in enumerate(PAIRS)]
    GROUP_A = {(1, 0), (-1, 1), (1, 2), (-1, 3)}

    def leg_rot(R, sx, names, az, sweep, lift, knee=0.0, curl=0.0):
        o = leg_dir(sx, az); la = o.cross(Zv); sgn = 1.0 if o.x > 0 else -1.0
        R[names[0]] = wq(rig, names[0], Zv, sgn * sweep) @ wq(rig, names[0], la, lift)
        R[names[1]] = wq(rig, names[1], la, knee)
        R[names[2]] = wq(rig, names[2], la, -1.3 * knee)
        R[names[3]] = wq(rig, names[3], la, -curl + 0.3 * knee)

    def gait(R, t, SW, LF, duty, tangential=0.0):
        """tangential: turning in place - every leg sweeps the same way round the body instead of front->back."""
        for sx, p, az, names in LEGS:
            ph = (t + (0.0 if (sx, p) in GROUP_A else 0.5) + 0.06 * p) % 1.0
            if ph < duty: sw = -SW + 2 * SW * ph / duty; lf = 0.0; kn = 0.0
            else:
                q = (ph - duty) / (1 - duty); sw = SW - 2 * SW * ease(q); lf = LF * math.sin(math.pi * q); kn = math.radians(10) * math.sin(math.pi * q)
            if tangential:
                sw = sw * (1 if sx > 0 else -1) * tangential
            leg_rot(R, sx, names, az, sw, lf, knee=kn)

    def palps(R, t, amp):
        for s_ in ("l", "r"):
            R[f"ss_palp_{s_}"] = wq(rig, f"ss_palp_{s_}", X, math.radians(amp) * math.sin(TAU * 3 * t + (0 if s_ == "l" else 1.7)))

    D = math.radians
    # SS_Run: 24f loop - chase: faster alternating gait (duty 0.5), longer strides, trunk low and pitched forward
    c = Clip(rig, "SS_Run", 24)
    for f, t, _ in c.frames():
        R = {}
        gait(R, t, D(20), D(22), 0.5); palps(R, t, 18)
        R["ss_body"] = wq(rig, "ss_body", X, D(6)) @ wq(rig, "ss_body", Y, D(2.5) * math.sin(TAU * t))
        R["ss_prob_1"] = wq(rig, "ss_prob_1", X, -D(6))
        c.key(f, R, "ss_root", (0, 0, -0.08 + 0.02 * math.sin(TAU * 2 * t)))
    c.done()
    # SS_TurnL / SS_TurnR: 48f - turns 90 deg in place (root yaw, root motion) with the legs stepping round
    for nm_, sgn in (("SS_TurnL", 1), ("SS_TurnR", -1)):
        c = Clip(rig, nm_, 48, loop=False)
        for f, t, i in c.frames():
            R = {}
            gait(R, 2 * t, D(14), D(16), 0.6, tangential=sgn)
            palps(R, t, 12)
            R["ss_root"] = wq(rig, "ss_root", Zv, sgn * D(90) * ease(t))
            c.key(f, R, "ss_root", (0, 0, 0.01 * math.sin(TAU * 4 * t)))
        c.done()
    # SS_Alert: 30f - startles: trunk rises, front legs flick up and spread, palps flick, settles into a guarded stance
    c = Clip(rig, "SS_Alert", 30, loop=False)
    for f, t, i in c.frames():
        R = {}
        a = ease(i / 5) * (1 - 0.5 * ease((i - 12) / 14))
        for sx, p, az, names in LEGS:
            if p == 0: leg_rot(R, sx, names, az, -D(15) * a, D(45) * a, knee=-D(15) * a)
            else: leg_rot(R, sx, names, az, 0.0, 0.0, knee=-D(10) * a)
        palps(R, t * 2, 25)
        R["ss_body"] = wq(rig, "ss_body", X, -D(10) * a)
        R["ss_prob_1"] = wq(rig, "ss_prob_1", X, -D(12) * a)
        c.key(f, R, "ss_root", (0, 0, 0.12 * a))
    c.done()
    # SS_Death: 60f - death curl: every leg folds in under the trunk, the trunk drops to the floor, last twitches
    c = Clip(rig, "SS_Death", 60, loop=False)
    for f, t, i in c.frames():
        R = {}
        k_ = ease(i / 30)
        for sx, p, az, names in LEGS:
            tw = D(6) * math.sin(i * 1.3 + p + sx) * math.exp(-i / 15)
            leg_rot(R, sx, names, az, tw, D(25) * k_, knee=D(35) * k_, curl=D(60) * k_)
        R["ss_body"] = wq(rig, "ss_body", X, D(8) * k_) @ wq(rig, "ss_body", Y, D(10) * k_)
        R["ss_prob_1"] = wq(rig, "ss_prob_1", X, D(25) * k_)
        c.key(f, R, "ss_root", (0, 0, -0.75 * ease((i - 8) / 26)))
    c.done()
    DONE_EXTRA.append("SeaSpider")


# ====================================================================== Giant starfish
def starfish_extra(rig):
    NARM = 15
    ARMS = [[f"sf_arm{i + 1:02d}_{j}" for j in range(1, 5)] for i in range(NARM)]

    def arm_dir(i):
        a = -math.pi / 2 + i / NARM * TAU; return Vector((math.cos(a), math.sin(a), 0))

    def front(i):
        return max(0.0, arm_dir(i).dot(Vector((0, -1, 0))))

    def arm_rot(R, i, lift, sway=0.0, tip_curl=0.0):
        la = arm_dir(i).cross(Zv)
        for j, nm in enumerate(ARMS[i]):
            w = (0.4, 0.25, 0.2, 0.15)[j]
            R[nm] = wq(rig, nm, la, lift * w + tip_curl * (0.0, 0.15, 0.35, 0.5)[j]) @ wq(rig, nm, Zv, sway * w)

    def ripple(R, t, speed, amp, front_lift, tang=0.0):
        for i in range(NARM):
            ph = TAU * (speed * t - i / NARM * 2)
            arm_rot(R, i, math.radians(amp) * math.sin(ph) + math.radians(front_lift) * front(i) ** 2,
                    sway=math.radians(4) * math.sin(ph + 1) + tang,
                    tip_curl=math.radians(18) * front(i) ** 3 + math.radians(amp) * max(0.0, math.sin(ph)))

    D = math.radians
    # SF_Fast: 48f loop - chase: faster rim ripple, forward arms held higher, the disc bobs
    c = Clip(rig, "SF_Fast", 48)
    for f, t, _ in c.frames():
        R = {}
        ripple(R, t, 3, 10, 22)
        R["sf_disc"] = wq(rig, "sf_disc", X, -D(3) + D(2) * math.sin(TAU * 3 * t))
        c.key(f, R, "sf_root", (0, 0, 0.02 + 0.015 * math.sin(TAU * 3 * t)))
    c.done()
    # SF_TurnL / SF_TurnR: 72f - pivots 60 deg on the spot (root yaw, root motion), arms sweep against the turn
    for nm_, sgn in (("SF_TurnL", 1), ("SF_TurnR", -1)):
        c = Clip(rig, nm_, 72, loop=False)
        for f, t, i in c.frames():
            R = {}
            drag = -sgn * D(8) * math.sin(math.pi * t)
            ripple(R, t, 2, 7, 8, tang=drag)
            R["sf_root"] = wq(rig, "sf_root", Zv, sgn * D(60) * ease(t))
            c.key(f, R, "sf_root", (0, 0, 0.01 * math.sin(TAU * 2 * t)))
        c.done()
    # SF_Alert: 30f - every arm tip flicks up at once, the front arms rise, then a tense hold
    c = Clip(rig, "SF_Alert", 30, loop=False)
    for f, t, i in c.frames():
        R = {}
        a = ease(i / 5) * (1 - 0.4 * ease((i - 12) / 16))
        for k in range(NARM):
            arm_rot(R, k, D(8) * a + D(30) * a * front(k) ** 1.5, tip_curl=D(35) * a)
        c.key(f, R, "sf_root", (0, 0, 0.05 * a))
    c.done()
    # SF_Eat: 96f loop - arched over the prey, arms clamped down; the everted stomach pulses (disc rises / falls)
    c = Clip(rig, "SF_Eat", 96)
    for f, t, _ in c.frames():
        R = {}
        pulse = 0.5 + 0.5 * math.sin(TAU * 3 * t)
        for k in range(NARM):
            arm_rot(R, k, -D(26) + D(3) * math.sin(TAU * t + k), tip_curl=-D(48) + D(5) * pulse, sway=D(2) * math.sin(TAU * t + k * 0.6))
        R["sf_disc"] = wq(rig, "sf_disc", X, D(2) * math.sin(TAU * 3 * t))
        c.key(f, R, "sf_root", (0, 0, 0.32 + 0.04 * pulse))
    c.done()
    # SF_Death: 60f - arms go limp and flatten, tips droop, the disc sinks, slow last curl of a few arms
    c = Clip(rig, "SF_Death", 60, loop=False)
    for f, t, i in c.frames():
        R = {}
        k_ = ease(i / 35)
        for a in range(NARM):
            last = D(25) * bump(i / 60, 0.7, 0.15) if a % 4 == 0 else 0.0
            arm_rot(R, a, -D(10) * k_, sway=D(6) * k_ * math.sin(a * 2.3), tip_curl=-D(20) * k_ + last)
        c.key(f, R, "sf_root", (0, 0, -0.06 * k_))
    c.done()
    DONE_EXTRA.append("GiantStarfish")


for rn, fn in (("BobbitWorm_Rig", bobbit_extra), ("SeaSpider_Rig", spider_extra), ("GiantStarfish_Rig", starfish_extra)):
    r = bpy.data.objects.get(rn)
    if r:
        keep = r.animation_data.action if r.animation_data else None
        fn(r)
        if keep:
            r.animation_data.action = keep
            if len(keep.slots): r.animation_data.action_slot = keep.slots[0]
print("EXTRA_DONE", DONE_EXTRA, flush=True)
