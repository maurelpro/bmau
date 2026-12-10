## 3. Déclarations en Bmau

Les déclarations décrivent les symboles du programme : entrées, sorties, mémoires, compteurs, temporisations et constantes. Elles se placent en tête de `main.bm` ou, le plus souvent dans les exemples, dans `vars.bm` inclus par `#include "vars.bm"`.

Pour les symboles, deux mots-clés suffisent :

- `let` : déclare un symbole relié à une adresse de l'automate.
- `alias` : donne un nom à une valeur constante.

### 3.1 `let` — déclarer un symbole

Forme générale :

```bmau
let nom : TYPE @ adresse;
```

Le `@` relie le symbole à une adresse. L'adresse peut être écrite directement entre guillemets ou désignée par un alias.

Exemples pris dans les fichiers d'exemple :

```bmau
// Counter_simpleV0 — vars.bm
let btn_piece   : INPUT @ adr_BtnPiece
let voyant      : OUTPUT @ adr_Voyant
let nbr_counter : COUNTER @ "C0"

// Timer_simpleV0 — vars.bm
let duree         : int @ "MW10"
let consigneDuree : int @ "MW12"

let timer_ton : TON @ "T0"
let timer_tof : TOF @ "T1"
let timer_tp  : TP  @ "T2"


// Ctrl_simpleV1 — vars.bm
let switch_KM1_KM2 : bool @ adress_SwitchKM1KM2

// Ctrl_simpleV0 — main.bm
let btnMarche_M1 : INPUT @ "I0.0";
```

Types rencontrés dans les exemples :

- `INPUT` : entrée physique, lue par le programme.
- `OUTPUT` : sortie physique, pilotée par le programme.
- `COUNTER` : compteur natif (`nbr_counter`).
- `TON` / `TOF` / `TP` : temporisations (le type fixe le mode). Voir `10_temporisations.md`.
- `int` : mot mémoire entier (`"MW10"`, `"MW12"`).
- `bool` : bit mémoire (`"M10.0"`, `"M10.1"`).

Règles :

- Le nom est unique dans le programme.
- `INPUT` est une entrée : elle se lit, elle ne s'écrit pas dans la logique. Les exemples n'écrivent jamais sur une entrée.
- Une sortie (`OUTPUT`) peut être pilotée par `SET`, `RESET`, une affectation ou une action.
- Le `;` final est facultatif dans les déclarations : `vars.bm` n'en met pas, `Ctrl_simpleV0/main.bm` en met. Il vaut mieux garder le même style dans un projet.

### 3.2 `alias` — nommer une constante

`alias` ne crée pas de mémoire : il donne un nom lisible à une valeur. L'alias est remplacé par sa valeur là où il est utilisé.

Trois usages dans les exemples :

**Adresse**

```bmau
alias adr_BtnPiece = "I0.0"

let btn_piece : INPUT @ adr_BtnPiece
```

**Entier**

```bmau
alias seuilDuree = 42

consigneDuree = seuilDuree;
```

**Temporel**

```bmau
alias preset_ton = T#5s
alias preset_tof = T#10s
alias preset_tp  = T#500ms

timer_ton.PT = preset_ton;
timer_tof.PT = preset_tof;
timer_tp.PT  = preset_tp;
```

Dans la sortie générée, `preset_ton` devient `S5T#5S` et `seuilDuree` devient `42` : l'alias n'apparaît pas comme une variable.

Règles :

- Un alias s'écrit `alias nom = valeur` (pas de `@`, pas de `:`).
- La valeur peut être une chaîne d'adresse, un entier ou un temporel (les formes utilisées dans les exemples).
- Un alias s'utilise comme adresse (@ adr_...) ou comme valeur dans une expression ou le membre PT d'une temporisation.
- Un alias n'est pas une entrée/sortie : pour créer un symbole matériel, utiliser `let`.

### 3.3 Littéraux utilisés dans les exemples

- **Adresses** : `"I0.0"`, `"Q0.0"`, `"M10.0"`, `"MW10"`, `"C0"`, `"T0"`.
- **Entiers** : `0`, `5`, `42`.
- **Booléens** : `true`, `false` (et `1` / `0` pour les sorties dans `Ctrl_simpleV1`).
- **Temporels** : `T#5s`, `T#10s`, `T#500ms`. Un temporel commence par `T#`, suivi d'un nombre et d'une unité (`ms`, `s` dans les exemples).
- **Chaînes** : utilisées pour les adresses dans les exemples.

### 3.4 Méta-commentaires

`/** ... */` est un méta-commentaire. Il ne s'exécute pas, mais il est conservé et sert de documentation ou de titre.

Deux usages dans les exemples :

**Titre de réseau, juste avant une action**

```bmau
/** === DEMARRAGE MOTEUR M1 ===*/
btn_M1 ---> {
    SET motor_M1;
}
```

La sortie générée contient alors :

```text
NETWORK
TITLE = "DEMARRAGE MOTEUR M1"
```

Les `===` sont décoratifs : seul le texte devient le titre du réseau.

**Documentation d'une déclaration**

```bmau
let btnMarche_M1 : INPUT @ "I0.0"; /** Bouton de marche du moteur M1 */
```

Règles et rôle :

- `/**` ouvre le méta-commentaire, `*/` le ferme.
- Placé juste avant un réseau (action ou affectation), il donne son titre au réseau dans la sortie générée.
- Placé après une déclaration, il documente le symbole dans le source.
- `//` est un commentaire simple, ignoré ; `/** ... */` est le méta-commentaire qui sert de titre ou de documentation.
- Un méta-commentaire n'est pas une instruction : il ne modifie pas la logique.

### 3.5 Règles de déclaration — récapitulatif

- Déclarer avant utilisation : en tête de `main.bm` ou dans `vars.bm` inclus avec `#include "vars.bm"`.
- Utiliser `let` pour un symbole matériel ou mémoire ; utiliser `alias` pour une constante.
- Un nom correspond à un seul symbole.
- Une adresse s'écrit directement entre guillemets (`@ "Q0.0"`) ou via un alias (`@ adr_Voyant`).
- Le `;` final est facultatif dans les déclarations.
- Les entrées ne s'écrivent pas ; les sorties se pilotent.
- Les méta-commentaires servent à titrer les réseaux et à documenter les déclarations.

| `let` | `alias` |
|---|---|
| Crée un symbole relié à une adresse | Donne un nom à une valeur |
| Entrée, sortie, mémoire, compteur, timer | Adresse, entier, temporel |
| Apparaît dans le programme | Remplacé par sa valeur |

Pour l'organisation des fichiers et le `#include`, voir le fichier `2_inclusion de fichier.md`.

### 3.6 Les fonctions

Un programme se termine par une ou plusieurs **fonctions**, déclarées au niveau
du fichier :

```bmau
func bm__main() {          // s'exécute à chaque cycle
    btn_M1 ---> SET motor_M1;
}

func bm__firstCycle() {    // s'exécute une fois au démarrage
    alarme = false;
}

@func arret_urgence() {    // fonction d'interruption
    SET defaut;
}
```

- `func bm__main()` : la fonction principale (une seule).
- `func bm__firstCycle()` : le démarrage (au plus une).
- `@func <nom>()` : une fonction d'interruption (aucun paramètre).
- `func <nom>()` : une fonction simple, **réservée** en v1 (non générée).

Le corps contient des assignations, des blocs événementiels (`cond ---> …`) et
des `let`. Les actions nues `SET`/`RESET`/`ASSIGN` restent interdites hors
`--->`. Détail complet : [`11_fonctions.md`](11_fonctions.md).
