# Rebuild the diver mesh with build_diver_v3.py (keeps Diver_Rig + all DV_* actions), optionally bake 4096 textures and
# export SK_Diver.fbx, then save.
#   blender -b --factory-startup Source/Diver.blend --python Source/_tools/dev/run_diver_model.py -- [--bake] [--save <out.blend>]
# Without --save the opened file is saved in place.  --bake overwrites Textures/T_Diver_*.png and SK_Diver.fbx.
import bpy, sys, os
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ASSETS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TOOLS = os.path.join(ASSETS, "Source", "_tools")
g = {"__name__": "__main__"}
for f in ("mk.py", "rig.py", "horror.py", "horror2.py"):
    exec(open(os.path.join(TOOLS, f), encoding="utf-8").read(), g)
g["OUT_DIR"] = ASSETS; g["SRC_DIR"] = os.path.join(ASSETS, "Source")
if "Diver" not in bpy.data.collections:
    c = bpy.data.collections.new("Diver"); bpy.context.scene.collection.children.link(c)
exec(open(os.path.join(TOOLS, "build_diver_v3.py"), encoding="utf-8").read(), g)
if "--bake" in args:
    exec(open(os.path.join(TOOLS, "monsters_v2_pipeline.py"), encoding="utf-8").read(), g)
    g["OUT_DIR"] = ASSETS
    print("BAKE_EXPORT", g["bake_monster"]("SK_Diver_Body", "Diver", 4096, rig_name="Diver_Rig"), flush=True)
out = args[args.index("--save") + 1] if "--save" in args else bpy.data.filepath
bpy.ops.wm.save_as_mainfile(filepath=out, copy=("--save" in args))
print("SAVED", out, flush=True)
