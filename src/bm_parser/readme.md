# bm_parser — fichiers

| Fichier | Rôle |
|---|---|
| `parseTree_func.py` | Parsing seul de l'arbre : consomme les tokens et fabrique les nœuds `bm_AST`. |
| `parser_map.py` | Classifications `TokenDef`, validation des UID et règles/cohérence. |
| `parserAnalyserTree.py` | Analyse de l'arbre et des nœuds ; diagnostics propres et appel au resolver. |
| `parser_resolver.py` | Correction post-parse : alias `#define` et résolution de type d'expression. |
| `parser.py` | Chef d'orchestre : lexer, parsing, arbre, analyse, resolver, diagnostics. |
| `parse_msg.py` | Codes de diagnostics du parser. |
| `readme.md` | Liste des fichiers du module. |
| `extra.txt` | Règles, fonctionnement, grammaire, contraintes et journal ; tout sauf la liste des fichiers. |

Depuis `Examples/Counter_simpleV0`, `parse_action` reconnaît le postfixe compteur `++`/`--` (`POSTFIX_COUNT_DIRECTIONS` → `UID_UP_COUNT`/`UID_DOWN_COUNT`) et `are_types_coherent` accepte `COUNTER` ↔ `NUMERIC_TYPES`.


## Conversion `as` / types
- `expr as Type` parse en `AsNode(value, uid_type_target)` (`KN.UID_AS_NODE`).
- Cible valide : type connu ou orienteur timer `INT_MS/INT_SEC/INT_MIN/INT_H` (nom, jamais type declarable).
- `timer as INT_MS|INT_SEC|INT_MIN|INT_H` autorise (resultat entier). `timer as int` sans orienteur => `PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED`.
- `int <-> float` explicite autorise. `bool <-> int` explicite : warning. Autres incompatibles => `PARSER_MSG_AS_INCOMPATIBLE`.
- `COUNTER` compare/assigne avec entier : accepte comme int mais `PARSER_MSG_COUNTER_INT_WARNING`.
- Timer nu (TON/TOF/TP) en contexte numerique : warning `PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED` (defaut INT_MS). Valeur temporelle (`ET`/`PT`) en contexte numerique direct : erreur `PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED` (conversion explicite requise via `as INT_MS/SEC/MIN/H`).

## Temporisations / compteurs (TL-030)
- Types declarables : `TON`, `TOF`, `TP` (mode porte par le type). `TIMER` n'est plus declarable.
- Membres timer : `PT` (ecriture litteral `T#` uniquement), `Q` (lecture bool), `ET` (lecture temps). `IN` supprime. `Q/ET` en ecriture => `PARSER_MSG_TIMER_MEMBER_READONLY`. Membre inconnu => `PARSER_MSG_TIMER_MEMBER_UNKNOWN`.
- Timer nu = `Q` (bool). `PT` non-litteral `T#` => `PARSER_MSG_TIMER_PRESET_LITERAL_EXPECTED`.
- Actions timer : `START_TIMER <timer>` / `RESET_TIMER <timer>` uniquement dans un bloc evenementiel (`cond ---> ...`). Hors bloc => `PARSER_MSG_TIMER_ACTION_OUTSIDE_EVENT`.
- Cible action timer invalide => `PARSER_MSG_TIMER_ACTION_TARGET_INVALID`.
- Compteur (`++/--`, preset `c = <lit>`) : uniquement dans un bloc evenementiel. Hors bloc => `PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT`.

## Fonctions / @func (TL-026)
- `func bm__main()` -> `FUNC_KIND_MAIN` (OB1). Sans parametre.
- `func bm__firstCycle()` -> `FUNC_KIND_FIRST_CYCLE` (OB100). Sans parametre.
- `@func <nom>()` (token `UID_AT_FUNC`) -> `FUNC_KIND_EVENT` (interruption). Aucun parametre, aucun `cond_event`, corps standard.
- `func <nom>()` (sans `@`) -> `FUNC_KIND_SIMPLE` (reservee, aucun codegen v1).
- Listes AST (TreeProject) : `list_main_functions()`, `list_first_cycle_functions()`, `list_event_functions()`, `list_simple_functions()` ; getters `getMainFuncNode()`, `getFirstCycleFuncNode()`, `getlistEventFuncNode()`. Pas d'inference, pas de `[2:]`.
- Diagnostics : `PARSER_MSG_SPECIAL_FUNC_SIGNATURE` (signature/parametres/parentheses), `PARSER_MSG_RESERVED_FUNC_NAME` (nom reserve/prefixe `bm__` interdit selon kind), `PARSER_MSG_DUPLICATE_FUNC_NAME` (doublon, toutes categories). `cond_event` n'est plus un parametre special.
- Corps de fonction : grammaire standard ; `SET`/`RESET`/`ASSIGN` nus restent rejetes (`PARSER_MSG_EXPECTED_VALUE` / `PARSER_MSG_UNEXPECTED_TOKEN`).
