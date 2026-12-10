# bmau v1.0 — Grammaire (EBNF simplifiée)

> **Notation** : `{...}`=répétition, `[...]`=optionnel, `|`=alternative, `'...'`=littéral. Cette grammaire décrit **bmau v1**. Les mots-clés et types non pris en charge ne sont pas documentés ici.

## Source & compilation

```ebnf
source        = { NEWLINE | COMMENT | META_COMMENT | include | declaration } ;
include       = '#include' STRING ;
```

- **Top-level** : seulement `let`, `alias`, `func`, `@func`, `#include`, commentaires, meta, newline. Le premier token inattendu émet `PARSER_MSG_UNEXPECTED_TOKEN` et **arrête la boucle top-level** (le reste du fichier n'est pas parsé). 
- `#include` est un `COMPIL_TOK`, **pas un statement de fonction**. Le chemin est un `LIT_STRING` (guillemets doubles) ; il est résolu par `Parser.include_handler` puis `Lexer.include`. Un chemin relatif, ou un nom simple sans `master.getFull_linkLibPath`, est résolu sous `pathFolderMain`. `Lexer.include` gère les boucles (`TOK_MSG_INCLUDE_LOOP`), les erreurs de lecture (`TOK_MSG_READ_ERROR`) et évite de relire un fichier déjà vu. `PARSER_MSG_INCLUDE_UNRESOLVED` est déclaré mais **non émis** en v1.0. 

## Déclarations

```ebnf
declaration   = let_decl | alias_decl | func_decl ;

let_decl      = 'let' IDENT
                [ ':' TYPE ]
                [ address ]
                [ '=' value ]
                [ ';' ]
                [ META_COMMENT ] ;                  (* forme canonique *)
address       = ( '@' | '@link' ) ( STRING | IDENT ) ;
value         = literal | IDENT ;                   (* valeur SIMPLE, pas expression *)

alias_decl    = 'alias' IDENT '=' expression [ META_COMMENT ] ;

func_decl     = 'func' IDENT '(' ')'
              | '@func' IDENT '(' expr ')' ;             (* interruption: condition d'entree *)
                '{' { func_item } '}' ;
func_item     = statement | let_decl | COMMENT | META_COMMENT | NEWLINE | ';' ;
```

- `let` global + local. `INPUT`/`OUTPUT` interdits en local (`FORBIDDEN_LOCAL_TYPE_UIDS`) ; `bitField` est autorisé en local. `let` global **sans initialisation `=`** : un `let` global avec `=` est accepté par le parser mais rejeté par l'analyse (`PARSER_MSG_GLOBAL_INIT`). L'initialisation d'un global se fait dans une fonction (`bm__main`). 
- **Forme canonique seulement** : `parse_let_var_declaration` est permissif. Les champs `:`/`@`/`=` peuvent apparaître dans n'importe quel ordre, les doublons sont acceptés (le dernier gagne), `let x` sans champ est accepté, et un seul `;` est admis. Une déclaration tient sur une seule ligne logique : un newline ou un token de ligne suivante la termine. Après un `;` ou un premier meta, seuls commentaires/meta/`;` sont acceptés avant la fin de ligne, sinon `PARSER_MSG_META_POSITION`. 
- `value` est **un seul token** (`literal` ou `IDENT`), pas une expression. `null` est un `IDENT` ordinaire (voir Littéraux). 
- `alias` accepte une expression complète (`parse_expression`), pas seulement une chaîne. Un meta après l'expression est consommé et ignoré. **Pas de `;` après un alias** : le `;` provoque `PARSER_MSG_UNEXPECTED_TOKEN` et arrête le top-level. Le resolver gère alias indéfini (`PARSER_MSG_ALIAS_UNDEFINED`), cycle (`PARSER_MSG_ALIAS_CYCLE`) et doublon (`PARSER_MSG_ALIAS_DUPLICATE`). 
- `func` / `@func` : pas de valeur ni de type de retour, pas de contrôle de flux, pas d'appel de fonction dans les expressions.
- **Quatre catégories** (détail : `docs/11_fonctions.md`) :
  - `func bm__main()` → `FUNC_KIND_MAIN`, exactement une ;
  - `func bm__firstCycle()` → `FUNC_KIND_FIRST_CYCLE`, au plus une ;
  - `@func <nom>()` → `FUNC_KIND_EVENT`, nom unique ;
  - `func <nom>()` (tout autre nom) → `FUNC_KIND_SIMPLE`, réservée et non générée en v1.
- `@func` est un **token unique** (`@func`, pas `@` puis `func`). `@func` est interdit sur `main`/`firstCycle` ; le préfixe `bm__` est interdit hors `bm__main`/`bm__firstCycle`.
- **Aucun paramètre** : toutes les fonctions s'écrivent `(...)` vide. `cond_event` n'existe plus ; une liste de paramètres non vide (ou une forme positionnelle) est refusée (`PARSER_MSG_SPECIAL_FUNC_SIGNATURE`).
- Les **doublons** (`bm__main` ×2, `bm__firstCycle` ×2, deux `@func` de même nom) sont refusés. 
- **Corps** : les `{`/`}` imbriqués sont consommés comme marqueurs de profondeur et leur contenu est parsé comme des `func_item` ; il n'y a pas de production `block` distincte. Un `}` manquant donne `PARSER_MSG_UNCLOSED_FUNCTION`. 
- `@`/`@link` adresse `STRING`/`IDENT` ; la forme de l'adresse est contrôlée par le core (`check_adressFormat`) quand un `master` est présent, sinon `check_adresses` ne fait rien. 

## Statements (dans `func`)

```ebnf
statement     = event_block | assignment | let_decl | NEWLINE | ';' ;

event_block   = expression '--->' action_block ;
action_block  = action_seq ( ';' | NEWLINE )
              | '{' { action | NEWLINE | ';' } '}' ;
action_seq    = [ action { action } ] ;               (* actions non séparées acceptées *)
action        = ( 'SET' | 'RESET' | 'ASSIGN' ) target
              | target '++'                       (* compteur +1, dans un bloc ?v?nementiel *)
              | target '--'                       (* compteur -1, dans un bloc ?v?nementiel *)
              | 'START_TIMER' target               (* d?marre une temporisation TON/TOF/TP, bloc ?v?nementiel *)
              | 'RESET_TIMER' target               (* remet ? z?ro une temporisation, bloc ?v?nementiel *)
              | target assign_op expression
              | target ;                              (* condition ---> target : ASSIGN implicite *)
assignment    = expression assign_op expression ;
assign_op     = '=' | '+=' | '-=' | '*=' | '/=' | '%='
              | '&=' | '|=' | '^=' | '<<=' | '>>=' ;
target        = primary ;
```

- **Les `SET`/`RESET`/`ASSIGN` nus ne sont pas des statements** : `SET x;`, `RESET x;`, `ASSIGN x;` seuls sont rejetés (`PARSER_MSG_EXPECTED_VALUE` puis `PARSER_MSG_UNEXPECTED_TOKEN`). Ils ne sont valides qu'après `--->`. 
- **Bloc d'actions** : `A ---> ;` et `A ---> { }` sont accept?s (liste vide). Hors accolades, `make_event_block` accepte **plusieurs actions** avant le premier `;`/newline (`A ---> SET x SET y;`), puis s'arr?te sur ce s?parateur. Dans `{ ... }`, les `;`/newlines sont consomm?s et ignor?s.
- `A ---> x` cr?e une `ActionNode` `UID_ASSIGN` (assignation implicite), pas un `AssignNode`. `A ---> SET x`, `A ---> RESET x`, `A ---> ASSIGN x`, `A ---> x = e` sont valides.
- **Compteurs** (`COUNTER`) : actions **uniquement dans un bloc ?v?nementiel**. `cond ---> c++;` (`UP_COUNT`), `cond ---> c--;` (`DOWN_COUNT`), `cond ---> c = n;` (preset litt?ral entier 0..999), `cond ---> c = 0;` (remise ? z?ro).
- **Temporisations** (`TON`/`TOF`/`TP`) : actions **uniquement dans un bloc ?v?nementiel**. `cond ---> START_TIMER t;` d?marre selon le type d?clar? ; `cond ---> RESET_TIMER t;` remet ? z?ro. Membres : `t.PT = T#5s;` (litt?ral `T#`), `t.Q` (bool, lecture seule), `t.ET` (temps ?coul?, lecture seule). La temporisation nue vaut `Q`. Pas de membre `IN`. `Q`/`ET` en ?criture rejet?.
- **Edges** : `RISING_EDGE x ---> ...` / `FALLING_EDGE x ---> ...` = `UnaryOperationNode` pr?fixe en racine directe de condition uniquement (v1) ; voir `Examples/Edge_simpleV0`.

- **Assignation de statement** : `parse_statement` parse d’abord une expression, puis un `assign_op` éventuel. L'assignation **n'est pas une expression** : `a = b = c` n'est pas supporté (`EXPECTED_VALUE`/`UNEXPECTED_TOKEN`). Le parser **ne vérifie pas la lvalue** : `1 = 2`, `(a) = 1`, `a + b = 1` passent le parsing et le contrôle de types. 
- `let` dans un corps de fonction est intercepté par la boucle de `parse_function` avant `parse_statement` ; `parse_statement` seul n'accepte que `event_block` et `assignment`. 
- Séparateurs `;` et `NEWLINE` : ils terminent les statements/actions ; le parser les consomme et les ignore ensuite. L'indentation n'est pas significative. 
- Exemples valides : `cond ---> ASSIGN x`, `cond ---> SET x`, `cond ---> RESET x`, `cond ---> x = e`, `cond ---> x`, `cond ---> { SET x; SET y; }`, `A ---> SET x SET y;`, `A = e;`. 
- **Pas** : `SET x;` seul, `RESET x;` seul, `ASSIGN x;` seul, `a = b = c`, `f(1)` (appel), `a[0]` (indexation), `1..2` (range). 

## Types & cohérence

```ebnf
TYPE = 'int8_t' | 'int16_t' | 'int32_t' | 'int'
     | 'uint8_t' | 'uint16_t' | 'uint32_t'
     | 'float' | 'bool' | 'char' | 'bitField'
     | 'INPUT' | 'OUTPUT' | 'COUNTER' | 'TON' | 'TOF' | 'TP' ;
```

- Types d?clarables de temporisation : `TON`, `TOF`, `TP` (le type fixe le mode). `TIMER` n'est plus d?clarable. `WATCH` est hors v1 (ROADMAP).
- **Locales** : `INPUT`, `OUTPUT`, `COUNTER`, `TON`, `TOF`, `TP` interdits en local ; `bitField` autoris? en local.
- **Litt?ral temporel** : `T#...` (`LIT_TIMER`) est une valeur temporelle utilis?e pour `PT` (et comparable au type de `ET`).
- **Compteurs** : `COUNTER` coh?rent avec les num?riques (preset litt?ral entier 0..999).
- **Temporisations** : une temporisation nue (`TON/TOF/TP`) vaut `Q` en lecture bool?enne. `ET` se convertit en entier par `as INT_MS/SEC/MIN/H`.
- **Pas de conversions implicites g?n?rales**. `LIT_STRING` n'a pas de type.
- Une condition d'event n'est pas vérifiée bool-like ; `x ---> ...` avec `x : int` passe. `SET`/`RESET` sur un littéral (`1 ---> SET 2;`) passe aussi. 

## Expressions

```ebnf
expression    = assign_expr ;                        (* assignation séparée en statement *)
assign_expr   = or_expr ;
or_expr       = and_expr { '||' and_expr } ;                         (* 1 *)
and_expr      = bit_or { '&&' bit_or } ;                             (* 2 *)
bit_or        = bit_xor { '|' bit_xor } ;                            (* 3 *)
bit_xor       = bit_and { '^' bit_and } ;                            (* 3 même niveau *)
bit_and       = equality { '&' equality } ;                          (* 3 même niveau *)
equality      = relational { ( '==' | '!=' ) relational } ;          (* 4 *)
relational    = shift { ( '<' | '>' | '<=' | '>=' ) shift } ;        (* 5 *)
shift         = additive { ( '<<' | '>>' ) additive } ;              (* 6 *)
additive      = multiplicative { ( '+' | '-' ) multiplicative } ;    (* 7 *)
multiplicative= power { ( '*' | '/' | '%' ) power } ;                (* 8 *)
power         = unary { '**' unary } ;                               (* 9 ; gauche-assoc *)
unary         = ( '~' | '!' | '+' | '-' | '++' | '--' ) unary
              | primary ;
primary       = literal | IDENT | '(' expression ')' ;
```

- **Précédence** (faible→fort) `||`(1) `&&`(2) `|`/`^`/`&`(3 même niveau) `==`/`!=`(4) `<`/`>`/`<=`/`>=`(5) `<<`/`>>`(6) `+`/`-`(7) `*`/`/`/`%`(8) `**`(9). **Tout est gauche-associatif**, y compris `**`, via `parse_expression(prec+1)`. **`&`/`|`/`^` ne sont pas séparés comme en C.** 
- Les `assign_op` ne sont **pas** des opérateurs binaires : ils ne participent pas à `parse_expression` et sont traités au niveau statement/action. Pas d'assignation chaînée. 
- Unaires **préfixes uniquement** : `~`, `!`, `+`, `-`, `++`, `--`. Pas de postfixe `x++`/`x--` dans une expression ; le postfixe compteur est traité uniquement au niveau action (`cond ---> x++`). `!` retourne `bool` ; les autres retournent le type de l'opérande. 
- `primary` : littéral, `IDENT`, accès membre `timer.membre` (`.IDENT` après identifiant uniquement, un niveau v1), ou `( expression )`. **Pas d'appel de fonction** (`f(1)`), **pas d'indexation** (`a[0]`), **pas de range** (`..`) ; membre après parenthèses `(t).Q` rejeté.
- `let`/`alias` utilisent `parse_expression` pour leur valeur/expression ; `value` de `let` est plus restrictif (`literal | IDENT`, un seul token). 

## Littéraux

```ebnf
literal = INT | PREFIXED_INT | FLOAT | CHAR | STRING | BOOL ;
INT     = digit { digit } ;                          (* 0/1 UID spéciaux ; PAS de '_' *)
PREFIXED_INT = ('D#'|'B#'|'H#'|'O#')
               ( alnum | '_' ) { alnum | '_' } ;    (* préfixe insensible casse *)
FLOAT   = digit { digit } '.' digit { digit } ;      (* chiffre après '.' ; pas d'exposant *)
BOOL    = 'true' | 'false' ;                         (* sensible à la casse *)
CHAR    = '\'' [ '\\' ] char '\'' ;                  (* un seul caractère *)
STRING  = '"' { char | '\\' char } '"' ;             (* pas newline ; échappement \ *)
```

- **Entiers** : `0`/`1` utilisent `UID_LIT_INT_ZERO/ONE` ; les autres sont internés dynamiquement. Les entiers non préfixés n'acceptent **pas** `_` : `1_000` est `INT(1)` + `IDENT(_000)`. 
- **Préfixés** : payload `isalnum`/`_`, sans validation de chiffres (`B#_`, `B#zz`, `O#99` sont acceptés). Un payload vide (`D#`, `B#`, etc.) émet `TOK_MSG_INVALID_NUMBER` et **aucun token**. Les `_` sont conservés dans le lexème ; ils ne sont retirés que pour la détection `0`/`1`. Tout préfixe dont le payload vaut `0`/`1` utilise `UID_LIT_INT_ZERO/ONE` ; `[~]` `RegValues.initRegister` écrase le texte de ces UID avec le dernier préfixe enregistré (`O#0`/`O#1`), à corriger côté lexer/registre. 
- **Float** : `digit+ '.' digit+`, chiffre obligatoire après `.`, pas d'exposant. `1.` est `INT(1)` + `.` ; `.5` est `.` + `INT(5)`, pas un float. 
- **Bool** : `true`/`false` sont des `LIT_BOOL`, **pas** des `BM_KEYWORD` ; sensibles à la casse (`TRUE`/`FALSE` sont des `IDENT`). La détection booléenne teste un préfixe avant l'identifiant : `trueX`/`falseX` donnent `LIT_BOOL(true)` + `IDENT(X)`, pas un identifiant. `[~]` à corriger ou documenter côté lexer. 
- **Timer** : `T#` composant { [_] composant }, composant = nombre (chiffres et `_` internes bornés par des chiffres) + unité `ms`/`s`/`m`/`h`, ordre strictement décroissant `h > m > s > ms` chaque unité une fois (`T#1h_30m_45s_500ms`) ; un token `LIT_TIMER`, invalides en `TOK_MSG_INVALID_NUMBER`. Préfixe direct uniquement : les formes inversées (`#T`, `#D`, `#B`, `#H`, `#O`) ne sont plus reconnues. La représentabilité sur la cible est contrôlée par le backend, pas par le lexer.
- **Char** : un seul caractère, ou `\` + un caractère ; pas de validation supplémentaire. **String** : `"..."`, échappement `\`, pas de newline réel, chaîne vide acceptée. `LIT_STRING` n'a pas de type ; voir Types. 
- **`null`** : **pas un littéral, pas un mot réservé**. Il tokenise en `IDENT_NAME` et peut servir de nom (`let null : int;` est accepté). 
- **Pas de `null` littéral, pas de type `string`.** 

## Commentaires & méta

```ebnf
COMMENT_LINE  = '//' { not NEWLINE } ;
COMMENT_NETWORK = '/*' { char } '*/' ;               (* NON imbriqué ; premier '*/' *)
META_COMMENT  = '/**' { char } '*/' ;                (* META_COMMENTAIRE ; premier '*/' *)
```

- `//` s'arrête à `\n`/`\r`. `/* ... */` et `/** ... */` s'arrêtent au **premier** `*/` ; ils ne sont **pas imbriqués**. Un commentaire non terminé émet `TOK_MSG_UNTERMINATED` et aucun token. 
- Ordre de reconnaissance : `//`, puis `/**`, puis `/*` ; `/**` est donc un meta, pas un commentaire réseau. 
- `TokenStream` bloque `COMMENT_LINE`, `COMMENT_NETWORK` et `EOF` ; `META_COMMENTAIRE` est **propagé**. Le parser accepte les meta au top-level, dans le corps de fonction, dans `let` et après un `alias` ; pas dans une expression générale. 

## Identifiants & mots réservés

```ebnf
IDENT = (alpha|'_') { alnum|'_' } ;                  (* sensible à la casse *)
```

- `alpha`/`alnum` = `str.isalpha()`/`str.isalnum()` Python (Unicode), pas seulement ASCII. 
- **Réservés `BM_KEYWORD` utiles aux productions documentées** : `alias let func ASSIGN SET RESET`, `uint8_t uint16_t uint32_t int8_t int16_t int32_t int bool char float`, `INPUT OUTPUT`, `bitField`. 
- **COMPIL** `#include`, `EOF`. **Opérateurs** `@`, `@link`, `--->`, etc. 
- `true`/`false` ne sont pas dans `BM_KEYWORD` mais sont des `LIT_BOOL` (donc pas des identifiants) ; `TRUE`/`FALSE` sont des identifiants. 
- `null` **n'est pas réservé** : c'est un `IDENT` ordinaire. 

## Séparateurs & espaces

- ` `, `\t`, `\r` ignorés ; `\n` produit `UID_NEWLINE` (`DELIMITER`) et est **significatif**. Indentation **non significative**. 
- `;` sépare les statements/actions ; `NEWLINE` termine un `let` et une liste d'actions non accoladée ; dans `{ ... }`, les `;`/newlines sont ignorés. 
- Délimiteurs tokenisés : `,` `:` `.` `..` `(` `)` `[` `]` `{` `}`. Les `[` `]` ne servent à aucune production (pas d'indexation) ; `.` n'apparaît que dans les floats ; `..` n'est utilisé par aucune production (pas de range). 
- `@`/`@link` pour les adresses ; `--->` pour les blocs d'événements. 

## Cas d'erreur que le lexer/parser rejette ou signale

- **Lexer** : `TOK_MSG_UNKNOWN_CHAR` (caractère non reconnu, avancée de 1), `TOK_MSG_UNTERMINATED` (chaîne/char/commentaire non fermé), `TOK_MSG_INVALID_NUMBER` (**payload vide** après un préfixe), `TOK_MSG_INCLUDE_LOOP`, `TOK_MSG_READ_ERROR`. 
- **Parser (syntaxe)** : `PARSER_MSG_EXPECTED_TOKEN`, `PARSER_MSG_UNEXPECTED_TOKEN`, `PARSER_MSG_EXPECTED_IDENT`, `PARSER_MSG_EXPECTED_TYPE`, `PARSER_MSG_EXPECTED_VALUE`, `PARSER_MSG_EXPECTED_EQ`, `PARSER_MSG_EXPECTED_ADDRESS`, `PARSER_MSG_EXPECTED_INCLUDE_PATH`, `PARSER_MSG_META_POSITION`, `PARSER_MSG_UNCLOSED_FUNCTION`, `PARSER_MSG_INVALID_UID`, `PARSER_MSG_TREE_INVALID`. 
- **Analyse (post-parse)** : `PARSER_MSG_GLOBAL_INIT` (global `let` avec `=`), `PARSER_MSG_LOCAL_TYPE_FORBIDDEN` (types interdits en local), `PARSER_MSG_EXPECTED_ADDRESS` (adresse refusée par le core), `PARSER_MSG_ALIAS_UNDEFINED`, `PARSER_MSG_ALIAS_CYCLE`, `PARSER_MSG_ALIAS_DUPLICATE`, `PARSER_MSG_EXPRESSION_TYPE_UNKNOWN`, `PARSER_MSG_EXPRESSION_TYPE_MISMATCH`, `PARSER_MSG_SPECIAL_FUNC_SIGNATURE` (signature de fonction, nom réservé, `cond_event`). 
- **Rejets/limites confirmés** : `SET x;`/`RESET x;`/`ASSIGN x;` nus ; `alias x = 1;` (le `;` arrête le top-level) ; `a = b = c` ; `f(1)` ; `a[0]` ; `1..2` ; `D#`/`B#`/`H#`/`O#` sans payload ; `let` global avec `=` ; types locaux interdits ; `char` vs numérique ; `PARSER_MSG_META_POSITION` après `;`/meta dans un `let` ; paramètres de fonction et `cond_event`.
- **Non rejetés malgré l'apparence** : `let x : char = 1;`, `let x : int = "abc";`, `1 = 2`, `1 ---> SET 2;`, `x ---> ...` avec `x : int`.

---

Grammaire de **bmau v1**. Pour les fonctions (les quatre catégories, les règles de corps et les capacités backend), voir [`11_fonctions.md`](11_fonctions.md).
