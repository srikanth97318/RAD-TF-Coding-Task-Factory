# RAD-TF 2.0

Repository-Aware Task Factory (RAD-TF) is a local-first Python system for producing and validating repository-specific software feature-development tasks.

The project analyzes one approved public repository, discovers feature opportunities, builds structured task genomes, generates independent test oracles and reference patches, and packages results for Harbor 0.25.x. It does not require an LLM or paid API to discover repository symbols or build the task specifications.

> **Current target:** Pallets Click
>
> **Repository:** https://github.com/pallets/click
>
> **Release/tag:** `8.5.1`
>
> **Pinned base commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`

## Table of Contents

- [Current Status](#current-status)
- [Problem Statement](#problem-statement)
- [Implemented Architecture](#implemented-architecture)
- [Key Innovations](#key-innovations)
- [Technology Stack](#technology-stack)
- [Repository Setup](#repository-setup)
- [Quick Start](#quick-start)
- [CLI Commands](#cli-commands)
- [Task Generation Workflow](#task-generation-workflow)
- [Generated Click Tasks](#generated-click-tasks)
- [Harbor Validation](#harbor-validation)
- [Counterfactual Testing and Agent Intelligence](#counterfactual-testing-and-agent-intelligence)
- [Reproducibility](#reproducibility)
- [Project Structure](#project-structure)
- [Reviewer Demonstration](#reviewer-demonstration)
- [Known Limitations and Future Work](#known-limitations-and-future-work)
- [Documentation and Research Foundations](#documentation-and-research-foundations)

## Current Status

The project currently contains:

| Area | Status |
|---|---|
| Repository integrity and pinned Click checkout | Implemented and tested |
| AST repository analysis and symbol index | Implemented |
| NetworkX dependency and relationship graph | Implemented |
| Repository feature discovery and Task Genomes | Implemented |
| Similarity, diversity, and candidate scoring | Implemented |
| End-to-end Harbor task package generator | Implemented |
| Six independent generated task packages | Present |
| Independent pytest feature and regression oracles | Implemented |
| Reference patches in isolated worktrees | Implemented |
| Harbor no-op/oracle result parsing | Implemented |
| Task 001–006 actual Harbor evidence | Recorded |
| Mutation laboratory | Implemented |
| AI agent failure categorization framework | Implemented; no non-oracle AI agent run |
| Final pytest suite | **40 passed** |

Task 006 has verified Harbor base/oracle behavior, but remains a **medium-confidence novelty case requiring human review** for API shape and practical value. It should not be marked fully competition-ready until that review is resolved.

## Problem Statement

Most repository task benchmarks are difficult to reproduce because feature specifications, tests, patches, and environments are not tied together by a machine-verifiable provenance chain. RAD-TF addresses this by preserving a separately cloned target repository, pinning an exact commit, grounding feature candidates in repository evidence, and validating independently generated packages in clean worktrees and Docker environments.

The implemented pipeline produces:

1. A reproducible repository analysis.
2. Repository-grounded feature candidates.
3. Structured Task Genomes.
4. Independent feature and regression tests.
5. Isolated reference patches.
6. Harbor 0.25.x task packages.
7. Mutation and Harbor evidence reports.

## Implemented Architecture

### Repository Integrity

- [rad_tf/integrity/repository.py](rad_tf/integrity/repository.py) verifies the Git worktree, exact commit, hash format, tracked/untracked modifications, dirty state, Python/dependency versions, and Docker availability.
- It never runs `git reset`, `git clean`, or other destructive operations.

### Repository Intelligence

- [rad_tf/intelligence/analyzer.py](rad_tf/intelligence/analyzer.py) uses Python AST parsing for modules, classes, functions, methods, signatures, decorators, imports, exceptions, calls, public/private status, and source snippets.
- [rad_tf/intelligence/engine.py](rad_tf/intelligence/engine.py) builds repository maps and reports.
- [rad_tf/intelligence/search.py](rad_tf/intelligence/search.py) provides symbol, module, class, function, test, caller, dependency, and snippet searches.

### Feature Discovery and Task Genome

- [rad_tf/discovery/engine.py](rad_tf/discovery/engine.py) discovers repository-grounded candidate features, records novelty evidence, validates genome fields, scores candidates, rejects duplication, and compares diversity.
- The current discovery model uses deterministic Jaccard and token-overlap similarity features. Embeddings are not required.

### Task Package Generation

- [rad_tf/task_generation/generator.py](rad_tf/task_generation/generator.py) converts a selected candidate into a complete package.
- [rad_tf/task_generation/engine.py](rad_tf/task_generation/engine.py) validates package structure, manifests, metadata, and test independence.
- Generation uses an isolated detached worktree and does not modify the original Click checkout.
- Generated package validation requires:
  - Feature tests that fail on the pinned base.
  - Regression tests that pass on the pinned base.
  - Feature tests that pass after the reference implementation.
  - Regression tests that pass after the reference implementation.
  - Valid Harbor task metadata and package structure.

### Counterfactual and Evidence Validation

- [rad_tf/validation/engine.py](rad_tf/validation/engine.py) parses actual Harbor result JSON and reward files, runs deterministic mutation variants, records provenance, and constructs the agent-failure report.
- The mutation experiment is separate from correctness proof.
- The agent-failure framework categorizes possible failures but does not fabricate agent performance data.

## Key Innovations

### Task Genome & Evolution Engine

The Task Genome stores the problem statement, expected behavior, acceptance criteria, affected modules and symbols, dependencies, input/output patterns, state transitions, business rules, edge cases, test characteristics, patch scope, novelty evidence, risk, and candidate score.

In the implemented project, “Evolution” means deterministic candidate ranking and diversity/duplicate selection across the candidate set. It is not a genetic or generational genome-evolution loop.

Candidate scoring combines:

- Novelty evidence
- Implementation feasibility
- Testability
- Repository relevance
- Behavioral distinctiveness
- Scope clarity
- Regression risk

### Counterfactual Test Laboratory

The implemented laboratory applies controlled source mutations to isolated worktrees and runs focused feature tests. It reports generated, valid, equivalent, detected, and surviving mutants.

This is a test-sensitivity measurement, not a proof that the implementation or test suite is correct.

### AI Agent Failure Intelligence

The framework supports an extensible failure taxonomy:

- Repository misunderstanding
- Requirement omission
- Implementation logic
- Regression
- Edge-case failure
- Test manipulation
- Environment/setup failure

No non-oracle AI agent was executed, so agent performance is explicitly marked unavailable.

## Technology Stack

| Technology | Use |
|---|---|
| Python 3.10+ project support | Implementation and CLI |
| Python 3.14.2 verified environment | Current execution environment |
| Python AST | Primary repository symbol parser |
| NetworkX 3.7 | Module and relationship graph |
| pytest 9.2.0 | Unit, feature, and regression testing |
| JSON reports | Phase 2 and later structured evidence |
| Docker 29.9.2 | Harbor execution environment |
| Harbor 0.25.0 | Competition package validation |
| Git worktrees | Clean base and reference validation |
| TOML | Harbor task metadata |
| Shell scripts | Setup, pipeline, testing, and Harbor execution |

No LLM or paid API is required for repository analysis or task generation.

## Repository Setup

First-time setup:

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
python -m pip install -e ".[dev]"
python -m pip install "harbor==0.25.*"
```

