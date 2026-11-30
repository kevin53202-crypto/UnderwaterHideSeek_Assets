# Diver animations v5 (2026-11-30): merge of the school swim v4 and the 11-28 clips.  exec after anim_kit, v3, v4 (needs TOOLS).
#  DV_Swim / DV_SwimFast / DV_Idle_Vertical / DV_Idle_Stand : build_diver_swim_v4.py
#  DV_SwimIdle, DV_Pickup, DV_TurnL/R                       : build_diver_anims_v4.py   (swim v4's 16 s idle kept as DV_SwimIdle_Long)
#  DV_SwimTurnL/R, DV_SwimFastTurnL/R                       : here, = swim v4 pose + turn layer, so the beat matches DV_Swim / DV_SwimFast
import os
bpy.data.actions["DV_SwimIdle"].name = "_keep_idle"
for n_ in ("DV_SwimIdle_Long",):
    if n_ in bpy.data.actions: bpy.data.actions.remove(bpy.data.actions[n_])
exec(open(os.path.join(TOOLS, "build_diver_swim_v4.py"), encoding="utf-8").read())
bpy.data.actions["DV_SwimIdle"].name = "DV_SwimIdle_Long"
bpy.data.actions["_keep_idle"].name = "DV_SwimIdle"

rig.location = (0, 0, 0); bpy.context.view_layer.update()
BANK5 = -14                                # deg; sign checked by the assert below (inside shoulder must drop)
def turn5(s, amt):                        # s = +1 left / -1 right
    return {"head": [("Z", 24 * s * amt)], "neck_01": [("Z", 9 * s * amt)], "spine_03": [("Y", 10 * s * amt)],
            "spine_02": [("Y", 8 * s * amt)], "spine_01": [("Y", 6 * s * amt)], "pelvis": [("Z", BANK5 * s * amt)]}
for base_, fn_, N_, arms_, amt_ in (("DV_SwimTurn", swim_pose, N_SWIM, arms_tuck, 1.0), ("DV_SwimFastTurn", fast_pose, N_FAST, arms_fast, 0.8)):
    for sd_, s_ in (("L", 1), ("R", -1)):
        o_ = "r" if s_ > 0 else "l"
        def pose_(t, fn_=fn_, s_=s_, o_=o_, amt_=amt_):
            return merge(fn_(t), turn5(s_, amt_), {"thigh_" + o_: [("Y", 8 * s_)]})          # outside leg further out
        bake_cycle(base_ + sd_, N_, pose_, arms_)
        bpy.context.scene.frame_set(1)
        P_ = lambda b: rig.pose.bones[b].head
        drop_ = (P_("upperarm_r").z - P_("upperarm_l").z) * s_; side_ = (P_("head").x - P_("pelvis").x) * s_
        print("TURNCHECK", base_ + sd_, "inside shoulder lower by %.1f cm, head toward turn %.1f cm" % (drop_ * 100, side_ * 100), flush=True)
        assert drop_ > 0.02 and side_ > 0.02, "bank / curve points the wrong way"
for e in [o for o in bpy.data.objects if o.name.startswith("_IKT_")]: bpy.data.objects.remove(e)
rig.location = _rig_loc
_a = bpy.data.actions["DV_SwimIdle"]; rig.animation_data.action = _a
if len(_a.slots): rig.animation_data.action_slot = _a.slots[0]
