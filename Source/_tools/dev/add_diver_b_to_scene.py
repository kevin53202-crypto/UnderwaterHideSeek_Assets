# Append Diver B (DiverB_Rig + SK_DiverB_Body) from Source/DiverB.blend into the opened scene, next to the original diver.
# Duplicate DV_* actions that come along (DV_Swim.001 ...) are remapped to the scene's own DV_* actions and removed.
#   blender -b --factory-startup Source/DiveGear_Scene.blend --python Source/_tools/dev/add_diver_b_to_scene.py
import bpy, os
for o in [o for o in bpy.data.objects if o.name in ("DiverB_Rig", "SK_DiverB_Body")]:
    bpy.data.objects.remove(o)                                   # re-runnable
src = os.path.join(os.path.dirname(bpy.data.filepath), "DiverB.blend")
before = set(a.name for a in bpy.data.actions)
with bpy.data.libraries.load(src, link=False) as (df, dt):
    dt.objects = ["DiverB_Rig", "SK_DiverB_Body"]
col = bpy.data.collections.get("DiverB") or bpy.data.collections.new("DiverB")
if col.name not in bpy.context.scene.collection.children:
    bpy.context.scene.collection.children.link(col)
for o in dt.objects:
    col.objects.link(o)
rig = bpy.data.objects["DiverB_Rig"]; body = bpy.data.objects["SK_DiverB_Body"]
body.parent = rig
for m in body.modifiers:
    if m.type == "ARMATURE": m.object = rig
d = bpy.data.objects.get("Diver_Rig")
rig.location = (d.location.x - 1.6, d.location.y, d.location.z) if d else (-5.0, 0, 0)
for a in list(bpy.data.actions):
    if a.name not in before and "." in a.name and a.name.rsplit(".", 1)[0] in before:
        a.user_remap(bpy.data.actions[a.name.rsplit(".", 1)[0]]); bpy.data.actions.remove(a)
for im in bpy.data.images:
    if im.filepath and not im.filepath.startswith("//"):
        try: im.filepath = bpy.path.relpath(im.filepath)
        except ValueError: pass
print("DIVERB_ADDED", rig.location[:], "actions", len([a for a in bpy.data.actions if a.name.startswith("DV_")]), flush=True)
bpy.ops.wm.save_mainfile()
