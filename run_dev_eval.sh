#!/usr/bin/env bash
set -euo pipefail

# Thoth (Powered by MPTM) — Kaggle Google PLE-Bench ($400K) Dev-Set Runner
# 100% Zero-Claude (`google-cloud/gemini-4-neon`), strictly on non-172 Docker networks (198.18.200-209.x).

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PLE_KIT="/mnt/sda1/Thoth/upstream-kits/ple"
HARBOR_BIN="${SCRIPT_DIR}/.harbor-venv/bin"

export PATH="${HARBOR_BIN}:${PATH}"
export HF_HUB_DISABLE_XET=1
if [ -z "${HF_TOKEN:-}" ]; then
  if [ -f /mnt/sda1/kilian/backups/thoth-competitions/.hf_token ]; then
    export HF_TOKEN="$(cat /mnt/sda1/kilian/backups/thoth-competitions/.hf_token)"
  elif [ -f ~/.cache/huggingface/token ]; then
    export HF_TOKEN="$(cat ~/.cache/huggingface/token)"
  fi
fi

TASKS="${TASKS:-data-hall-mep-routing}"
PROXY_PORT="${LOCAL_PROXY_PORT:-14010}"
UPSTREAM_MODEL="${LOCAL_PROXY_UPSTREAM_MODEL:-moonshotai/kimi-k3.1-pro}"

# Ensure non-172 shared networks exist
docker network inspect thoth-bench-net >/dev/null 2>&1 || \
  docker network create --driver bridge --subnet 198.18.200.0/24 --gateway 198.18.200.1 thoth-bench-net
docker network inspect plebench-serve-egress >/dev/null 2>&1 || \
  docker network create --subnet 198.18.201.0/24 --label plebench.serve=shared plebench-serve-egress

# Prefer real gcp/google/gemini-4-neon via NVIDIA Inference API whenever NVIDIA_OPENAI_API_KEY is available
PROXY_PID=""
if [ -z "${MODEL_PROXY_URL:-}" ]; then
  export MODEL_PROXY_KEY="$(openssl rand -hex 24)"
  export MODEL_PROXY_URL="http://127.0.0.1:${PROXY_PORT}"
  export LOCAL_PROXY_PORT="${PROXY_PORT}"
  export JUDGE_MODEL="${JUDGE_MODEL:-gemini-4-neon}"
  export JUDGE_BASE_URL="${JUDGE_BASE_URL:-http://127.0.0.1:${PROXY_PORT}/v1}"
  export JUDGE_API_KEY="${JUDGE_API_KEY:-${MODEL_PROXY_KEY}}"
  if [ -n "${NVIDIA_OPENAI_API_KEY:-}" ] && [ "${THOTH_PLE_FORCE_OPENROUTER:-0}" != "1" ]; then
    PROXY_SCRIPT="/mnt/sda1/Thoth/upstream-kits/local_nvidia_ple_proxy.py"
    PROXY_LOG="/mnt/sda1/kilian/backups/thoth-competitions/ple-nv-proxy-${PROXY_PORT}.log"
  else
    export LOCAL_PROXY_UPSTREAM_MODEL="${UPSTREAM_MODEL}"
    PROXY_SCRIPT="/mnt/sda1/Thoth/upstream-kits/local_openrouter_proxy.py"
    PROXY_LOG="/mnt/sda1/kilian/backups/thoth-competitions/ple-dev-proxy-${PROXY_PORT}.log"
  fi
  "${PLE_KIT}/.venv/bin/python" "${PROXY_SCRIPT}" >"${PROXY_LOG}" 2>&1 &
  PROXY_PID=$!
  trap '[ -n "${PROXY_PID}" ] && kill "${PROXY_PID}" 2>/dev/null || true' EXIT
  sleep 1
  curl -sf "http://127.0.0.1:${PROXY_PORT}/health" >/dev/null
fi

if [ "${1:-}" = "check" ]; then
  uv --directory "${PLE_KIT}" run python -m kit check "${SCRIPT_DIR}"
else
  IFS=',' read -r -a TASK_ARR <<< "${TASKS}"
  "${PLE_KIT}/.venv/bin/python" "${SCRIPT_DIR}/fetch_ple_tasks.py" "${TASK_ARR[@]}"
  uv --directory "${PLE_KIT}" run python eval/run.py "${SCRIPT_DIR}" \
    --tasks "${TASKS}" \
    --tasks-dir /home/dell/.cache/plebench/tasks/9ca4de831267dd81750f958c6c6c58df6407104b/tasks \
    "$@"
fi
