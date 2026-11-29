# Copy all actions of creatures from Source/<Prefix>.blend into the opened scene (replacing same-named ones).
#   blender -b --factory-startup Source/DiveGear_Scene.blend --python Source/_tools/dev/sync_creature_actions.py -- BobbitWorm:BW SeaSpider:SS
# Also usable inside a running Blender: set SYNC = ["BobbitWorm:BW", ...] and exec this file (it then does not save).
import bpy, os, sys
items = globals().get("SYNC") or sys.argv[sys.argv.index("--") + 1:]
src_dir = os.path.dirname(bpy.data.filepath)
for it in items:
    pf, ap = it.split(":")
    path = os.path.join(src_dir, pf + ".blend")
    with bpy.data.libraries.load(path, link=False) as (df, dt):
        names = [nm for nm in (getattr(n, "name", n) for n in df.actions) if nm.startswith(ap + "_")]
    for n in names:
        a = bpy.data.actions.get(n)
        if a: a.name = n + "__old"
    with bpy.data.libraries.load(path, link=False) as (df, dt):
        dt.actions = list(names)          # a copy: Blender replaces the list items with the loaded IDs
    for n in names:
        old = bpy.data.actions.get(n + "__old")
        if old:
            old.user_remap(bpy.data.actions[n]); bpy.data.actions.remove(old)
        bpy.data.actions[n].use_fake_user = True
    print("SYNCED", pf, len(names), flush=True)
if "SYNC" not in globals():
    bpy.ops.wm.save_mainfile(); print("SAVED", bpy.data.filepath, flush=True)
