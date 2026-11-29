# Monster motion v5 (2026-11-23): biomechanics-based clips, replacing the hand-tuned sine clips.
# exec in a .blend that contains any of DeepSeaEel_Rig / Gigantura_Rig / Kraken_Rig / GiantIsopod_Rig (per-model file or
# DiveGear_Scene).  Only actions are replaced; meshes / weights / textures are untouched.  Bones stay in Euler XYZ mode
# (the other clips of each rig use Euler), so every clip keys rotation_euler of EVERY bone on EVERY frame.
#
# Fish & eel: the body midline is computed from swimming kinematics and converted to bone yaw:
#   lateral displacement h(s,t) = A(s) * sin(2pi (s/lambda - f t)),   s = distance from the snout
#   eel  (anguilliform): A(s) = 0.09 L * exp(2.18 (s/L - 1)), lambda = 0.65 L       (Gillis 1996 / Tytell 2004)
#   fish (carangiform):  A(s) = L (0.02 - 0.0825 u + 0.1625 u^2), lambda = 1.0 L     (Videler & Hess 1984)
#   bone yaw = -atan(dh/ds) at the bone's middle; the mean yaw is removed and the root slides sideways so the body
#   recoils about its centre of mass (in place, no drift).  Startle (hit) = C-start: C-bend in ~0.15 s, counter-bend.
# Kraken: squid-style arms-first cruising - arms gathered into a cone, drag-lagged waves along every arm, mantle jet pulse.
# Isopod: metachronal gait - 7 leg pairs, wave runs back to front, left/right in antiphase, duty factor 0.65,
#   stance feet sweep back at constant speed (no sliding), swing feet lift.
# Loops are keyed 1..N+1 with frame N+1 == frame 1.  Natural speeds (cm/s, in-place clips): see SPEEDS at the end.
import bpy, math
from mathutils import Vector, Quaternion

TAU = math.tau
D = math.radians

# ---- SPEED: playback-speed multipliers per clip (1.0 = as designed, 1.2 = 20 % faster, 0.8 = slower).  Change, then re-run
#      dev/run_monster_motion.py -- --export on each Source/<Monster>.blend (and without --export on DiveGear_Scene.blend).
SPEED = {"EEL_Swim": 1.0, "EEL_Idle": 1.0, "EEL_Search": 1.0, "GT_Swim": 1.0, "GT_Idle": 1.0, "GT_Search": 1.0,
         "KR_Swim": 1.0, "KR_Idle": 1.0, "IS_Walk": 1.0, "IS_Idle": 1.0}     # loops only (Bite / Hit are timed in frames)
Z = Vector((0, 0, 1)); X = Vector((1, 0, 0)); Y = Vector((0, 1, 0))


def ease(x):
    x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)


def bump(t, c, w):
    d = (t - c + 0.5) % 1.0 - 0.5
    return 0.5 * (1 + math.cos(math.pi * d / w)) if abs(d) < w else 0.0


def wq(rig, bn, axis, ang):
    """Rotation of a pose bone about a WORLD (rest) axis, expressed in the bone's local space."""
    a = rig.data.bones[bn].matrix_local.to_3x3().inverted() @ Vector(axis)
    return Quaternion(a.normalized(), ang) if a.length > 1e-9 and abs(ang) > 1e-12 else Quaternion()


