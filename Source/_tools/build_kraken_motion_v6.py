# Kraken v6 (2026-11-30): smooth skin + spring-driven motion, 11 clips.  exec after the definitions of build_monster_motion_v5.py.
#  skin : along every limb the weight is spread over 3 bones with a quadratic B-spline (was ~rigid to one bone -> creases).
#         Bones, rest pose, mesh and UVs are unchanged, so the Unreal skeleton stays the same.
#  motion: every clip gives TARGET curl / side angles per limb bone; a damped spring per bone follows the target, slower toward
#         the tip (water drag).  Loops are simulated until periodic; one-shots start and end in the KR_Idle frame-1 pose.
K = bpy.data.objects["Kraken_Rig"]; KB = K.data.bones
CHAINS = [["kr_arm%d_%d" % (a, k) for k in range(1, 7)] for a in range(1, 9)] + [["kr_tent%s_%d" % (s, k) for k in range(1, 9)] for s in "RL"]
MANTLE = ("kr_mantle_01", "kr_mantle_02", "kr_mantle_03")


def smooth_skin(body):
    G = {n: body.vertex_groups[n] for c in CHAINS for n in c if n in body.vertex_groups}
    name = {g.index: g.name for g in body.vertex_groups}
    where = {n: ci for ci, c in enumerate(CHAINS) for n in c}
    for v in body.data.vertices:
        tot = {}
        for g in v.groups:
            ci = where.get(name[g.group])
            if ci is not None: tot[ci] = tot.get(ci, 0.0) + g.weight
        for ci, w in tot.items():
            if w <= 0: continue
            c = CHAINS[ci]; best = None
            for k, n in enumerate(c):
                a, d = KB[n].head_local, KB[n].tail_local - KB[n].head_local
                t = max(0.0, min(1.0, (v.co - a).dot(d) / d.length_squared)); e = (v.co - a - d * t).length_squared
                if best is None or e < best[0]: best = (e, k, t)
            _, k, f = best; ws = {}
            for kk, x in ((k - 1, 0.5 * (1 - f) ** 2), (k, 0.75 - (f - 0.5) ** 2), (k + 1, 0.5 * f * f)):
                kk = max(0, min(len(c) - 1, kk)); ws[kk] = ws.get(kk, 0.0) + x
            for kk, n in enumerate(c):
                if ws.get(kk, 0) * w > 1e-4: G[n].add([v.index], ws[kk] * w, "REPLACE")
                else: G[n].remove([v.index])
    for v in body.data.vertices:                                              # at most 4 bones per vertex, normalised
        gs = sorted(((g.group, g.weight) for g in v.groups), key=lambda x: -x[1]); t = sum(w for _, w in gs[:4])
        for k, (gi, w) in enumerate(gs):
            if k < 4: body.vertex_groups[gi].add([v.index], w / t, "REPLACE")
            else: body.vertex_groups[gi].remove([v.index])


AXK = {}
for ch_ in CHAINS:
    h_ = KB[ch_[0]].head_local; o_ = Vector((h_.x, 0, h_.z)).normalized()
    for n_ in ch_: AXK[n_] = (o_.cross((KB[n_].tail_local - KB[n_].head_local).normalized()).normalized(), o_)
PH = [0.0, 2.4, 4.8, 0.9, 3.3, 5.7, 1.8, 4.2, 0.6, 3.6]                       # scattered phases: no two limbs in step
def S(x): return math.sin(TAU * x)
def pulse(t, up=0.3):                                                         # smooth asymmetric jet: fast squeeze, slow refill
    t %= 1.0
    return ease(t / up) if t < up else 1 - ease((t - up) / (1 - up))


# ---- targets: fn(t, i) -> (limb(ci, k, u, tent) -> (curl, side) deg, mantle (pitch, yaw) deg, head (pitch, yaw) deg, root m)
def idle_t(t, i):
    def limb(ci, k, u, tent):
        a = 1 + ci % 2
        return ((8 if k == 0 else 1.0) + (3.5 if tent else 5.5) * (0.35 + 0.65 * u) * S(a * t - 0.10 * k + PH[ci] / TAU) + 1.5 * S(3 * t - 0.06 * k),
                3.5 * (0.3 + 0.7 * u) * S(t - 0.09 * k + PH[ci] * 0.4))
    return limb, (2.0 * S(3 * t), 2.5 * S(t)), (1.5 * S(2 * t), 5 * S(t + 0.1)), (0.02 * S(t), 0.03 * S(2 * t), 0.05 * S(t + 0.2))
