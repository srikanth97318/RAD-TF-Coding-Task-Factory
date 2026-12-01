# Add a finite prompt validation retry policy

## Feature objective

Allow `click.prompt` to stop after a configured number of validation failures.

## Existing repository context

Prompt validation is implemented in `src/click/termui.py`. Existing prompt behavior loops until valid input or Abort.

## Required behavior

- Add optional `max_retries` to `click.prompt`.
- `None` preserves unlimited retries.
- A non-negative integer enables a finite retry limit.
- Invalid input counts toward the retry limit.
- When the limit is reached after a validation failure, raise `UsageError` with message `Maximum prompt retries exceeded`.
- Negative values raise `ValueError`.
- Non-integer values raise `TypeError`.

## Acceptance criteria

- Zero allows no failed validation after the initial attempt.
- One allows one retry after the initial failed attempt.
- Valid input before the limit succeeds normally.
- EOF and keyboard interrupt preserve existing `Abort` behavior.
- Existing defaults and confirmation prompts remain compatible.

## Input/output expectations

A validator that raises `UsageError("invalid")` produces existing validation output for each allowed attempt, then raises or displays `Maximum prompt retries exceeded`.

## Edge cases

- Hidden input.
- Empty input with a default.
- Confirmation mismatches.
- EOF.
- Keyboard interrupt.
- Non-callable or unusual value processors.

## Compatibility requirements

- Existing prompt calls without `max_retries` retain unlimited behavior.
- Existing `UsageError`, `Abort`, and output formatting remain intact.

## Constraints

- No credentials or network access.
- Do not inspect a reference solution.
