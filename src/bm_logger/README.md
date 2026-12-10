# bm_logger

Logger à instance, sans singleton. Le message est toujours fourni par
l'appelant : aucun texte métier n'est stocké ni traduit ici.

## Fichiers

- `key_const.py` : clés, niveaux, constantes.
- `logger.py` : classe `Logger`.

## `key_const.py`

- Clés : `MAIN`, `BMAU`, `CORE`, `PARSER`, `PARSER_FUNC`,
  `PARSER_ANALYSER`, `LEXER`, `TOKENIZER`, `TRANSFORMER`, `TRANS_BACKEND`.
- Niveaux : `NOTICE`, `INFO`, `WARNING`, `ERROR` ; `LEVELS`.
- `DEV_MODE`, `NO_CODE`.
- Pas de `LANG` : le logger ne traduit rien et ne privilégie aucun PLC.
- Aucune constante retirée : clés, niveaux, `LEVELS`, `DEV_MODE` et
  `NO_CODE` restent utilisés.

## `logger.py`

- `logger = Logger(KEY)` puis `logger.notice(msg, code)`, `.info`,
  `.warning`, `.error`.
- La clé est dans `self.key_logger` ; pas de singleton.
- `Logger(PARSER).disable_notice()` supprime uniquement les `NOTICE` de
  `PARSER` (les `INFO` restent) ; `.enable_notice()` les réactive ;
  `logger.disabled_notices()` renvoie les clés filtrées.
- `logger.set_NamePlc(name)` change `self.name_plc`, affiché pour
  `TRANSFORMER` / `TRANS_BACKEND` en mode non développeur ; le défaut est le
  terme générique `PLC`, jamais un constructeur. Le vrai nom est fourni à
  l'exécution par le backend (`Backend/res_Backend.json`, champs `targetName`,
  `folder`).
- Mode développeur : `[{key_logger}][{level}][{code_msg}] {msg}`.
- Sinon : `[BMAU][{level}][{code_msg}] {msg}`, sauf pour
  `TRANSFORMER` / `TRANS_BACKEND` :
  `[{name_plc}][{level}][{code_msg}] {msg}`.
- Les messages sont passés en entrée, pour permettre plusieurs langues plus
  tard (fr, en, de, …).

## Règles

- Aucun texte métier traduit en dur.
- Aucun nom de constructeur de PLC codé en dur.
- Toute lecture de l'annuaire backend passe par `fileManag.read_text`.