The repository includes setup automation:

```bash
bash scripts/setup.sh
```

Verify the runtime:

```bash
python --version
python -m pip --version
docker --version
docker info
harbor --version
python -m rad_tf.cli doctor
```

## Quick Start

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
bash scripts/run_pipeline.sh
bash scripts/run_tests.sh
```

`run_pipeline.sh` runs local repository discovery, task discovery, ranking, mutation, and report generation. It does not rerun expensive Harbor trials.

## CLI Commands

```bash
python -m rad_tf.cli --help
```

| Command | Implemented purpose |
|---|---|
| `doctor` | Report Python, Docker, Harbor, and project readiness |
| `inspect-repository` | Inspect the configured target repository |
| `verify-integrity` | Verify pinned commit and working-tree integrity |
| `analyze-repository` | Generate AST, symbol, dependency, test, and repository reports |
| `search-symbol <name>` | Search the persisted symbol index |
| `show-repository-map` | Print the generated repository map |
| `discover-features` | Discover repository-grounded feature opportunities |
| `generate-task-genomes` | Generate and validate Task Genomes |
| `rank-task-candidates` | Rank candidates using the transparent score |
| `generate-task-packages` | Generate complete Harbor packages from candidates |
| `validate-tasks` | Parse actual Harbor reward and exception evidence |
| `run-mutation-lab` | Run deterministic source mutations |
| `generate-final-report` | Generate final evidence and provenance reports |

The `rad-tf` console entry point provides the same parser:

```bash
rad-tf --help
```

## Task Generation Workflow

Dry-run a candidate:

```bash
rad-tf generate-task-packages \
  --candidate CLICK-P3-006 \
  --count 1 \
  --output-dir generated_tasks \
  --seed 6 \
  --dry-run
