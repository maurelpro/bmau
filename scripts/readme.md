# scripts

Scripts de fondation du compilateur. Ils sont **hors** de `src/` : ils
préparent les données, génèrent les fichiers UID, produisent un diagnostic ou
un binaire. Seul `init_compiler.init_registry()` est appelé par le code métier
(`src/bm_text/`) ; les autres restent des outils de développement.

## Fichiers

- `map_Token.py` : `BM_TOKEN_MAP`, source unique de vérité des tokens.
- `init_compiler.py` : enregistre `BM_TOKEN_MAP` dans `RegValues` et génère
  `src/bm_uid/kind_tok.py`, `uid_tok.py`, `tokUid_map.py`.
- `diagnostic.py` : diagnostic en lecture seule (tokens, fichiers générés,
  backends, logger).
- `build.py` : build PyInstaller onefile et préparation de `dist/Bmau/`.

## `map_Token.py` — `BM_TOKEN_MAP`

- `BM_TOKEN_MAP` associe un **kind** à un dictionnaire `UID_name -> token_str`.
- C'est la seule source : les UID ne sont jamais écrits à la main dans le code.
- Les littéraux (`LIT_DECIMAL`, `LIT_BINARY`, `LIT_HEX`, `LIT_OCTAL`)
  n'exposent que les exemples `0` et `1` (`UID_LIT_INT_ZERO`,
  `UID_LIT_INT_ONE`) ; les autres valeurs sont dynamiques, produites par le
  lexer.
- Un même `UID_name` peut apparaître dans plusieurs kinds : une seule
  définition dans `uid_tok.py`, avec la valeur unique de `RegValues`.

## `init_compiler.py` — génération

`init_compiler` fait toutes les initialisations du compilateur :

1. charge `BM_TOKEN_MAP` (`scripts/map_Token.py`) ;
2. initialise `RegValues` (`list_str` / `list_uid`) ;
3. génère `src/bm_uid/kind_tok.py`, `uid_tok.py`, `tokUid_map.py`.

Fonctions :

- `init_registry()` : enregistre les tokens statiques dans `RegValues`.
- `gen_uid_files(output_dir=None)` : génère `kind_tok.py` (un kind par ligne,
  valeur = position) et `uid_tok.py` (une définition par UID unique).
- `gen_tokUid_map(output_dir=None)` : génère `tokUid_map = [list[uid], ...]`.
- `init_all()` : `init_registry()` + les deux générateurs, puis écrit dans
  `src/bm_uid/`.

### `tokUid_map.py`

- `tokUid_map = [list[uid], list[uid], ...]`.
- Chaque sous-liste contient les UIDs des tokens du kind correspondant.
- L'index du tableau est lié à la position du kind dans `kind_tok.py` : la
  valeur du kind sert directement d'index.
- Pour chercher les UIDs d'un kind, on utilise sa valeur, sans recherche par
  nom : `tokUid_map[LIT_INT]` avec `LIT_INT` importé de `kind_tok`.
- `tokUid_map[0]` = `BM_KEYWORD`, puisque `BM_KEYWORD = 0`.
- Les UIDs viennent de `RegValues.get_uid`, jamais d'un nombre écrit à la main.
- Un même UID peut apparaître dans plusieurs sous-listes (ex.
  `UID_LIT_INT_ZERO` dans `LIT_INT`, `LIT_DECIMAL`, `LIT_BINARY`, …).
- C'est la valeur du kind (sa position) qui donne le groupe, jamais la valeur
  UID.

### Règles

- Ne jamais éditer à la main `kind_tok.py`, `uid_tok.py`, `tokUid_map.py`.
- Aucun UID hardcodé en valeur numérique.
- `TokenKind` (0-based) ≠ `SymbolId` (1-based) : jamais comparés.
- `RegValues` : `get_uid(str) -> int`, `get_value(int) -> str` ;
  `initRegister` et `get` restent (legacy requis par le script).
- Toute E/S passe par `src/bm_utils/fileManag.py`.

### Utilisation

```text
python -m scripts.init_compiler
python scripts/init_compiler.py
```

## `diagnostic.py` — diagnostic en lecture seule

- Lecture seule ; aucune écriture, aucun test, aucun golden.
- Affiche l'état : tokens (`BM_TOKEN_MAP`, `RegValues`), fichiers générés
  (`kind_tok.py`, `uid_tok.py`, `tokUid_map.py`), annuaire backend
  (`Backend/res_Backend.json` + contrat `plc_backend.py`) et logger.
- Contrôle du contrat backend : `describe`, `handle_args`, `validate`,
  `generate` doivent être callables.
- `Logger.DEV_MODE = True` dans le diagnostic garde la clé visible sur la même
  ligne, même en mode non développeur.
- `Logger(key).disable_notice()` / `.enable_notice()` puis
  `logger.disabled_notices()` montrent le filtrage des notices.
- Piste (non implémentée) : construire chaque diagnostic via une méthode
  `build_diagnostic(self, ...)` recevant `key_logger`, niveau, `code_msg`,
  message et données à contrôler ; une méthode par clé ou par contrôle,
  sans singleton.

```text
python -m scripts.diagnostic
python scripts/diagnostic.py
```

## `build.py` — binaire PyInstaller

- Construit `bmau` (ou `--name <nom>`) en un fichier via PyInstaller.
- Prépare `dist/Bmau/` avec le binaire et une copie de `Backend/`
  (modifiable sans recompiler).
- Écrit `dist/artifact_name.txt` (`bmau-<system>-<machine>`).
- Pour la distribution officielle (assets, `logo-bm.*`, packages, workflow),
  voir `packaging/` ; `build.py` reste un build local minimal.

```text
python scripts/build.py
python scripts/build.py --name bmau
```
