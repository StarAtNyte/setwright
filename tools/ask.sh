# One unattended session of a coding agent on a scene. Sourced after settings.sh by plan.sh, author.sh and review_bake.sh, which
# set run (the run folder), fin (its finish folder) and photo.
# SCENE_AGENT   claude or codex (default: Claude Code when it is installed, else Codex)
# SCENE_MODEL   any model name the agent takes (default: `opus`, the newest Opus, for Claude Code; Codex's own default)
# SCENE_EFFORT  how hard it thinks (default high); SCENE_WISH  what the owner wants better, in plain words
# Both work without a sandbox: Codex's hides the graphics card from Blender.
agent="${SCENE_AGENT:-$(command -v claude > /dev/null && echo claude || echo codex)}"
ask() {  # ask <log name> <session id or ''> <prompt>; leaves <log name>.json with agent, session_id, is_error and result
  local name="$1" session="$2" prompt="$3" code=0
  if [ "$agent" = codex ]; then
    ( cd "$fin" && printf '%s' "$prompt" | codex exec ${session:+resume "$session"} --json --skip-git-repo-check ${SCENE_MODEL:+-m "$SCENE_MODEL"} \
        --effort "${SCENE_EFFORT:-high}" --web-search disabled --dangerously-bypass-approvals-and-sandbox - ) > "$run/$name.jsonl" 2> "$run/$name.err" || code=$?
    "$PY" - "$run/$name.jsonl" "$run/$name.json" "$code" <<'END'
import json, sys
events = [json.loads(line) for line in open(sys.argv[1]) if line.startswith('{')]
said = [e['item'].get('text', '') for e in events if e.get('type') == 'item.completed' and e['item'].get('type') == 'agent_message']
wrong = [str(e.get('message') or e.get('error')) for e in events if e.get('type') in ('error', 'turn.failed')]
bad = sys.argv[3] != '0'
json.dump({'agent': 'codex', 'session_id': next((e['thread_id'] for e in events if 'thread_id' in e), ''), 'is_error': bad,
           'result': (wrong or said or ['failed'])[-1] if bad else (said or [''])[-1]}, open(sys.argv[2], 'w'))
END
  else
    ( cd "$fin" && claude -p "$prompt" --model "${SCENE_MODEL:-opus}" --effort "${SCENE_EFFORT:-high}" ${session:+--resume "$session"} \
        --permission-mode acceptEdits --allowedTools Bash Read Write Edit --add-dir "$home" "$(dirname "$photo")" --output-format json < /dev/null ) \
      > "$run/$name.json" 2> "$run/$name.err" || true
  fi
  "$PY" -c "import json,sys; r=json.load(open(sys.argv[1])); r=r[-1] if isinstance(r,list) else r; sys.exit(r.get('result','failed') if r.get('is_error') else 0)" "$run/$name.json"
}
passed() { "$PY" -c "import json,sys; sys.exit(not json.load(open(sys.argv[1]))['pass'])" "$1"; }
session_of() {  # the session that wrote <file>, if this agent can go on with it
  "$PY" -c "import json,sys; r=json.load(open(sys.argv[1])); r=r[-1] if isinstance(r,list) else r; print(r['session_id'] if r.get('agent','claude') == sys.argv[2] else '')" "$1" "$agent" 2>/dev/null || true
}
rules="Blender: $BLENDER -b -noaudio. Python with numpy, cv2 and PIL: PYTHONNOUSERSITE=1 $PY
Work only in $fin. Do not touch git or processes you did not start. The GPU may be shared: one Blender at a time, small previews, single commands under two minutes. No downloads.${SCENE_WISH:+
The owner of the scene asks for this, and it comes first: $SCENE_WISH}"
