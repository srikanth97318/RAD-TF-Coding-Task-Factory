# Feature Discovery

Phase 3 analyzes the pinned Click checkout and produces repository-grounded feature candidates and Task Genomes. It does not modify Click or generate Harbor task packages.

## Candidate workflow

1. Verify Click at `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` and require a clean worktree.
2. Extract repository-grounded candidate templates from actual components and extension points.
3. Search the pinned source, tests, docs, and public API inventory for novelty terms.
4. Validate each Task Genome against the required JSON schema.
5. Calculate deterministic semantic, module, symbol, behavioral, dependency, and test similarities.
6. Reject near-duplicates and select at most five candidates.

## Novelty status

- `verified absent in inspected scope`: no exact candidate terms were found in the inspected source, tests, docs, or public API inventory.
- `possibly existing`: evidence was inconclusive.
- `rejected`: the candidate violates a Phase 3 constraint.
- `requires human review`: uncertain candidates are not promoted automatically.

Novelty evidence is not a claim of absolute upstream novelty.

## Scoring

The transparent formula is:

`novelty evidence (20) + implementation feasibility (15) + testability (17) + repository relevance (16) + behavioral distinctiveness (14) + scope clarity (10) + low regression risk (8)`

Maximum: 100. Selection threshold: 75.

## Commands

```bash
python -m rad_tf.cli discover-features
python -m rad_tf.cli generate-task-genomes
python -m rad_tf.cli rank-task-candidates
```
