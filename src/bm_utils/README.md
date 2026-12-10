# bm_utils

Utilitaires transverses : entrées/sorties fichiers et registre UID.
Aucune logique métier.

## Fichiers

- `fileManag.py` : seul point de lecture/écriture de fichiers du projet.
- `reg_values.py` : registre UID (`RegValues`).

## `fileManag.py`

Fonctions :

- `read_text(path)` : lecture UTF-8 (BOM toléré).
- `write_text(path, content)` : écriture UTF-8, dossier parent créé,
  renvoie `len(content)`.
- `ensure_dir(path)` : crée le dossier et ses parents.
- `resolve_path(path)` : résolution absolue unique.
- `parent_path(path)`.
- `join_path(base, *parts)`.
- `canonical_path(path)` : clé unique normalisée
  (`normcase` + `realpath`, séparateurs `/`).
- `remove_dir(path)` : suppression récursive tolérante.

Règles :

- Aucun module n'ouvre un fichier directement ; toute E/S passe par
  `fileManag`, sauf le CLI pour ses arguments et son affichage.
- `fileManag` **ne fait pas** `resolve_include` : aucune résolution d'include
  ici.
- Pas de logique métier dans ce module.

## `reg_values.py`

- `UID_NOT_EXIST = 0`, `NOT_EXIST_VALUE = "bm__bm__NOT_EXIST__"`.
- Deux listes parallèles : `list_str[i] <-> list_uid[i]`.
- `get_uid(str) -> int`, `get_value(int) -> str`, `initRegister(token_map)`.
- L'index 0 est réservé à « pas de valeur ».
- Les tokens statiques de `BM_TOKEN_MAP` (`scripts/map_Token.py`) sont
  enregistrés dans l'ordre du dictionnaire : leurs UID sont reproductibles.
- Le texte n'est stocké **que** dans `RegValues` : aucun `TokenDef` ne porte
  de lexème, on le récupère via `RegValues.get_value(uid)`.
