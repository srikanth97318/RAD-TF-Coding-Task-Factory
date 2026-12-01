# Validation

## Harbor

Harbor 0.25.0 is installed and Docker is running. The real validation commands are:

```bash
harbor run -p generated_tasks/task_001 -a nop -k 1 -o results/task_001/nop --no-delete -y
harbor run -p generated_tasks/task_001 -a oracle -k 1 -o results/task_001/oracle --no-delete -y
```

Repeat these commands for tasks 002–005.

A no-op trial is valid only when the result contains reward `0.0` and no exception.
An oracle trial is valid only when the result contains reward `1.0` and no exception.
Missing reward files or Docker exceptions are environment/crash states, not test failures.

## Mutation laboratory

The mutation laboratory applies controlled source mutations to isolated worktrees after applying the reference patch. It runs only the independent feature tests.

Metrics:

- `total_mutants_generated`
- `valid_mutants`
- `equivalent_mutants`
- `mutants_detected`
- `surviving_mutants`
- `mutation_detection_rate`

Mutation sensitivity is not a proof of correctness. A surviving mutant means the current test set did not detect that mutation.

## Agent failure intelligence

The framework records the categories:

- repository misunderstanding
- requirement omission
- implementation logic
- regression
- edge-case failure
- test manipulation
- environment/setup failure

No non-oracle AI agent was executed. Its result status is therefore `unavailable`, not a simulated score.
