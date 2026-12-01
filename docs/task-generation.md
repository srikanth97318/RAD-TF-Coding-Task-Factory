# Task Generation

Phase 4 creates five independent Harbor 0.25.x competition-task packages for Click 8.5.1 at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.

## Package layout

Each `generated_tasks/task_NNN/` directory contains:

- `instruction.md`: the only task-specific agent-visible specification;
- `task.toml`: Harbor 0.25.x configuration with target metadata;
- `environment/Dockerfile`: isolated pinned Python and Click environment;
- `solution/reference.patch`: reference implementation patch;
- `solution/solve.sh`: applies the reference patch;
- `tests/test_feature.py`: independent feature tests;
- `tests/test_regression.py`: existing-behavior regression tests;
- `tests/test.sh`: verifier runner;
- `fail_to_pass.json` and `pass_to_pass.json`: pytest node manifest.

## Validation model

For every task, an isolated clean worktree at the pinned commit verifies:

1. Feature tests fail on the base.
2. Regression tests pass on the base.
3. The reference patch applies.
4. Feature tests pass after the patch.
5. Regression tests pass after the patch.
6. The original target repository remains unchanged.

No test imports or reads the solution directory or reference patch.

## Harbor format

Task configuration uses Harbor 0.25.x `schema_version = "1.4"`, `[task]`, `[metadata]`, `[verifier]`, `[agent]`, and `[environment]` sections. The verifier and agent use `network_mode = "no-network"` for local deterministic execution.

The Dockerfile clones Click and checks out the exact full commit. It installs pytest and installs Click in editable mode. It does not copy a reference solution into the agent-visible environment.

## Reproduce package validation

```bash
python -m pytest
python - <<'PY'
from rad_tf.task_generation.engine import validate_all_packages
print(validate_all_packages("generated_tasks"))
PY
```

## Generate a package

```bash
rad-tf generate-task-packages \
  --candidate CLICK-P3-006 \
  --count 1 \
  --output-dir generated_tasks \
  --seed 6
```

The generator verifies the candidate's feature tests fail on the pinned base, regression tests pass on the base, and both pass after the generated reference implementation is applied in a detached worktree.

## Harbor execution

```bash
for n in 001 002 003 004 005; do
  harbor run -p "generated_tasks/task_$n" -a nop -k 1 -o "results/task_$n/nop" --no-delete -y
  harbor run -p "generated_tasks/task_$n" -a oracle -k 1 -o "results/task_$n/oracle" --no-delete -y
done
python -m rad_tf.cli validate-tasks
python -m rad_tf.cli run-mutation-lab
python -m rad_tf.cli generate-final-report
```
