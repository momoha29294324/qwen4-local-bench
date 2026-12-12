#!/bin/bash
# Source this file in a subshell before invoking the local Splash profile.
# No downloads, model loading or deletion.
swift_profile() {
  local root="${LLM_MODELS_DIR:-$HOME/llm-models}" variant name
  case "${1:-standard}" in
    standard) variant=Swift-Qwen4-35B-A3B; name=local/swift-qwen4-splash-gsq-iq3xxs ;;
    heretic) variant=Swift-Qwen4-35B-A3B-Uncensored-Heretic; name=local/swift-qwen4-splash-abli-heretic-gsq ;;
    *) echo "Choose standard or heretic" >&2; return 2 ;;
  esac
  local dir="$root/$variant-GGUF/GSQ-RCO-IQ3_XXS"
  local prefix="$dir/$variant-GSQ-RCO-IQ3_XXS"
  local shard
  for shard in "$prefix"-0000{1,2}-of-00002.gguf; do
    if [[ ! -s "$shard" ]]; then echo "Missing $shard" >&2; return 1; fi
  done
  export QWEN4_MODEL_DIR="$dir" QWEN4_MODEL_NAME="$name"
  export QWEN4_ENGINE=splash QWEN4_VISION=0 QWEN4_CTX=262144 QWEN4_KV=nvfp4 QWEN4_TEMP=1.0
  export QWEN4_DRAFT="$root/splash-1.8.0/draft-inco"
}
