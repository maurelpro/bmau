# bm_uid

Constantes UID du projet : nœuds AST (`kind_node.py`) et tokens
(`kind_tok.py`, `uid_tok.py`, `tokUid_map.py`).

## Fichiers

- `kind_node.py` : UID des nœuds AST, écrit à la main
  (`UID_ITEM_NODE = 0`, `UID_ACTION_NODE = 1`, `UID_LET_VAR_NODE = 2`, …).
  Importé partout comme `from src.bm_uid import kind_node as KN`.
- `kind_tok.py` : un kind par ligne, valeur = position dans la liste
  (`BM_KEYWORD = 0`, `LIT_INT = 1`, …).
- `uid_tok.py` : une définition `UID_*` par UID unique, valeur donnée par
  `RegValues`.
- `tokUid_map.py` : `tokUid_map = [list[uid], ...]`, une sous-liste par kind,
  indexée par la valeur du kind (`tokUid_map[LIT_INT]`).

## Règles

- `kind_tok.py`, `uid_tok.py` et `tokUid_map.py` sont **générés** par
  `scripts/init_compiler.py` depuis `BM_TOKEN_MAP`
  (`scripts/map_Token.py`) : **ne jamais les éditer à la main**.
- Aucun UID numérique en dur dans le code : utiliser `KN.*` / `UT.*`.
- Comparaison de nœuds : `node.uid_node == KN.UID_*`, jamais `isinstance`.
- `kind_node.py` n'est pas généré : c'est la seule source écrite à la main
  dans ce dossier.
- `TokenKind` (0-based) ≠ `SymbolId` (1-based) : jamais comparés.

Génération et détail de `tokUid_map` : voir `scripts/readme.md`.
