"""Make one picture with Codex's built-in image tool.

python3 gen_image.py "<description of a place>" OUT.png                    a photograph of a scene
python3 gen_image.py "<description of an object>" OUT.png object [SCENE.png]    one object alone, to model from; as it is in SCENE.png
"""
import json
import os
import re
import shutil
import sys
import tempfile
from pathlib import Path

from settings import run

ASK = '''Use the built-in image generation tool exactly once to create ONE image. Do not run commands, write files or browse. When the image exists, reply with the single word: done.

'''
OBJECT = '''Image to create (square):
A product reference photograph of one single object, not a render or illustration: {desc}{seen}
The entire object is visible and centred, three-quarter front view from slightly above, on a plain seamless light-grey background, in soft even diffuse studio light without harsh shadows. No other objects, no hands, no text, no brand names or logos. Realistic used condition, sharp focus everywhere, true-to-life materials.'''
SEEN = '''
It is the object seen in the attached photograph of a scene: keep its design, proportions, materials, colours and wear, and show plainly what the photograph hides or blurs.'''
PLACE = '''Image to create (landscape, 1536 x 1024 px if the tool lets you choose):
A real photograph of a place, not a render or illustration: {desc}
Shot on a full-frame camera with a 24 mm lens at eye height (about 1.5 m), level. Indoors: from one corner, so that the floor, at least two walls, part of the ceiling and the whole furniture group are in frame. Outdoors: so that the ground in front, what stands on both sides and the sky are in frame. Believable light, realistic exposure, sharp focus everywhere, no people, no text, no watermark, no fisheye distortion, straight vertical lines.'''


def picture(desc, out, alone=False, scene=None):
    """True when OUT was made; what went wrong is printed."""
    work = Path(tempfile.mkdtemp())
    prompt = ASK + (OBJECT.format(desc=desc, seen=SEEN if scene else '') if alone else PLACE.format(desc=desc))
    with open(work / 'events.jsonl', 'w', encoding='utf-8') as f, open(work / 'stderr.txt', 'w', encoding='utf-8') as err:
        run(['codex', 'exec', '--json', '--skip-git-repo-check', '--ignore-user-config', '--ignore-rules', '-s', 'read-only', '-C', work, '--enable', 'image_generation',
             '-c', 'web_search=disabled', '-c', 'approval_policy=never', *(['-i', Path(scene).resolve()] if scene else []), '-'], input=prompt, stdout=f, stderr=err)
    events = (work / 'events.jsonl').read_text(encoding='utf-8')
    thread = next((e['thread_id'] for e in map(json.loads, (x for x in events.splitlines() if x.startswith('{'))) if 'thread_id' in e), '')
    codex = Path(os.environ.get('CODEX_HOME') or Path.home() / '.codex')
    made = sorted((codex / 'generated_images' / thread).glob('*.png'), key=lambda p: p.stat().st_mtime, reverse=True) if thread else []
    named = re.search(r'generated_images[^"]*\.(?:png|jpg|webp)', events)
    img = made[0] if made else codex / re.sub(r'\\+', '/', named[0]) if named else None
    if not img or not img.is_file():
        print(f'no image (thread {thread}); see {work}')
        return False
    shutil.copyfile(img, out)
    shutil.rmtree(work)
    print(f'{out} <- {img}')
    return True


if __name__ == '__main__':
    desc, out, *rest = sys.argv[1:]
    sys.exit(not picture(desc, out, rest[:1] == ['object'], rest[1] if len(rest) > 1 else None))
