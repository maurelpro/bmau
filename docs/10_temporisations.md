## 10. Les temporisations (`TON`, `TOF`, `TP`)

Les temporisations utilisent trois types, un par mode de fonctionnement. Le type choisi ? la d?claration fixe le mode : il ne change pas au lancement.

| Type | Nom | Comportement |
| --- | --- | --- |
| `TON` | Retard ? l'enclenchement | `Q` passe ? vrai quand la dur?e `PT` est ?coul?e, tant que la condition de d?marrage est vraie. |
| `TOF` | Retard au d?clenchement | `Q` reste vrai pendant la dur?e `PT` apr?s la retomb?e de la condition de d?marrage. |
| `TP`  | Impulsion | Un front de la condition de d?marrage lance une impulsion `Q` de dur?e `PT`. |

D?claration (le type porte le mode) :

```bm
let tempo_marche : TON @ "T0";
let tempo_arret  : TOF @ "T1";
let impulsion    : TP  @ "T2";
```

### 10.1 Les membres

Chaque temporisation expose trois membres :

- `tempo_marche.PT` ? la dur?e vis?e, un litt?ral temporel `T#?` (voir `7_litteraux.md`).
- `tempo_marche.Q` ? la sortie temps ?coul? (bool?enne, lecture seule).
- `tempo_marche.ET` ? le temps ?coul? (lecture seule).

En lecture, le temporisateur nu vaut sa sortie `Q` : `tempo_marche ---> voyant;` allume le voyant quand `tempo_marche.Q` est vrai.

Il n'y a pas de membre `IN` ?crivable : le d?marrage se fait par l'action `START_TIMER` dans un bloc ?v?nementiel.

### 10.2 Le r?glage de la dur?e

La dur?e `PT` se r?gle avec un litt?ral temporel :

```bm
tempo_marche.PT = T#5s;
tempo_arret.PT  = T#500ms;
impulsion.PT    = T#1h30m;
```

### 10.3 D?marrer et remettre ? z?ro (dans un bloc ?v?nementiel)

Les actions de temporisation s'?crivent **uniquement dans un bloc ?v?nementiel**, car elles d?pendent d'une condition :

```bm
btn_start ---> START_TIMER tempo_marche;  // d?marre selon le type (TON/TOF/TP)
btn_stop  ---> RESET_TIMER tempo_marche;  // remet la temporisation ? z?ro
```

- `START_TIMER` lance la temporisation. Le comportement (retard, retomb?e, impulsion) est celui du type d?clar? (`TON`, `TOF` ou `TP`).
- `RESET_TIMER` remet la temporisation ? z?ro.
- Ces deux actions sont r?serv?es aux temporisations (`TON`/`TOF`/`TP`) et doivent ?tre plac?es dans un bloc ?v?nementiel.

### 10.4 Lire la sortie et le temps ?coul?

```bm
/** === SORTIE Q ===*/
tempo_marche.Q ---> {
    moteur;
}

/** === LECTURE DIRECTE (Q implicite) ===*/
tempo_marche ---> voyant;
```

`tempo_marche.ET` est une valeur **temporelle**. Pour l'utiliser dans un calcul entier (comparaison, affectation ? un `int`), on la convertit avec une unit? :

```bm
duree_ms = tempo_marche.ET as INT_MS;
duree_s  = tempo_marche.ET as INT_SEC;
duree_m  = tempo_marche.ET as INT_MIN;
duree_h  = tempo_marche.ET as INT_H;
```

Les orienteurs disponibles sont `INT_MS`, `INT_SEC`, `INT_MIN` et `INT_H` (millisecondes, secondes, minutes, heures). La conversion donne le temps ?coul? converti dans l'unit? demand?e, en entier tronqu?.

Le d?tail des conversions `as` est dans la grammaire.
