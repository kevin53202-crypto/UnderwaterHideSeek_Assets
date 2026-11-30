# Diver animations v4 (2026-11-28) — run AFTER anim_kit.py + build_diver_anims_v3.py; replaces 2 clips and adds 2.
#  - DV_SwimIdle: horizontal hover (v3 leaned only ~50 deg, which reads as "standing" from the game's top-down camera).
#    Same horizontal body line as DV_Swim, frog trim legs, hands sculling under the chest, breathing, looking around.
#  - DV_Pickup: v3 tipped head-down ~90 deg and stopped the hand in mid-water (59 cm above the feet origin) — read as
#    "pulling something out of the ground". Now: eyes first, sink toward the floor, upper body tips only ~35 deg, the hand
#    reaches the FLOOR (FLOOR_Z, see below) in front, grabs (GrabItem @34), lifts, checks, pockets, rises back to the hover.
#  - DV_TurnL / DV_TurnR (new, 20f, not looped): head leads, spine curves into the turn, one asymmetric fin sweep.
#  - DV_SwimTurnL/R (56f loop) and DV_SwimFastTurnL/R (28f loop): turning WHILE swimming, same beat as DV_Swim / DV_SwimFast.
#    Played by game code while the diver's yaw is catching up to the input direction (see README_UNREAL, diver section).
# Game placement (team code AbyssDiver.cpp): mesh 60 cm below the pawn centre, scale 1.55, pawn sphere radius 36 cm ->
# when the sphere touches the floor, the floor is ~24 cm above the mesh origin = 0.155 m in model units.
V = Vector
FLOOR_Z = 0.16                   # model units (m) above the feet origin where the sea floor is in game
_rig_loc = rig.location.copy(); rig.location = (0, 0, 0); bpy.context.view_layer.update()

HSWIM = {"pelvis": [("X", 84)], "spine_01": [("X", -3)], "spine_02": [("X", -4)], "spine_03": [("X", -6)],
         "neck_01": [("X", -30)], "head": [("X", -38)]}
HARMS = sym({"clavicle_l": [("Z", -4)], "upperarm_l": [("Z", -48), ("Y", 70)], "lowerarm_l": [("Z", -100)],
             "hand_l": [("Y", 8), ("T", -28)]})                   # forearms folded under the chest
HFROG = sym({"thigh_l": [("X", 4), ("Y", -12)], "calf_l": [("X", 92)], "foot_l": [("X", -10)]})   # knees bent, fins level behind the knees (11-30: was 60 = fins pointing straight up)
HOVER_H = merge(HSWIM, HARMS, HFROG)

# ---------------------------------------------------------------- DV_SwimIdle v4 (144f loop, 6 s)
act = new_action("DV_SwimIdle")
BREATH = {"spine_03": [("X", -2.5)], "spine_02": [("X", -1)], "clavicle_l": [("Y", -3)], "clavicle_r": [("Y", 3)], "neck_01": [("X", 1.5)]}
SC_A = sym({"lowerarm_l": [("Z", -10)], "hand_l": [("T", -22), ("Y", -8)]})
SC_B = sym({"lowerarm_l": [("Z", 8)], "hand_l": [("T", 16), ("Y", 8)]})
KEYS = [
    (1,   HOVER_H),
    (24,  merge(HOVER_H, BREATH, SC_A, {"head": [("Z", 14)], "pelvis": [("L", (0, 0, 0.012))]})),                # look left, breathe in (rise)
    (48,  merge(HOVER_H, SC_B, {"head": [("Z", 4), ("X", 3)], "thigh_r": [("X", 10)], "calf_r": [("X", -28)], "foot_r": [("X", -14)]})),  # small fin scull
    (72,  merge(HOVER_H, BREATH, SC_A, {"head": [("Z", -15)], "pelvis": [("L", (0, 0, 0.012))]})),               # look right
    (96,  merge(HOVER_H, SC_B, {"head": [("Z", -3), ("X", 4)], "thigh_l": [("X", 10)], "calf_l": [("X", -28)], "foot_l": [("X", -14)]})),
    (120, merge(HOVER_H, BREATH, {"head": [("X", -4)], "pelvis": [("X", -2), ("L", (0, 0, 0.01))]})),
    (145, HOVER_H),
]
for f, p in KEYS:
    key_pose(f, p, lag=1.0)
finish(act, 1, 144, loop=True, arms=True, legs=0.5, layer=0.8)

