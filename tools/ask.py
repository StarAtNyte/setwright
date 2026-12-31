"""One unattended session of a coding agent on a scene, for plan.py, author.py and review_bake.py.

SCENE_AGENT   claude or codex (default: Claude Code when it is installed, else Codex)
SCENE_MODEL   any model name the agent takes (default: `opus`, the newest Opus, for Claude Code; Codex's own default)
SCENE_EFFORT  how hard it thinks (default high)
Both work without a sandbox: Codex's hides the graphics card from Blender.
"""
import json
import os
import shutil
from pathlib import Path

from settings import BLENDER, HOME, PY, run

AGENT = os.environ.get('SCENE_AGENT') or ('claude' if shutil.which('claude') else 'codex')
EFFORT = os.environ.get('SCENE_EFFORT') or 'high'
MODEL = os.environ.get('SCENE_MODEL')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def has(path):
    """Is the file there, and not empty?"""
    return Path(path).is_file() and Path(path).stat().st_size > 0


class Scene:
    def __init__(self, folder, photo, wish=''):
        self.run, self.photo = Path(folder).resolve(), Path(photo).resolve()
        self.fin = self.run / 'finish'
        self.fin.mkdir(parents=True, exist_ok=True)
        self.rules = f'''Blender: "{BLENDER}" -b -noaudio. Python with numpy, cv2 and PIL: "{PY}"
Work only in {self.fin}. Do not touch git or processes you did not start. The GPU may be shared: one Blender at a time, small previews, single commands under two minutes. No downloads.'''
        if wish:
            self.rules += f'\nThe owner of the scene asks for this, and it comes first: {wish}'

    def ask(self, name, prompt, session=''):
        """Leaves <name>.json with agent, session_id, is_error and result; stops the run when the agent failed."""
        out = self.run / f'{name}.json'
        with open(self.run / f'{name}.err', 'w', encoding='utf-8') as err:
            if AGENT == 'codex':
                events = self.run / f'{name}.jsonl'
                with open(events, 'w', encoding='utf-8') as f:
                    code = run(['codex', 'exec', *(['resume', session] if session else []), '--json', '--skip-git-repo-check', *(['-m', MODEL] if MODEL else []),
                                '--effort', EFFORT, '--web-search', 'disabled', '--dangerously-bypass-approvals-and-sandbox', '-'],
                               cwd=self.fin, input=prompt, stdout=f, stderr=err).returncode
                seen = [json.loads(line) for line in events.read_text(encoding='utf-8').splitlines() if line.startswith('{')]
                said = [e['item'].get('text', '') for e in seen if e.get('type') == 'item.completed' and e['item'].get('type') == 'agent_message']
                wrong = [str(e.get('message') or e.get('error')) for e in seen if e.get('type') in ('error', 'turn.failed')]
                out.write_text(json.dumps({'agent': 'codex', 'session_id': next((e['thread_id'] for e in seen if 'thread_id' in e), ''), 'is_error': code != 0,
                                           'result': (wrong or said or ['failed'])[-1] if code else (said or [''])[-1]}), encoding='utf-8')
            else:
                with open(out, 'w', encoding='utf-8') as f:
                    run(['claude', '-p', '--model', MODEL or 'opus', '--effort', EFFORT, *(['--resume', session] if session else []),
                         '--permission-mode', 'acceptEdits', '--allowedTools', 'Bash', 'PowerShell', 'Read', 'Write', 'Edit',
                         '--add-dir', HOME, self.photo.parent, '--output-format', 'json'], cwd=self.fin, input=prompt, stdout=f, stderr=err)
        if not has(out):
            raise SystemExit(f'{AGENT} gave no answer, see {self.run / name}.err')
        answer = self.answer(name)
        if answer.get('is_error'):
            raise SystemExit(f"{AGENT} stopped ({name}): {answer.get('result', 'failed')}")

    def answer(self, name):
        got = read(self.run / f'{name}.json')
        return got[-1] if isinstance(got, list) else got

    def session_of(self, name):
        """The session that did this step, if this agent can go on with it."""
        if not has(self.run / f'{name}.json'):
            return ''
        a = self.answer(name)
        return a.get('session_id', '') if a.get('agent', 'claude') == AGENT else ''
