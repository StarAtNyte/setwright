"""A real bake of a tiny room, by day and by night, with the Blender of this computer.

python3 tests/small_bake.py OUT_DIR
"""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCENE = '''
import bpy, sys
bpy.ops.wm.read_factory_settings(use_empty=True)
s = bpy.context.scene
s.world = bpy.data.worlds.new('sky')
def thing(name, add, colour, **kw):
    add(**kw)
    o = bpy.context.object
    o.name = name
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*colour, 1)
    o.data.materials.append(m)
thing('floor', bpy.ops.mesh.primitive_plane_add, (.5, .3, .2), size=3)
thing('box', bpy.ops.mesh.primitive_cube_add, (.2, .5, .3), size=.5, location=(0, 0, .25))
bpy.ops.object.light_add(type='POINT', location=(.8, -.8, 1.6))
bpy.context.object.data.energy = 60
bpy.context.object.data['night'] = .2
bpy.ops.object.camera_add(location=(0, -3, 1.5), rotation=(1.2, 0, 0))
s.camera = bpy.context.object
bpy.ops.wm.save_as_mainfile(filepath=sys.argv[-1])
'''

if __name__ == '__main__':
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=True)
    sys.path.insert(0, str(ROOT / 'tools'))
    from settings import BLENDER
    (out / 'scene.py').write_text(SCENE)
    (out / 'shots.json').write_text(json.dumps([{'name': 'front', 'position': [0, -2.5, 1.5], 'target': [0, 0, .3], 'fov': 50}]))
    subprocess.run([BLENDER, '-b', '--python-exit-code', '1', '--python', out / 'scene.py', '--', out / 'authored.blend'], check=True)
    small = {**os.environ, 'BAKE_SAMPLES': '4', 'BAKE_DENSITY': '60', 'BAKE_PARTS': '2', 'BAKE_BACKDROP': '512'}
    for step in (['bake_scene.py', out / 'authored.blend', out / 'web'], ['bake_scene.py', out / 'authored.blend', out / 'web', '--only', 'box|nothing'], ['bake_test.py', out / 'authored.blend', out / 'trial', 'box']):
        subprocess.run([sys.executable, ROOT / 'tools' / step[0], *step[1:]], env=small, check=True)
    assert (out / 'web/scene.glb').stat().st_size > 5000 and (out / 'trial/front_night.png').is_file()
    print('a small bake passed on', sys.platform)
