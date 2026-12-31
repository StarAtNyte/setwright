"""Put each object of a scene beside the picture it was modelled from.

blender -b SCENE.blend --python compare_refs.py -- REFS_DIR OUT_DIR [ID_REGEX] [SIZE_PX] [SAMPLES]

REFS_DIR holds <id>.png (plan.sh). Every object that belongs to a picture carries the custom property `ref` = that id; all
objects with the same id are shown together. Writes OUT_DIR/<id>.png: the picture, the object alone in the same soft studio
light from the same three-quarter view, and the same in plain clay, which shows what is real shape and what is only texture.
The object's front looks along -Y; if it is turned in the scene, give one of its objects `ref_front` = the direction its front
looks in degrees (0 is +X, 90 is +Y, -90 is -Y). Prints the pictures no object belongs to; the scene is not changed.
"""
import math
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

a = sys.argv[sys.argv.index('--') + 1:]
refs, out, pattern = a[0], a[1], re.compile(a[2] if len(a) > 2 else '.')
size, samples = int(a[3]) if len(a) > 3 else 640, int(a[4]) if len(a) > 4 else 48
os.makedirs(out, exist_ok=True)
scene = bpy.context.scene
layer = bpy.context.view_layer

ids = sorted(f[:-4] for f in os.listdir(refs) if f.endswith('.png') and pattern.search(f[:-4]))
groups = {i: [o for o in scene.objects if o.type in {'MESH', 'CURVE'} and o.get('ref') == i and not o.hide_render] for i in ids}
for ob in scene.objects:
    ob.hide_render = True

world = bpy.data.worlds.new('studio')
world.use_nodes = True
world.node_tree.nodes['Background'].inputs['Color'].default_value = (0.8, 0.8, 0.8, 1)
scene.world = world
key = bpy.data.objects.new('key', bpy.data.lights.new('key', 'SUN'))
key.data.energy, key.data.angle = 1.5, 1.0
cam = bpy.data.objects.new('compare', bpy.data.cameras.new('compare'))
cam.data.lens, cam.data.clip_start = 70, 0.01
for ob in (key, cam):
    scene.collection.objects.link(ob)
scene.camera = cam
r = scene.render
r.engine = 'CYCLES'
r.resolution_x = r.resolution_y = size
r.resolution_percentage = 100
r.film_transparent = False
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
scene.use_nodes = False
scene.view_settings.exposure = 0
scene.cycles.samples, scene.cycles.use_denoising = samples, True
clay = bpy.data.materials.new('clay')
clay.use_nodes = True
bsdf = next(n for n in clay.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
bsdf.inputs['Base Color'].default_value = (0.45, 0.45, 0.45, 1)
bsdf.inputs['Roughness'].default_value = 0.7


def pixels(path):
    im = bpy.data.images.load(path, check_existing=False)
    w, h = im.size
    k = size / max(w, h)
    w, h = max(1, round(w * k)), max(1, round(h * k))
    im.scale(w, h)
    px = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(px)
    bpy.data.images.remove(im)
    tile = np.ones((size, size, 4), np.float32)
    y, x = (size - h) // 2, (size - w) // 2
    tile[y:y + h, x:x + w] = px.reshape(h, w, 4)
    return tile


for i in ids:
    group = groups[i]
    if not group:
        print(f'COMPARE {i}: no object has ref = {i!r}', flush=True)
        continue
    dg = bpy.context.evaluated_depsgraph_get()
    pts = [o.matrix_world @ Vector(c) for o in group for c in o.evaluated_get(dg).bound_box]
    lo, hi = (Vector([f(p[k] for p in pts) for k in range(3)]) for f in (min, max))
    mid, radius = (lo + hi) / 2, (hi - lo).length / 2
    front = math.radians(next((float(o['ref_front']) for o in group if 'ref_front' in o), -90.0))
    az = front - math.radians(35)
    d = Vector((math.cos(az) * 0.94, math.sin(az) * 0.94, 0.34)).normalized()
    eye = mid + d * radius / math.sin(cam.data.angle / 2) * 0.95
    cam.matrix_world = Matrix.Translation(eye) @ (mid - eye).to_track_quat('-Z', 'Y').to_matrix().to_4x4()
    up = d + Vector((0, 0, 1))
    key.matrix_world = up.to_track_quat('Z', 'Y').to_matrix().to_4x4()
    for o in group:
        o.hide_render = False
    tiles = [pixels(os.path.join(refs, i + '.png'))]
    for material in (None, clay):
        layer.material_override = material
        r.filepath = os.path.join(out, '_view.png')
        bpy.ops.render.render(write_still=True)
        tiles.append(pixels(r.filepath))
    os.remove(r.filepath)
    for o in group:
        o.hide_render = True
    sheet = np.concatenate(tiles, axis=1)
    im = bpy.data.images.new('sheet', size * 3, size)
    im.pixels.foreach_set(sheet.ravel())
    im.filepath_raw, im.file_format = os.path.join(out, i + '.png'), 'PNG'
    im.save()
    print(f'COMPARE {i}: {", ".join(o.name for o in group[:8])}{" ..." if len(group) > 8 else ""}; {" x ".join(f"{v:.2f}" for v in hi - lo)} m', flush=True)
