# Add read-only progress snapshots

## Feature objective

Expose a read-only snapshot of a Click `ProgressBar` state.

## Existing repository context

`ProgressBar` and `progressbar` are implemented in `src/click/_termui_impl.py` and `src/click/termui.py`.

## Required behavior

- Add `ProgressBar.snapshot()` returning a dictionary.
- Add `ProgressBar.progress_snapshot` as a property containing the same snapshot.
- The dictionary contains `pos`, `length`, `percentage`, `elapsed`, and `finished`.
- `length` is `None` for unknown-length iterables.
- `percentage` is `None` when length is unknown and otherwise a number from zero to 100.
- `elapsed` is a non-negative elapsed-time number.
- Snapshot access must not render or mutate the progress bar.

## Acceptance criteria

- Known-length progress snapshots report position and percentage correctly.
- Unknown-length progress snapshots use `None` for length and percentage.
- Finished bars report `finished=True`.
- Hidden and non-TTY bars continue to iterate correctly.
- Snapshots are independent dictionary values.

## Input/output expectations

For a four-item known-length bar, `pos=2` after item 2 has been yielded and before the following update means `percentage=50.0`.

## Edge cases

- Iteration before entering the context.
- Unknown-length iterators.
- Empty iterables.
- Zero-length bars.
- Hidden bars.
- Nested progress bars.

## Compatibility requirements

- Existing `progressbar`, `ProgressBar.__iter__`, update, finish, and rendering behavior remain intact.
- No snapshot call should print output.

## Constraints

- No credentials or network access.
- Do not inspect a reference solution.