def swim_t(gather, jet_amp, surge):
    def fn(t, i):
        j = pulse(t)
        def limb(ci, k, u, tent):
            jl = pulse(t - 0.045 * k)
            base = (8 if k == 0 else 0.8) if tent else (gather if k == 0 else 2.6)
            return (base - jet_amp * (0.4 + u) * jl * (0.5 if tent else 1) + 5.0 * u * S(t - 0.11 * k + PH[ci] / TAU * 0.3),
                    4.0 * (0.3 + u) * S(t - 0.1 * k + PH[ci] * 0.3))
        return limb, (4.5 * S(t - 0.1) - 2 * j, 1.5 * S(t)), (1.5 * S(t + 0.2), 0), (0, -surge * j, 0.02 * S(t + 0.15))
    return fn
def search_t(t, i):                                                           # limbs reach out one after another
    def limb(ci, k, u, tent):
        p = max(0.0, S(t - ci / 10)) ** 2
        return ((6 if k == 0 else 1) - 8 * p * (1 - 0.5 * u) + 4.5 * u * S(2 * t - 0.11 * k + PH[ci] / TAU),
                (7 * p + 2.5) * (0.4 + 0.6 * u) * S(2 * t - 0.09 * k + PH[ci] * 0.3))
    return limb, (2 * S(2 * t), 4 * S(t)), (2 * S(2 * t), 13 * S(t)), (0.05 * S(t), 0, 0.04 * S(2 * t))
def grab_t(t, i):                                                             # holding prey: wrapped arms squeeze in waves
    def limb(ci, k, u, tent):
        return ((20 if k == 0 else 8) * (0.5 if tent else 1) + 3 * pulse(t - 0.05 * k - 0.04 * ci), 2 * S(t - 0.08 * k + PH[ci]))
    return limb, (3 * S(t), 0), (2 * S(t), 2 * S(t)), (0, 0.03 * S(t), 0.02 * S(t))


def env(i, a, b, c, d): return ease((i - a) / (b - a)) * (1 - ease((i - c) / (d - c)))       # 0 -> 1 (a..b), hold, 1 -> 0 (c..d)
def over_idle(fn):                                                            # one-shot = KR_Idle frame-1 pose + extra
    def out(t, i):
        L0, M0, H0, R0 = idle_t(0.0, 0); lf, m, h, r = fn(t, i)
        def limb(ci, k, u, tent):
            a, b = L0(ci, k, u, tent), lf(ci, k, u, tent); return a[0] + b[0], a[1] + b[1]
        return limb, tuple(map(sum, zip(M0, m))), tuple(map(sum, zip(H0, h))), tuple(map(sum, zip(R0, r)))
    return out
def nothing(t, i): return (lambda *a: (0, 0)), (0, 0), (0, 0), (0, 0, 0)
def attack_x(t, i):                                                           # open 0-9, lunge + wrap, grab at frame 16, release
    o, g = env(i, 0, 9, 9, 17), env(i, 8, 16, 24, 44); l = ease((i - 7) / 11)
    return (lambda ci, k, u, tent: ((-4 * o + 4 * g if tent else -(24 if k == 0 else 6) * o + (20 if k == 0 else 9) * g), 2.5 * u * g * S(i / 20 - 0.1 * k + PH[ci])),
            (-8 * o + 7 * g, 0), (9 * o - 9 * g, 0), (0, 0.15 * o - 1.0 * l, 0))
def hit_x(t, i):
    j, w = env(i, 0, 5, 7, 34), env(i, 4, 11, 14, 46)
    return (lambda ci, k, u, tent: (((4 if tent else 12 if k == 0 else 7) * j), 5 * u * w * S(i / 16 - 0.08 * k + PH[ci])),
            (-9 * j, 3 * w * S(i / 18)), (9 * j, 4 * w * S(i / 18)), (0, 0.4 * env(i, 0, 7, 10, 44), 0.06 * j))
def alert_x(t, i):
    j = env(i, 0, 12, 22, 44)
    return (lambda ci, k, u, tent: (-(18 if k == 0 else 4.5) * j * (0.4 if tent else 1) + 4 * u * j * S(i / 14 - 0.1 * k + PH[ci]), 0),
            (6 * j, 0), (-7 * j, 0), (0, 0.15 * j, 0.10 * j))
def turn_x(s):                                                                # in place, no root rotation: game code turns the actor
    def fn(t, i):
        j, b = env(i, 0, 14, 18, 44), env(i, 10, 24, 26, 46)
        return (lambda ci, k, u, tent: (3 * b * u, s * AXK[CHAINS[ci][k]][1].z * 6 * (0.5 + u) * (j - 0.5 * b)),
                (0, -s * 7 * j), (0, s * 16 * j), (0, 0, 0.03 * j))
    return fn
def death_x(t, i):
    a, b = env(i, 0, 8, 12, 40), ease((i - 14) / 60)
    return (lambda ci, k, u, tent: ((3 if tent else 10 if k == 0 else 6) * a + (5 if k else -12) * b * (0.5 if tent else 1), 4 * a * u * S(i / 15 + PH[ci]) + 9 * b * u * math.sin(PH[ci])),
            (-8 * a + 14 * b, 7 * b), (8 * a + 24 * b, 10 * b), (0.1 * b, 0.25 * a + 0.1 * b, -1.0 * b))


