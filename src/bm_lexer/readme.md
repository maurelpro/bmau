# bm_lexer

Phase lexicale : transforme un contenu source en flux de `TokenDef`.

## Fichiers

- `tok_def.py` — structures de base : `Span(line, col, uid_file)` et `TokenDef(uid_name, uid_kind, span)`. Aucun lexème stocké dans le token ; le texte se récupère via `RegValues.get_value(uid)`.
- `lex_msg.py` — codes diagnostics lexer (`TOK_MSG_UNKNOWN_CHAR`, `TOK_MSG_UNTERMINATED`, `TOK_MSG_INVALID_NUMBER`).
- `tokenizer.py` — `Tokenizer(lexer)`. Découpe le contenu en tokens avec `tokenize(content, uid_file=0) -> list[TokenDef]`. Utilise `self.current_*` pour l'état de parcours et `self.advance()`. Inclut `match_lit_tempo()` pour les littéraux `T#`.
- `tokenStream.py` — `TokenStream` : buckets de `TokenDef`, `push`, `peek_token`, `next_token`, `is_eof`. `COMMENT_LINE`, `COMMENT_NETWORK` et `UID_EOF` sont bloqués en sortie ; `META_COMMENTAIRE` est propagé. `is_eof()` signale la fin globale du flux.
- `lexer.py` — `Lexer` : orchestre `Tokenizer` + `TokenStream`, lit via `fileManag.read_text`, enregistre les fichiers vus (`list_UidFileSeen`).

## Règles de résolution

- `tokUid_map` (`src/bm_uid/tokUid_map.py`) est la source des UIDs statiques par kind ; l'index est la valeur du kind (`kind_tok`).
- `BM_TOKEN_MAP` n'est pas utilisé dans `bm_lexer`.
- Les lookups statiques (keywords, opérateurs, délimiteurs, compil tokens, bool) sont construits depuis `tokUid_map` + `RegValues.get_value(uid)`.
- `++`/`--` sont des `OPERATOR` ; `COUNTER` est un `BM_KEYWORD` désormais consommé par le parser (postfixe compteur).
- `TIMER`, `START`, `START_TON`, `START_TOF`, `START_TP`, `RISING_EDGE`, `FALLING_EDGE` sont des `BM_KEYWORD` générés ; les membres `IN`/`PT`/`Q`/`ET` (et `PREV`) ne sont jamais des tokens, ce sont des `IDENT_NAME` après `.`. `TON`/`TOF`/`TP`/`TEMPO` ne sont plus des mots-clés de type.
- Les littéraux dynamiques, identifiants et commentaires sont internés via `RegValues.get_uid(text)`.

## Mot-clé `as`

- `as` (minuscule) est un `BM_KEYWORD` réservé, `UID_AS` (33, dernière entrée de `BM_KEYWORD`). Il sert au parser pour la conversion de type `expression as Type` ; le lexer ne valide ni la source ni la cible.
- Reconnaissance par `match_ident()` : le lexer lit l'identifiant complet puis compare le texte exact à la table `BM_KEYWORD`. Seul `as` devient `UID_AS` ; `asset`, `As` ou `AS` restent des `IDENT_NAME`, et `alias`/`ASSIGN`/les autres mots-clés sont inchangés.
- Exemples : `x as int` → `IDENT_NAME x`, `BM_KEYWORD as`, `BM_KEYWORD int` ; `timer_1 as INT_MS` → `IDENT_NAME timer_1`, `BM_KEYWORD as`, puis la cible (les orienteurs `INT_*` sont traités au lot Parser).

## Fonction d'interruption `@func`

- `@func` (sans espace) est un seul token `OPERATOR`, `UID_AT_FUNC`, dernière entrée du bloc `OPERATOR`. Le parser l'utilise pour `@func <nom>()` ; le lexer ne valide pas la signature.
- Ordre de reconnaissance : le matching des opérateurs est trié du plus long au plus court, donc `@func` et `@link` passent avant `@`. `@ "I0.0"` reste `UID_AT` + `LIT_STRING` et `@link "x"` reste `UID_AT_LINK`.
- Frontière : `@func` n'est valide que si le caractère suivant n'est pas `[A-Za-z0-9_]`. `@func main() {}` → `UID_AT_FUNC`, `IDENT_NAME main`, `(`, `)`, `{`, `}` ; `@funcx` → `UID_AT` + `IDENT_NAME funcx` ; `@ func` (espace) → `UID_AT` + `BM_KEYWORD func`.
- `@funcx` ne produit jamais `@func` + `x` ; aucun autre opérateur ni littéral n'est modifié.

## Littéral temporel `T#`

- Forme unique `T#` (T majuscule) ; il n'existe plus de variante inversée `#T`. `match_lit_tempo()` est appelé après `match_lit_char()` et avant `match_lit_bool()`, les littéraux préfixés `D#`/`B#`/`H#`/`O#` et `match_ident()`. `match_compil_tok()` reste en tête mais ne reconnaît que `#include`/`EOF` ; une forme `#T…` n'est jamais un temporel (aucun `LIT_TIMER`), le `#` suit le trajet normal des caractères inconnus.
- Grammaire : `T#` puis un ou plusieurs composants `nombre unité`, séparés ou non par `_`. `nombre` = chiffres avec `_` internes, commençant et finissant par un chiffre. Unités `ms`, `s`, `m`, `h` (minuscules) ; ordre grammatical strictement décroissant `h` puis `m` puis `s` puis `ms`, chaque unité au plus une fois. La reconnaissance retient le préfixe le plus long (`ms` n'est pas lu comme `m` + `s`).
- Un seul token `LIT_TIMER` ; le lexème est interné tel quel via `RegValues.get_uid(raw)` et les `_` sont conservés.
- Invalides (`T#`, `T#ms`, `T#1x`, `T#1h2h`, `T#30m1h`, séparateur mal placé, unité répétée ou croissante) : `TOK_MSG_INVALID_NUMBER`, aucun token. Tout le candidat (`préfixe + alnum/_`) est consommé une seule fois, sans découpage partiel en `IDENT`/`#`.
- `tokenize()` arrête la chaîne de matchers dès qu'un matcher a consommé une forme invalide avec diagnostic (littéral temporel, chaîne/commentaire non terminé) : évite de relire hors du contenu et de dupliquer le diagnostic.

## Littéraux préfixés `D#` / `B#` / `H#` / `O#`

- Forme directe unique : `D#`, `B#`, `H#`, `O#` (la lettre reste insensible à la casse : `d#`, `b#`, `h#`, `o#` sont acceptés comme avant). Les formes inversées `#D`, `#B`, `#H`, `#O` (toutes casses) ne sont pas des littéraux préfixés et ne produisent aucun token préfixé.
- `match_lit_prefixed(prefixes, kind)` reçoit désormais une seule forme par appel (`("d#",)`, `("b#",)`, `("h#",)`, `("o#",)`).

## Point d'attention

Le matching statique suppose que `RegValues` est initialisé avec les lexèmes (pas les noms d'UID). Si `RegValues.get_value(uid)` renvoie un nom comme `UID_ALIAS`, les tokens statiques ne seront pas reconnus.
