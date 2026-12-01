# RAD-TF 2.0 Run Commands

All commands below are intended to be run from `/workspaces/RAD-TF-Coding-Task-Factory`.

## Prerequisites

- Python 3.10 or newer
- pip
- Git
- Docker CLI and a running Docker daemon
- Harbor 0.25.x
- Network access for first-time package and image setup

The pinned target is Click 8.5.1 at:

`cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`

## First-time setup

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
bash scripts/setup.sh
```

Equivalent manual setup:

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
python -m pip install -e ".[dev]"
python -m pip install "harbor==0.25.*"
```

## Quick start

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
bash scripts/setup.sh
bash scripts/run_pipeline.sh
bash scripts/run_tests.sh
```

`run_pipeline.sh` does not rerun Harbor. `run_harbor_all.sh` is required for Docker/Harbor validation.

## Runtime checks

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
python --version
python -m pip --version
docker --version
docker info
docker info >/dev/null && echo "Docker daemon is running"
harbor --version
python -m rad_tf.cli doctor
```

## RAD-TF CLI help

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
python -m rad_tf.cli --help

for command in \
  doctor inspect-repository verify-integrity analyze-repository \
  search-symbol show-repository-map discover-features generate-task-genomes \
  rank-task-candidates validate-tasks run-mutation-lab generate-final-report
do
  python -m rad_tf.cli "$command" --help
done
```

Rad-TF console entry point:

```bash
rad-tf --help
```

## Individual pipeline stages

### Repository integrity

```bash
python -m rad_tf.cli inspect-repository
python -m rad_tf.cli verify-integrity
```

### Repository analysis

```bash
python -m rad_tf.cli analyze-repository
python -m rad_tf.cli show-repository-map
python -m rad_tf.cli search-symbol Context
```

### Feature discovery

```bash
python -m rad_tf.cli discover-features
python -m rad_tf.cli generate-task-genomes
python -m rad_tf.cli rank-task-candidates
```

### Task packages

Task packages can be generated from a selected candidate and validated with the existing package logic:

```bash
rad-tf generate-task-packages \
  --candidate CLICK-P3-006 \
  --count 1 \
  --output-dir generated_tasks \
  --seed 6
```

Preview selection without writing files:

```bash
rad-tf generate-task-packages \
  --candidate CLICK-P3-006 \
  --count 1 \
  --output-dir generated_tasks \
  --seed 6 \
  --dry-run
```

Validate generated and existing packages:

```bash
python - <<'PY'
from rad_tf.task_generation.engine import validate_all_packages
print(validate_all_packages("generated_tasks"))
PY
```

Do not claim package regeneration if this command is not run with a generator.

### Mutation laboratory

```bash
python -m rad_tf.cli run-mutation-lab
```

### Harbor result parsing

```bash
python -m rad_tf.cli validate-tasks
```

### Final reports

```bash
python -m rad_tf.cli generate-final-report
```

## Testing

Full suite:

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
python -m pytest
```

Run through the test wrapper:

```bash
bash scripts/run_tests.sh
```

Focused tests:

```bash
python -m pytest tests/test_phase5_validation.py
python -m pytest tests/test_task_generation.py
python -m pytest tests/test_feature_discovery.py
python -m pytest tests/test_integrity.py
python -m pytest tests/test_intelligence.py
```

## Harbor validation

Existing results are preserved. The all-task wrapper refuses to rerun if any result directory exists unless explicitly confirmed:

```bash
bash scripts/run_harbor_all.sh
```

To explicitly rerun existing result roots:

```bash
bash scripts/run_harbor_all.sh --confirm-existing
```

Individual no-op and oracle commands:

```bash
for n in 001 002 003 004 005; do
  harbor run -p "generated_tasks/task_$n" -a nop -k 1 \
    -o "results/task_$n/nop" --no-delete -y
done

for n in 001 002 003 004 005; do
  harbor run -p "generated_tasks/task_$n" -a oracle -k 1 \
    -o "results/task_$n/oracle" --no-delete -y
done
```

Harbor lint is informational; the actual shared-verifier mode is intentional for oracle patch visibility:

```bash
harbor lint generated_tasks/task_001 generated_tasks/task_002 generated_tasks/task_003 generated_tasks/task_004 generated_tasks/task_005
```

## Reports and task package inspection

```bash
find generated_tasks -maxdepth 3 -type f | sort
find reports -maxdepth 1 -type f | sort
find results -maxdepth 4 -type f | sort

python -m json.tool reports/harbor_validation_report.json
python -m json.tool reports/mutation_report.json
python -m json.tool reports/agent_failure_report.json
python -m json.tool reports/reproducibility_report.json
cat reports/final_summary.md
```

View task instructions:

```bash
for n in 001 002 003 004 005; do
  sed -n '1,220p' "generated_tasks/task_$n/instruction.md"
done
```

## Troubleshooting

Docker daemon unavailable:

```bash
docker info
docker --version
```

Harbor missing:

```bash
python -m pip install "harbor==0.25.*"
harbor --version
```

RAD-TF module missing:

```bash
python -m pip install -e ".[dev]"
python -m rad_tf.cli --help
```

Click worktree dirty or wrong commit:

```bash
cd target_repositories/click
git rev-parse HEAD
git --no-pager status --porcelain=v1
cd ../..
python -m rad_tf.cli verify-integrity
```

Do not reset or discard Click modifications. Integrity commands are read-only.

Inspect Harbor trial exceptions:

```bash
find results -name 'result.json' -print
grep -R \"exception_info\" -n results/*/*/*/*/result.json 2>/dev/null
```

## Safe cleanup

Mutation worktrees are created through temporary directories and removed by the mutation laboratory. No evidence, task packages, report, or result directories are removed by the scripts.

The only explicitly named temporary project artifact can be removed after checking it is no longer needed:

```bash
rm -rf /tmp/rad_tf_phase4
```

Do not remove `generated_tasks/`, `reports/`, `results/`, or `target_repositories/click/`.

## Expected output locations

- Repository reports: `reports/`
- Harbor results: `results/task_NNN/nop/` and `results/task_NNN/oracle/`
- Harbor console logs: `logs/` when created by `scripts/run_harbor_all.sh`
- Generated task packages: `generated_tasks/task_NNN/`
