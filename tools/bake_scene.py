"""Bake a finished Blender scene into the scene the studio shows: OUT_DIR/scene.glb, outside.glb and scene.json.

python3 bake_scene.py SCENE.blend OUT_DIR [ENTITIES.json]                  day and night
python3 bake_scene.py SCENE.blend OUT_DIR [ENTITIES.json] --only REGEX     some objects again, after repairs
python3 bake_scene.py --night-of OLD_DIR OUT_DIR                           only the night of an earlier bake again

ENTITIES.json names objects that stay separate in the world (tessellate_glb.py). --night-of keeps the day of OLD_DIR and is
for a fault that shows only at night. A bake is mostly per-object setup on one CPU thread, so it is cut into BAKE_PARTS
parts, baked by as many Blender processes at once as the free GPU memory, RAM and BAKE_JOBS allow. Every
BAKE_BATCH objects the textures are saved in OUT_DIR/unfinished: run the same command again after a failure and it goes on
from there. One bake runs at a time.
BAKE_DENSITY (texels per metre, 400), BAKE_SAMPLES (400), BAKE_BATCH (objects per call, 40), BAKE_PARTS (4), BAKE_JOBS (at most, 6).
BAKE_BACKDROP: width of the picture of the World behind the windows (4096; 8192 where trees fill them).
"""
import argparse
import filecmp
import itertools
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from ask import has
from settings import GPU_LOCK, HERE, PY, blender, lock, log, ram_free, run, wait_for_gpu


def bake(scene, out, entities=None, only=None, night_of=None):
    number = lambda name, default: int(os.environ.get(name) or default)
    out, parts, jobs = Path(out).resolve(), number('BAKE_PARTS', 4), number('BAKE_JOBS', 6)
    out.mkdir(parents=True, exist_ok=True)
    env, name, source = dict(os.environ), 'part', out / 'source.blend'
    if night_of:
        scene, entities, name, env['BAKE_NIGHT_ONLY'] = Path(night_of) / 'source.blend', None, 'night', '1'
    if only:  # in tessellate_glb.py an object of a later part replaces the earlier one
        k = next(k for k in itertools.count(1) if not has(out / f'part_fix{k}.glb'))
        name, source, parts, env['BAKE_ONLY'] = f'part_fix{k}', out / f'fix{k}.blend', 1, only
        shutil.rmtree(out / 'unfinished', ignore_errors=True)

    with lock(GPU_LOCK + '.bake'):  # one scene's bake at a time, using the whole GPU
        gpu = wait_for_gpu(3000, 'the bake')
        n = (ram_free() - 4000) // 10000  # a quarter of a large room grows to about 10 GB of RAM
        n = max(1, min(n, jobs, 1 if gpu is None else (gpu - 500) // 2500))
        log(f'baking {scene} in {parts} parts, {n} at a time')
        if only:
            shutil.copyfile(scene, source)
        elif not source.is_file() or not filecmp.cmp(scene, source, shallow=False):  # another scene: start again
            for old in [*out.glob('part_*.glb'), *out.glob('night_*.glb')]:
                old.unlink()
            shutil.rmtree(out / 'unfinished', ignore_errors=True)
            shutil.copyfile(scene, source)

        def part(i):
            file, half = out / f'{name}_{i}.glb', out / 'unfinished' / f'{name}_{i}.glb'
            if has(file):
                return True
            half.parent.mkdir(exist_ok=True)
            try:
                blender(['-t', '12', source, '--python-exit-code', '1', '--python', HERE / 'bake_glb.py', '--', half,
                         number('BAKE_DENSITY', 400), number('BAKE_SAMPLES', 400), number('BAKE_BATCH', 40)], out / f'bake_{i}.log', env={**env, 'BAKE_SHARD': f'{i}/{parts}'}, low=True)
            except SystemExit:
                pass  # what counts is the file: Blender may fail while it closes
            if has(half):
                half.replace(file)
            return has(file)

        with ThreadPoolExecutor(n) as pool:
            done = list(pool.map(part, range(parts)))
        if not all(done):
            i = done.index(False)
            raise SystemExit(f'part {i} failed, see {out / f"bake_{i}.log"}; run the same command again, after running out of memory with BAKE_JOBS=1')
        shutil.rmtree(out / 'unfinished', ignore_errors=True)

    if only:
        (out / f'{name}_0.glb').replace(out / f'{name}.glb')
    if night_of:
        nights = sorted(out.glob('night_*.glb'))
        for old in sorted(Path(night_of).glob('part_*.glb')):
            run([PY, HERE / 'merge_night.py', old, out / old.name, *nights], check=True)
        for night in nights:
            night.unlink()
    log('splitting long edges and separating the outdoor view')
    blender(['--python-exit-code', '1', '--python', HERE / 'tessellate_glb.py', '--', out / 'part_*.glb', out / 'scene.glb', '0.6', *([entities] if entities else [])], out / 'tess.log')
    log(f'done: {out / "scene.glb"}')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('paths', nargs='+')
    p.add_argument('--only')
    p.add_argument('--night-of')
    a = p.parse_args()
    if a.night_of:
        bake(None, a.paths[0], night_of=a.night_of)
    else:
        bake(*a.paths, only=a.only)
