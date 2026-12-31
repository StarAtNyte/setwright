# One unattended Claude Code session on a scene. Sourced after settings.sh by author.sh and review_bake.sh, which set run
# (the run folder), fin (its finish folder) and photo.
# SCENE_MODEL (default `opus`, the newest Opus; any name `claude --model` takes), SCENE_EFFORT (low to max, default high),
# SCENE_WISH what the owner wants better, in plain words.
ask() {  # ask <log name> <session id or ''> <prompt>
  local name="$1" session="$2" prompt="$3"
  ( cd "$fin" && claude -p "$prompt" --model "${SCENE_MODEL:-opus}" --effort "${SCENE_EFFORT:-high}" ${session:+--resume "$session"} \
      --permission-mode acceptEdits --allowedTools Bash Read Write Edit --add-dir "$home" "$(dirname "$photo")" --output-format json < /dev/null ) \
    > "$run/$name.json" 2> "$run/$name.err"
  "$PY" -c "import json,sys; r=json.load(open(sys.argv[1])); r=r[-1] if isinstance(r,list) else r; sys.exit(r.get('result','failed') if r.get('is_error') else 0)" "$run/$name.json"
}
passed() { "$PY" -c "import json,sys; sys.exit(not json.load(open(sys.argv[1]))['pass'])" "$1"; }
session_of() { "$PY" -c "import json,sys; r=json.load(open(sys.argv[1])); print((r[-1] if isinstance(r,list) else r)['session_id'])" "$1" 2>/dev/null || true; }
rules="Blender: $BLENDER -b -noaudio. Python with numpy, cv2 and PIL: PYTHONNOUSERSITE=1 $PY
Work only in $fin. Do not touch git or processes you did not start. The GPU may be shared: one Blender at a time, small previews, single commands under two minutes. No downloads.${SCENE_WISH:+
The owner of the scene asks for this, and it comes first: $SCENE_WISH}"
