# bm_AST

Dossier de l’arbre syntaxique abstrait du compilateur `bmau`. Il porte les nœuds AST réels et la construction incrémentale de l’arbre du projet. Ce README reste volontairement court : il décrit le dossier, son état actuel et les conventions à garder.

## Rôle du dossier

- `node.py` : définitions des nœuds AST réels. Ces nœuds sont les **charges utiles** qu’un arbre de construction enveloppe, sans que la hiérarchie du projet soit déduite d’eux.
- `ast_treeBuilder.py` : implémentation `ItemTree` + `BuilderTree`, construction incrémentale, repère `parent + "-" + index`, racine `Programme`, sentinelle `REPERE_RACINE=""`, aucune notion de portée ni résolution de noms.
- `README.md` : présente le dossier et sera mis à jour en continu.

## Contenu actuel

- `node.py` : module importable. `itemNode` est la base commune de tout nœud AST réel ; sous-types `ActionNode`, `LetVarNode`, `AliasVarNode`, `LitteralNode`, `AssignNode`, `EventBlock`, `UnaryOperationNode`, `BinaryOperationNode`, `FunctionNode`, `MemberAccessNode`, `AsNode`. `Span` vient de `src.bm_lexer.tok_def.Span`. `KN` contient les UIDs de types de nœuds, distincts des UIDs de tokens. `uid_adress` renommé `uid_address`; `metaCommentaire` renommé `meta_commentaire`; `slf` corrigé; `self.uid` corrigé en `uid_node`. Question d’origine répondue en tête de fichier. `ActionNode` porte `uid_action` (`SET`, `RESET`, `ASSIGN`, `UP_COUNT`, `DOWN_COUNT`, `START_TIMER`, `RESET_TIMER`, …) et `target`. Compteur : `UP_COUNT`/`DOWN_COUNT`. Timer `TON`, `TOF`, `TP`. `START_TIMER`, `RESET_TIMER`. `AliasVarNode` contient un `listExp`, donnée interne du nœud AST, pas une liste d’enfants `ItemTree`.
- `MemberAccessNode` : `uid_node=KN.UID_MEMBER_ACCESS_NODE=11`, `object`, `member`, accès `object.member`. `member` est un `itemNode` `IDENT_NAME`, `object` un `itemNode` identifiant objet/timer ; **aucun nouveau champ**. Membres `timer.PT`, `timer.Q`, `timer.ET`. Timer nu = `Q`. `Q`/`ET` lecture seule. `PT`. Pas de membre `IN` écrivable. Pas de `PREV`.
- `AsNode` : `uid_node=KN.UID_AS_NODE=12`, `value` expression, `uid_type_target` UID type cible, `spanStart`, `spanEnd` hérités `itemNode`. Conversion `value as type`. Pas de `kind_node` renumérotation ; `UID_AS` token lexer séparé. `AsNode` `haveBranch=false` recommandé `BuilderTree.addNode`. Pas de sémantique conversion ici.
- `ItemTree` / `BuilderTree` implémentés dans `ast_treeBuilder.py`.
- **DECISION D5 — edges** : `UnaryOperationNode(operator=UT.UID_RISING_EDGE|UT.UID_FALLING_EDGE, operand, is_prefix=True)` **suffit** ; pas de nœud edge dédié, pas de `KN.*` nouveau. `RISING_EDGE`/`FALLING_EDGE` orthographes `task_Agent.txt`. `UID_RISING_EDGE`/`UID_FALLING_EDGE` appartiennent au lexer/`uid_tok`, pas à `kind_node.py`; `UID_*` numériques en dur interdits. `operand` complet conservé ; `RISING_EDGE`/`FALLING_EDGE` préfixes. Sémantique edge (`FP`/`FR`, mémoire front, restrictions) hors `bm_AST`. `UID_RISING_EDGE`/`UID_FALLING_EDGE` pas créés ici.
- `MemberAccessNode` `haveBranch=false` avec `BuilderTree.addNode` ; peut aussi être `ItemTree` conteneur si explicitement `openBranch`, mais `object`/`member` restent **payload**, pas enfants `ItemTree`. `BuilderTree.walk`, `TreeProject`, `BuilderTree.renderer` traversent l’`ItemTree` et rendent `MemberAccessNode(object=..., member=...)`. `TreeProject` indexe le `MemberAccessNode`, pas les `itemNode` payload `object`/`member` comme `_items` séparés. Rien perdu.
- `AsNode` feuille `BuilderTree.addNode`, repère normal. `ItemTree` conteneur explicitement `openBranch` possible, mais `value` reste payload, pas enfant `ItemTree`. `BuilderTree.walk`, `TreeProject`, `BuilderTree.renderer`, `tree`, `flat`, `itemNode.__repr__` rendent `AsNode(value=..., uid_type_target=...)`. Aucune perte.
- `TreeProject` lecture seule implémentée dans `treeProject.py`. `BuilderTree.renderer(str_path=...)` écrit `tree` + `flat`. `MemberAccessNode`, `AsNode` héritent `itemNode.__repr__`.
- `FunctionNode.func_kind`. `FUNC_KIND_MAIN = 0`, `FUNC_KIND_FIRST_CYCLE = 1`, `FUNC_KIND_EVENT = 2`, `FUNC_KIND_SIMPLE = 3`. `FUNC_KIND_SIMPLE`. `FUNC_KIND_*`. Le parser pose `func_kind`, pas l'AST par index. `func_kind`.
- `TreeProject`. `list_functions()`. `list_main_functions()`. `list_first_cycle_functions()`. `list_event_functions()`. `list_simple_functions()`. Filtrer par `func_kind`, conserver ordre source, ne pas muter. `getMainFuncNode`. `getFirstCycleFuncNode`. `getlistEventFuncNode`. no `[2:]`.
- `getMainFuncNode()`. `FUNC_KIND_MAIN`. `getFirstCycleFuncNode`. `FUNC_KIND_FIRST_CYCLE`. `getlistEventFuncNode`. `list_event_functions`. `getlistEventFuncNode`. `getFirstCycleFuncNode`. `getMainFuncNode`. `None`. no static.
- Fonctions. `func bm__main`. `func bm__firstCycle`. `@func <nom>()`. `func <nom>()`. no `cond_event`. no `@`.
- `bm__main`. `bm__firstCycle`. `bm__{name_func}` eventual. Convention `func bm__main()`. `func bm__firstCycle()`. `@func`. `FUNC_KIND_MAIN`. `FUNC_KIND_FIRST_CYCLE`. `FUNC_KIND_EVENT`. `FUNC_KIND_SIMPLE`.
- `INDEX_MAIN_FUNC_NODE`, `INDEX_FIRST_CYCLE_FUNC_NODE`. lecture seule. no mutation.
- Aucun test, golden, module annexe ni dossier `tests/` n’est créé ici.

