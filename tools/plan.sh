#!/usr/bin/env bash
# Before a scene is built: what is in it, and a picture of each object that decides whether it looks real.
#
#   tools/plan.sh <run-dir> <photo.png>
#
# The agent (ask.sh) writes finish/plan.md (the scene, its zones, its light sources, every object with its real size) and
# finish/refs.json, the objects worth a picture of their own. Codex then draws each of them alone, as it is in the photo, into
# finish/refs/<id>.png. The builder models from those pictures and compare_refs.py puts each object beside its own.
#
# SCENE_REFS  most pictures (default 16; each uses some of your Codex plan). 0, or no `codex`: only the plan, no pictures
# Resumable: what exists is not made again. A picture that fails is left out; the scene is built all the same.
set -euo pipefail
run="$(cd "$1" && pwd)"; photo="$(realpath "$2")"
. "$(cd "$(dirname "$0")" && pwd)/settings.sh"
fin="$run/finish"; refs="$fin/refs"; mkdir -p "$refs"
. "$here/ask.sh"
most="${SCENE_REFS:-16}"
command -v codex > /dev/null || most=0

if [ ! -s "$fin/refs.json" ]; then
  ask plan '' "Plan a photoreal Blender scene before anyone models it. Model nothing.
Guide (read it first): $home/MODELLING.md
Photo of the scene: $photo (look at it whole and in enlarged crops)
Prompt it came from: $run/prompt.txt$([ -s "$fin/authored.blend" ] && printf '\nThe room is built already and will be refined: %s/authored.blend. Its latest review_<n>.json in %s says what is weak; those objects come first.' "$fin" "$fin")
$rules
Write two files in $fin:
- plan.md: the size of the place in metres (outdoors: where it ends and what closes each view), its zones, the side the photo does not show, every real light source by day and by night, and a list of all objects from large to small with their real sizes. Real places are full: include the small things people leave lying about.
- refs.json: at most $most objects that need a picture of their own, most important first, as [{\"id\": short_snake_case, \"object\": what it is, \"size\": [width, depth, height] in metres, \"prompt\": one or two sentences describing that single object, its materials, construction and wear}]. Choose what has character and is hard to get right from memory: plants, chairs, lamps, cushions and throws, ceramics, appliances, tools, food. Leave out what is simple and exact (walls, shelves, boxes, plain tables, panes) and give things that repeat one entry. With $most at 0 write []."
  "$PY" -c "import json,sys; [(r['id'], r['prompt'], r['size']) for r in json.load(open(sys.argv[1]))]" "$fin/refs.json"
fi

[ "$most" -gt 0 ] || { echo "planned without pictures"; exit 0; }
while IFS=$'\t' read -r id prompt; do
  [ -s "$refs/$id.png" ] && continue
  bash "$here/gen_image.sh" "$prompt" "$refs/$id.png" object "$photo" < /dev/null || echo "no picture of $id"
done < <("$PY" -c "
import json, re, sys
for r in json.load(open(sys.argv[1]))[:int(sys.argv[2])]:
    print(re.sub(r'\W+', '_', r['id']), ' '.join(r['prompt'].split()), sep='\t')" "$fin/refs.json" "$most")
echo "planned, $(find "$refs" -name '*.png' | wc -l) pictures"
