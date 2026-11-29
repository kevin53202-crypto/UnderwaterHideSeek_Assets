# Remove creatures (rig, body, collection, their actions / materials / images) from the opened scene and save.
#   blender -b --factory-startup Source/DiveGear_Scene.blend --python Source/_tools/dev/remove_creatures_from_scene.py -- PhantomJelly:PJ Siphonophore:PS
import bpy, sys
for arg in sys.argv[sys.argv.index("--") + 1:]:
    pf, ap = arg.split(":")
    for nm in (pf + "_Rig", "SK_" + pf + "_Body"):
        o = bpy.data.objects.get(nm)
        if o: bpy.data.objects.remove(o, do_unlink=True)
    c = bpy.data.collections.get(pf)
    if c: bpy.data.collections.remove(c)
    for n in [a.name for a in bpy.data.actions if a.name.startswith(ap + "_")]:
        bpy.data.actions.remove(bpy.data.actions[n])
    for n in [m.name for m in bpy.data.materials if m.name == "M_" + pf or m.name.startswith("M_" + ap[0] + ap[1].lower() + "X_")]:
        bpy.data.materials.remove(bpy.data.materials[n])
    for n in [i.name for i in bpy.data.images if i.name.startswith("T_" + pf)]:
        bpy.data.images.remove(bpy.data.images[n])
    print("REMOVED", pf, flush=True)
for coll in (bpy.data.meshes, bpy.data.armatures):
    for n in [d.name for d in coll if d.users == 0]:
        coll.remove(coll[n])
bpy.ops.wm.save_mainfile()
print("SAVED", bpy.data.filepath, flush=True)