```

Generate and validate a package:

```bash
rad-tf generate-task-packages \
  --candidate CLICK-P3-006 \
  --count 1 \
  --output-dir generated_tasks \
  --seed 6
```

Supported generator options:

| Option | Meaning |
|---|---|
| `--candidate` | Exact candidate ID or unique text match |
| `--count` | Number of candidates to select |
| `--output-dir` | Destination directory |
| `--seed` | Deterministic selection seed |
| `--dry-run` | Print the generation plan without writing files |

The generator does not copy existing packages as templates. It verifies the base and reference behavior in temporary detached worktrees and refuses to overwrite an existing package directory.

## Generated Click Tasks

| Package | Feature summary | Status |
|---|---|---|
| [task_001](generated_tasks/task_001/) | Ordered stdout/stderr output events in `CliRunner` results | Harbor no-op/oracle evidence present |
| [task_002](generated_tasks/task_002/) | Read-only parameter-resolution trace in `Context` | Harbor no-op/oracle evidence present |
| [task_003](generated_tasks/task_003/) | Deterministic priority metadata and stable sorting for completion items | Harbor no-op/oracle evidence present |
| [task_004](generated_tasks/task_004/) | Finite retry policy for prompt validation | Harbor no-op/oracle evidence present |
| [task_005](generated_tasks/task_005/) | Read-only progress snapshot state | Harbor no-op/oracle evidence present |
| [task_006](generated_tasks/task_006/) | Opt-in deep metadata snapshot for `Context.to_info_dict(include_meta=True)` | Harbor no-op/oracle verified; novelty human review remains open |

Each package contains:

- `instruction.md`
- `task.toml`
- `environment/Dockerfile`
- `solution/reference.patch`
- `solution/solve.sh`
- `tests/test_feature.py`
- `tests/test_regression.py`
- `tests/test.sh`
- `tests/fail_to_pass.json`
- `tests/pass_to_pass.json`

## Harbor Validation

The actual Harbor 0.25.0 parser reports validated no-op and oracle results for task 001–006.

| Package | No-op reward | Oracle reward | Evidence status |
|---|---:|---:|---|
| task 001 | 0.0 | 1.0 | Verified |
| task 002 | 0.0 | 1.0 | Verified |
| task 003 | 0.0 | 1.0 | Verified |
| task 004 | 0.0 | 1.0 | Verified |
| task 005 | 0.0 | 1.0 | Verified |
| task 006 | 0.0 | 1.0 | Verified |

Task 006 evidence:

- No-op: [results/task_006/nop/2026-12-01__04-45-02](/workspaces/RAD-TF-Coding-Task-Factory/results/task_006/nop/2026-12-01__04-45-02)
- Oracle: [results/task_006/oracle/2026-12-01__04-45-39](/workspaces/RAD-TF-Coding-Task-Factory/results/task_006/oracle/2026-12-01__04-45-39)
- Task report: [reports/task_006_test_report.json](reports/task_006_test_report.json)

Run all trials:

```bash
for n in 001 002 003 004 005 006; do
  harbor run -p "generated_tasks/task_$n" -a nop -k 1 \
    -o "results/task_$n/nop" --no-delete -y

  harbor run -p "generated_tasks/task_$n" -a oracle -k 1 \
    -o "results/task_$n/oracle" --no-delete -y
