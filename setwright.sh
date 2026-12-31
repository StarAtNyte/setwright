#!/usr/bin/env bash
# One photoreal scene from a description or a picture: modelled in Blender by Claude Code (or Codex), drawn object by object by Codex,
# reviewed, and baked for the browser.
#
#   ./setwright.sh <id> "<description>"
#   SCENE_PHOTO=picture.jpg ./setwright.sh <id> ["<what matters in it>"]     from your own picture
#   ./setwright.sh --refine <id> ["<what should be better>"]                more rounds on a finished scene, and a new bake
#   ./setwright.sh --publish <id>     add it to Aether's gallery, commit and push it (NO_PUSH=1 only writes the files)
#   ./setwright.sh --check            what is missing on this computer, if anything
#
# Everything about a scene is in scenes/<id>. Steps: photo.png -> camera/ (camera and 3D points) -> finish/plan.md and
# finish/refs/ (plan.sh) -> finish/authored.blend (author.sh) -> web/scene.glb (bake_scene.sh) -> its review (review_bake.sh).
# Resumable: each finished step is skipped on a re-run. Settings: README.md.
set -euo pipefail
. "$(cd "$(dirname "$0")" && pwd)/tools/settings.sh"
mode=make
case "${1:-}" in --refine | --publish | --check) mode="${1#--}"; shift;; esac
if [ "$mode" = check ]; then
  missing=()
  [ -x "$BLENDER" ] || missing+=("Blender 5.2 (BLENDER)")
  [ -x "$PY" ] || missing+=("Python with its packages (./setup.sh)")
  command -v claude > /dev/null || command -v codex > /dev/null || missing+=("Claude Code or Codex")
  command -v nvidia-smi > /dev/null || missing+=("an NVIDIA GPU")
  command -v codex > /dev/null || echo "note: without Codex every scene needs your own picture (SCENE_PHOTO)"
  [ -s "$CAMERA_MODEL/model.safetensors" ] || echo "note: without MapAnything (./setup.sh) the agent works out the camera of a picture itself"
  [ ${#missing[@]} -eq 0 ] && exit 0
  (IFS=';'; echo "${missing[*]}"); exit 3
fi
id="${1:?scene id}"; desc="${2:-}"
run="$home/scenes/$id"; photo="$run/photo.png"; scene="$run/finish/authored.blend"; out="$run/web"
log() { printf '[%s %s] %s\n' "$(date +%H:%M:%S)" "$id" "$*"; }
export PYTHONNOUSERSITE=1 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

if [ "$mode" = publish ]; then  # the newest finished bake
  done=$(ls -td "$run"/web*/.done 2>/dev/null | head -1); [ -n "$done" ] || { echo "no finished scene in $run" >&2; exit 2; }
  ROOM_HOUR="${SCENE_HOUR:-}" exec bash "$AETHER_ROOT/scripts/blender/aha3d/publish_room.sh" "$id" "$(dirname "$done")/scene.glb" "$photo" "$run/prompt.txt"
fi
if [ "$mode" = refine ]; then  # the finished bake stays; a refinement that was interrupted goes on
  [ -s "$scene" ] || { echo "no finished scene in $run/finish" >&2; exit 2; }
  export SCENE_REFINE=1 SCENE_WISH="$desc"; desc=
  k=1; while [ -e "$run/web_refined$k/.done" ]; do k=$((k + 1)); done; out="$run/web_refined$k"
fi
mkdir -p "$out"
exec 7> "$run/.lock"; flock -n 7 || { echo "the scene $id is being made already" >&2; exit 4; }  # held until everything it started has ended
trap 'log "FAILED at line $LINENO (see the logs in $run)"' ERR

# 1. photo
if [ ! -s "$photo" ] && [ -n "${SCENE_PHOTO:-}" ]; then
  "$PY" -c "import sys; from PIL import Image, ImageOps; im = ImageOps.exif_transpose(Image.open(sys.argv[1])).convert('RGB'); im.thumbnail((1536, 1536)); im.save(sys.argv[2])" "$SCENE_PHOTO" "$photo"
fi
if [ ! -s "$photo" ]; then
  [ -n "$desc" ] || { echo "no photo and no description for $id" >&2; exit 2; }
  command -v codex > /dev/null || { echo "Codex, which draws the picture, is not installed: give your own with SCENE_PHOTO=picture.jpg" >&2; exit 2; }
  log "drawing the photo"
  bash "$here/gen_image.sh" "$desc" "$photo"
fi
[ -s "$run/prompt.txt" ] && [ -z "$desc" ] || printf '%s\n' "${desc:-the scene in the picture}" > "$run/prompt.txt"

# 2. camera and 3D points (shared GPU lock); without MapAnything the agent works them out from the photo
if [ ! -s "$run/camera/cameras.json" ] && [ -s "$CAMERA_MODEL/model.safetensors" ]; then
  log "finding the camera (MapAnything)"
  while [ "$(nvidia-smi --query-gpu=memory.free --format=csv,noheader,nounits | head -1)" -lt 8000 ]; do log "waiting: MapAnything needs 8000 MB of free GPU memory"; sleep 60; done
  flock "${AHA3D_GPU_LOCK:-/tmp/aha3d-gpu.lock}" "$PY" "$here/camera.py" "$photo" "$run/camera" "$CAMERA_MODEL" > "$run/camera.log" 2>&1
fi

# 3. the scene: planned, built, reviewed close up and refined
if [ ! -s "$out/scene.glb" ]; then
  log "planning, building and refining the scene (${SCENE_AGENT:-$(command -v claude > /dev/null && echo claude || echo codex)}, effort ${SCENE_EFFORT:-high})"
  bash "$here/author.sh" "$run" "$photo" "$run/camera" > "$run/author.log" 2>&1
  log "$(tail -n 1 "$run/author.log")"
  # 4. the light, by day and by night, baked into the scene's textures
  log "baking the light"
  bash "$here/bake_scene.sh" "$scene" "$out"
fi
if [ ! -e "$out/.done" ]; then
  log "reviewing the baked scene"
  bash "$here/review_bake.sh" "$run" "$photo" "$out" > "$run/review_bake.log" 2>&1
  log "$(tail -n 1 "$run/review_bake.log")"
  touch "$out/.done"
fi
log "done: $out/scene.glb"
