## 5. Les actions `SET`, `RESET` et `ASSIGN`

Après l'opérateur de déclenchement `--->`, trois actions agissent sur une sortie. Elles ne s'exécutent **que si la condition est vraie** ; si la condition est fausse, la sortie conserve sa valeur précédente (il n'y a pas de forçage cyclique).

| Action | Effet quand la condition est vraie | Équivalent en assignation |
| --- | --- | --- |
| `SET x;` | met `x` à `1` et le **maintient** à `1` (verrouillage) jusqu'à un `RESET` | `x = true;` ou `x = 1;` |
| `RESET x;` | met `x` à `0` et le **maintient** à `0` jusqu'à un `SET` | `x = false;` ou `x = 0;` |
| `ASSIGN x;` | **recopie** dans `x` la valeur de la condition (ou de la source) | `x = <source>;` |

Exemples réels (`Examples/EventBlocks_simpleV0/main.bm`) :

```bm
/** === DEMARRAGE MOTEUR M1 ===*/
btn_M1 ---> {
    SET motor_M1;
}

/** === ARRET MOTEUR M1 ===*/
stop_M1 ---> {
    RESET motor_M1;
}

/** === RECOPIE DEFAUT M2 ===*/
therm_M2 ---> ASSIGN voyant;
```

- `SET`/`RESET` sont des **verrous** : une fois actifs, ils persistent même quand la condition retombe, jusqu'à l'action inverse.
- Leurs équivalents `= true`/`= 1` et `= false`/`= 0` produisent le même résultat **dans le bloc conditionnel** : l'assignation ne s'exécute que lorsque la condition est vraie.
- `ASSIGN` est différent : il **recopie une valeur** (ici le défaut thermique M2 vers le voyant), il ne force pas une constante.
- Attention au contexte : `RESET_TIMER` sur une **temporisation** (`btn_stop ---> RESET_TIMER tempo_1;`) remet la temporisation à zéro. Ce n'est pas le `RESET` booléen d'une sortie (voir `10_temporisations.md`).
