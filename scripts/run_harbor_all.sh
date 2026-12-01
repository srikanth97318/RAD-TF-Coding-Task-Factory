#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

CONFIRM_EXISTING=0
if [[ "${1:-}" == "--confirm-existing" ]]; then
  CONFIRM_EXISTING=1
fi

echo "== Preflight: Docker ==" 
docker info >/dev/null
echo "Docker daemon is available."

echo "== Preflight: Harbor ==" 
command -v harbor >/dev/null
harbor --version

mkdir -p "$ROOT/logs"

for n in 001 002 003 004 005; do
  for agent in nop oracle; do
    output="$ROOT/results/task_${n}/${agent}"
    if [[ -d "$output" && "$CONFIRM_EXISTING" -ne 1 ]]; then
      echo "Refusing to rerun existing result directory: $output"
      echo "Review it or rerun with: scripts/run_harbor_all.sh --confirm-existing"
      exit 2
    fi
  done
done

run_trial() {
  local n="$1"
  local agent="$2"
  local output="$ROOT/results/task_${n}/${agent}"
  local log="$ROOT/logs/harbor_task_${n}_${agent}.log"

  echo "== Running Harbor task_${n} agent=${agent} ==" 
  set -o pipefail
  if ! harbor run \
    -p "generated_tasks/task_${n}" \
    -a "$agent" \
    -k 1 \
    -o "results/task_${n}/${agent}" \
    --no-delete -y 2>&1 | tee "$log"; then
    echo "FAILED: task_${n} ${agent}. See $log"
    return 1
  fi
  echo "Completed task_${n} ${agent}. Log: $log"
}

for n in 001 002 003 004 005; do
  run_trial "$n" nop
done

for n in 001 002 003 004 005; do
  run_trial "$n" oracle
done

echo "== Parsing Harbor results and generating final reports ==" 
python -m rad_tf.cli validate-tasks
python -m rad_tf.cli generate-final-report
