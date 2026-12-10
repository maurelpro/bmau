# bm_cli

Interface en ligne de commande. Aucune logique métier.

## Fichiers

- `cli.py` : `parse_args`, `resolve_main_relative_paths`, `ask_interactive`,
  `handle_init`, `handle_gen_conf`, installation/mise à jour des backends.
- `config_builder.py` : `Cli_ConfigBuilder`, construction de la configuration.

## `cli.py`

- `parse_args(argv=None) -> CliArgs` : `argparse` + `parse_known_args`.
  Les arguments inconnus sont conservés dans `CliArgs.unknown` et transmis
  au backend.
- Options : `source` (positionnel, optionnel), `--conf` (défaut `conf.toml`),
  `--out`, `--init`, `--interactive` (avec `--init`), `--force`, `--gen-conf`.
- `--backend-path` / `--pathBackend` : alias exacts (même `dest`, même aide,
  même comportement). Les formes `--pathBackend=PATH` et `--pathBackend PATH`
  sont acceptées ; l'ancien nom reste valable.
- `ask_interactive()` : questions numérotées (`targetName`, modèle, dossier de
  sortie, verbose).
- `handle_init(args)` / `handle_gen_conf(args)` : refusent d'écraser sans
  `--force` et délèguent l'écriture à `Cli_ConfigBuilder`.
- `handle_install_default_backends`, `handle_update`, `--check-update` :
  installation et mise à jour des backends (aucun backend intégré au dépôt).

### Résolution des chemins (`resolve_main_relative_paths`)

Après avoir résolu le `main.bm`, **le dossier du `main.bm`** devient la base
des chemins relatifs :

- `--conf` explicite relatif -> `<dossier_main>/<conf>` ;
- `--out` explicite relatif -> `<dossier_main>/<out>` ;
- `--conf` absent -> `<dossier_main>/conf.toml` s'il existe, sinon la
  configuration du bundle (binaire) ou `conf.toml` à la racine (source) ;
- les `#include "..."` du `main.bm` restent résolus depuis le dossier du
  `main.bm` ;
- `--backend-path` / `--pathBackend` est un **outil** : un chemin relatif est
  résolu depuis le dossier d'invocation, pas depuis le `main.bm`.

Le binaire installé (`packaging/bmau_entry.py`) et le runner source
(`src/main.py`, via cette même fonction) appliquent la même règle.

## `config_builder.py` — `Cli_ConfigBuilder`

Une seule source de vérité pour le texte : les gabarits de `bm_core.config`
(`template` et `complete_template`). `Cli_ConfigBuilder` ne les duplique pas ;
il choisit les valeurs par défaut de l'annuaire et écrit via `fileManag`.

- `default_target()` : `default` de l'annuaire, sinon le premier `targetName`.
- `default_model(target)` : dernier modèle déclaré pour la cible.
- `complete_text(...)` / `minimal_text(...)` : textes `--gen-conf` / `--init`.
- `write_complete(path, ...)` / `write_minimal(path, ...)` : écriture disque.

La configuration générée contient `[target]`, `[output]`, `[options]`,
`[backend.<targetName>]`, `[ide]` (`--gen-conf`) et `[types]` :

```toml
[types]
int = "int16_t"    # int8_t | int16_t | int32_t | int64_t | uint8_t | ...
float = "float_32" # float_32 | float_64
timer = "INT_MS"   # INT_MS | INT_SEC | INT_MIN | INT_H
```

## Règles

- Ne lit ni n'écrit de fichier directement : l'annuaire passe par
  `bm_core.config`, l'écriture par `fileManag.write_text`.
- Pas de `sys.exit` ici : le code de retour est renvoyé à `src/main.py`.
- Le backend accède au constructeur via `resolved["config_builder"]` (injecté
  par le core) : aucun import circulaire, aucun import de `bm_cli` côté backend.
