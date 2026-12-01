#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "== Running RAD-TF pytest suite ==" 
python -m pytest

echo "== Validating generated task packages ==" 
python - <<'PY'
from rad_tf.task_generation.engine import validate_all_packages

report = validate_all_packages("generated_tasks")
print(report)
if not report["passed"]:
    raise SystemExit(1)
PY
