# Setup

## RAD-TF environment

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
python -m pip install -e ".[dev]"
python -m rad_tf.cli doctor
python -m rad_tf.cli inspect-repository
python -m rad_tf.cli verify-integrity
python -m pytest
```

## Target repository baseline

Click 8.5.1 is checked out in `target_repositories/click` at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`.

```bash
cd target_repositories/click
python -m pip install -e .
python -m pip install pytest
python -m pytest -q
```

The Click `pyproject.toml` adds `-m 'not stress'`, so the normal baseline run deselects stress tests. A collect-only run is used to count all collected tests.

## Harbor

```bash
python -m pip install "harbor==0.25.*"
harbor --version
```

Docker must be both installed and running. `python -m rad_tf.cli doctor` reports Docker daemon availability accurately.

## Reproduce full validation

```bash
python -m rad_tf.cli validate-tasks
python -m rad_tf.cli run-mutation-lab
python -m rad_tf.cli generate-final-report
python -m pytest
```

Harbor trial results are preserved under `results/task_NNN/nop` and `results/task_NNN/oracle`. Do not synthesize or delete them.
