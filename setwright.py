#!/usr/bin/env python3
"""One photoreal scene from a description or a picture: modelled in Blender by Claude Code (or Codex), drawn object by object by
Codex, reviewed, and baked for the browser. Runs on Linux, Windows and macOS with any Python 3.9 or newer.

  setwright.py <id> "<description>"                        make a scene; the same command goes on after a stop
  setwright.py <id> --photo picture.jpg ["<what matters in it>"]     from your own picture
  setwright.py --refine <id> ["<what should be better>"]   more rounds on a finished scene, and a new bake
  setwright.py --publish <id> [--no-push]                  add it to Aether's gallery, commit and push it (--no-push: only the files)
  setwright.py --running <id>                              is it being made? Exit code 0 for yes
  setwright.py --setup [--no-pi3x]                         get the Python packages and Pi3X into .runtime/
  setwright.py --check                                     what is missing on this computer, if anything
  setwright.py --install [skills folder ...]               link this folder into the skills of Claude Code, Codex and others

With --background a scene goes on by itself after you close the terminal, and writes to scenes/<id>/scene.log.

Everything about a scene is in scenes/<id>. Steps: photo.png -> pi3x/ (camera and 3D points) -> finish/plan.md and
finish/refs/ (plan.py) -> finish/authored.blend (author.py) -> web/scene.glb (bake_scene.py) -> its review (review_bake.py).
Resumable: each finished step is skipped on a re-run. Settings: README.md.
"""
import argparse
import itertools
import os
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / 'tools'))
import settings as at
from ask import AGENT, EFFORT, Scene, has
from author import author
from bake_scene import bake
from gen_image import picture
from review_bake import review_bake

PI3 = ('https://github.com/yyfz/Pi3.git', 'a65e87ee9fb84ee4fd7a15ff8d8a26d16119da99')
PI3X = ('yyfz233/Pi3X', 'bb1deea4d7423de5b30691739cb451a3f57dc1d5')


def check():
    missing = []
    if not shutil.which(at.BLENDER or '-'):
        missing.append('Blender 5.2 (BLENDER in local.env)')
    if not shutil.which(at.PY):
        missing.append('Python with its packages (setwright.py --setup)')
    if not shutil.which('claude') and not shutil.which('codex'):
        missing.append('Claude Code or Codex')
    if not shutil.which('codex'):
        print('note: without Codex every scene needs your own picture (--photo)')
    if at.gpu_free() is None:
        print('note: no NVIDIA card found: Blender uses what it can, which nobody has tried yet and which may be very slow')
    if not at.PI3X_CHECKPOINT or not has(at.PI3X_CHECKPOINT):
        print('note: without Pi3X (setwright.py --setup) the agent works out the camera of a picture itself')
    if missing:
        raise SystemExit('missing: ' + '; '.join(missing))
    print('ready')


def setup(pi3x):
    """Python with its packages (6 GB) and Pi3X (5 GB). Pi3X's weights are CC BY-NC 4.0, NOT for commercial work: --no-pi3x for that."""
    env, uv = at.RUNTIME / 'python', shutil.which('uv')
    py = env / ('Scripts/python.exe' if at.WINDOWS else 'bin/python')
    at.RUNTIME.mkdir(exist_ok=True)
    if not py.is_file():
        at.run([uv, 'venv', '-q', '--python', '3.12', env] if uv else [sys.executable, '-m', 'venv', env], check=True)
    pip = [uv, 'pip', 'install', '-q', '--python', py] if uv else [py, '-m', 'pip', 'install', '-q']
    at.run([*pip, 'numpy', 'Pillow', 'opencv-python-headless'], check=True)
    if pi3x:
        # on Windows the usual package index has PyTorch for the processor only
        cuda = ['--index-url', 'https://download.pytorch.org/whl/cu130'] if at.WINDOWS and at.gpu_free() is not None else []
        at.run([*pip, *cuda, 'torch', 'torchvision'], check=True)
        at.run([*pip, 'safetensors', 'huggingface_hub'], check=True)
        repo, part = at.RUNTIME / 'Pi3', at.RUNTIME / 'Pi3.part'
        if not repo.is_dir():
            at.run(['git', 'clone', '-q', PI3[0], part], check=True)
            at.run(['git', '-C', part, 'checkout', '-q', PI3[1]], check=True)
            part.rename(repo)
        at.run([py, '-c', "import sys; from huggingface_hub import hf_hub_download as get; get(sys.argv[1], 'model.safetensors', revision=sys.argv[2], local_dir=sys.argv[3])",
                *PI3X, at.RUNTIME / 'pi3x'], check=True)


def install(more):
    for folder in [Path(os.environ.get('CLAUDE_CONFIG_DIR') or Path.home() / '.claude') / 'skills', Path.home() / '.agents' / 'skills', *map(Path, more)]:
        link = folder / 'setwright'
        folder.mkdir(parents=True, exist_ok=True)
        if link.exists() and link.resolve() == at.HOME:
            pass
        elif link.is_symlink() or not link.exists():
            if link.is_symlink():
                link.unlink()
            if at.WINDOWS:  # a junction needs no administrator rights
                at.run(['cmd', '/c', 'mklink', '/J', link, at.HOME], check=True, stdout=subprocess.DEVNULL)
            else:
                link.symlink_to(at.HOME, target_is_directory=True)
        else:
            print(f'left alone, it is something else: {link}')
            continue
        print(link)


