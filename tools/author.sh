#!/usr/bin/env bash
# Build and refine one scene in Blender with Claude Code or Codex (ask.sh), until a separate reviewer passes every object.
#
#   tools/author.sh <run-dir> <photo.png> <camera-dir>
#
# plan.sh first lists what is in the scene and gets a picture of each object that matters. Round 1 builds the scene from the
# photo and those pictures (MODELLING.md). Each later round starts with a fresh reviewer, who sees only the scene, the
# pictures and the rubric, puts the objects beside their pictures (compare_refs.py), renders every object close up (closeups.py) and writes review_<n>.json; the builder then
# fixes what it lists. Stops when the reviewer passes the scene, or after SCENE_ROUNDS reviews.
#
# SCENE_REFS  most object pictures (default 16, 0 for none; see plan.sh); SCENE_ROUNDS  most review rounds (default 5); SCENE_MODEL, SCENE_EFFORT and SCENE_WISH: see ask.sh
# SCENE_REFINE=1  the scene is finished already: go on with new reviews after its last one
#
# The agent runs unattended with its file and shell tools allowed: run it on a machine where that is acceptable.
# Resumable: a finished round is not repeated.
set -euo pipefail
run="$(cd "$1" && pwd)"; photo="$(realpath "$2")"; camera_dir="$(realpath -m "$3")"
. "$(cd "$(dirname "$0")" && pwd)/settings.sh"
rounds="${SCENE_ROUNDS:-5}"
fin="$run/finish"; mkdir -p "$fin/closeups"
. "$here/ask.sh"

bash "$here/plan.sh" "$run" "$photo"

camera="Camera and coloured 3D points recovered from the photo: $camera_dir (cameras.json is OpenCV camera-to-world, world Z up, an estimate: lens and tilt can be 5 to 20 degrees off, so fit them to the vanishing lines before you trust them; when floor_alignment says no floor was accepted, tilt and height are unknown; metres uncalibrated; reference_samples.npz has vertices, colors, pixel_yx)"
[ -s "$camera_dir/cameras.json" ] || camera="There is no recovered camera and there are no 3D points: work out lens, height and direction from the vanishing lines of the photo, set the scale by things of known size (doors, chairs, sockets), and lay a render over the photo until the edges meet, before you model."

context="Guide (read it first, it is binding): $home/MODELLING.md
Photo to match: $photo
Prompt the photo came from: $run/prompt.txt
$camera
Plan of the scene and its objects: $fin/plan.md
Pictures of single objects to model from: $fin/refs/<id>.png, described in $fin/refs.json (there may be none)
Lessons of earlier sessions on this scene: $fin/NOTES.md, if it is there
$rules"

if [ ! -s "$fin/authored.blend" ]; then
  ask build '' "Build this scene as a photoreal Blender scene.
$context
Deliver authored.blend (images packed), review.png (the photo's camera, 1536 px wide), walk1.png, walk2.png, night.png, your build scripts, shots.json (the twelve views of the guide), NOTES.md (one line for each thing that cost you time), and meta.json: {\"title\": two or three words, \"description\": one sentence naming what is in the scene}. Refine it yourself object by object with closeups.py and compare_refs.py before you finish."
fi

first=1
if [ -n "${SCENE_REFINE:-}" ]; then  # an unrepaired review is finished first
  while [ -s "$fin/review_$first.json" ] && { [ -e "$fin/.fixed_$first" ] || passed "$fin/review_$first.json"; }; do first=$((first + 1)); done
fi
last=$((first + rounds - 1))
for ((n = first; n <= last; n++)); do
  if [ ! -s "$fin/review_$n.json" ]; then
    ask "review_$n" '' "You are the reviewer of a Blender scene someone else built. Be exacting: the bar is that no object looks computer-made or cartoonish, seen alone from close by.
$context
Do not change the scene. Render every object with closeups.py from $fin/authored.blend into $fin/closeups/$n (a name pattern at a time) and look at every sheet; put the objects beside their pictures with compare_refs.py into $fin/compare/$n: shape, proportions, construction and materials must be those of the picture, and an object without its picture's detail in the clay view is only painted; look at review.png, walk1.png, walk2.png and night.png beside the photo, whole and in enlarged crops. Judge shape, surface, edges, scale, light, repeats, floating or intersecting parts, small objects as strictly as large ones.
Write $fin/review_$n.json: {\"pass\": true or false, \"objects\": [{\"name\", \"problem\", \"fix\"}], \"room\": [{\"problem\", \"fix\"}]}, worst first. pass is true only when nothing in it would give the scene away."
    [ -s "$fin/review_$n.json" ] || { echo "the reviewer wrote no review_$n.json" >&2; exit 1; }
  fi
  if passed "$fin/review_$n.json"; then echo "passed at review $n"; exit 0; fi
  if [ ! -e "$fin/.fixed_$n" ]; then
    cp "$fin/authored.blend" "$fin/authored_r$n.blend"
    builder=$(session_of "$run/build.json")
    ask "fix_$n" "$builder" "A reviewer listed what still looks fake in this scene: $fin/review_$n.json.
$context
Fix every entry in authored.blend, worst first. After each fix render the same close-up again and go on until that object looks photographic alone; then add what you learned to NOTES.md and render review.png, walk1.png, walk2.png and night.png again."
    touch "$fin/.fixed_$n"
  fi
done
echo "stopped after $rounds reviews; the last open points are in $fin/review_$last.json"
