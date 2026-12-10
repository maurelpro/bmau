## 8. Quand quelque chose ne va pas — les messages d'erreur

Si un programme ne peut pas être compilé, bmau ne s'arrête pas en silence : à la fin de la compilation, il affiche un **rendu final** avec le nombre de problèmes trouvés, puis un message par problème indiquant le **fichier**, la **ligne**, la **colonne** et, quand il y en a un, le **mot fautif** entre guillemets :

```
rendu final : 1 diagnostic(s)
fichier=mon_programme.bm ligne=5 colonne=5 lexeme='btn'
```

Il n'y a que trois familles de problèmes possibles, en langage simple :

1. **La lecture du texte** — un caractère inconnu, un texte commencé mais jamais terminé, un nombre mal formé, une inclusion qui tourne en boucle ou introuvable.
2. **La compréhension du programme** — un mot qu'on ne reconnaît pas, un élément attendu mais absent, deux types qui ne vont pas ensemble, une règle non respectée (par exemple vouloir écrire dans une sortie temporelle en lecture seule).
3. **La préparation pour l'automate** — une adresse invalide pour la cible choisie, un preset hors plage ou impossible à représenter pour cet automate, une extension de fichier de table refusée par le backend.

Chaque message porte aussi un **code** (par exemple `PARSER_MSG_EXPRESSION_TYPE_UNKNOWN`), destiné aux développeurs : il dit exactement quelle règle a été vérifiée. Avec `[options] dev = true` dans le `conf.toml`, les préfixes techniques d'origine s'affichent à la place des noms simples.

Pour les développeurs : tous ces codes sont **déclarés** dans les fichiers `*_msg.py` — `src/bm_lexer/lex_msg.py` (lecture du texte), `src/bm_parser/parse_msg.py` (compréhension du programme), et le fichier `backend_msg.py` de chaque backend (préparation pour l'automate). Ajouter un nouveau message d'erreur commence toujours par y déclarer son code.

### 8.1 Les erreurs de fonctions

Les fonctions ont leurs propres messages, en langage simple :

- **Signature invalide** — une fonction `bm__main`, `bm__firstCycle` ou `@func` reçoit un paramètre, ou une ancienne forme `cond_event` est utilisée. Code : `PARSER_MSG_SPECIAL_FUNC_SIGNATURE`.
- **Nom réservé mal utilisé** — un nom `bm__…` autre que `bm__main`/`bm__firstCycle`, ou `@func` appliqué à `main`/`firstCycle`.
- **Doublon** — deux `bm__main`, deux `bm__firstCycle`, ou deux fonctions du même nom.

Le message indique le fichier, la ligne, la colonne et le nom en cause. Voir
[`11_fonctions.md`](11_fonctions.md).
