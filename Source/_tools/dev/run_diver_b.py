# Build "Diver B" (commercial helmet diver, build_diver_b.py) into Source/DiverB.blend.
# Start from a copy of Source/Diver.blend (same skeleton + all DV_* actions):
#   copy Source/Diver.blend Source/DiverB.blend
#   blender -b --factory-startup Source/DiverB.blend --python Source/_tools/dev/run_diver_b.py -- [--bake] [--save <out.blend>]
# --bake: 4096 textures -> Textures/T_DiverB_*.png, exports SK_DiverB.fbx (textures embedded).
import bpy, sys, os
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ASSETS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TOOLS = os.path.join(ASSETS, "Source", "_tools")
# rename the copied rig / collection, drop the copied v3 body
rig = bpy.data.objects.get("DiverB_Rig") or bpy.data.objects["Diver_Rig"]; rig.name = "DiverB_Rig"; rig.data.name = "DiverB_Rig"
colB = bpy.data.collections.get("DiverB") or bpy.data.collections.get("Diver")
if colB is None:
    colB = bpy.data.collections.new("DiverB"); bpy.context.scene.collection.children.link(colB)
colB.name = "DiverB"
for o in [o for o in bpy.data.objects if o.name in ("SK_Diver_Body",)]:
    me = o.data; bpy.data.objects.remove(o); bpy.data.meshes.remove(me)
g = {"__name__": "__main__"}
for f in ("mk.py", "rig.py", "horror.py", "horror2.py"):
    exec(open(os.path.join(TOOLS, f), encoding="utf-8").read(), g)
g["OUT_DIR"] = ASSETS; g["SRC_DIR"] = os.path.join(ASSETS, "Source")
exec(open(os.path.join(TOOLS, "build_diver_b.py"), encoding="utf-8").read(), g)
if "--bake" in args:
    exec(open(os.path.join(TOOLS, "monsters_v2_pipeline.py"), encoding="utf-8").read(), g)
    g["OUT_DIR"] = ASSETS
    g["MONSTERS"].append(("SK_DiverB_Body", "DiverB_Rig", "SK_DiverB", "M_DiverB", "DvB"))
    g["EMBED_TEXTURES"].add("SK_DiverB")
    print("BAKE_EXPORT", g["bake_monster"]("SK_DiverB_Body", "DiverB", 4096, rig_name="DiverB_Rig"), flush=True)
out = args[args.index("--save") + 1] if "--save" in args else bpy.data.filepath
bpy.ops.wm.save_as_mainfile(filepath=out, copy=("--save" in args))
print("SAVED", out, flush=True)