# ---------------------------------------------------------------- DV_TurnL / DV_TurnR (20f): head leads, body curves, one fin sweep
def turn_pose(s, amt):           # s = +1 left / -1 right
    return {"head": [("Z", 38 * s * amt)], "neck_01": [("Z", 16 * s * amt)],
            "spine_03": [("Y", 15 * s * amt)], "spine_02": [("Y", 12 * s * amt)], "spine_01": [("Y", 8 * s * amt)],
            "pelvis": [("Y", -6 * s * amt)], "clavicle_l": [("Z", -6 * s * amt)], "clavicle_r": [("Z", -6 * s * amt)]}
def sweep(s, amt):               # outside leg (right for a left turn) sweeps out-back, inside leg tucks
    o, i = ("r", "l") if s > 0 else ("l", "r")
    so = -1 if o == "r" else 1
    return {f"thigh_{o}": [("Y", 18 * so * amt), ("X", 8 * amt)], f"calf_{o}": [("X", -40 * amt)], f"foot_{o}": [("X", 10 * amt)],
            f"thigh_{i}": [("X", -6 * amt)], f"calf_{i}": [("X", 10 * amt)]}
for name, s in (("DV_TurnL", 1), ("DV_TurnR", -1)):
    act = new_action(name)
    KEYS = [(1, HOVER_H, 0), (6, merge(HOVER_H, turn_pose(s, 1.0)), 0.6),
            (11, merge(HOVER_H, turn_pose(s, 0.8), sweep(s, 1.0)), 0.6),
            (16, merge(HOVER_H, turn_pose(s, 0.3), sweep(s, 0.3)), 0.6), (20, HOVER_H, 0)]
    for f, p, lg in KEYS:
        key_pose(f, p, lag=lg)
    finish(act, 1, 20, seed=31 + s, smooth=1, layer=0.3)

# ---------------------------------------------------------------- DV_Pickup v4 (72f, GrabItem @34)
act = new_action("DV_Pickup")
ITEM = V((-0.12, -0.70, FLOOR_Z + 0.12))        # right wrist just above the part lying on the floor (glove reaches it), ~62 cm ahead
LOOK = merge(HOVER_H, {"neck_01": [("X", 14)], "head": [("X", 22)]})                     # eyes find the part
SINK = merge(HOVER_H, {"pelvis": [("X", 12), ("L", (0, -0.03, -0.24))], "spine_02": [("X", 5)], "spine_03": [("X", 5)],
                       "neck_01": [("X", 4)], "head": [("X", -6)],
                       "thigh_l": [("X", 8)], "calf_l": [("X", -12)], "thigh_r": [("X", 4)],
                       "upperarm_l": [("Z", -10), ("Y", -20)], "lowerarm_l": [("Z", 50)]})   # left arm out for balance
KICK = merge(SINK, {"thigh_l": [("X", 10)], "calf_l": [("X", -34)], "thigh_r": [("X", 8)], "calf_r": [("X", -28)]})
REACH = merge(SINK, {"pelvis": [("X", 4), ("L", (0, -0.02, -0.03))], "spine_03": [("X", 3)], "clavicle_r": [("Y", 8)]})   # shoulder drops to lengthen the reach
OPEN = side_r([("Y", -10), ("T", -15)]); CURL = side_r([("Y", 18), ("T", -10)])
RISE = merge(HOVER_H, {"pelvis": [("X", 6), ("L", (0, 0, -0.14))], "neck_01": [("X", 8)], "head": [("X", 12)]})
INSPECT = merge(HOVER_H, {"pelvis": [("L", (0, 0, -0.05))], "head": [("X", 18), ("Z", -8), ("Y", 8)], "neck_01": [("X", 8)]})
KEYS = [
    (1,  HOVER_H, 0, None),
    (8,  LOOK, 1.0, None),
    (18, KICK, 1.0, None),                                                    # one small kick down toward the floor
    (29, REACH, 0.6, {"r": (ITEM + V((0.02, 0.04, 0.08)), OPEN)}),
    (34, REACH, 0, {"r": (ITEM, OPEN)}),                                      # touch -> GrabItem
    (37, REACH, 0, {"r": (ITEM + V((0, 0, -0.008)), CURL)}),
    (42, REACH, 0, {"r": (ITEM + V((0, 0.01, 0.02)), CURL)}),                 # weight
    (51, RISE, 0.8, {"r": (V((-0.12, -0.55, 0.62)), CURL)}),                  # part comes up to the chest
    (58, INSPECT, 0.8, {"r": (V((-0.06, -0.62, 0.86)), side_r([("Y", 10), ("T", 35)]))}),
    (65, HOVER_H, 0.8, {"r": (V((-0.24, -0.05, 0.74)), side_r([("Y", 20)]))}),  # into the thigh pocket
    (72, HOVER_H, 0, None),
]
for f, p, lg, hands in KEYS:
    key_pose(f, p, lag=lg, hands=hands)
