# Where this computer keeps Blender, AHA-3D and Aether. Sourced by the other scripts; not run on its own.
# Set the names below in the environment or in local.env at the top of the workspace (git-ignored, see local.env.example).
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; home="$(dirname "$here")"
[ -f "$home/local.env" ] && . "$home/local.env"
BLENDER="${BLENDER:-$(command -v blender || true)}"
AHA3D_ROOT="${AHA3D_ROOT:-$(dirname "$home")/aha-3d}"
AHA3D="${AHA3D:-$(command -v aha3d || true)}"
PY="${AHA3D_PYTHON:-$(dirname "${AHA3D:-/usr/bin/x}")/python}"
[ -x "$PY" ] || PY="$(command -v python3 || true)"
AETHER_ROOT="${AETHER_ROOT:-$(dirname "$home")/aether}"
