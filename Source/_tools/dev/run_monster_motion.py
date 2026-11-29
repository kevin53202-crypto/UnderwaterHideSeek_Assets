# Rebuild monster clips with build_monster_motion_v5.py in the opened .blend, optionally export SK_<name>.fbx, then save.
#   blender -b --factory-startup Source/Kraken.blend --python Source/_tools/dev/run_monster_motion.py -- [--export] [--nosave]
import bpy, sys, os
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ASSETS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TOOLS = os.path.join(ASSETS, "Source", "_tools")
g = {"__name__": "__main__"}
for f in ("rig.py", "build_monster_motion_v5.py"):
    exec(open(os.path.join(TOOLS, f), encoding="utf-8").read(), g)
g["OUT_DIR"] = ASSETS
if "--export" in args:
    for rn in g["DONE"]:
        name = "SK_" + rn[:-4]                           # DeepSeaEel_Rig -> SK_DeepSeaEel
        print("EXPORT", g["export_skeletal"](bpy.data.objects[rn], name), flush=True)
if "--nosave" not in args:
    bpy.ops.wm.save_mainfile()
    print("SAVED", bpy.data.filepath, flush=True)
