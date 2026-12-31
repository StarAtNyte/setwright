"""Where this computer keeps Blender, Python, Pi3X and Aether, and what differs between Linux, Windows and macOS.

python3 tools/settings.py      prints the paths in use

The defaults are what `setwright.py --setup` installs. Set the names below in the environment, or as NAME=value lines in
local.env at the top of this folder (git-ignored, see local.env.example), for what is elsewhere. Only the standard library is
used here and in the scripts that import this one, so any Python 3.9 or newer runs them.
"""
import contextlib
import os
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

WINDOWS = os.name == 'nt'
HERE = Path(__file__).resolve().parent
HOME = HERE.parent
RUNTIME = HOME / '.runtime'

if (HOME / 'local.env').is_file():
    for line in (HOME / 'local.env').read_text(encoding='utf-8').splitlines():
        name, eq, value = line.partition('=')
        if eq and not line.lstrip().startswith('#'):  # what the environment sets already wins
            os.environ.setdefault(name.strip(), os.path.expanduser(value.strip().strip('"\'')))


def find_blender():
    usual = [*Path(os.environ.get('ProgramFiles', r'C:\Program Files')).glob('Blender Foundation/Blender 5*/blender.exe')] if WINDOWS \
        else [Path('/Applications/Blender.app/Contents/MacOS/Blender')]
    return shutil.which('blender') or next((str(p) for p in sorted(usual, reverse=True) if p.is_file()), '')


BLENDER = os.environ.get('BLENDER') or find_blender()
PY = os.environ.get('SETWRIGHT_PYTHON') or str(RUNTIME / 'python' / ('Scripts/python.exe' if WINDOWS else 'bin/python'))
PI3X_REPO = os.environ.get('PI3X_REPO') or str(RUNTIME / 'Pi3')
PI3X_CHECKPOINT = os.environ.get('PI3X_CHECKPOINT', str(RUNTIME / 'pi3x' / 'model.safetensors'))  # empty or missing: no Pi3X
AETHER_ROOT = Path(os.environ.get('AETHER_ROOT') or HOME.parent / 'aether')
GPU_LOCK = os.environ.get('AHA3D_GPU_LOCK') or os.path.join(tempfile.gettempdir(), 'aha3d-gpu.lock')
os.environ.update(PYTHONNOUSERSITE='1', PYTHONUTF8='1', PYTORCH_CUDA_ALLOC_CONF='expandable_segments:True')
for stream in (sys.stdout, sys.stderr):
    stream.reconfigure(encoding='utf-8', errors='replace', line_buffering=True)


def log(text):
    print(time.strftime('[%H:%M:%S]'), text)


_held = []  # locks our child processes keep with us, so that a scene counts as busy until everything it started has ended


def run(argv, **kw):
    """subprocess.run in UTF-8, with the program looked up on the PATH (on Windows it may be a .cmd)."""
    argv = [str(a) for a in argv]
    argv[0] = shutil.which(argv[0]) or argv[0]
    if not WINDOWS:
        kw['pass_fds'] = tuple(f.fileno() for f in _held)
    if 'input' in kw or kw.get('stdout') == subprocess.PIPE:
        kw.setdefault('encoding', 'utf-8')
    if 'input' not in kw:
        kw.setdefault('stdin', subprocess.DEVNULL)
    return subprocess.run(argv, **kw)


def blender(argv, log_file, low=False, **kw):
    """Blender without a window, its output in log_file; stops the run when it fails. low: give way to other programs."""
    with open(log_file, 'w', encoding='utf-8') as f:
        if run([*(['nice', '-n', '5'] if low and shutil.which('nice') else []), BLENDER, '-b', *argv], stdout=f, stderr=subprocess.STDOUT, **kw).returncode:
            raise SystemExit(f'Blender failed, see {log_file}')


@contextlib.contextmanager
def lock(path, wait=True):
    """One process at a time; BlockingIOError when it is taken and wait is False."""
    with open(path, 'a+') as f:
        if WINDOWS:
            import msvcrt
            while True:
                try:
                    f.seek(0)
                    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                    break
                except OSError:
                    if not wait:
                        raise BlockingIOError(path)
                    time.sleep(1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        _held.append(f)
        try:
            yield
        finally:
            _held.remove(f)
            if WINDOWS:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f, fcntl.LOCK_UN)


def gpu_free():
    """Free memory of the first NVIDIA card in MB, or None without one."""
    if not shutil.which('nvidia-smi'):
        return None
    got = run(['nvidia-smi', '--query-gpu=memory.free', '--format=csv,noheader,nounits'], stdout=subprocess.PIPE).stdout.split()
    return int(got[0]) if got and got[0].isdigit() else None


def wait_for_gpu(mb, what):
    while (free := gpu_free()) is not None and free < mb:
        log(f'waiting: {what} needs {mb} MB of free GPU memory ({free} MB free)')
        time.sleep(60)
    return free


def ram_free():
    """Memory programs can still use, in MB."""
    if WINDOWS:
        import ctypes
        state = (ctypes.c_ulonglong * 8)()  # MEMORYSTATUSEX: two 32-bit fields, then available memory is the second 64-bit one
        ctypes.cast(state, ctypes.POINTER(ctypes.c_ulong))[0] = ctypes.sizeof(state)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(state))
        return state[2] // 2**20
    if os.path.exists('/proc/meminfo'):
        with open('/proc/meminfo') as f:
            return next(int(line.split()[1]) // 1024 for line in f if line.startswith('MemAvailable'))
    return os.sysconf('SC_PAGE_SIZE') * os.sysconf('SC_PHYS_PAGES') // 2**21  # macOS: count on half of it


if __name__ == '__main__':
    print(f'Blender: {BLENDER}\nPython with the packages: {PY}\nTools: {HERE}\nPi3X: {PI3X_CHECKPOINT if PI3X_CHECKPOINT and os.path.isfile(PI3X_CHECKPOINT) else "not used"}\nAether: {AETHER_ROOT}')
