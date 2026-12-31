# Where this computer keeps Blender, Python, MapAnything and Aether. Sourced by the other scripts; not run on its own.
# The defaults are what setup.sh installs. Set the names below in the environment or in local.env at the top of this folder
# (git-ignored, see local.env.example) for what is elsewhere.
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; home="$(dirname "$here")"
[ -f "$home/local.env" ] && . "$home/local.env"
BLENDER="${BLENDER:-$(command -v blender || true)}"
PY="${SETWRIGHT_PYTHON:-$home/.runtime/python/bin/python}"
CAMERA_MODEL="${CAMERA_MODEL-$home/.runtime/mapanything}"  # folder with the MapAnything weights; empty or missing: not used
AETHER_ROOT="${AETHER_ROOT:-$(dirname "$home")/aether}"
