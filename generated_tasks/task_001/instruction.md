# Add an ordered output-event timeline to CliRunner results

## Feature objective

Enhance Click's `CliRunner` result object so an invocation can expose the ordered stream writes that produced mixed terminal output.

## Existing repository context

The pinned Click implementation has `CliRunner`, `Result`, `StreamMixer`, and `BytesIOCopy` in `src/click/testing.py`. Existing `output`, `stdout`, and `stderr` properties remain part of the public behavior.

## Required behavior

- Add `Result.output_events` as a read-only tuple.
- Each event represents one stream write and has `stream`, `text`, and `index` fields.
- Stream names are `stdout` or `stderr`.
- Event text is the decoded text for that write, without changing existing captured text.
- Event indices start at zero and increase in observed write order.
- Empty output produces an empty tuple.
- Existing `stdout`, `stderr`, and mixed `output` behavior must remain unchanged.

## Acceptance criteria

- Interleaved writes preserve the order observed in the invocation.
- Standard output and standard error writes are classified correctly.
- Event indices are sequential and deterministic.
- No output or stream behavior is lost.
- The feature works with text writes and normal Click testing isolation.

## Input/output expectations

For a command that writes `out-1`, then `err-1`, then `out-2`, the event stream sequence is `stdout`, `stderr`, `stdout`, and the text fields contain the corresponding newline-terminated text.

## Edge cases

- No writes.
- Consecutive writes to the same stream.
- Interleaved stdout and stderr.
- Binary or undecodable text may use replacement decoding.
- Exceptions during command execution must not corrupt existing result fields.

## Compatibility requirements

- Preserve existing `Result.output_bytes`, `Result.stdout_bytes`, `Result.stderr_bytes`, `Result.output`, `Result.stdout`, and `Result.stderr`.
- Do not remove or alter existing stream capture behavior.
- Use only the Python standard library and existing Click APIs.

## Constraints

- No network access or credentials are required.
- Do not inspect or copy a reference solution.
- Add focused tests without changing existing public behavior.
