# bm_core

Orchestration `bm → cli → core` : configuration, annuaire backend et `Core`.
Aucune logique de lexing/parsing, aucune écriture de sortie.

## Fichiers

- `config.py` : `CliArgs`, `Config`, annuaire backend, fichier TOML, `[types]`.
- `core.py` : `Core`, orchestration.
- `cli_manager.py` : `CliManager`, configuration exposée au backend + questions.

## `config.py`

- `CliArgs` (dataclass gelée) : `source`, `conf` (`conf.toml`), `out`, `init`,
  `interactive`, `force`, `unknown`.
- `Config` (dataclass gelée) : `target_name`, `target_model`, `folder`, `out`,
  `verbose`, `dev`, `log_file`, `ide`, `types`.
- `load_index()` : lit `Backend/res_Backend.json` via `fileManag`.
- `resolve_backend(index, target_name=None, model=None)` : `targetName` (ou
  modèle, insensible à la casse) → `(clé, entrée)` ; `default` sinon.
- `load_config(path, index=None)` : lit `[target]`, `[output]`, `[options]`,
  `[ide]`, `[types]`.
- `resolve_types(data)` : lit `[types]` et valide chaque valeur contre
  `TYPES_OPTIONS` ; clé inconnue ou valeur hors liste = `ValueError` explicite
  (jamais de repli silencieux). Absent = `TYPES_DEFAULTS`.
- `load_output_dir(path, default=DEFAULT_OUT)` : lit `[output] dir` sans
  charger le backend.
- `load_dev_mode(path)` : lit `[options] dev` sans charger le backend.
- `load_backend_section(path, target_name)` : renvoie `[backend.<targetName>]`
  (ou `{}`).
- `template(...)`, `complete_template(...)`, `config_exists(path)`.
- Constantes : `DEFAULT_CONF = "conf.toml"`, `DEFAULT_OUT = "build/out"`,
  `BACKEND_INDEX = "Backend/res_Backend.json"`, `INT_SIZES`, `FLOAT_SIZES`,
  `TIMER_INT_UNITS`, `TYPES_DEFAULTS`, `TYPES_OPTIONS`.

### `[types]`

Représentation concrète choisie par le projet :

- `int` : `int8_t` | `int16_t` | `int32_t` | `int64_t` | `uint8_t` |
  `uint16_t` | `uint32_t` | `uint64_t` ;
- `float` : `float_32` | `float_64` ;
- `timer` : `INT_MS` | `INT_SEC` | `INT_MIN` | `INT_H` (orienteur
  timer → entier).

### `conf.toml`

Format TOML, lu avec `tomllib` (stdlib). Sections :

- `[target] targetName`, `[target] targetModel` ;
- `[output] dir` ;
- `[options] verbose`, `[options] dev`, `[options] log` ;
- `[ide] name`, `sdf`, `table_file` (transmise au backend via `resolved["ide"]`) ;
- `[types] int`, `[types] float`, `[types] timer` ;
- `[backend.<targetName>]` (optionnelle, transmise au backend).

Chaque projet de `Examples/` porte son propre `conf.toml` ; à défaut, le
`conf.toml` racine s'applique. `[output] dir` est résolu depuis le dossier du
fichier de configuration : `dir = "out"` dans
`Examples/<projet>/conf.toml` écrit dans `Examples/<projet>/out/` ; le
`conf.toml` racine écrit dans `build/out/`.

`--out` écrase `output.dir`. Pas d'option `--plc` : le backend est déduit de
`targetName` / `targetModel`. Les options `--init`, `--interactive`, `--force` sont
décrites dans `src/bm_cli/README.md`.

## `core.py`

- `class Core` : `__init__()` et `run(args: CliArgs) -> int`.
  Ni `sys.argv`, ni `argparse`.
- `run` : charge l'annuaire et la configuration, applique `--out`, charge le
  backend dynamiquement (`Backend/<folder>/plc_backend.py`), appelle
  `handle_args` + `validate`, parse via `Parser.parse_project`, vérifie les
  diagnostics **avant** `backend.generate`, puis transmet
  `resolved["tree_project"]`.
- Types : `describe()` du backend peut déclarer `int_sizes`, `float_sizes`,
  `timer_int_units`. Une valeur `[types]` non supportée passe par
  `cli_manager.ask_user` ; hors terminal, `ValueError` → code 2 (aucun choix
  silencieux).
- Conserve `last_config`, `last_backend`, `last_project`.
- `check_adressFormat(let_node)` : vérification miroir de la forme d'adresse
  côté core.
- Backend absent ou contrat incomplet : erreur et arrêt (code de retour 1),
  sans repli.

## `cli_manager.py` — `CliManager`

Passé au backend dans `resolved["cli_manager"]` (avec
`resolved["config_builder"]`), sans import circulaire.

- `get_config(key=None, default=None)` / `as_dict()` : configuration retenue
  (`targetName`, `targetModel`, `out`, `dev`, `verbose`, `ide`, `types`).
- `set_config(key, value)`.
- `ask_user(message, choices, default=None)` : un seul choix = retenu ; hors
  terminal = `default` ou `ValueError` ; terminal = menu numéroté, vide =
  `default` s'il existe, sinon question reposée ; fin d'entrée sans défaut =
  `ValueError`. Jamais de repli silencieux.

## Couleurs console

`bm_logger.logger.colorize` colore warning (jaune), erreur (rouge) et
succès/notice (vert). Désactivé si la sortie n'est pas un terminal, si
`NO_COLOR` est défini, `CLICOLOR=0` ou `TERM=dumb`. Le journal fichier
(`[options] log`) reste toujours en texte brut, sans séquence ANSI.

## Règles

- Aucun import statique d'un backend concret : import dynamique uniquement.
- Toute E/S via `src/bm_utils/fileManag.py`.
- Pas de singleton `Core`.
