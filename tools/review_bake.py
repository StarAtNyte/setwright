"""Look at a baked scene as the studio shows it, repair what the bake spoiled, bake only that again, until it passes.

python3 review_bake.py RUN_DIR PHOTO.png WEB_DIR

Renders scene.glb from the views in finish/shots.json by day and by night (show_bake.py) and the same views of the scene
(shots.py). A fresh reviewer compares them and names the objects at fault; a builder repairs authored.blend and
bake_scene.py bakes those objects again. At most BAKE_ROUNDS (2) repairs. Resumable.
"""
import itertools
import os
import shutil
import sys
from pathlib import Path

from ask import Scene, has, read
from bake_scene import bake
from settings import HERE, HOME, PY, blender


def review_bake(s, web):
    """Returns how it ended."""
    fin, web, rounds = s.fin, Path(web).resolve(), int(os.environ.get('BAKE_ROUNDS') or 2)
    if not has(fin / 'shots.json'):
        return 'no shots.json: the baked scene was not reviewed'
    for n in itertools.count(1):
        look = web / f'look_{n}'
        review, again = look / 'review.json', look / 'again.txt'
        look.mkdir(exist_ok=True)
        if not has(review):
            blender(['--python-exit-code', '1', '--python', HERE / 'show_bake.py', '--', web / 'scene.glb', fin / 'shots.json', look], look / 'show.log')
            s.ask(f'look_{n}', f'''You are the reviewer of a baked Blender scene someone else made. Its light is stored in textures, and baking spoils things that look right in the scene. Be exacting: no object may look computer-made or broken.
Guide: {HOME / 'MODELLING.md'}, and the table of faults in {HOME / 'README.md'}
{s.rules}
Do not change the scene. The baked scene as visitors see it: {look}/<view>_day.png and <view>_night.png. Render the same views of the scene {fin / 'authored.blend'} with {HERE / 'shots.py'} into {look / 'scene'} (a few at a time) and compare each pair, whole and in enlarged crops. Look for dark lines and cracks, black or missing glass and water, specks, blurred patterns, unlit or burnt-out lamps, seams of light, wrong colours, and anything that looks flat or plastic.
Write {review}: {{"pass": true or false, "objects": [{{"name": the exact object name in the scene, "problem", "fix"}}]}}, worst first. pass is true only when nothing in it would give the scene away.''')
            if not has(review):
                raise SystemExit(f'the reviewer wrote no {review}')
        if read(review)['pass']:
            return f'the baked scene passed at look {n}'
        if n > rounds:
            return f'stopped after {rounds} repairs of the bake; the open points are in {review}'
        if not has(again):
            shutil.copyfile(fin / 'authored.blend', fin / f'authored_look{n}.blend')
            s.ask(f'mend_{n}', f'''A reviewer listed what is wrong with the baked scene: {review}. The pictures are beside it.
Guide: {HOME / 'MODELLING.md'}, and the table of faults in {HOME / 'README.md'}
{s.rules}
Repair the causes in {fin / 'authored.blend'}, keeping every object's name. Try each repair with "{PY}" "{HERE / 'bake_test.py'}" before you finish. Only the objects you name are baked again, so leave the lights and everything else as they are. Then write {again}: one line, a Python regular expression that matches exactly the names of the objects to bake again.''', s.session_of('build'))
            if not has(again):
                raise SystemExit(f'the builder wrote no {again}')
        if not (look / '.baked').exists():
            bake(fin / 'authored.blend', web, only=again.read_text(encoding='utf-8').splitlines()[0].strip())
            (look / '.baked').touch()


if __name__ == '__main__':
    print(review_bake(Scene(sys.argv[1], sys.argv[2]), sys.argv[3]))