def publish(folder, name, push):
    """The newest finished bake, through Aether's own script."""
    done = sorted(folder.glob('web*/.done'), key=lambda p: p.stat().st_mtime)
    if not done:
        raise SystemExit(f'no finished scene in {folder}')
    if not shutil.which('bash'):
        raise SystemExit("Aether's publish_room.sh needs bash (on Windows: Git Bash or WSL)")
    env = {**os.environ, 'ROOM_HOUR': os.environ.get('SCENE_HOUR', '')}
    if not push:
        env['NO_PUSH'] = '1'
    script = at.AETHER_ROOT / 'scripts/blender/aha3d/publish_room.sh'
    sys.exit(at.run(['bash', script, name, done[-1].parent / 'scene.glb', folder / 'photo.png', folder / 'prompt.txt'], env=env).returncode)


def make(folder, text, photo, refine):
    shot, prompt, web, wish = folder / 'photo.png', folder / 'prompt.txt', folder / 'web', ''
    if refine:  # the finished bake stays; a refinement that was interrupted goes on
        if not has(folder / 'finish/authored.blend'):
            raise SystemExit(f'no finished scene in {folder / "finish"}')
        k = next(k for k in itertools.count(1) if not (folder / f'web_refined{k}/.done').exists())
        web, wish, text = folder / f'web_refined{k}', text, ''
    web.mkdir(parents=True, exist_ok=True)

    # 1. photo
    if not has(shot):
        if photo:
            at.run([at.PY, '-c', "import sys; from PIL import Image, ImageOps; im = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert('RGB'); im.thumbnail((1536, 1536)); im.save(sys.argv[2])",
                    Path(photo).expanduser(), shot], check=True)
        elif not text:
            raise SystemExit(f'no picture and no description for {folder.name}')
        elif not shutil.which('codex'):
            raise SystemExit('Codex, which draws the picture, is not installed: give your own with --photo picture.jpg')
        else:
            at.log('drawing the photo')
            if not picture(text, shot):
                raise SystemExit('the picture could not be drawn')
    if text or not has(prompt):
        prompt.write_text((text or 'the scene in the picture') + '\n', encoding='utf-8')

    # 2. camera and 3D points (shared GPU lock); without Pi3X the agent works them out from the photo
    if not has(folder / 'pi3x/cameras.json') and at.PI3X_CHECKPOINT and has(at.PI3X_CHECKPOINT):
        at.log('finding the camera (Pi3X)')
        at.wait_for_gpu(8000, 'Pi3X')
        with at.lock(at.GPU_LOCK), open(folder / 'camera.log', 'w', encoding='utf-8') as f:
            if at.run([at.PY, at.HERE / 'camera.py', shot, folder / 'pi3x', at.PI3X_REPO, at.PI3X_CHECKPOINT], stdout=f, stderr=subprocess.STDOUT).returncode:
                raise SystemExit(f'the camera was not found, see {folder / "camera.log"}')

    scene = Scene(folder, shot, wish)
    if not has(web / 'scene.glb'):
        # 3. the scene: planned, built, reviewed close up and refined
        at.log(f'planning, building and refining the scene ({AGENT}, effort {EFFORT})')
        at.log(author(scene, refine))
        # 4. the light, by day and by night, baked into the scene's textures
        bake(folder / 'finish/authored.blend', web)
    if not (web / '.done').exists():
        at.log('reviewing the baked scene')
        at.log(review_bake(scene, web))
        (web / '.done').touch()
    at.log(f'finished: {web / "scene.glb"}')


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter, usage=argparse.SUPPRESS)
    mode = p.add_mutually_exclusive_group()
    for name in ('refine', 'publish', 'running', 'setup', 'check', 'install'):
        mode.add_argument(f'--{name}', action='store_true')
    for name in ('no-push', 'no-pi3x', 'background'):
        p.add_argument(f'--{name}', action='store_true')
    p.add_argument('--photo')
    p.add_argument('words', nargs='*')
    a = p.parse_intermixed_args()
    if a.check:
        return check()
    if a.setup:
        setup(not a.no_pi3x)
        return check()
    if a.install:
        return install(a.words)
    if not 1 <= len(a.words) <= 2:
        p.error('give the id of a scene, and its description in quotes')
    name, text = a.words[0], ' '.join(a.words[1:])
    folder = at.HOME / 'scenes' / name
    if a.publish:
        return publish(folder, name, not a.no_push)
    if a.running and not folder.is_dir():
        return 1
    folder.mkdir(parents=True, exist_ok=True)
    try:
        with at.lock(folder / '.lock', wait=False):
            if a.running:
                return 1
            if not a.background:
                return make(folder, text, a.photo, a.refine)
    except BlockingIOError:
        if a.running:
            return 0
        raise SystemExit(f'the scene {name} is being made already')
    again = [x for x in sys.argv[1:] if x != '--background']
    apart = {'creationflags': subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP} if at.WINDOWS else {'start_new_session': True}
    with open(folder / 'scene.log', 'a', encoding='utf-8') as f:
        subprocess.Popen([sys.executable, os.path.abspath(__file__), *again], stdin=subprocess.DEVNULL, stdout=f, stderr=subprocess.STDOUT, **apart)
    print(f'started; see {folder / "scene.log"}')


if __name__ == '__main__':
    sys.exit(main())
