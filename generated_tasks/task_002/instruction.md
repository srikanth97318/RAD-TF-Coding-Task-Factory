# Add parameter-resolution tracing to Context

## Feature objective

Enhance Click's `Context` with a read-only snapshot of parameter resolution.

## Existing repository context

The pinned implementation has `Context`, `ParameterSource`, `Context.params`, and `Context.get_parameter_source` in `src/click/core.py`.

## Required behavior

- Add `Context.parameter_resolution_trace` as a read-only dictionary snapshot.
- Add `Context.get_parameter_resolution_trace()` for an independent dictionary copy.
- Each parameter entry contains `name`, `source`, `raw_value`, `processed_value`, and `stage`.
- `source` uses the existing parameter-source name such as `COMMANDLINE`, `ENVIRONMENT`, `DEFAULT_MAP`, `PROMPT`, or `DEFAULT`.
- `stage` is `processed`.
- `raw_value` and `processed_value` may be equal when no separate raw representation is tracked.

## Acceptance criteria

- Trace command-line, environment, default-map, prompt, and default sources correctly.
- Trace nested or absent parameter sources without failing.
- Existing parameter processing and source precedence remain unchanged.
- The snapshot cannot mutate `Context.params`.
- Existing `get_parameter_source` behavior remains unchanged.

## Input/output expectations

The trace is keyed by parameter name and contains a dictionary with the fields above.

## Edge cases

- Missing parameter source.
- `UNSET` values.
- Callable defaults.
- Feature-switch groups.
- Nested contexts.
- Eager options.

## Compatibility requirements

- Do not change option precedence or callback behavior.
- Do not expose secret values beyond values already held in `Context.params`.
- Preserve existing type conversion and prompt behavior.

## Constraints

- No network access or credentials.
- No reference implementation access.
