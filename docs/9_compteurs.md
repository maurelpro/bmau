## 9. Les compteurs (`COUNTER`)

Un compteur compte des impulsions ? par exemple des pi?ces qui d?filent devant un capteur ? entre 0 et 999. Il se d?clare avec son adresse compteur :

```bm
let nbr_counter : COUNTER @ "C0";
```

### 9.1 Les actions compteur (dans un bloc ?v?nementiel)

Les actions du compteur s'?crivent **uniquement dans un bloc ?v?nementiel** (`condition ---> action;`), car elles r?agissent ? une condition.

```bm
btn_piece   ---> nbr_counter++;   // incr?mente quand la condition est vraie
btn_retrait ---> nbr_counter--;   // d?cr?mente quand la condition est vraie
btn_charge  ---> nbr_counter = 5; // charge une valeur de d?part (preset)
btn_raz     ---> nbr_counter = 0; // remet le compteur ? z?ro
```

- `nbr_counter++` incr?mente le compteur d'un cran.
- `nbr_counter--` le d?cr?mente.
- `nbr_counter = 5` charge une valeur de d?part (le ? preset ?), entre 0 et 999.
- `nbr_counter = 0` remet le compteur ? z?ro.

Le preset est un nombre entier ?crit directement (litt?ral) : une autre forme est refus?e avec un diagnostic clair (voir `8_erreurs.md`).

### 9.2 Lire le compteur

Le compteur se lit comme un bool?en : il est vrai tant que sa valeur n'est pas z?ro.

```bm
nbr_counter ---> voyant;
```

Le backend traduit ces actions en instructions de compteur pour la cible choisie (`CU`/`CD` pour compter, chargement du preset, remise ? z?ro). Le programme bm, lui, ne change pas d'un backend ? l'autre.
