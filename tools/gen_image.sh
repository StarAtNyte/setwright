#!/usr/bin/env bash
# Make one picture with Codex's built-in image tool.
# usage: gen_image.sh "<room description>" OUT.png                      a photograph of a scene
#        gen_image.sh "<object description>" OUT.png object [ROOM.png]  one object alone, to model from; as it is in ROOM.png
set -euo pipefail
desc="$1"; out="$2"; kind="${3:-room}"; room="${4:-}"
work=$(mktemp -d)
if [ "$kind" = object ]; then
  picture="Image to create (square):
A product reference photograph of one single object, not a render or illustration: ${desc}${room:+
It is the object seen in the attached photograph of a scene: keep its design, proportions, materials, colours and wear, and show plainly what the photograph hides or blurs.}
The entire object is visible and centred, three-quarter front view from slightly above, on a plain seamless light-grey background, in soft even diffuse studio light without harsh shadows. No other objects, no hands, no text, no brand names or logos. Realistic used condition, sharp focus everywhere, true-to-life materials."
else
  picture="Image to create (landscape, 1536 x 1024 px if the tool lets you choose):
A real photograph of a place, not a render or illustration: ${desc}
Shot on a full-frame camera with a 24 mm lens at eye height (about 1.5 m), level. Indoors: from one corner, so that the floor, at least two walls, part of the ceiling and the whole furniture group are in frame. Outdoors: so that the ground in front, what stands on both sides and the sky are in frame. Believable light, realistic exposure, sharp focus everywhere, no people, no text, no watermark, no fisheye distortion, straight vertical lines."
fi
prompt="Use the built-in image generation tool exactly once to create ONE image. Do not run commands, write files or browse. When the image exists, reply with the single word: done.

$picture"
log="$work/events.jsonl"
printf '%s' "$prompt" | codex exec --json --skip-git-repo-check --ignore-user-config --ignore-rules -s read-only -C "$work" \
  --enable image_generation -c 'web_search="disabled"' -c 'approval_policy="never"' ${room:+-i "$(realpath "$room")"} - > "$log" 2>"$work/stderr.txt" || true
thread=$(grep -o '"thread_id":"[^"]*"' "$log" | head -1 | cut -d'"' -f4)
img=$(ls -t "${CODEX_HOME:-$HOME/.codex}/generated_images/$thread"/*.png 2>/dev/null | head -1 || true)
[ -z "$img" ] && img=$(grep -o 'generated_images/[^"]*\.\(png\|jpg\|webp\)' "$log" | head -1 | sed "s#^#${CODEX_HOME:-$HOME/.codex}/#")
if [ -z "${img:-}" ] || [ ! -f "$img" ]; then echo "no image (thread $thread); see $work" >&2; exit 1; fi
cp "$img" "$out"; echo "$out <- $img"
