## 6. Les blocs événementiels

Un **bloc événementiel** relie une condition à une ou plusieurs actions. Il prend trois formes, toutes présentes dans les exemples du dépôt (`Examples/`) :

### 6.1 Action unique, sans accolades

La forme la plus courte (ici un preset de compteur) :

```bm
btn_charge ---> nbr_counter = 5;
```

### 6.2 Bloc entre accolades `{ … }`

Une ou plusieurs instructions séparées par `;` ou par des retours à la ligne. On l'utilise aussi pour une seule instruction, pour garder une structure uniforme et pouvoir étendre le bloc ensuite :

```bm
therm_M1 ---> {
    RESET motor_M1;
    alarme = true;
}
```

### 6.3 Bloc imbriqué

Un bloc événementiel complet à l'intérieur des accolades d'un autre : la condition interne ne s'exécute que si la condition externe est aussi vraie (combinaison ET des deux conditions). Le backend structure cet imbriqué par un saut conditionnel fermé par un label `NOP` :

```bm
/** === MODE AUTO : M2 SUIT M1 ===*/
mode_auto ---> {
    btn_M1 ---> {
        SET motor_M2;
    }
    stop_M1 ---> {
        RESET motor_M2;
    }
}
```

Ici, en mode automatique, le bouton de démarrage de M1 démarre aussi M2, et le bouton d'arrêt de M1 arrête aussi M2 — les deux sous-conditions restent indépendantes à l'intérieur du même cadre externe.

### 6.4 Bloc événementiel ou fonction d'interruption ?

Un **bloc événementiel** et une **fonction d'interruption** ne sont pas la même chose :

- un **bloc événementiel** s'écrit **dans** une fonction : `condition ---> actions ;`. La condition est évaluée à chaque cycle ; aucune fonction n'est créée.
- une **fonction d'interruption** est une fonction complète, déclarée au niveau du fichier avec `@func` :

```bm
@func arret_urgence() {
    SET defaut;
    RESET motor_M1;
}
```

Une fonction d'interruption :

- prend **aucun paramètre** et **pas de `cond_event`** (cette ancienne forme n'existe plus) ;
- a un **nom unique** ;
- est appelée par le backend / l'automate, pas par une condition écrite dans le programme ;
- peut contenir les mêmes actions qu'un bloc événementiel, mais aussi des assignations et des `let`.

Autrement dit : le bloc événementiel décrit *quand agir* dans le cycle ; la
fonction `@func` décrit *un traitement à part* que l'automate déclenche. Voir
[`11_fonctions.md`](11_fonctions.md).