class Clip:
    def __init__(self, rig, name, N, loop=True):
        N = max(8, int(round(N / SPEED.get(name, 1.0))))
        self.rig, self.name, self.N, self.loop = rig, name, N, loop
        old = bpy.data.actions.get(name)
        if old:
            bpy.data.actions.remove(old)
        self.act = bpy.data.actions.new(name); self.act.use_fake_user = True
        rig.animation_data_create(); rig.animation_data.action = self.act
        self.prev = {}
        for pb in rig.pose.bones:
            pb.rotation_mode = "XYZ"

    def frames(self):
        n = self.N + 1 if self.loop else self.N
        for i in range(n):
            yield 1 + i, (i / self.N if self.loop else i / max(1, self.N - 1)), i

    def key(self, f, rots, root=None, root_loc=(0, 0, 0)):
        """rots: {bone: Quaternion (local)}; bones not given are keyed at rest."""
        for pb in self.rig.pose.bones:
            q = rots.get(pb.name, Quaternion())
            e = q.to_euler("XYZ", self.prev[pb.name]) if pb.name in self.prev else q.to_euler("XYZ")
            self.prev[pb.name] = e
            pb.rotation_euler = e
            pb.keyframe_insert("rotation_euler", frame=f)
        if root:
            pb = self.rig.pose.bones[root]
            pb.location = self.rig.data.bones[root].matrix_local.to_3x3().inverted() @ Vector(root_loc)
            pb.keyframe_insert("location", frame=f)

    def done(self):
        n = self.N + 1 if self.loop else self.N
        self.act.frame_range = (1, n); self.act.use_frame_range = True
        if hasattr(self.act, "use_cyclic"):
            self.act.use_cyclic = self.loop
        return self.act


# ====================================================================== fish / eel midline -> bones
class Fish:
    def __init__(self, rig, P, A_fn, lam):
        self.rig, self.P = rig, P
        b = rig.data.bones
        self.root, self.head, self.jaw = P + "_root", P + "_head", P + "_jaw"
        self.spine = sorted(n.name for n in b if n.name.startswith(P + "_spine_"))
        hd = b[self.head]
        self.snout = min(hd.head_local.y, hd.tail_local.y)
        tail = b[self.spine[-1]].tail_local.y
        self.L = (tail - self.snout) * 1.08            # tail fin / lure past the last bone
        self.A_fn, self.lam = A_fn, lam * self.L
        self.mid = {n: 0.5 * (b[n].head_local.y + b[n].tail_local.y) - self.snout for n in [self.head] + self.spine}
        self.blen = {n: b[n].length for n in [self.head] + self.spine}

    def wave(self, s, t, amp=1.0, freq_t=None):
        u = s / self.L
        return amp * self.A_fn(u) * self.L * math.sin(TAU * (s / self.lam - t))

    def pose(self, disp, center=1.0, pitch=None, jaw=0.0, head_extra=(0.0, 0.0), root_loc=(0, 0, 0), pecs=None):
        """disp(s) -> lateral displacement (m, +X).  pitch(s) -> extra pitch (rad, + = nose down) per bone.
        Returns ({bone: quat}, root_loc)."""
        h = 0.01
        yaw = {n: -math.atan((disp(self.mid[n] + h) - disp(self.mid[n] - h)) / (2 * h)) for n in self.mid}
        mean = sum(yaw.values()) / len(yaw)
        yaw = {n: v - center * mean for n, v in yaw.items()}
        # in-place recoil: slide the root so the bone midpoints average to x = 0
        xs, x = [], 0.0
        for n in self.spine:
            l = self.blen[n]; xs.append(x - 0.5 * l * math.sin(yaw[n])); x -= l * math.sin(yaw[n])
        xs.append(0.5 * self.blen[self.head] * math.sin(yaw[self.head]))
        rl = Vector(root_loc) + Vector((-sum(xs) / len(xs), 0, 0))
        R = {}
        prev = 0.0; prevp = 0.0
        for n in self.spine:
            p = pitch(self.mid[n]) if pitch else 0.0
            R[n] = wq(self.rig, n, Z, yaw[n] - prev) @ wq(self.rig, n, X, p - prevp); prev, prevp = yaw[n], p
        hp = pitch(self.mid[self.head]) if pitch else 0.0
        R[self.head] = wq(self.rig, self.head, Z, yaw[self.head] + head_extra[0]) @ wq(self.rig, self.head, X, hp + head_extra[1])
        R[self.jaw] = wq(self.rig, self.jaw, X, jaw)
        if pecs:
            R.update(pecs)
        return R, rl


def jaw_sign(rig, P):
    """+1 if positive rotation about world X opens the jaw (tip moves down)."""
    b = rig.data.bones[P + "_jaw"]; d = (b.tail_local - b.head_local)
    return 1.0 if X.cross(d).z < 0 else -1.0


