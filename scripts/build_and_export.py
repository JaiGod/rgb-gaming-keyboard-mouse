# Builds the scene in a clean background Blender, saves the .blend, renders a preview and exports the GLB.
# Usage: blender --background --factory-startup --python scripts/build_and_export.py
import bpy, os, runpy
HERE = os.path.dirname(os.path.abspath(__file__))
PROJ = os.path.dirname(HERE)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.context.scene.name = "GamingSet"
runpy.run_path(os.path.join(HERE, "build_scene.py"), run_name="__main__")
scene = bpy.context.scene
for d in ("renders", "model"):
    os.makedirs(os.path.join(PROJ, d), exist_ok=True)
blend = os.path.join(PROJ, "RGB_Gaming_Set.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend)
for img in bpy.data.images:
    print("IMAGE", img.name, repr(img.filepath), img.size[:], img.has_data)
studio = set(bpy.data.collections["Studio"].objects)
for ob in bpy.data.objects:
    ob.select_set(ob not in studio)
bpy.ops.export_scene.gltf(filepath=os.path.join(PROJ, "model", "gaming_set.glb"), export_format="GLB",
                          use_selection=True, export_apply=True, export_cameras=False, export_lights=False)
print("GLB_DONE")
scene.render.image_settings.file_format = "PNG"
scene.render.filepath = os.path.join(PROJ, "renders", "preview.png")
bpy.ops.render.render(write_still=True)
print("RENDER_DONE")
