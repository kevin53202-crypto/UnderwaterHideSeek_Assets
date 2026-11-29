# Append creatures built with dev/run_creature.py (Source/<Prefix>.blend) into the opened scene, each in its own collection.
#   blender -b --factory-startup Source/DiveGear_Scene.blend --python Source/_tools/dev/add_creatures_to_scene.py -- PhantomJelly BobbitWorm ...
# Re-runnable: an existing <Prefix>_Rig / SK_<Prefix>_Body in the scene is replaced.  Saves in place.
import bpy, os, sys
PLACE = {"MantisShrimp": (-14.0, -20.0, 0.0), "BobbitWorm": (-8.0, -20.0, 0.0), "SeaSpider": (-2.0, -20.0, 0.0),
         "VampireSquid": (4.0, -20.0, 2.0), "GiantStarfish": (10.0, -20.0, 0.0)}
names = sys.argv[sys.argv.index("--") + 1:]
src_dir = os.path.dirname(bpy.data.filepath)
for pf in names:
    rn, bn = pf + "_Rig", "SK_" + pf + "_Body"
    for o in [o for o in bpy.data.objects if o.name in (rn, bn)]:
        bpy.data.objects.remove(o)
    with bpy.data.libraries.load(os.path.join(src_dir, pf + ".blend"), link=False) as (df, dt):
        dt.objects = [rn, bn]
    col = bpy.data.collections.get(pf) or bpy.data.collections.new(pf)
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    for o in dt.objects:
        col.objects.link(o)
    rig, body = bpy.data.objects[rn], bpy.data.objects[bn]
    body.parent = rig
    for m in body.modifiers:
        if m.type == "ARMATURE": m.object = rig
    rig.location = PLACE.get(pf, (0, -25, 0))
    print("ADDED", pf, rig.location[:], flush=True)
for im in bpy.data.images:
    if im.filepath and not im.filepath.startswith("//"):
        try: im.filepath = bpy.path.relpath(im.filepath)
        except ValueError: pass
bpy.ops.wm.save_mainfile()
print("SAVED", bpy.data.filepath, flush=True)