def eel_clips(rig):
    F = Fish(rig, "eel", lambda u: 0.09 * math.exp(2.18 * (u - 1.0)), 0.65)
    js = jaw_sign(rig, "eel")
    L = F.L
    # ---- EEL_Swim: 40f = 0.6 Hz
    c = Clip(rig, "EEL_Swim", 40)
    for f, t, _ in c.frames():
        R, rl = F.pose(lambda s: F.wave(s, t), jaw=js * D(6 + 3 * math.sin(TAU * t)),
                       pitch=lambda s: D(1.0) * math.sin(TAU * (s / (0.9 * L) - t) + 1.0) * (s / L))
        c.key(f, R, F.root, rl)
    c.done()
    # ---- EEL_Idle: 96f hover - weak slow wave, head scanning, slow breathing jaw, small vertical drift
    c = Clip(rig, "EEL_Idle", 96)
    for f, t, _ in c.frames():
        look = D(11) * math.sin(TAU * t + 0.4)
        R, rl = F.pose(lambda s: 0.3 * F.wave(s, t) + 0.12 * F.wave(s, 2 * t + 0.3), center=0.8,
                       pitch=lambda s: D(1.5) * math.sin(TAU * (s / (0.8 * L) - 2 * t)) * (s / L),
                       jaw=js * (D(4) + D(8) * (0.5 + 0.5 * math.sin(TAU * 2 * t - 1.0)) ** 2),
                       head_extra=(look, D(2) * math.sin(TAU * 2 * t + 0.7)), root_loc=(0, 0, 0.03 * math.sin(TAU * 2 * t)))
        c.key(f, R, F.root, rl)
    c.done()
    # ---- EEL_Search: 96f - head sweeps wide, the body follows the head's path (follow-the-leader), slow cruise wave
    c = Clip(rig, "EEL_Search", 96)
    V = 1.6                                                  # how fast the sweep travels down the body (m/s at 24 fps)
    def sweep(tt): return 0.32 * math.sin(TAU * tt) + 0.08 * math.sin(TAU * 3 * tt + 0.5)
    for f, t, _ in c.frames():
        tsec = t * 4.0
        disp = lambda s: sweep((tsec - s / V) / 4.0) * (1 - 0.5 * s / L) + 0.35 * F.wave(s, 2 * t)
        R, rl = F.pose(disp, center=0.35, jaw=js * (D(4) + D(12) * max(0.0, math.sin(TAU * 4 * t)) ** 3),
                       head_extra=(0.0, D(4) * math.sin(TAU * 2 * t + 1.0)))
        c.key(f, R, F.root, rl)
    c.done()
    # ---- EEL_Bite: 36f one-shot - draw back into an S (1-10), strike ~95 cm (10-16) gaping, snap (16), settle
    c = Clip(rig, "EEL_Bite", 36, loop=False)
    for f, t, i in c.frames():
        coil = ease(i / 9) * (1 - ease((i - 10) / 4))
        strike = ease((i - 9) / 6); settle = ease((i - 17) / 18)
        gape = ease((i - 6) / 5) * (1 - ease((i - 15) / 2))
        def disp(s):
            u = s / L
            S_ = 0.22 * coil * math.sin(TAU * u / 0.55 + 0.3) * max(0.0, 1 - u) ** 0.6   # S-coil, strongest at the neck
            th = (0.6 * strike * (1 - 0.7 * settle)) * F.wave(s, i / 10.0)              # tail thrust burst
            return S_ + th
        R, rl = F.pose(disp, center=0.6, jaw=js * (D(4) + D(68) * gape),
                       head_extra=(0.0, D(-8) * coil + D(10) * gape), root_loc=(0, 0.25 * coil - 0.95 * strike * (1 - 0.15 * settle), 0))
        c.key(f, R, F.root, rl)
    c.done()
    # ---- EEL_Hit: 30f one-shot - C-start away from the hit, counter-bend, recover
    c_start(Clip(rig, "EEL_Hit", 30, loop=False), F, js, L)


