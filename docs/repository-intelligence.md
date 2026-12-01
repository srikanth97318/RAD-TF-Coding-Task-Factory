# Repository Intelligence

## Generated evidence

For Click 8.5.1 at commit `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`, analysis produced:

- `reports/repository_map.json`
- `reports/symbol_index.json`
- `reports/dependency_graph.json`
- `reports/test_inventory.json`
- `reports/repository_analysis.md`

The run currently identifies 76 modules, 1345 symbols, and 568 test symbols. Parsing produced no errors.

## Actual Click components

- Commands and groups: `src/click/core.py`, `src/click/decorators.py`
- Context: `src/click/core.py`, `src/click/globals.py`
- Parameters and types: `src/click/types.py`
- Shell completion: `src/click/parser.py`, `src/click/shell_completion.py`
- Exceptions: `src/click/exceptions.py`
- Prompts: `src/click/termui.py`, `src/click/_termui_impl.py`
- File handling: `src/click/utils.py`, `src/click/_compat.py`
- Testing utilities: `src/click/testing.py`
- Formatting: `src/click/formatting.py`
- Compatibility: `src/click/_compat.py`, `src/click/_winconsole.py`

## Relationship confidence

- `static`: module imports, class inheritance, module containment, and directly parsed AST calls.
- `inferred_from_ast`: call-name matches that are not fully resolved.
- `inferred`: test-to-source mappings based on imports and test filename/module heuristics.

These labels are preserved in `reports/dependency_graph.json`.

## Commands

```bash
python -m rad_tf.cli analyze-repository
python -m rad_tf.cli search-symbol Context
python -m rad_tf.cli show-repository-map
python -m pytest
```

The analysis stops before writing reports if Click's `HEAD` differs from the configured base commit or if the working tree is dirty.