class Spring:                                                                 # damped spring, 4 substeps per frame
    def __init__(self, x, w): self.x, self.v, self.w = x, 0.0, w
    def step(self, target):
        w, h = self.w, 1 / 96
        for _ in range(4):
            self.v += (w * w * (target - self.x) - 2 * 0.95 * w * self.v) * h; self.x += self.v * h
        return self.x


def chan(fn, t, i):                                                           # target -> flat list of scalars
    limb, m, h, r = fn(t, i); out = []
    for ci, c in enumerate(CHAINS):
        for k in range(len(c)): out += limb(ci, k, k / (len(c) - 1), len(c) == 8)
    return out + [m[0], m[1], m[0] * 0.7, m[1] * 0.8, m[0] * 0.5, m[1] * 0.6] + list(h) + list(r)
WS = []
for c_ in CHAINS:
    for k_ in range(len(c_)): WS += [19 - 8 * k_ / (len(c_) - 1)] * 2          # rad/s: base quick, tip lazy
WS += [13] * 8 + [17] * 3


def bake(name, N, fn, loop, stiff=1.0, hold=False):
    c = Clip(K, name, N, loop); N = c.N
    if loop:
        sp = [Spring(x, w * stiff) for x, w in zip(chan(fn, 0, 0), WS)]
        for _ in range(8):                                                    # run until the motion repeats exactly
            rows = [[s.step(x) for s, x in zip(sp, chan(fn, i / N, i))] for i in range(N)]
        rows.append(rows[0])
    else:
        sp = [Spring(x, w * stiff) for x, w in zip(HOME, WS)]; base = chan(over_idle(nothing), 0, 0)
        rows = [list(HOME)]
        for i in range(1, N):                                                 # offset so the rest target equals HOME exactly
            rows.append([s.step(x - b + h) for s, x, b, h in zip(sp, chan(fn, i / (N - 1), i), base, HOME)])
        if not hold:                                                          # ease out the residue: ends exactly in HOME (root y keeps the lunge)
            fin = list(HOME); fin[-2] += round(rows[-1][-2] - HOME[-2], 1)
            res = [f - x for f, x in zip(fin, rows[-1])]; Z0 = N - 16
            for i in range(Z0, N):
                e = ease((i - Z0) / (N - 1 - Z0)); rows[i] = [x + e * d for x, d in zip(rows[i], res)]
    for f, row in enumerate(rows, 1):
        R = {}; p = 0
        for ch in CHAINS:
            for bn in ch:
                ca, o = AXK[bn]; R[bn] = wq(K, bn, ca, D(row[p])) @ wq(K, bn, o, D(row[p + 1])); p += 2
        for bn in MANTLE: R[bn] = wq(K, bn, X, D(row[p])) @ wq(K, bn, Z, D(row[p + 1])); p += 2
        R["kr_head"] = wq(K, "kr_head", Z, D(row[p + 1])) @ wq(K, "kr_head", X, D(row[p]))
        c.key(f, R, "kr_root", row[p + 2:p + 5])
    for fc in [fc for l in c.act.layers for s in l.strips for cb in s.channelbags for fc in cb.fcurves]:
        for kp in fc.keyframe_points: kp.interpolation = "LINEAR"
    if name == "KR_Attack":
        cur = [sum(r[0:96:2]) for r in rows]; print("GRABFRAME", 1 + cur.index(max(cur)), "openest", 1 + cur.index(min(cur)), flush=True)
    c.done(); return rows


keep_ = K.location.copy(); K.location = (0, 0, 0)
HOME = bake("KR_Idle", 144, idle_t, True)[0]
bake("KR_Swim", 48, swim_t(24, 11, 0.16), True)
bake("KR_SwimFast", 32, swim_t(28, 13, 0.22), True, 1.25)
bake("KR_Search", 144, search_t, True)
bake("KR_Grab", 72, grab_t, True)
for nm_, n_, fx_, st_ in (("KR_Attack", 56, attack_x, 1.7), ("KR_Hit", 56, hit_x, 1.5), ("KR_Alert", 56, alert_x, 1.1),
                          ("KR_TurnL", 56, turn_x(1), 1.0), ("KR_TurnR", 56, turn_x(-1), 1.0)):
    bake(nm_, n_, over_idle(fx_), False, st_)
bake("KR_Death", 96, over_idle(death_x), False, 1.1, hold=True)
smooth_skin(bpy.data.objects["SK_Kraken_Body"])
K.location = keep_; a_ = bpy.data.actions["KR_Swim"]; K.animation_data.action = a_; K.animation_data.action_slot = a_.slots[0]
