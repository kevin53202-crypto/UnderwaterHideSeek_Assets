# Diver v3 -> v4 -> v5 + monster motion v5 in the opened scene; export; save a copy next to it.
#   blender -b --factory-startup Source/DiveGear_Scene.blend --python Source/_tools/dev/merge_school_work.py -- <out.blend>
import bpy, os, sys
T = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); A = os.path.dirname(os.path.dirname(T))
def run(*files):
    g = {"__name__": "__main__", "TOOLS": T}
    for f in files: exec(open(os.path.join(T, f), encoding="utf-8").read(), g)
    return g
run("anim_kit.py", "build_diver_anims_v3.py", "build_diver_anims_v4.py", "build_diver_anims_v5.py")
run("build_monster_motion_v5.py")
g = run("mk.py", "rig.py"); g["OUT_DIR"] = A; g["SRC_DIR"] = os.path.join(A, "Source")
for n in ("Diver", "Gigantura", "Kraken", "GiantIsopod"):      # SK_DeepSeaEel.fbx from school already holds v5
    print("EXPORT", g["export_skeletal"](bpy.data.objects[n + "_Rig"], "SK_" + n), flush=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(sys.argv[sys.argv.index("--") + 1]), compress=True); print("SAVED", flush=True)
