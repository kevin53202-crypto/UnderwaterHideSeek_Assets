# Add the extra clips (creature_anims_extra.py) to a creature .blend, optionally re-export SK_<Prefix>.fbx, then save.
#   blender -b --factory-startup Source/SeaSpider.blend --python Source/_tools/dev/run_creature_anims.py -- [--export] [--nosave]
import bpy, sys, os
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ASSETS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TOOLS = os.path.join(ASSETS, "Source", "_tools")
g = {"__name__": "__main__"}
for f in ("mk.py", "rig.py", "horror.py", "horror2.py", "build_monster_motion_v5.py", "creature_anims_extra.py"):
    exec(open(os.path.join(TOOLS, f), encoding="utf-8").read(), g)
g["OUT_DIR"] = ASSETS
if "--export" in args:
    for pf in g["DONE_EXTRA"]:
        g["EMBED_TEXTURES"].add("SK_" + pf)
        print("EXPORT", g["export_skeletal"](bpy.data.objects[pf + "_Rig"], "SK_" + pf), flush=True)
if "--nosave" not in args:
    bpy.ops.wm.save_mainfile(); print("SAVED", bpy.data.filepath, flush=True)