finish(act, 1, 72, seed=3, legs=0.5, spine=0.6, smooth=2)

# ---------------------------------------------------------------- swimming turns (same beat as DV_Swim / DV_SwimFast, loopable)
# DV_SwimTurnL/R (56f, frog kick) and DV_SwimFastTurnL/R (28f, flutter): the v3 swim keys + a turn layer on top:
# head looks into the turn first, spine curves toward it, the body banks into it, the outside leg sweeps wider.
# Same frame count and kick phase as the straight clips, so the game can swap Swim <-> SwimTurn at any frame without a pop.
BANK = 1                                  # flip to -1 if the bank reads the wrong way in game
def curve(s, amt=1.0):                    # s = +1 left / -1 right
    return {"head": [("Z", 24 * s * amt)], "neck_01": [("Z", 9 * s * amt)],
            "spine_03": [("Y", 10 * s * amt)], "spine_02": [("Y", 8 * s * amt)], "spine_01": [("Y", 6 * s * amt)],
            "pelvis": [("Z", -14 * s * BANK * amt)]}
def wide(s, amt):                         # outside leg (right for a left turn) sweeps further out
    o = "r" if s > 0 else "l"
    return {f"thigh_{o}": [("Y", (12 if o == "r" else -12) * amt)], f"calf_{o}": [("X", 8 * amt)]}
for name, s in (("DV_SwimTurnL", 1), ("DV_SwimTurnR", -1)):
    act = new_action(name)
    KEYS = [(1, merge(BODY, GLIDE2, curve(s))), (14, merge(BODY, RECOV, wide(s, 0.6), curve(s), {"pelvis": [("X", 2)]})),
            (21, merge(BODY, TURN, wide(s, 1.0), curve(s), {"pelvis": [("X", 2)]})), (28, merge(BODY, POWER, wide(s, 1.0), SURGE, curve(s, 1.1))),
            (34, merge(BODY, SNAP, SURGE, curve(s, 1.1))), (46, merge(BODY, GLIDE, curve(s), {"head": [("Z", 4 * s)]})), (57, merge(BODY, GLIDE2, curve(s)))]
    for f, p_ in KEYS:
        key_pose(f, p_, lag=0.6)
    finish(act, 1, 56, loop=True, arms=True, legs=0.2, layer=0.8)
def fast_wide(s, k):                      # outside leg kicks ~30 % bigger
    o = "r" if s > 0 else "l"
    return {f"thigh_{o}": [("X", 5 * k), ("Y", (8 if o == "r" else -8))]}
for name, s in (("DV_SwimFastTurnL", 1), ("DV_SwimFastTurnR", -1)):
    act = new_action(name)
    KEYS = [(1, merge(FAST, flutter(1), curve(s, 0.8), fast_wide(s, 1))), (8, merge(FAST, flutter(-1), curve(s, 0.8), fast_wide(s, -1), {"pelvis": [("X", -2)]})),
            (15, merge(FAST, flutter(1), curve(s, 0.8), fast_wide(s, 1))), (22, merge(FAST, flutter(-1), curve(s, 0.8), fast_wide(s, -1), {"pelvis": [("X", -2)]})),
            (29, merge(FAST, flutter(1), curve(s, 0.8), fast_wide(s, 1)))]
    for f, p_ in KEYS:
        key_pose(f, p_, lag=0.4)
    finish(act, 1, 28, loop=True, legs=0.0, layer=0.4)

for e in [o for o in bpy.data.objects if o.name.startswith("_IKT_")]:
    bpy.data.objects.remove(e)
rig.location = _rig_loc
_a = bpy.data.actions["DV_SwimIdle"]; rig.animation_data.action = _a
if hasattr(rig.animation_data, "action_slot") and len(_a.slots): rig.animation_data.action_slot = _a.slots[0]
print("DV_ANIMS_V4", sorted((a.name, tuple(a.frame_range)) for a in bpy.data.actions if a.name.startswith("DV_")))