def c_start(c, F, js, L, mag=1.0):
    for f, t, i in c.frames():
        bend = ease(i / 3.5) * (1 - ease((i - 4) / 5))                 # stage 1: C (0.15 s)
        counter = ease((i - 4) / 4) * (1 - ease((i - 10) / 12))         # stage 2: tail flicks back
        fade = math.exp(-max(0, i - 8) / 7)
        def disp(s):
            u = s / L
            C = -0.55 * mag * bend * (u - 0.45) ** 2 * L * 0.5            # curvature ~ constant -> C shape
            K = 0.5 * mag * counter * F.wave(s, i / 7.0)
            W = 0.4 * fade * F.wave(s, i / 8.0) * (1 - fade * 0.3)
            return C + K + W * (1 - bend)
        R, rl = F.pose(disp, center=0.3, jaw=js * D(30) * ease(i / 2) * (1 - ease((i - 8) / 6)),
                       head_extra=(0.0, D(8) * bend), root_loc=(0.12 * bend, 0.3 * ease(i / 5) * (1 - ease((i - 12) / 16)), 0.04 * bend))
        c.key(f, R, F.root, rl)
    c.done()


def gigantura_clips(rig):
    F = Fish(rig, "gt", lambda u: 1.3 * max(0.0, 0.02 - 0.0825 * u + 0.1625 * u * u), 1.0)
    js = jaw_sign(rig, "gt")
    L = F.L
    pl, pr = "gt_pec_l", "gt_pec_r"

    def pecs(tuck, flap_l, flap_r):
        return {pl: wq(rig, pl, Z, D(42) * tuck) @ wq(rig, pl, Y, flap_l),
                pr: wq(rig, pr, Z, -D(42) * tuck) @ wq(rig, pr, Y, -flap_r)}
    # ---- GT_Swim: 40f = 0.6 Hz tail beat, stiff front, pecs folded against the body
    c = Clip(rig, "GT_Swim", 40)
    for f, t, _ in c.frames():
        fl = D(4) * math.sin(TAU * 2 * t)
        R, rl = F.pose(lambda s: F.wave(s, t), jaw=js * D(5 + 2 * math.sin(TAU * t)), pecs=pecs(1.0, fl, fl))
        c.key(f, R, F.root, rl)
    c.done()
    # ---- GT_Idle: 96f hover - alternating pectoral strokes (real hovering), small tail sculls, gill/jaw breathing
    c = Clip(rig, "GT_Idle", 96)
    for f, t, _ in c.frames():
        R, rl = F.pose(lambda s: 0.22 * F.wave(s, 2 * t), center=0.9,
                       jaw=js * (D(3) + D(7) * (0.5 + 0.5 * math.sin(TAU * 2 * t)) ** 2),
                       head_extra=(D(6) * math.sin(TAU * t + 0.3), D(1.5) * math.sin(TAU * 2 * t)),
                       pecs=pecs(0.15, D(18) * math.sin(TAU * 4 * t), D(18) * math.sin(TAU * 4 * t + math.pi)),
                       root_loc=(0, 0.02 * math.sin(TAU * 4 * t), 0.025 * math.sin(TAU * 2 * t + 0.6)))
        c.key(f, R, F.root, rl)
    c.done()
    # ---- GT_Search: 96f - slow cruise, head sweeps, body follows the head's path, pecs steer
    c = Clip(rig, "GT_Search", 96)
    V = 1.3
    def sweep(tt): return 0.28 * math.sin(TAU * tt) + 0.06 * math.sin(TAU * 3 * tt + 0.8)
    for f, t, _ in c.frames():
        tsec = t * 4.0
        st = math.cos(TAU * t)
        R, rl = F.pose(lambda s: sweep((tsec - s / V) / 4.0) * (1 - 0.6 * s / L) + 0.4 * F.wave(s, 2 * t), center=0.35,
                       jaw=js * (D(3) + D(10) * max(0.0, math.sin(TAU * 4 * t)) ** 3),
                       pecs=pecs(0.4, D(14) * st + D(6) * math.sin(TAU * 4 * t), -D(14) * st + D(6) * math.sin(TAU * 4 * t + 2)))
        c.key(f, R, F.root, rl)
    c.done()
    # ---- GT_Bite: 30f one-shot - arch back + gape (1-7), tail-driven lunge ~75 cm (7-13), snap (13), settle
    c = Clip(rig, "GT_Bite", 30, loop=False)
    for f, t, i in c.frames():
        draw = ease(i / 6) * (1 - ease((i - 7) / 4))
        lunge = ease((i - 6) / 6); settle = ease((i - 14) / 16)
        gape = ease((i - 3) / 5) * (1 - ease((i - 12) / 2))
        def disp(s):
            return 0.9 * lunge * (1 - 0.8 * settle) * F.wave(s, i / 6.0) + 0.05 * draw * math.sin(TAU * s / L)
        R, rl = F.pose(disp, center=0.7, jaw=js * (D(3) + D(55) * gape),
                       pitch=lambda s: -D(5) * draw * max(0.0, 1 - 2 * s / L),
                       head_extra=(0.0, -D(14) * draw + D(4) * gape), pecs=pecs(1.0 * lunge, D(20) * draw, D(20) * draw),
                       root_loc=(0, 0.18 * draw - 0.75 * lunge * (1 - 0.1 * settle), 0))
        c.key(f, R, F.root, rl)
    c.done()
    # ---- GT_Hit: C-start
    c = Clip(rig, "GT_Hit", 30, loop=False)
    c_start(c, F, js, L, mag=0.8)


