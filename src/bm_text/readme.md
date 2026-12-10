# bm_text

Textes de diagnostic du **lexer** et du **parser**. Tout le module tient dans
un seul fichier : `text.py`. Aucun golden n'est produit ni lu.

## Fichiers

- `text.py` : lexe et parse un `.bm`, affiche les tokens, l'arbre et les
  diagnostics, puis écrit les fichiers collectés dans `[output] dir`.
- `__init__.py` : réexporte `main`, `run_source`, `list_projects`.
- `__main__.py` : lanceur `python -m src.bm_text`.
- `readme.md` : ce fichier.

## API

- `run_source(source=DEFAULT_SOURCE, out_dir=None, conf=None, log=True)
  -> dict[str, int]` : traite un fichier, écrit les sorties et renvoie
  `tokens`, `nodes`, `lexer_diagnostics`, `parser_diagnostics`,
  `reg_val_entries`.
- `list_projects(folder=EXAMPLES_DIR) -> list[str]` : sous-dossiers
  contenant `main.bm`, triés.
- `main(argv=None) -> int` : point d'entrée CLI.
- `token_lines(tokens)`, `reg_val_lines()` : lignes stables des sorties.
- Constantes : `DEFAULT_SOURCE = "Examples/Ctrl_simpleV1/main.bm"`,
  `EXAMPLES_DIR = "Examples"`, `DEFAULT_TREE_DIR = DEFAULT_OUT`
  (`build/out`).

## Configuration et sorties

Pour un projet `Examples/<projet>/main.bm`, `text.py` cherche d'abord
`Examples/<projet>/conf.toml`. S'il est absent, il utilise le `conf.toml`
standard de la racine.

La section `[output] dir` du fichier retenu donne le dossier de sortie, résolu
depuis le dossier du `conf.toml`. Les exemples utilisent `dir = "out"` :

| Fichier | Contenu |
|---|---|
| `lexer.txt` | une ligne stable par token (`kind`, `uid`, texte, ligne, colonne) |
| `reg_val.txt` | table UID → valeur (`uid`, `value`) pour décoder les UID des autres fichiers |
| `tree.txt` | arbre indenté |
| `tree_flat.txt` | arbre plat en pré-ordre |
| `diagnostics.txt` | diagnostics lexer + parser |
| `summary.txt` | source, configuration, dossier de sortie, compteurs |

Les mêmes informations passent par le logger (`LEXER`, `PARSER`, `TOKENIZER`,
`MAIN`).

## Utilisation

```text
python -m src.bm_text                      # tous les projets de Examples/
python -m src.bm_text Examples/Ctrl_simpleV0/main.bm
python src/bm_text/text.py                 # exécution directe, tous les Examples/
python -m src.bm_text --out build/out --dev
python -m src.bm_text --conf Examples/Ctrl_simpleV1/conf.toml
```

Sans argument, chaque sous-dossier de `Examples/` contenant `main.bm` est
traité directement, sans confirmation. `--out` (alias `--tree-dir`) écrase
`[output] dir` ; `--conf` force un fichier de configuration.

## Conventions

- Aucun `isinstance` sur les nœuds AST : `node.uid_node == KN.UID_*`.
- Aucun UID numérique en dur : constantes `UT.*` / `KN.*`.
- Toute E/S passe par `src/bm_utils/fileManag.py`.
- Pas de golden, pas de dossier `tests/`, pas de commit.
