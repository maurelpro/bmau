## 11. Les fonctions

Un programme bmau est fait de **fonctions**. Chaque fonction est un bloc de logique
nommé, délimité par des accolades `{ … }`. Il existe **quatre catégories** de
fonctions, reconnaissables à leur en-tête :

| En-tête | Catégorie | Rôle | Bloc automate (Siemens) | Ordre / unicité |
| --- | --- | --- | --- | --- |
| `func bm__main()` | principale | s'exécute à **chaque cycle** | OB1 | exactement **une** |
| `func bm__firstCycle()` | démarrage | s'exécute **une fois** au démarrage | OB100 | **au plus une** |
| `@func <nom>()` | interruption | fonction événementielle appelée par le backend / l'automate | capacité `event_functions` | nom **unique**, aucun paramètre |
| `func <nom>()` | simple | fonction ordinaire, **réservée** : non générée en v1 | capacité `simple_functions` | nom **unique**, aucun paramètre |

> En v1, seules `bm__main`, `bm__firstCycle` et les fonctions d'interruption
> `@func` ont un rôle d'exécution. Une fonction simple `func <nom>()` est
> reconnue mais **laissée de côté** par la génération (avertissement non
> bloquant).

### 11.1 `func bm__main()` — la fonction principale

C'est le cœur du programme : elle s'exécute à chaque cycle de l'automate.
Elle ne prend **aucun paramètre** et il ne peut y en avoir **qu'une seule**.

```bm
#include "vars.bm"

func bm__main() {
    /** === DÉMARRAGE MOTEUR M1 === */
    btn_M1 ---> {
        SET motor_M1;
    }

    /** === DÉFAUT THERMIQUE === */
    therm_M1 ---> {
        RESET motor_M1;
        alarme = true;
    }
}
```

### 11.2 `func bm__firstCycle()` — le démarrage

Elle s'exécute **une seule fois**, au premier cycle (démarrage de l'automate).
Elle sert à initialiser des valeurs ou à armer un défaut. Aucun paramètre, et
**au plus une** par programme.

```bm
func bm__firstCycle() {
    compteur_defaut = 0;
    alarme = false;
}
```

### 11.3 `@func <nom>()` — une fonction d'interruption

Une fonction d'interruption est une fonction **événementielle** : c'est le
backend / l'automate qui décide quand l'appeler. Elle ne prend **aucun
paramètre** — en particulier **pas de `cond_event`** — et son nom doit rester
unique.

```bm
/** === INTERRUPTION : ARRÊT D'URGENCE ===*/
@func arret_urgence(btn_urgence) {
    SET defaut;
    RESET motor_M1;
}

func bm__main() {
    btn_M1 ---> SET motor_M1;
}
```

Le mot-clé `@func` est un **token unique** : il s'écrit d'un seul tenant
(`@func`), et non `@` puis `func`. On ne peut pas l'appliquer à `main` ou à
`firstCycle`.

### 11.4 `func <nom>()` — la fonction simple (réservée en v1)

Une fonction préfixée par `func` mais qui n'est ni `bm__main` ni
`bm__firstCycle` est une **fonction simple**. En v1 elle est **réservée** : elle
est acceptée à la lecture, mais **aucun code n'est généré** pour elle. Le
compilateur émet un **avertissement non bloquant** et l'ignore.

```bm
func calcul_seuil() {
    seuil = consigne * 2;
}
```

### 11.5 Les règles du corps

Le corps d'une fonction suit la **grammaire standard** du langage :

- des **assignations** : `x = y + 1;` ;
- des **blocs événementiels** : `condition ---> actions ;` (y compris les
  accolades `{ … }` et l'imbrication) ;
- des **déclarations locales** : `let x : int;` ;
- des commentaires et méta-commentaires.

En revanche, les actions **nues** `SET` / `RESET` / `ASSIGN` **ne sont pas des
instructions** : elles ne valent qu'**après `--->`**. Ceci est faux dans **tout**
corps de fonction, y compris une fonction d'interruption :

```bm
func bm__main() {
    SET motor_M1;          // INTERDIT : action nue hors --->
    btn_M1 ---> SET motor_M1;  // correct
}
```

### 11.6 Noms réservés et doublons

- `bm__main` et `bm__firstCycle` sont **réservés** : ce sont les seuls noms
  autorisés avec le préfixe `bm__`.
- Le préfixe `bm__` est **interdit pour tout autre nom** (`bm__autre`).
- `@func` est **interdit** sur `main` et `firstCycle`, et doit avoir une condition d'entr?e.
- Les noms de fonctions doivent être **uniques** : deux `bm__main`, deux
  `bm__firstCycle`, ou deux `@func` du même nom sont refusés.
- Une fonction d'interruption ou une fonction simple ne prend **aucun
  paramètre**.

### 11.7 Ce que le backend doit déclarer

La génération dépend des capacités du backend, lues dans `describe()` :

- `event_functions` : le backend sait-il générer les fonctions `@func` ?
- `simple_functions` : le backend sait-il générer les fonctions simples ?

Si une capacité est **absente** ou **fausse**, la fonction correspondante est
**ignorée** avec un **avertissement non bloquant** : le programme compile
quand même, et le reste (dont `bm__main`) est généré normalement. Aucun échec
n'est forcé.

### 11.8 Diagnostics attendus

| Situation | Diagnostic |
| --- | --- |
| `bm__main`/`bm__firstCycle` avec un paramètre | `PARSER_MSG_SPECIAL_FUNC_SIGNATURE` |
| `@func` avec un paramètre (dont `cond_event`) | `PARSER_MSG_SPECIAL_FUNC_SIGNATURE` |
| `cond_event` utilisé dans une fonction | `PARSER_MSG_SPECIAL_FUNC_SIGNATURE` |
| Nom réservé mal utilisé (`bm__autre`, `@func main`, …) | diagnostic explicite de signature, avec le nom et la ligne |
| Doublon (`bm__main` ×2, `@func` ×2, …) | diagnostic explicite de doublon, avec le nom et la ligne |

Le message indique toujours le **fichier**, la **ligne**, la **colonne** et le
**nom** en cause.

### 11.9 Chemins relatifs et `--pathBackend`

Le dossier du `main.bm` sert de base aux chemins relatifs : un `--conf` ou un
`--out` relatif est cherché **à côté du `main.bm`**, et un `conf.toml` local y
est utilisé par défaut. L'option `--pathBackend` (alias exact de
`--backend-path`) teste un backend **sans l'installer** ; un chemin relatif y
est résolu depuis le dossier d'invocation. Voir
[`1_utiliser_bmau.md`](1_utiliser%20bmau.md).
