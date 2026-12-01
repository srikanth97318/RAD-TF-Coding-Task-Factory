#!/usr/bin/env sh
set -eu
cd /app/click
feature_rc=0
python -m pytest -q /tests/test_feature.py || feature_rc=$?
regression_rc=0
python -m pytest -q /tests/test_regression.py || regression_rc=$?
if [ "$feature_rc" -eq 0 ] && [ "$regression_rc" -eq 0 ]; then
  mkdir -p /logs/verifier
  printf '1.0\n' > /logs/verifier/reward.txt
  exit 0
fi
mkdir -p /logs/verifier
if [ "$feature_rc" -ne 0 ] && [ "$regression_rc" -eq 0 ]; then
  printf '0.0\n' > /logs/verifier/reward.txt
else
  printf '0.0\n' > /logs/verifier/reward.txt
fi
exit 1
