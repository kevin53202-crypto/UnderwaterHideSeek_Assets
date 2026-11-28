# Rebuild the diver animations (v3 + v4 overrides) in the scene, then measure / render / export.
#   blender -b --factory-startup Source/DiveGear_Scene.blend --python Source/_tools/dev/run_diver_anims.py -- <assets_dir> [--sheet <out_dir> <clip,clip>] [--export <new_scene.blend>]
# Always prints, per clip: lowest body point and right-hand height (model units, feet origin) so floor clipping shows up.
import bpy, sys, os
from mathutils import Vector
a = sys.argv[sys.argv.index("--") + 1:]; A = os.path.abspath(a[0])
T = os.path.join(A, "Source", "_tools"); g = {"__name__": "__main__"}
for f in ("anim_kit.py", "build_diver_anims_v3.py", "build_diver_anims_v4.py"):
    exec(open(os.path.join(T, f), encoding="utf-8").read(), g)
rig = bpy.data.objects["Diver_Rig"]; body = bpy.data.objects["SK_Diver_Body"]; scn = bpy.context.scene
dg = bpy.context.evaluated_depsgraph_get(); Hi = rig.matrix_world.inverted()
for nm in ("DV_SwimIdle", "DV_Swim", "DV_TurnL", "DV_TurnR", "DV_SwimTurnL", "DV_SwimTurnR", "DV_SwimFastTurnL", "DV_SwimFastTurnR", "DV_Pickup"):
    act = bpy.data.actions[nm]; rig.animation_data.action = act
    if len(act.slots): rig.animation_data.action_slot = act.slots[0]
    f0, f1 = (int(v) for v in act.frame_range); lo, hand = 9, 9
    for f in range(f0, f1 + 1, 2):
        scn.frame_set(f); dg.update(); ev = body.evaluated_get(dg); me = ev.to_mesh()
        lo = min(lo, min((Hi @ (ev.matrix_world @ v.co)).z for v in me.vertices)); ev.to_mesh_clear()
        hand = min(hand, (Hi @ (rig.matrix_world @ rig.pose.bones["hand_r"].tail)).z)
    print(f"MEASURE {nm:12s} frames {f0}-{f1}  lowest body {lo*100:6.1f}cm  lowest hand {hand*100:6.1f}cm  (floor {g['FLOOR_Z']*100:.0f}cm)", flush=True)
if "--sheet" in a:
    i = a.index("--sheet"); out, clips = a[i + 1], a[i + 2].split(",")
    scn.render.engine = "BLENDER_WORKBENCH"; sh = scn.display.shading; sh.light = "STUDIO"; sh.color_type = "SINGLE"
    sh.single_color = (0.75, 0.72, 0.68); sh.show_cavity = True; scn.render.resolution_x = scn.render.resolution_y = 380
    for o in scn.objects: o.hide_render = o not in (rig, body)
    floor = bpy.data.objects.new("_floor", bpy.data.meshes.new("_floor")); scn.collection.objects.link(floor)
    import bmesh; bm = bmesh.new(); bmesh.ops.create_grid(bm, x_segments=1, y_segments=1, size=1.6); bm.to_mesh(floor.data); bm.free()
    floor.location = rig.matrix_world @ Vector((0, -0.4, g["FLOOR_Z"]))
    cam = bpy.data.objects.new("_cam", bpy.data.cameras.new("_cam")); scn.collection.objects.link(cam); scn.camera = cam; cam.data.lens = 40
    H = rig.matrix_world.copy()
    for nm in clips:
        act = bpy.data.actions[nm]; rig.animation_data.action = act
        if len(act.slots): rig.animation_data.action_slot = act.slots[0]
        f0, f1 = (int(v) for v in act.frame_range)
        top = "Turn" in nm                                   # turns read from above (game camera), the rest from the side
        p, q = (H @ Vector((0.0, 0.2, 4.2)), H @ Vector((0, 0.2, 0.8))) if top else (H @ Vector((3.6, -0.6, 1.1)), H @ Vector((0, -0.5, 0.7)))
        cam.location = p; cam.rotation_euler = (q - p).to_track_quat("-Z", "Y").to_euler()
        for k in range(6):
            f = round(f0 + (f1 - f0) * k / 5); scn.frame_set(f)
            scn.render.filepath = os.path.join(out, f"v4_{nm}_{k}_f{f}.png"); bpy.ops.render.render(write_still=True)
    print("SHEET_DONE", flush=True)
if "--export" in a:
    for f in ("mk.py", "rig.py"):
        exec(open(os.path.join(T, f), encoding="utf-8").read(), g)
    g["OUT_DIR"] = A; g["SRC_DIR"] = os.path.join(A, "Source")
    print("EXPORT", g["export_skeletal"](rig, "SK_Diver"), flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=a[a.index("--export") + 1], compress=True); print("SAVED_NEW", flush=True)