# ====================================================================== Kraken
def kraken_clips(rig):
    b = rig.data.bones
    CH = [["kr_arm%d_%d" % (a, k) for k in range(1, 7)] for a in range(1, 9)] + \
         [["kr_tent%s_%d" % (s, k) for k in range(1, 9)] for s in ("R", "L")]
    AX = {}
    for ch in CH:
        h = b[ch[0]].head_local; o = Vector((h.x, 0, h.z)).normalized()
        for bn in ch:
            d = (b[bn].tail_local - b[bn].head_local).normalized()
            AX[bn] = (o.cross(d).normalized(), o)            # (curl axis: + = toward the body axis, outward axis)

    def arm_rot(bn, curl, side):
        ca, o = AX[bn]
        return wq(rig, bn, ca, curl) @ wq(rig, bn, o, side)

    def mantle(R, pitch_fn):
        for k, bn in enumerate(("kr_mantle_01", "kr_mantle_02", "kr_mantle_03")):
            R[bn] = wq(rig, bn, X, pitch_fn(k))

    # ---- KR_Swim: 48f (2 s) squid-style, arms first: arms gathered into a cone, a drag wave runs to the tips,
    #      mantle contracts fast (jet, 30%) and refills slowly (70%) -> body surges, fins (mantle tip) flap.
    c = Clip(rig, "KR_Swim", 48)
    for f, t, _ in c.frames():
        R = {}
        jet = bump(t, 0.15, 0.17)                                     # fast contraction
        for ci, ch in enumerate(CH):
            tent = ch[0].startswith("kr_tent"); n = len(ch)
            ph = ci * 0.11
            for k, bn in enumerate(ch):
                u = k / (n - 1)
                lagged = bump((t - 0.05 * k) % 1.0, 0.15, 0.17)         # each segment feels the jet later
                if tent:
                    curl = (D(10) if k == 0 else D(1.5)) + D(4) * math.sin(TAU * (t - 0.09 * k) + ph) * u
                    side = D(3) * math.sin(TAU * (t - 0.07 * k) + ph * 2)
                else:
                    gather = D(30) if k == 0 else D(4.5)                 # cone: tips converge ahead
                    drag = -D(7) * lagged * u                            # tips trail back during the surge
                    wav = D(3.5) * math.sin(TAU * (t - 0.12 * k) + ph) * (0.3 + u)
                    curl = gather + drag + wav - (D(6) * jet if k == 0 else 0)
                    side = D(2.5) * math.sin(TAU * (t - 0.1 * k) + ph * 3)
                R[bn] = arm_rot(bn, curl, side)
        mantle(R, lambda k: D(3) * math.sin(TAU * (t - 0.08 * k)) * (k + 1) - D(2) * jet)
        R["kr_head"] = wq(rig, "kr_head", X, D(1.5) * math.sin(TAU * t))
        c.key(f, R, "kr_root", (0, -0.10 * jet + 0.04 * math.sin(TAU * t), 0.02 * math.sin(TAU * t + 1)))
    c.done()
    # ---- KR_Idle: 96f hover - arms half open, each arm writhes with its own slow travelling wave, mantle breathes
    c = Clip(rig, "KR_Idle", 96)
    for f, t, _ in c.frames():
        R = {}
        br = math.sin(TAU * 2 * t)
        for ci, ch in enumerate(CH):
            tent = ch[0].startswith("kr_tent"); n = len(ch)
            fr = 1 + (ci % 3 == 0)                                       # some arms faster
            ph = ci * 0.73
            for k, bn in enumerate(ch):
                u = k / (n - 1)
                curl = (D(12) if k == 0 else 0) + D(6 if tent else 9) * math.sin(TAU * (fr * t - 0.13 * k) + ph) * (0.25 + u)
                side = D(5) * math.sin(TAU * (t - 0.1 * k) + ph * 1.7) * (0.3 + u)
                R[bn] = arm_rot(bn, curl + D(3) * br * (1 if k == 0 else 0), side)
        mantle(R, lambda k: D(2.5) * math.sin(TAU * (2 * t - 0.1 * k)) * (k + 1) * 0.6)
        R["kr_head"] = wq(rig, "kr_head", Z, D(6) * math.sin(TAU * t + 0.5)) @ wq(rig, "kr_head", X, D(2) * br)
        c.key(f, R, "kr_root", (0, 0, 0.04 * math.sin(TAU * 2 * t)))
    c.done()


