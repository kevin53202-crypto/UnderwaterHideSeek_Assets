# Kraken v6 skin + clips on the opened .blend, saved to <out.blend>.  --export also writes SK_Kraken.fbx
#   blender -b --factory-startup Source/DiveGear_Scene.blend --python Source/_tools/dev/run_kraken_motion.py -- Source/_k.blend [--export]
import bpy, os, sys
a = sys.argv[sys.argv.index("--") + 1:]; T = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); g = {"__name__": "__main__"}
R = lambda f: open(os.path.join(T, f), encoding="utf-8").read()
exec(R("build_monster_motion_v5.py").split("# ====================================================================== run on whatever")[0], g)   # helpers only
exec(R("build_kraken_motion_v6.py"), g)
if "--export" in a:
    e = {"__name__": "__main__"}; exec(R("mk.py"), e); exec(R("rig.py"), e); e["OUT_DIR"] = os.path.dirname(os.path.dirname(T))
    print("EXPORT", e["export_skeletal"](bpy.data.objects["Kraken_Rig"], "SK_Kraken"), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[0]), compress=True); print("SAVED", flush=True)
