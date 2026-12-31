#!/usr/bin/env bash
# Get what Setwright needs besides Blender, Claude Code or Codex, and an NVIDIA driver: all of it into .runtime/ here.
#
#   ./setup.sh              Python with its packages (about 6 GB), and Pi3X, which finds the camera of a picture (6 GB)
#   ./setup.sh --no-pi3x    without Pi3X: the agent then works the camera out from the lines of the picture
#
# Pi3X's code is BSD, but its weights are CC BY-NC 4.0: NOT for commercial work. Use --no-pi3x for that.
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
if [ "${1:-}" != --no-pi3x ]; then
  install torch torchvision safetensors huggingface_hub
  if [ ! -d "$rt/Pi3" ]; then
    git clone -q https://github.com/yyfz/Pi3.git "$rt/Pi3.part"
    git -C "$rt/Pi3.part" checkout -q a65e87ee9fb84ee4fd7a15ff8d8a26d16119da99
    mv "$rt/Pi3.part" "$rt/Pi3"
  fi
  "$py" -c "from huggingface_hub import hf_hub_download as get; import sys; get('yyfz233/Pi3X', 'model.safetensors', revision='bb1deea4d7423de5b30691739cb451a3f57dc1d5', local_dir=sys.argv[1])" "$rt/pi3x"
fi
"$home/setwright.sh" --check && echo "ready"
