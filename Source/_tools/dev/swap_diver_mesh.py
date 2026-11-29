# Put the diver mesh from Source/Diver.blend into the opened scene (e.g. DiveGear_Scene.blend): only the mesh datablock
# (with its vertex groups + baked M_Diver material) is loaded and assigned to the scene's SK_Diver_Body, so the scene's
# Diver_Rig, its location and all DV_* actions stay untouched.  Saves in place.
#   blender -b --factory-startup Source/DiveGear_Scene.blend --python Source/_tools/dev/swap_diver_mesh.py
import bpy, os
src = os.path.join(os.path.dirname(bpy.data.filepath), "Diver.blend")
with bpy.data.libraries.load(src, link=False) as (data_from, data_to):
    data_to.meshes = ["SK_Diver_Body"]
new = data_to.meshes[0]
body = bpy.data.objects["SK_Diver_Body"]
old = body.data
body.data = new
groups = new.vertex_group_names if hasattr(new, "vertex_group_names") else None
if old.users == 0:
    bpy.data.meshes.remove(old)
new.name = "SK_Diver_Body"
print("SWAPPED", len(new.polygons), "polys, mats", [m.name for m in new.materials], "groups", len(body.vertex_groups), flush=True)
bpy.ops.wm.save_mainfile()
print("SAVED", bpy.data.filepath, flush=True)
