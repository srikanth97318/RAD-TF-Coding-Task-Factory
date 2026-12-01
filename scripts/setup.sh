#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "== RAD-TF setup: project directory =="
echo "$ROOT"

echo "== Installing RAD-TF dependencies =="
python -m pip install -e ".[dev]"

echo "== Installing Harbor 0.25.x =="
python -m pip install "harbor==0.25.*"

echo "== Runtime versions =="
python --version
python -m pip --version
docker --version
docker info >/dev/null
harbor --version

echo "== Setup complete =="
