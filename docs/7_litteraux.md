## 7. Les littéraux — les valeurs écrites directement

Un **littéral**, c'est une valeur écrite telle quelle dans le programme, sans passer par une variable. bmau en reconnaît plusieurs sortes, toujours avec la même écriture dans tous les exemples :

- **Entiers** — `0`, `1`, `42` (par exemple `alias seuilDuree = 42`). Pour les grandes valeurs dans une autre base, on préfixe la lettre de la base suivie de `#` : `D#123` (décimal), `B#101` (binaire), `H#FF` (hexadécimal), `O#17` (octal) — toujours dans cet ordre-là, la lettre puis le `#`.
- **Nombres décimaux** — avec un point : `1.5`.
- **Booléens** — `true` et `false` (par exemple `alarme = true;`). Dans un contexte booléen, `1` vaut vrai et `0` vaut faux.
- **Caractère** — un seul caractère entre apostrophes : `'a'`.
- **Chaînes de texte** — entre guillemets doubles : `"I0.0"` pour une adresse, `"vars.bm"` pour une inclusion.
- **Temporels** — durées écrites `T#…`, toujours dans cet ordre : `T#500ms` (500 millisecondes), `T#5s`, `T#10s`, `T#1h30m`. Le `_` sert de séparateur lisible dans les grands nombres (`T#1_000ms`) et entre les unités (`T#1h_30m`). Les unités vont des plus grandes aux plus petites : heures, minutes, secondes, millisecondes.

Ces valeurs peuvent aussi recevoir un nom avec `alias` pour être réutilisées partout — c'est exactement ce que font les exemples, par exemple pour les presets des temporisations ou les seuils entiers (voir `3_declarations en bmau.md`).
