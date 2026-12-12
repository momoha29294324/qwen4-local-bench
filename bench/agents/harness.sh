#!/bin/bash
# Usage : harness.sh HARNESS WORK HHOME PROMPT EFFORT
# Lance un harness dans WORK, avec un HOME isolé (HHOME), branché sur le proxy du banc (port 8003).
set -u
H="$1"; WORK="$2"; HH="$3"; P="$4"; EFFORT="$5"
B="$(cd "$(dirname "$0")" && pwd)"
URL="http://127.0.0.1:8003"
SBX=(/usr/bin/sandbox-exec -f "$B/sandbox.sb" -D "WORK=$WORK" -D "HHOME=$HH")
COMMON=(HOME="$HH" TMPDIR="$HH/tmp" NO_COLOR=1 CI=1 GIT_CEILING_DIRECTORIES="$(dirname "$WORK")")
mkdir -p "$HH/tmp"
case "$H" in
  pi|pi18|pi18cm|pi18on|pi18pc)
    ext="$HH/.pi/agent/extensions"
    mkdir -p "$ext" || exit 98
    cp "$B/../../pi/extensions/delai-bash.ts" "$ext/" || exit 98
    if [[ -f "$WORK/cmark.py" && -f "$WORK/run_spec.py" ]]; then
      cp "$B/../../pi/extensions/ram-bash.ts" "$ext/" || exit 98
    fi ;;
esac
cd "$WORK" || exit 90
case "$H" in
  claude)
    exec env "${COMMON[@]}" ANTHROPIC_BASE_URL="$URL" ANTHROPIC_API_KEY=local \
      ANTHROPIC_MODEL=qwen4 ANTHROPIC_DEFAULT_OPUS_MODEL=qwen4 ANTHROPIC_DEFAULT_SONNET_MODEL=qwen4 \
      ANTHROPIC_DEFAULT_HAIKU_MODEL=qwen4 CLAUDE_CODE_SUBAGENT_MODEL=qwen4 \
      CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC=1 DISABLE_AUTOUPDATER=1 DISABLE_TELEMETRY=1 \
      API_TIMEOUT_MS=3600000 CLAUDE_CODE_MAX_OUTPUT_TOKENS=65536 CLAUDE_CODE_MAX_CONTEXT_TOKENS=131072 \
      "${SBX[@]}" /Users/you/.local/bin/claude -p "$P" --model qwen4 --strict-mcp-config \
      --dangerously-skip-permissions --output-format stream-json --verbose ;;
  qwen)
    exec env "${COMMON[@]}" OPENAI_BASE_URL="$URL/v1" OPENAI_API_KEY=local OPENAI_MODEL=qwen4 \
      "${SBX[@]}" /Users/you/.local/bin/qwen --auth-type openai --openai-base-url "$URL/v1" \
      --openai-api-key local -m qwen4 --yolo -o stream-json "$P" ;;
  opencode)
    exec env "${COMMON[@]}" OPENCODE_DISABLE_AUTOUPDATE=1 OPENCODE_DISABLE_MODELS_FETCH=1 \
      OPENCODE_DISABLE_CLAUDE_CODE=1 OPENCODE_DISABLE_FREE_MODELS=1 \
      "${SBX[@]}" /opt/homebrew/bin/opencode run --standalone --auto -m "qwen4/128k" --format json "$P" ;;
  pi)
    exec env "${COMMON[@]}" PI_OFFLINE=1 PI_SKIP_VERSION_CHECK=1 PI_TELEMETRY=0 \
      "${SBX[@]}" /Users/you/.local/bin/pi -p --model local/qwen4 --mode json \
      --session-dir "$HH/pi-sessions" "$P" ;;
  pi18|pi18cm|pi18on|pi18pc)
    # Pi 1.8.0 installé à part (~/.local/pi18) ; pi18cm = même chose + codemode « only » (réglé dans le modèle de HOME)
    exec env "${COMMON[@]}" PI_OFFLINE=1 PI_SKIP_VERSION_CHECK=1 \
      "${SBX[@]}" /Users/you/.local/pi18/node_modules/.bin/pi -p --model local/qwen4 --mode json \
      --session-dir "$HH/pi-sessions" "$P" ;;
  hermes)
    exec env "${COMMON[@]}" HERMES_HOME="$HH/.hermes" UV_CACHE_DIR=/private/tmp/bench-harness-uv-cache \
      "${SBX[@]}" /Users/you/.hermes/hermes-agent/.hermes/bin/hermes chat -q "$P" --oneshot \
      --provider custom --base-url "$URL/v1" --api-key local -m qwen4 --reasoning "$EFFORT" \
      --yolo --ignore-rules --format stream-json --max-turns 300 ;;
  codex)
    exec env "${COMMON[@]}" CODEX_HOME="$HH/.codex" \
      "${SBX[@]}" /Users/you/.local/bin/codex exec --skip-git-repo-check \
      --dangerously-bypass-approvals-and-sandbox --json \
      -c model_reasoning_effort="\"$EFFORT\"" "$P" < /dev/null ;;
  *) echo "harness inconnu : $H"; exit 91 ;;
esac