## Work on bm_AST Node

Cette section correspond au travail courant sur `src/bm_AST/node.py` et `src/bm_AST/ast_treeBuilder.py`.

### `ItemTree`

Unité élémentaire de l’arbre. Elle enveloppe un `node` AST réel pour lui donner une place stable. Champs essentiels : `repere`, `haveBranch`, `node`. Caches dérivés possibles : `parent`, `children`, `closed`. `repere` est immuable et unique ; `haveBranch=false` signifie feuille sans enfant ; `haveBranch=true` signifie conteneur, éventuellement vide. Un item ne connaît que son propre repère, celui de son parent et ceux de ses enfants directs.

### `BuilderTree`

Constructeur de l’arbre complet du projet. Il garde une **branche courante**, toujours un `ItemTree` avec `haveBranch=true`, et construit l’arbre de proche en proche dans l’ordre de lecture du source. Opérations principales : `init`, `reset`, `finish`, `addNode`, `openBranch`, `quitBranch`, `currentBranch`, `currentRepere`, `nextChildIndex`, `getByRepere`, `parentOf`, `ancestorsOf`, `root`, `isEmpty`, `walk`, `validate`. `addNode` ajoute une feuille sans changer la branche courante ; `openBranch` ajoute un conteneur et le rend courant ; `quitBranch` ferme le conteneur courant et remonte d’un niveau, erreur à la racine ; `finish` vérifie toutes les branches fermées et la racine unique, puis retourne la racine.

### Le repère

Le **repère** est la source de vérité unique de position et de hiérarchie. Forme `parent + "-" + index`, `index` 1-based ; séparateur unique `-`. Enfants de racine `Programme` : `1`, `2`, …, `10`, …. Enfants de `10` : `10-1`, `10-2`, …. `10-1` + `1` → `10-1-1`. Racine `Programme` : `haveBranch=true`, pas de parent, sentinelle documentée `REPERE_RACINE=""`. Unicité, auto-description, préfixes significatifs, stabilité, traçabilité. `parentOf` / `ancestorsOf` se déduisent par découpage sur `-`. Les repères ne sont jamais réutilisés ; les indices ne reculent pas ; `parent`, `children`, caches ne sont que des dérivés. `parent_repere`, `decl_repère`, `use_repère` s’expriment par repères.

## Conventions propres au dossier

- `bm_AST` reste isolé : pas d’accès fichier direct, pas de backend, pas de CLI, pas de module hors périmètre.
- Lecture/écriture éventuelle via `bm_utils.fileManag`, mais ce dossier ne crée pas de module utilitaire concurrent.
- Lire `procedure.md` à la racine avant toute création de fichier.
- 1 fichier par prompt, diff minimal, validation explicite avant la suite, rapport court.
- Pas de code superflu ; pas de test ; pas de golden ; pas de `tests/`.
- La hiérarchie se déduit du repère ; pas de structure transverse dans `ItemTree` / `BuilderTree`.

## Mise à jour

Ce README est tenu à jour **en continu** : à chaque ajout, modification, renommage ou suppression dans `src/bm_AST`, à chaque changement d’état de `node.py`, `ast_treeBuilder.py`, `ItemTree`, `BuilderTree`, ou à chaque évolution des conventions de repère, mettre à jour la section concernée avant de s’arrêter. Le contenu décrit l’état réel, pas l’intention.
