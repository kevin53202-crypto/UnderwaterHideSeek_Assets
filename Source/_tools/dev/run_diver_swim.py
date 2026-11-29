# Rebuild the diver swim + idle cycles (build_diver_swim_v4.py) in the opened .blend, optionally export, then save.
#   blender -b --factory-startup Source/Diver.blend  --python Source/_tools/dev/run_diver_swim.py -- [--export] [--save <out.blend>]
#   blender -b --factory-startup Source/DiverB.blend --python Source/_tools/dev/run_diver_swim.py -- --rig DiverB_Rig --sk SK_DiverB --export
# Without --save the opened file is saved in place.  Other DV_* actions are kept as they are.
import bpy, sys, os
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ASSETS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TOOLS = os.path.join(ASSETS, "Source", "_tools")
rig_name = args[args.index("--rig") + 1] if "--rig" in args else "Diver_Rig"
sk_name = args[args.index("--sk") + 1] if "--sk" in args else "SK_Diver"
rig_obj = bpy.data.objects[rig_name]
rig_obj.name = "Diver_Rig"                      # anim_kit / build_diver_swim_v4 address the rig by this name
g = {"__name__": "__main__"}
try:
    for f in ("rig.py", "anim_kit.py", "build_diver_swim_v4.py"):
        exec(open(os.path.join(TOOLS, f), encoding="utf-8").read(), g)
finally:
    rig_obj.name = rig_name
g["OUT_DIR"] = ASSETS
if "--export" in args:
    print("EXPORT", g["export_skeletal"](rig_obj, sk_name), flush=True)
out = args[args.index("--save") + 1] if "--save" in args else bpy.data.filepath
bpy.ops.wm.save_as_mainfile(filepath=out, copy=("--save" in args))
print("SAVED", out, flush=True)
