# RAD-TF 2.0

RAD-TF (Repository-Aware Task Factory) is a local-first Python system for producing realistic, repository-specific software feature-development tasks from one approved public repository.

## Phase 1 scope

Phase 1 establishes repository integrity, pins Click 8.5.1, reproduces the baseline test suite, checks Docker and Harbor readiness, and provides a basic CLI. It does not generate feature tasks.

## Quick start

```bash
python -m pip install -e .
python -m rad_tf.cli doctor
python -m rad_tf.cli inspect-repository
python -m rad_tf.cli verify-integrity
python -m pytest
```

## Phase 2 repository intelligence

```bash
python -m rad_tf.cli analyze-repository
python -m rad_tf.cli search-symbol Context
python -m rad_tf.cli show-repository-map
```

## Phase 3 feature discovery

```bash
python -m rad_tf.cli discover-features
python -m rad_tf.cli generate-task-genomes
python -m rad_tf.cli rank-task-candidates
```

## Reproduce the Click baseline

```bash
cd target_repositories/click
python -m pip install -e .
python -m pip install pytest
python -m pytest -q
```

Pinned target:

- Repository: https://github.com/pallets/click
- Tag: `8.5.1`
- Commit: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`

Machine-readable metadata is in [configs/target_repository.json](configs/target_repository.json). Baseline evidence is in [reports/click_baseline.json](reports/click_baseline.json).

See [docs/setup.md](docs/setup.md), [docs/architecture.md](docs/architecture.md), and [docs/repository-integrity.md](docs/repository-integrity.md).