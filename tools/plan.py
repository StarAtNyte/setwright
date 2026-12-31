"""Before a scene is built: what is in it, and a picture of each object that decides whether it looks real.

The agent (ask.py) writes finish/plan.md (the scene, its zones, its light sources, every object with its real size) and
finish/refs.json, the objects worth a picture of their own. Codex then draws each of them alone, as it is in the photo, into
finish/refs/<id>.png. The builder models from those pictures and compare_refs.py puts each object beside its own.

SCENE_REFS  most pictures (default 16; each uses some of your Codex plan). 0, or no `codex`: only the plan, no pictures
Resumable: what exists is not made again. A picture that fails is left out; the scene is built all the same.
"""
import os
import re
import shutil

from ask import has, read
from gen_image import picture
from settings import HOME


def plan(s):
    refs, most = s.fin / 'refs', int(os.environ.get('SCENE_REFS') or 16) if shutil.which('codex') else 0
    refs.mkdir(exist_ok=True)
    if not has(s.fin / 'refs.json'):
        built = f'\nThe scene is built already and will be refined: {s.fin / "authored.blend"}. Its latest review_<n>.json in {s.fin} says what is weak; those objects come first.' if has(s.fin / 'authored.blend') else ''
        s.ask('plan', f'''Plan a photoreal Blender scene before anyone models it. Model nothing.
Guide (read it first): {HOME / 'MODELLING.md'}
Photo of the scene: {s.photo} (look at it whole and in enlarged crops)
Prompt it came from: {s.run / 'prompt.txt'}{built}
{s.rules}
Write two files in {s.fin}:
- plan.md: the size of the place in metres (outdoors: where it ends and what closes each view), its zones, the side the photo does not show, every real light source by day and by night, and a list of all objects from large to small with their real sizes. Real places are full: include the small things people leave lying about.
- refs.json: at most {most} objects that need a picture of their own, most important first, as [{{"id": short_snake_case, "object": what it is, "size": [width, depth, height] in metres, "prompt": one or two sentences describing that single object, its materials, construction and wear}}]. Choose what has character and is hard to get right from memory: plants, chairs, lamps, cushions and throws, ceramics, appliances, tools, food. Leave out what is simple and exact (walls, shelves, boxes, plain tables, panes) and give things that repeat one entry. With {most} at 0 write [].''')
    todo = [(re.sub(r'\W+', '_', r['id']), ' '.join(r['prompt'].split()), r['size']) for r in read(s.fin / 'refs.json')][:most]
    for name, prompt, _ in todo:
        if not has(refs / f'{name}.png') and not picture(prompt, refs / f'{name}.png', alone=True, scene=s.photo):
            print(f'no picture of {name}')
