#!/usr/bin/env bash
# Get what Setwright needs besides Blender, Claude Code or Codex, and an NVIDIA driver: all of it into .runtime/ here.
#
#   ./setup.sh                     Python with its packages (7 GB), and MapAnything, which finds the camera of a picture (5 GB)
#   ./setup.sh --no-camera-model   without it: the agent then works the camera out from the lines of the picture
#
# Run again after a failure; what is there is kept.
set -euo pipefail
. "$(cd "$(dirname "$0")" && pwd)/tools/settings.sh"
rt="$home/.runtime"; py="$rt/python/bin/python"; mkdir -p "$rt"
if command -v uv > /dev/null; then
  [ -x "$py" ] || uv venv -q --python 3.12 "$rt/python"
  install() { uv pip install -q --python "$py" "$@"; }
else
  [ -x "$py" ] || python3 -m venv "$rt/python"
  install() { "$py" -m pip install -q "$@"; }
fi
install numpy Pillow opencv-python-headless
if [ "${1:-}" != --no-camera-model ]; then  # the Apache-licensed weights; "facebook/map-anything" is non-commercial
  install torch torchvision "mapanything @ git+https://github.com/facebookresearch/map-anything.git@b9e220cd778b8559e8a868a553bc6890e684ae94"
  "$py" -c "from huggingface_hub import hf_hub_download as get; import sys
for name in ('config.json', 'model.safetensors'): get('facebook/map-anything-apache', name, revision='00f9c245bbcb60522d1ed7f9e9d88462c6e3f38a', local_dir=sys.argv[1])" "$rt/mapanything"
fi
"$home/setwright.sh" --check && echo "ready"
