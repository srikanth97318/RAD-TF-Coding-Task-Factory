#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "[1/8] Verifying Docker and Harbor"
docker info >/dev/null
command -v harbor >/dev/null

echo "[2/8] Checking repository integrity"
python -m rad_tf.cli verify-integrity

echo "[3/8] Analyzing Click repository"
python -m rad_tf.cli analyze-repository

echo "[4/8] Discovering feature opportunities"
python -m rad_tf.cli discover-features

echo "[5/8] Generating and validating task genomes"
python -m rad_tf.cli generate-task-genomes

echo "[6/8] Ranking task candidates"
python -m rad_tf.cli rank-task-candidates

echo "[7/8] Running mutation laboratory"
python -m rad_tf.cli run-mutation-lab

echo "[8/8] Generating final reports"
python -m rad_tf.cli generate-final-report

echo "Pipeline complete. Reports: $ROOT/reports"
