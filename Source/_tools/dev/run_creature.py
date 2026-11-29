# Build a new creature from its script into its own Source/<Prefix>.blend (empty scene), optionally bake + export.
#   blender -b --factory-startup --python Source/_tools/dev/run_creature.py -- <build_script.py> <Prefix> [--bake] [--out <file.blend>]
# The build script must create "<Prefix>_Rig" and "SK_<Prefix>_Body" (procedural materials named M_<tag>X_*).
# --bake: 4096 textures -> Textures/T_<Prefix>_*.png, SK_<Prefix>.fbx (textures embedded), all its actions.
import bpy, sys, os
args = sys.argv[sys.argv.index("--") + 1:]
script, prefix = args[0], args[1]
ASSETS = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
TOOLS = os.path.join(ASSETS, "Source", "_tools")
out = args[args.index("--out") + 1] if "--out" in args else os.path.join(ASSETS, "Source", prefix + ".blend")
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)
g = {"__name__": "__main__"}
for f in ("mk.py", "rig.py", "horror.py", "horror2.py", "build_monster_motion_v5.py", script):
    exec(open(os.path.join(TOOLS, f), encoding="utf-8").read(), g)
    g["OUT_DIR"] = ASSETS; g["SRC_DIR"] = os.path.join(ASSETS, "Source")
bpy.ops.wm.save_as_mainfile(filepath=out)          # a saved file -> relative texture paths
rig_name, body_name = prefix + "_Rig", "SK_" + prefix + "_Body"
print("INFO", {k: v for k, v in g.items() if k.endswith("_INFO")}, flush=True)
if "--bake" in args:
    exec(open(os.path.join(TOOLS, "monsters_v2_pipeline.py"), encoding="utf-8").read(), g)
    g["OUT_DIR"] = ASSETS
    g["MONSTERS"].append((body_name, rig_name, "SK_" + prefix, "M_" + prefix, g.get("MAT_TAG", prefix[:3] + "X")))
    g["EMBED_TEXTURES"].add("SK_" + prefix)
    print("BAKE_EXPORT", g["bake_monster"](body_name, prefix, 4096, rig_name=rig_name), flush=True)
    bpy.ops.wm.save_mainfile()
print("SAVED", out, flush=True)
