"""Bake only a scene's risky parts and show them by day and by night, before the full bake that takes hours.

python3 bake_test.py SCENE.blend OUT_DIR 'NAME_REGEX' [SHOTS.json]

Take the glass, bulbs, shades, flames, water, plants and hanging cloth: what bakes wrong looks right in a render.
Writes OUT_DIR/<shot>_day.png and _night.png; the parts float in front of the outdoor view. Compare them with shots.py's
renders: black, white, speckled or unlit parts are faults. BAKE_DENSITY (400) and BAKE_SAMPLES (64) as in bake_scene.py.
"""
import os
import re
import sys
from pathlib import Path

from settings import HERE, blender

scene, out, only, *shots = sys.argv[1:]
out = Path(out).resolve()
out.mkdir(parents=True, exist_ok=True)
blender(['-t', '6', scene, '--python-exit-code', '1', '--python', HERE / 'bake_glb.py', '--', out / 'test.glb',
         os.environ.get('BAKE_DENSITY') or 400, os.environ.get('BAKE_SAMPLES') or 64, 40], out / 'bake.log', env={**os.environ, 'BAKE_ONLY': only})
for line in (out / 'bake.log').read_text(encoding='utf-8', errors='replace').splitlines():
    if re.search(r'BAKE: (projected|wrote|.*black)', line):
        print(line)
blender(['--python-exit-code', '1', '--python', HERE / 'show_bake.py', '--', out / 'test.glb', shots[0] if shots else Path(scene).parent / 'shots.json', out], out / 'show.log')
print(*sorted(out.glob('*.png')), sep='\n')
