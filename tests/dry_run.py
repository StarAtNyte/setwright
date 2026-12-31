"""Every step of setwright.py in order, on this operating system, with stand-ins for Blender, Pi3X, Claude Code and Codex.

python3 tests/dry_run.py       needs Pillow; takes seconds, uses no graphics card and no agent plan
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT, WINDOWS = Path(__file__).resolve().parent.parent, os.name == 'nt'


def stand_in(kind, args):
    with open(os.environ['CALLS'], 'a', encoding='utf-8') as f:
        f.write(f'{kind} {" ".join(args)}\n')
    if kind == 'nvidia-smi':
        print(24000)
    elif kind == 'blender':
        script, rest = Path(args[args.index('--python') + 1]).name, args[args.index('--') + 1:]
        if script == 'bake_glb.py':
            Path(rest[0]).write_text('glb')
        elif script == 'tessellate_glb.py':
            assert list(Path(rest[0]).parent.glob(Path(rest[0]).name)), rest
            Path(rest[1]).write_text('glb')
    elif kind == 'codex' and 'image_generation' in args:
        from PIL import Image
        prompt = sys.stdin.read()
        assert 'café' in prompt or 'one single object' in prompt, prompt
        made = Path(os.environ['CODEX_HOME'], 'generated_images', 't1')
        made.mkdir(parents=True, exist_ok=True)
        Image.new('RGB', (4, 4)).save(made / 'a.png')
        print(json.dumps({'thread_id': 't1'}))
    else:
        prompt, first = sys.stdin.read(), True
        assert 'comes first: ' not in prompt or 'comes first: the café lamp' in prompt, prompt
        time.sleep(float(os.environ.get('SLOW', 0)))
        if prompt.startswith('Plan a'):
            Path('plan.md').write_text('plan')
            Path('refs.json').write_text(json.dumps([{'id': n, 'object': n, 'size': [1, 1, 1], 'prompt': f'a {n}'} for n in ('lamp', 'cup')]))
        elif prompt.startswith('Build this'):
            Path('authored.blend').write_text('blend')
            Path('shots.json').write_text('[]')
        elif written := re.search(r'^Write (.*review.*\.json): ', prompt, re.M):
            first = written[1].endswith('review_1.json') or 'look_1' in written[1]
            Path(written[1]).write_text(json.dumps({'pass': not first, 'objects': []}))
        elif written := re.search(r'Then write (.*again\.txt): ', prompt):
            Path(written[1]).write_text('(?i)lamp|cup\n')
        print(json.dumps({'thread_id': 's'} if kind == 'codex' else {'session_id': 's', 'result': 'ok'}))


def main():
    top = Path(tempfile.mkdtemp(prefix='set wright '))  # a space, as in many Windows user names
    copy, bins, calls = top / 'copy', top / 'bin', top / 'calls'
    shutil.copytree(ROOT, copy, ignore=shutil.ignore_patterns('.git', '.runtime', 'local.env', 'scenes', 'examples', '__pycache__'))
    (copy / 'tools/camera.py').write_text("import os, sys\nos.makedirs(sys.argv[2])\nopen(sys.argv[2] + '/cameras.json', 'w').write('{}')\n")
    (top / 'pi3x.safetensors').write_text('weights')

    def programs(*names):
        shutil.rmtree(bins, ignore_errors=True)
        bins.mkdir()
        for n in names:
            f = bins / (n + ('.cmd' if WINDOWS else ''))
            f.write_text(f'@"{sys.executable}" "{__file__}" {n} %*\n' if WINDOWS else f'#!/bin/sh\nexec "{sys.executable}" "{__file__}" {n} "$@"\n')
            f.chmod(0o755)

    env = {**os.environ, 'PATH': os.pathsep.join([str(bins), *([os.path.join(os.environ['SystemRoot'], 'System32')] if WINDOWS else [])]), 'CALLS': str(calls), 'CODEX_HOME': str(top / 'codex'),
           'SETWRIGHT_PYTHON': sys.executable, 'PI3X_CHECKPOINT': str(top / 'pi3x.safetensors'), 'AHA3D_GPU_LOCK': str(top / 'lock'), 'CLAUDE_CONFIG_DIR': str(top / 'claude'), 'HOME': str(top), 'USERPROFILE': str(top)}
    env = {k: v for k, v in env.items() if not k.startswith(('SCENE_', 'BAKE_')) and k != 'BLENDER'}

    def go(*args, code=0, **more):
        calls.write_text('')
        r = subprocess.run([sys.executable, copy / 'setwright.py', *args], env={**env, **more}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, encoding='utf-8')
        print('$', *args, f'\n{r.stdout}')
        assert r.returncode == code, r.returncode
        return r.stdout, calls.read_text(encoding='utf-8')

    scenes, words = copy / 'scenes', 'a small café, "warm" & quiet'
    programs('claude', 'codex', 'blender', 'nvidia-smi')
    assert 'ready' in go('--check')[0]
    said, did = go('tea', words)
    assert 'finding the camera' in said and 'passed at review 2' in said and 'passed at look 2' in said
    assert did.count('claude ') == 8 and did.count('codex ') == 3 and did.count('bake_glb.py') == 5, did
    assert (scenes / 'tea/web/scene.glb').is_file() and (scenes / 'tea/prompt.txt').read_text(encoding='utf-8').strip() == words
    assert go('tea')[1].count('claude') == 0  # finished: nothing is made again
    said, did = go('--refine', 'tea', 'the café lamp looks fake')
    assert (scenes / 'tea/web_refined1/.done').exists()

    shutil.copyfile(scenes / 'tea/photo.png', top / 'my photo.png')
    programs('claude', 'blender')  # only Claude Code, no NVIDIA card, no Pi3X
    assert 'give your own' in go('mine', words, code=1)[0]
    said, did = go('mine', '--photo', str(top / 'my photo.png'), words, PI3X_CHECKPOINT='')
    assert 'finding the camera' not in said and 'codex' not in did
    programs('codex', 'blender', 'nvidia-smi')  # only Codex
    assert 'passed at look 2' in go('other', words)[0]

    programs('claude', 'codex', 'blender', 'nvidia-smi')
    go('--running', 'slow', code=1)
    go('slow', words, '--background', SLOW='2')
    time.sleep(2)
    go('--running', 'slow')
    assert 'being made already' in go('slow', words, code=1)[0]
    for _ in range(60):
        if (scenes / 'slow/web/.done').exists():
            break
        time.sleep(1)
    time.sleep(1)
    go('--running', 'slow', code=1)
    assert 'finished:' in (scenes / 'slow/scene.log').read_text(encoding='utf-8')

    go('--install')
    go('--install')  # again, over its own link
    assert (top / 'claude/skills/setwright/SKILL.md').is_file() and (top / '.agents/skills/setwright/SKILL.md').is_file()
    for link in (top / 'claude/skills/setwright', top / '.agents/skills/setwright'):
        os.rmdir(link) if WINDOWS else link.unlink()
    shutil.rmtree(top, ignore_errors=True)
    print('all steps passed on', sys.platform)


if __name__ == '__main__':
    stand_in(sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else main()
