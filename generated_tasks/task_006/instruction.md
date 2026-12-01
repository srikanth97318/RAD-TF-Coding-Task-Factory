# Add an opt-in metadata snapshot to Context.to_info_dict so diagnostic and documentation tools can inspect nested context metadata without exposing it by default.

## Feature objective

Implement the repository-grounded feature described below for the pinned Click repository.

## Existing repository context

- Repository: https://github.com/pallets/click
- Base commit: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- Affected modules: `src/click/core.py`, `tests/test_context.py`, `tests/test_info_dict.py`
- Affected symbols: `Context`, `Context.to_info_dict`, `Context.meta`

## Required behavior

Context.to_info_dict(include_meta=True) includes an independent copy of Context.meta. The default call remains backward compatible and does not include the metadata key.

## Acceptance criteria

- The feature behaves according to the required behavior.
- Existing public behavior remains compatible.
- Normal, boundary, and invalid inputs are covered.
- The implementation is deterministic and requires no network access or credentials.

## Input/output expectations

- default dict call
- include_meta=True
- nested context metadata

## Edge cases

- empty metadata
- nested context metadata
- mutable nested metadata values
- unknown include_meta types

## Compatibility requirements

- Preserve existing Click public behavior outside the requested feature.
- Use only the pinned base repository and its existing dependencies.
- Do not introduce network or credential requirements.

## Constraints

- Do not alter files outside the affected implementation scope.
- Do not inspect or copy a hidden reference solution.
- Use Click's native pytest testing patterns.

## Observable behavior

The independent feature tests must fail on the base commit and pass after the implementation. Regression tests must pass in both states.
