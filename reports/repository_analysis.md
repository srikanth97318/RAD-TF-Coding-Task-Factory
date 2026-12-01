# Click Repository Analysis

- Repository: `pallets/click`
- Tag: `8.5.1`
- Base commit: `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1`
- Modules: 76
- Symbols: 1345
- Public symbols: 1075
- Tests: 568

## Discovered components

- **Commands and groups:** `src/click/core.py`, `src/click/decorators.py`
- **Compatibility:** `src/click/_compat.py`, `src/click/_winconsole.py`
- **Context:** `src/click/core.py`, `src/click/globals.py`
- **Exceptions:** `src/click/exceptions.py`
- **File handling:** `src/click/_compat.py`, `src/click/utils.py`
- **Formatting:** `src/click/formatting.py`
- **Parameters and types:** `src/click/types.py`
- **Prompts:** `src/click/_termui_impl.py`, `src/click/termui.py`
- **Shell completion:** `src/click/parser.py`, `src/click/shell_completion.py`
- **Testing utilities:** `src/click/testing.py`

## Analysis notes

- Relationships marked `static` are discovered directly by AST/import analysis.
- Test-to-source relationships marked `inferred` use imports or test filename/module matching.
- The symbol index includes source and pytest test symbols.
- No source files are modified by analysis.

## Parsing errors

None.
