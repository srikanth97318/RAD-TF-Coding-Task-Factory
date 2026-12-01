# Add deterministic completion priority

## Feature objective

Add optional priority metadata to Click shell completion items and provide deterministic stable sorting.

## Existing repository context

`CompletionItem` and shell completion formatting are implemented in `src/click/shell_completion.py`.

## Required behavior

- `CompletionItem` accepts an optional numeric `priority`.
- The default priority is zero.
- Priority must be an integer or float, excluding booleans.
- Invalid priority types raise `TypeError`.
- Add `sort_completions(items)` that returns a list sorted by descending priority.
- Equal-priority items retain their original relative order.
- Shell completion output uses priority ordering.

## Acceptance criteria

- Mixed positive, zero, negative, and tied priorities sort correctly.
- Existing `value`, `type`, and `help` fields remain unchanged.
- Custom shells and plain string completion behavior remain compatible.
- Sorting never mutates the input iterable.

## Input/output expectations

Priority 10 sorts before priority 3, and equal priorities retain insertion order.

## Edge cases

- Empty completion list.
- Duplicate values.
- Unicode values.
- Invalid booleans or strings.
- Custom completion metadata.

## Compatibility requirements

- Existing completion item construction must continue to work.
- Existing shell-specific formatting must remain unchanged.
- Use stable Python sorting.

## Constraints

- No network access or credentials.
- Do not inspect a reference solution.