done
```

The Harbor wrapper refuses to overwrite existing evidence unless `--confirm-existing` is explicitly supplied:

```bash
bash scripts/run_harbor_all.sh
bash scripts/run_harbor_all.sh --confirm-existing
```

Harbor lint currently reports an exit code of `1` for task 006 due to the shared-verifier configuration warning:

```text
generated_tasks/task_006/task.toml [shared-verifier]
Verifier shares the agent sandbox; set verifier.environment_mode = "separate"
```

The shared-verifier mode is intentional for the oracle workflow because the applied reference patch must remain visible to the verifier tests. Harbor lint therefore is a configuration warning, not a test or reward defect.

## Counterfactual Testing and Agent Intelligence

The mutation report records 10 generated mutants, 10 valid mutants, 10 detected mutants, 0 surviving mutants, and a 1.0 detection rate.

Limitations:

- The 10 mutants are a deliberately small deterministic experiment.
- Mutation detection is not proof of functional correctness.
- Equivalent-mutant classification is limited to the implemented mutant set.
- No non-oracle AI agent was executed.
- Agent-failure categories are implemented, but no agent performance data has been fabricated.

## Reproducibility

Verified task 006 reproducibility:

```bash
rad-tf generate-task-packages \
  --candidate CLICK-P3-006 \
  --count 1 \
  --output-dir /tmp/rad_tf_task006_repro \
  --seed 6
```

The fresh same-candidate/same-seed package matched the existing task 006 package byte-for-byte after patch index metadata was aligned.

Provenance is recorded in [reports/reproducibility_report.json](reports/reproducibility_report.json), including instruction, test, manifest, patch, base commit, versions, and execution commands.

## Project Structure

```text
rad_tf/
  cli.py
  config/
  integrity/
  intelligence/
  discovery/
  task_generation/
  validation/
  common/
configs/
target_repositories/click/
generated_tasks/task_001/
generated_tasks/task_002/
generated_tasks/task_003/
generated_tasks/task_004/
generated_tasks/task_005/
generated_tasks/task_006/
results/task_001/ through results/task_006/
reports/
scripts/
tests/
docs/
```

## Reviewer Demonstration

Recommended local demonstration:

```bash
cd /workspaces/RAD-TF-Coding-Task-Factory
python -m pytest
python -m rad_tf.cli verify-integrity
python -m rad_tf.cli analyze-repository
python -m rad_tf.cli discover-features
python -m rad_tf.cli generate-task-genomes
python -m rad_tf.cli rank-task-candidates
python -m rad_tf.cli validate-tasks
python -m rad_tf.cli run-mutation-lab
python -m rad_tf.cli generate-final-report
```

Inspect the main evidence:

```bash
python -m json.tool reports/harbor_validation_report.json
python -m json.tool reports/mutation_report.json
python -m json.tool reports/reproducibility_report.json
python -m json.tool reports/task_006_test_report.json
cat reports/final_summary.md
```

## Known Limitations and Future Work

- Task 006 novelty confidence is medium; human review is required for the API shape and practical value.
- Harbor lint currently exits 1 for shared-verifier packages. Separate verification could be investigated only if oracle visibility can be preserved safely.
- Mutation testing covers a small deterministic mutant set.
- No non-oracle AI agent executions are available.
- The generator is candidate-driven from registered candidates; it is not a general natural-language feature synthesis system.
- Task-package regeneration should be extended with broader candidate discovery and stronger automated patch synthesis.
- Complete Docker image rebuilds and Harbor reruns require Docker and Harbor network/build prerequisites.

## Documentation and Research Foundations

Repository-local foundations and implementation documentation:

- [Architecture](docs/architecture.md)
- [Repository Intelligence](docs/repository-intelligence.md)
- [Feature Discovery](docs/feature-discovery.md)
- [Task Generation](docs/task-generation.md)
- [Validation](docs/validation.md)
- [Repository Integrity](docs/repository-integrity.md)
- [Setup and Reproduction](docs/setup.md)
- [Run Commands](docs/RUN_COMMANDS.md)
- [Project Status](PROJECT_STATUS.md)

The repository is grounded in observable Click source, tests, documentation, public APIs, AST relationships, Git history, and actual Harbor trial artifacts. It does not claim external novelty beyond the evidence recorded in [reports/novelty_evidence.json](reports/novelty_evidence.json).
