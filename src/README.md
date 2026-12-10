# src/ — Source Folders Overview

This directory contains all the core source code for the bmau transpilation project. 
Each sub-folder is an independent agent workspace with its own purpose, readme.md, and governance.

## Folder Orchestra & Roles

### `bm_lexer/` — Lexical Analysis
- **Role**: Tokenizes `.bm` source files into a stream of token definitions.
- **Key files**: `lexer.py`, `tokenizer.py`, `tokenStream.py`, `tok_def.py`, `readme.md`
- **Orchestra**: The lexer is the first stage in the pipeline (`bm` → CLI → core). It produces `TokenDef` entries that feed the parser. No I/O, no business logic — pure lexical analysis.
- **Features**: Keyword/alias handling, number/bool/hex/dec/ bin/ oct literal recognition, comment handling, `#include` support.

### `bm_parser/` — Parsing & Analysis
- **Role**: Parses the token stream into an AST, resolves aliases, performs type/address checks, and produces `TreeProject`.
- **Key files**: `parser.py`, `parserAnalyserTree.py`, `parser_map.py`, `parser_resolver.py`, `parseTree_func.py`, `parse_msg.py`, `extra.txt`, `readme.md`
- **Orchestra**: `Parser` orchestrates the flow: `parse_project()` → `build_TreeProject()` → `getFinalProjectNode()` → `get_allDiagnostic()`. Alias resolution and type checking happen in `parserAnalyserTree`. Diagnostics are collected and emitted via `build_diagnotic`.
- **Features**: `check_adresses(project)` (address validation), `check_resolutions(project)` (alias resolution), `check_local_declarations`, `check_global_init`, `check_tree`. Full diagnostic system with `PARSER_MSG_EXPECTED_ADDRESS`, `PARSER_MSG_LOCAL_TYPE_FORBIDDEN`, etc.

### `bm_core/` — Core Orchestration
- **Role**: Coordinates the full `bm → cli → core` pipeline. Does NOT parse or resolve — it receives a pre-purified `TreeProject` from the parser.
- **Key files**: `core.py`, `config.py`, `README.md`
- **Orchestra**: `Core.__init__()` → `Core.run(args)` → `load_index()` → `load_config()` → `_load_backend()` → `backend.handle_args()` → `backend.validate()` → `parser.parse_project()` → `parser.get_allDiagnostic()` → `backend.generate()` → final output. The `ref_plc` mechanism connects to the backend.
- **Features**: `check_adressFormat(let_node) -> (bool, message)` mirror for address validation. No `dict | None = None` pattern (uses `dict = {}`). `last_backend: dict = {}` for state.

### `bm_AST/` — Abstract Syntax Tree Structures
- **Role**: Defines the node types (`LetVarNode`, `AliasVarNode`, `LitteralNode`, `AssignNode`, `EventBlock`, `FunctionNode`, `itemNode`) and the `TreeProject` index class for fast lookups.
- **Key files**: `node.py`, `treeProject.py`, `readme.md`
- **Orchestra**: Nodes carry `uid_node` (int) and metadata (`uid_name`, `uid_type`, `uid_address`, etc.). `TreeProject` wraps an `ItemTree` for fast indexing via `list_lets()`, `list_functions()`, `list_aliases()`, `is_global()`. No business logic — pure structure + indexing.
- **Features**: `uid_node == KN.UID_*` comparisons (no `isinstance`). `KN.UID_LET_VAR_NODE = 2`. `LET`, `ALIAS`, `LITTERAL`, `ASSIGN`, `EVENT_BLOCK`, `FUNCTION`, `BLOCK`, `ITEM` node types.

### `bm_logger/` — Logging Framework
- **Role**: Provides structured logger instances with key-based identity, `NOTICE`/`INFO`/`WARNING`/`ERROR` levels, and `TRANS_BACKEND`/`TRANSFORMER` prefixes for Siemens backend diagnostics.
- **Key files**: `logger.py`, `key_const.py`, `README.md`
- **Orchestra**: `Logger(KEY)` constructor — no singleton. `KEY` can be `MAIN`, `PARSER`, `CORE`, `LEXER`, `TRANSFORMER`, `TRANS_BACKEND`. `_prefix()` method outputs `[name_plc][level][code_msg]` for `TRANSFORMER`/`TRANS_BACKEND`, else `[BMAU]`. `name_plc` is resolved from `Backend/res_Backend.json` via `fileManag.read_text`.
- **Features**: `TRANS_BACKEND = "TRANS_BACKEND"` constant. `ERROR_CODES` / `diagnostic_functions` count. `disable_notice()`/`enable_notice()`. `log_diagnostic()`, `build_diagnostic()`, `build_diagnotic()`.

### `bm_cli/` — Command-Line Interface
- **Role**: Parses `argv` and delegates to `Core().run()`; no business logic.
- **Key files**: `cli.py`, `README.md`
- **Orchestra**: Called by `src/main.py` (`python -m src.main`). Parses `CliArgs` (source, conf, out, init, interactive, force, unknown). Handles `--init`, `--interactive`, `--force`.

### `bm_uid/` — Unique Identifier Definitions
- **Role**: Defines all `UID_*` constants used throughout the project as integer node/kind identifiers.
- **Key files**: `kind_node.py`, `kind_tok.py`, `uid_tok.py`, `tokUid_map.py`, `README.md`
- **Orchestra**: `UID_ITEM_NODE = 0`, `UID_ACTION_NODE = 1`, `UID_LET_VAR_NODE = 2`, `UID_ALIAS_VAR_NODE = 3`, `UID_LITTERAL_NODE = 4`, `UID_ASSIGN_NODE = 5`, etc. All node-type comparisons use `uid_node == KN.UID_*` — **never `isinstance`**.
- **Features**: `UID_TRUE = 31`, `UID_FALSE = 32`, `UID_LIT_INT_ZERO = 29`, `UID_LIT_INT_ONE = 30`, `UID_BANG = 38`, `UID_AMP = 45`, `UID_PIPE = 46`, `UID_CARET = 47`.

