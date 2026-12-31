"""Build and refine one scene in Blender with Claude Code or Codex (ask.py), until a separate reviewer passes every object.

plan.py first lists what is in the scene and gets a picture of each object that matters. Round 1 builds the scene from the
photo and those pictures (MODELLING.md). Each later round starts with a fresh reviewer, who sees only the scene, the pictures and
the rubric, puts the objects beside their pictures (compare_refs.py), renders every object close up (closeups.py) and writes
review_<n>.json; the builder then fixes what it lists. Stops when the reviewer passes the scene, or after SCENE_ROUNDS (5) reviews.

The agent runs unattended with its file and shell tools allowed: run it on a machine where that is acceptable.
Resumable: a finished round is not repeated.
"""
import itertools
import os
import shutil

from ask import has, read
from plan import plan
from settings import HOME


def author(s, refine=False):
    """refine: the scene is finished already, go on with new reviews after its last one. Returns how it ended."""
    fin, rounds, camera = s.fin, int(os.environ.get('SCENE_ROUNDS') or 5), s.run / 'pi3x'
    plan(s)
    if has(camera / 'cameras.json'):
        found = f'Camera and coloured 3D points recovered from the photo: {camera} (cameras.json is OpenCV camera-to-world, world Z up, scale uncalibrated; when floor_alignment says no floor was accepted, tilt and height are unknown: get them from the vanishing lines; reference_samples.npz has vertices, colors, pixel_yx)'
    else:
        found = 'There is no recovered camera and there are no 3D points: work out lens, height and direction from the vanishing lines of the photo, set the scale by things of known size (doors, chairs, sockets), and lay a render over the photo until the edges meet, before you model.'
    context = f'''Guide (read it first, it is binding): {HOME / 'MODELLING.md'}
Photo to match: {s.photo}
Prompt the photo came from: {s.run / 'prompt.txt'}
{found}
Plan of the scene and its objects: {fin / 'plan.md'}
Pictures of single objects to model from: {fin / 'refs'}/<id>.png, described in {fin / 'refs.json'} (there may be none)
Lessons of earlier sessions on this scene: {fin / 'NOTES.md'}, if it is there
{s.rules}'''

    if not has(fin / 'authored.blend'):
        s.ask('build', f'''Build this scene as a photoreal Blender scene.
{context}
Deliver authored.blend (images packed), review.png (the photo's camera, 1536 px wide), walk1.png, walk2.png, night.png, your build scripts, shots.json (the twelve views of the guide), NOTES.md (one line for each thing that cost you time), and meta.json: {{"title": two or three words, "description": one sentence naming what is in the scene}}. Refine it yourself object by object with closeups.py and compare_refs.py before you finish.''')
        if not has(fin / 'authored.blend'):
            raise SystemExit('the builder left no authored.blend')

    review = lambda n: fin / f'review_{n}.json'
    fixed = lambda n: fin / f'.fixed_{n}'
    first = 1
    if refine:  # an unrepaired review is finished first
        first = next(n for n in itertools.count(1) if not (has(review(n)) and (fixed(n).exists() or read(review(n))['pass'])))
    for n in range(first, first + rounds):
        if not has(review(n)):
            s.ask(f'review_{n}', f'''You are the reviewer of a Blender scene someone else built. Be exacting: the bar is that no object looks computer-made or cartoonish, seen alone from close by.
{context}
Do not change the scene. Render every object with closeups.py from {fin / 'authored.blend'} into {fin / 'closeups' / str(n)} (a name pattern at a time) and look at every sheet; put the objects beside their pictures with compare_refs.py into {fin / 'compare' / str(n)}: shape, proportions, construction and materials must be those of the picture, and an object without its picture's detail in the clay view is only painted; look at review.png, walk1.png, walk2.png and night.png beside the photo, whole and in enlarged crops. Judge shape, surface, edges, scale, light, repeats, floating or intersecting parts, small objects as strictly as large ones.
Write {review(n)}: {{"pass": true or false, "objects": [{{"name", "problem", "fix"}}], "room": [{{"problem", "fix"}}]}}, worst first. pass is true only when nothing in it would give the scene away.''')
            if not has(review(n)):
                raise SystemExit(f'the reviewer wrote no {review(n)}')
        if read(review(n))['pass']:
            return f'passed at review {n}'
        if not fixed(n).exists():
            shutil.copyfile(fin / 'authored.blend', fin / f'authored_r{n}.blend')
            s.ask(f'fix_{n}', f'''A reviewer listed what still looks fake in this scene: {review(n)}.
{context}
Fix every entry in authored.blend, worst first. After each fix render the same close-up again and go on until that object looks photographic alone; then add what you learned to NOTES.md and render review.png, walk1.png, walk2.png and night.png again.''', s.session_of('build'))
            fixed(n).touch()
    return f'stopped after {rounds} reviews; the last open points are in {review(n)}'