# ====================================================================== Giant isopod
def isopod_clips(rig):
    b = rig.data.bones
    legs = []
    for side, s in (("R", 1), ("L", -1)):
        for i in range(1, 8):
            ch = ["is_leg%s%d_%d" % (side, i, k) for k in (1, 2, 3)]
            if ch[0] in b:
                legs.append((side, s, i, ch))
    ants = [["is_ant%s_%d" % (sd, k) for k in range(1, 6)] for sd in ("R", "L")]
    claws = [["is_claw%s_%d" % (sd, k) for k in (1, 2)] for sd in ("R", "L")]

    def leg_rot(R, s, ch, sweep, lift, tuck=0.0):
        o = Vector((s, 0, 0)); la = o.cross(Z)                    # lift axis: + raises the leg
        R[ch[0]] = wq(rig, ch[0], Z * s, sweep) @ wq(rig, ch[0], la, lift)
        R[ch[1]] = wq(rig, ch[1], la, -0.5 * lift + tuck)
        R[ch[2]] = wq(rig, ch[2], la, -0.3 * lift - 0.6 * tuck)

    def antennae(R, t, amp, base_l=0.0, base_r=0.0):
        for j, ch in enumerate(ants):
            sgn = 1 if j == 0 else -1
            for k, bn in enumerate(ch):
                u = k / 4
                yaw = (base_l if j else base_r) * (1 if k == 0 else 0.3) + amp * math.sin(TAU * (t - 0.08 * k) + j * 1.9) * (0.3 + u)
                pit = D(3) * math.sin(TAU * (2 * t - 0.1 * k) + j) * (0.3 + u)
                R[bn] = wq(rig, bn, Z, yaw * sgn) @ wq(rig, bn, X, pit)

    # ---- IS_Walk: 36f (1.5 s); metachronal wave back -> front, L/R antiphase, duty 0.65
    c = Clip(rig, "IS_Walk", 36)
    SW, LIFT, DUTY = D(15), D(16), 0.65
    for f, t, _ in c.frames():
        R = {}
        for side, s, i, ch in legs:
            p = (t + (7 - i) * (1.0 / 7) * 0.55 + (0.5 if side == "L" else 0.0)) % 1.0   # hind legs lead
            if p < DUTY:                                       # stance: foot planted, sweeps front -> back linearly
                sweep = -SW + 2 * SW * p / DUTY; lift = 0.0
            else:                                              # swing: lift and bring forward
                q = (p - DUTY) / (1 - DUTY)
                sweep = SW - 2 * SW * ease(q); lift = LIFT * math.sin(math.pi * q)
            leg_rot(R, s, ch, sweep, lift)
        bob = math.sin(TAU * 2 * t)
        for k, bn in enumerate(("is_body", "is_seg3", "is_seg2", "is_seg1")):
            R[bn] = wq(rig, bn, Y, D(0.8) * math.sin(TAU * (t - 0.05 * k))) @ wq(rig, bn, X, D(0.5) * bob)
        for k, bn in enumerate(("is_seg5", "is_seg6", "is_seg7", "is_pleon", "is_tail")):
            R[bn] = wq(rig, bn, Y, D(0.6) * math.sin(TAU * (t - 0.05 * (k + 4))))
        R["is_head"] = wq(rig, "is_head", Z, D(2) * math.sin(TAU * t + 0.5))
        antennae(R, t * 2, D(6))
        for j, ch in enumerate(claws):
            R[ch[0]] = wq(rig, ch[0], X, D(5) * math.sin(TAU * 2 * t + j * math.pi))
        c.key(f, R, "is_root", (0, 0, 0.006 * bob))
    c.done()
    # ---- IS_Idle: 96f - standing still; two single-leg shuffles, antennae sweep with follow-through, mouthparts work
    c = Clip(rig, "IS_Idle", 96)
    for f, t, _ in c.frames():
        R = {}
        for side, s, i, ch in legs:
            shuffle = bump(t, 0.25, 0.06) if (side, i) == ("R", 3) else bump(t, 0.68, 0.06) if (side, i) == ("L", 5) else 0.0
            leg_rot(R, s, ch, D(4) * shuffle, D(12) * shuffle)
        br = math.sin(TAU * 2 * t)
        for k, bn in enumerate(("is_body", "is_seg3", "is_seg2", "is_seg1")):
            R[bn] = wq(rig, bn, X, D(0.6) * br * (k + 1) / 4)
        R["is_head"] = wq(rig, "is_head", Z, D(5) * math.sin(TAU * t)) @ wq(rig, "is_head", X, D(2) * math.sin(TAU * 2 * t + 1))
        antennae(R, t, D(14), base_l=D(4) * math.sin(TAU * t), base_r=D(4) * math.sin(TAU * t + 2))
        for j, ch in enumerate(claws):
            w = max(0.0, math.sin(TAU * 4 * t + j * math.pi)) ** 2
            R[ch[0]] = wq(rig, ch[0], X, D(10) * w); R[ch[1]] = wq(rig, ch[1], X, D(8) * w)
        R["is_uroR"] = wq(rig, "is_uroR", Z, D(3) * br); R["is_uroL"] = wq(rig, "is_uroL", Z, -D(3) * br)
        c.key(f, R, "is_root", (0, 0, 0.004 * br))
    c.done()


# ====================================================================== run on whatever rigs are in this file
SPEEDS = {"EEL_Swim": 130, "GT_Swim": 175, "KR_Swim": 120, "IS_Walk": 30}   # cm/s natural forward speed
DONE = []
for rn, fn, default in (("DeepSeaEel_Rig", eel_clips, "EEL_Swim"), ("Gigantura_Rig", gigantura_clips, "GT_Swim"),
                        ("Kraken_Rig", kraken_clips, "KR_Swim"), ("GiantIsopod_Rig", isopod_clips, "IS_Walk")):
    r = bpy.data.objects.get(rn)
    if not r:
        continue
    keep = r.location.copy(); r.location = (0, 0, 0)
    fn(r)
    r.location = keep
    a = bpy.data.actions[default]; r.animation_data.action = a
    if hasattr(r.animation_data, "action_slot") and len(a.slots):
        r.animation_data.action_slot = a.slots[0]
    DONE.append(rn)
print("MONSTER_V5", DONE, flush=True)