### `bm_utils/` — Utility Helpers
- **Role**: File I/O, path resolution, JSON/index reading, string utilities — used by all other folders.
- **Key files**: `fileManag.py`, `reg_values.py`, `README.md`
- **Orchestra**: `read_text()`, `write_text()`, `join_path()`, `resolve_path()`, `parent_path()`, `canonical_path()`, `ensure_dir()`. All I/O goes through this module — **no direct `Path`/`.` operations elsewhere**.
- **Features**: `UID_NOT_EXIST = 0`, `NOT_EXIST_VALUE = "bm__bm__NOT_EXIST__"`. `RegValues` with parallel `list_str`/`list_uid`. `BACKEND_INDEX = "Backend/res_Backend.json"`.

### `bm_text/` — Module Texts
- **Role**: Shows the lexical and syntactic views of a project (tokens, parser tree, diagnostics) without producing golden files.
- **Key files**: `text.py`, `__init__.py`, `__main__.py`, `readme.md`
- **Orchestra**: `python -m src.bm_text` (or `python src/bm_text/text.py`) processes every project in `Examples/` directly. With a `.bm` source it processes one file. It reads the project's `conf.toml` (or the root `conf.toml` as fallback) and writes `lexer.txt`, `reg_val.txt` (UID → value table), `tree.txt`, `tree_flat.txt`, `diagnostics.txt`, `summary.txt` into `[output] dir` (`Examples/<project>/out/` for the examples).
- **Features**: `main`, `run_source`, `list_projects`, `token_lines`. `--out` (alias `--tree-dir`), `--conf`, `--dev` flags.
- **Rule**: no golden output; all generated files go to the configured `[output] dir`; all I/O through `bm_utils/fileManag`.

## Entry point — `src/main.py`

- Initialise le logger (`Logger(MAIN)` puis `notice("Logger initialise")`),
  désactive les `NOTICE` de `PARSER`, puis `parse_args`.
- `--init` → `handle_init` ; sinon parcourt les projets de `Examples/`
  (sous-dossiers contenant `main.bm`).
- Pour chaque projet : `conf.toml` local sinon configuration fournie,
  collecte des textes via `run_source(..., log=False)`, puis
  `Core().run(...)`.
- Renvoie `0` si tout passe, sinon le premier code d'erreur ;
  `sys.exit(code)`.

## `bm_il/` — planned (not created)

- `src/bm_il/` n'existe **pas encore** sur disque.
- `Core.run` a déjà branché `Parser.parse_project` : le `TreeProject` est
  conservé dans `Core.last_project` et transmis au backend via
  `resolved["tree_project"]` ; le contrôle des diagnostics précède
  `backend.generate`.
- La chaîne IL consommera ce projet sans réinventer le parser et sans
  toucher `src/bm_parser/*` ou `src/bm_AST/*`.
- Elle reste indépendante d'un PLC concret : aucun nom de constructeur,
  aucun texte métier traduit ; les messages passent par
  `Logger(TRANSFORMER)`.
- Aucune écriture de fichier hors `[output] dir` via `fileManag` ; pas de
  test, pas d'écriture dans `Examples/Ctrl_simpleV1/output/`.
- Premier fichier prévu : `src/bm_il/il_builder.py`, après validation.

## Index & Navigation

- **`Backend/`**: Siemens backend modules (`plc_backend.py`, `Analyser.py`, `transformer.py`, `awl_generator.py`, `README.md`) — only folder that interface with external Siemens PLC simulation.
- **`Backend/res_Backend.json`**: Index of available backends (not modified by this project).
- **`src/README.md`**: This file — high-level overview of all sub-folders.
- **Most sub-folders have a `README.md` (or `readme.md`)** with detailed feature lists.

## Pipeline Summary

```
bm source file
    ↓ (lexer)       bm_lexer/
    ↓ (parser)      bm_parser/
    ↓ (core)        bm_core/      ← receives pre-purified TreeProject
    ↓ (backend)     Backend/siemens_s7/
    ↓ (output)      [output] dir  ← program.awl + io_table.csv + text files
```

## Governance

- **No `isinstance` on AST nodes** — use `node.uid_node == KN.UID_*`
- **No `dict | None = None`** — use `dict = {}`
- **All I/O through `bm_utils/fileManag`**
- **Most folders have a `README.md` (or `readme.md`)** with detailed feature lists
- **No `tests/` folder and no commits** in the repository
- **No golden text**: `src/bm_text/text.py` writes collected text files to `[output] dir`
- **Derogation explicite** accepted for `SiemensBackend` class vs `procedure.md` 4-functions-only rule

## How to Read This Tree

1. Start at `src/README.md` for the big picture.
2. Read the relevant sub-folder `README.md` / `readme.md` for details.
3. The `bm_lexer/readme.md` → lexer token format.
4. The `bm_parser/readme.md` → parser diagnostics & alias resolution.
5. The `bm_core/README.md` → configuration, annuaire backend, `Core`.
6. The `bm_text/readme.md` → module texts (tokens, tree, diagnostics).
7. The `Backend/README.md` → backend index and contract; `Backend/siemens_s7/README.md` → Siemens pipeline.
8. The `.agent/messages.md` → agent communication history.
