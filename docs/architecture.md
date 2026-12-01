# Architecture

RAD-TF is a local-first Python package. Phase 1 contains no task generation, LLM integration, or remote execution.

```text
rad_tf/
  cli.py                 Command-line entry point
  config/                JSON configuration loading
  integrity/             Git, environment, and Docker verification
  common/                Shared utilities
target_repositories/     Separate approved upstream checkouts
configs/                 Machine-readable repository configuration
reports/                 Baseline and verification evidence
tests/                   RAD-TF unit tests
docs/                    Engineering documentation
```

The target checkout is intentionally separate from the RAD-TF package. Integrity verification uses `git` read-only and never resets or discards modifications.

## Repository Intelligence Engine

Phase 2 adds AST-based source discovery:

- `rad_tf/intelligence/analyzer.py` extracts modules, symbols, signatures, imports, decorators, classes, exceptions, calls, and snippets.
- `rad_tf/intelligence/engine.py` builds the symbol index, repository map, test inventory, NetworkX dependency graph, and Markdown summary.
- `rad_tf/intelligence/search.py` provides reusable symbol, module, class, function, test, caller, dependency, and snippet queries.
- `rad_tf/cli.py` exposes repository analysis and search commands.

Generated reports are written under `reports/`. Analysis verifies the configured base commit and rejects a dirty target worktree; it never edits Click.

## Feature Discovery and Task Genome

Phase 3 adds deterministic repository-grounded candidate discovery:

- `rad_tf/discovery/engine.py` discovers candidates, verifies novelty within the inspected pinned scope, validates Task Genomes, calculates similarity and diversity, and ranks candidates.
- `CANDIDATES` remain feature additions or behavior enhancements. Bug fixes, refactors, documentation-only work, credentials, and external-network requirements are excluded.
- Novelty is explicit. Only candidates absent from the pinned source, tests, docs, and public API inventory may receive `verified absent in inspected scope`.
- NetworkX remains the relationship representation used by Phase 2. Phase 3 similarity uses deterministic Jaccard and token-overlap features rather than embeddings.

## Task Generation

Phase 4 builds independent Harbor 0.25.x packages in `generated_tasks/`. Reference patches are created only in detached git worktrees. Each package contains an instruction, shared Docker environment, independent pytest oracle, solve script, and test manifest.

## Validation and Evidence

Phase 5 distinguishes three evidence types:

- **Harbor evidence:** actual job and trial `result.json` files, reward files, and logs under `results/`.
- **Mutation evidence:** deterministic mutants run against focused feature tests in isolated worktrees.
- **Agent-failure evidence:** a structured extensible framework. It reports unavailable when no non-oracle AI agent was executed.

`rad_tf/validation/engine.py` parses actual Harbor rewards and writes provenance, without manufacturing rewards.
