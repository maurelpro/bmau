## 2. Inclusion de fichier

Dans les exemples, un projet Bmau est séparé en deux fichiers :

- `main.bm` : le programme et sa logique, avec `func bm__main()`.
- `vars.bm` : les déclarations (`alias` et `let`) utilisées par le programme.

Le lien entre les deux se fait par une ligne `#include`.

### 2.1 Syntaxe

```bmau
#include "vars.bm"

func bm__main() {
    // logique du programme
}
```

- `#include` est suivi du nom du fichier entre guillemets.
- La ligne se place en tête de `main.bm`, avant `func bm__main()`.
- Le fichier inclus doit se trouver dans le même dossier que le fichier qui l'inclut.

Exemple : dans `Timer_simpleV0`, `main.bm` commence par `#include "vars.bm"`. Le fichier `vars.bm` contient les alias d'adresses, les entrées/sorties, les constantes et les timers utilisés ensuite dans `bm__main()`.

### 2.2 Ce que fait l'inclusion

Le contenu du fichier inclus est intégré au programme. Les symboles déclarés dans `vars.bm` deviennent utilisables dans `main.bm` :

- `btn_start`, `btn_stop`, `motor_ton`, `voyant`… (déclarés avec `let`) ;
- `preset_ton`, `preset_tof`, `preset_tp`, `seuilDuree`… (déclarés avec `alias`) ;
- `timer_ton`, `timer_tof`, `timer_tp`… (timers déclarés avec `let`).

`vars.bm` ne contient pas de logique : il ne définit ni `func bm__main()`, ni action. C'est `main.bm` qui porte le programme exécutable.

### 2.3 Règles à retenir

- L'inclusion se fait **dans le même dossier** que le fichier qui inclut : `#include "vars.bm"`.
- Les **librairies avec chevrons** (`#include <...>`) ne sont pas encore disponibles. Pour l'instant, on ne peut inclure qu'un fichier du même dossier, sans chemin.
- Dans les exemples, un fichier est inclus **une seule fois**, en tête du fichier principal.
- Les déclarations doivent être incluses **avant** leur utilisation dans `bm__main()`.
- Le fichier inclus peut contenir des commentaires `//` (c'est le cas de `vars.bm`) et, comme `main.bm`, des méta-commentaires `/** ... */`.

### 2.4 Les fichiers du projet

Dans les exemples, un projet est un dossier :

```text
Timer_simpleV0/
├── main.bm       programme + #include
├── vars.bm       alias et déclarations
├── conf.toml     configuration de compilation
└── res_wait.txt  sortie de référence (`res_Wait.txt` pour Ctrl_simpleV1)
```

`#include` ne concerne que les fichiers `.bm`. `conf.toml` et le fichier de référence ne sont pas inclus :

- `conf.toml` configure la compilation (cible, dossier de sortie, options) ;
- le fichier de référence (`res_wait.txt`, ou `res_Wait.txt` pour `Ctrl_simpleV1`) sert à vérifier le résultat.

La compilation se lance sur `main.bm`. `vars.bm` n'est pas lancé séparément : il est lu par le `#include`.

### 2.5 En résumé

| Élément | Rôle |
|---|---|
| `main.bm` | point d'entrée, `func bm__main()`, logique |
| `vars.bm` | `alias` + `let`, inclus par `#include "vars.bm"` |
| `#include "..."` | inclut un fichier du même dossier |
| `#include <...>` | pas encore supporté |

Pour les déclarations elles-mêmes (`let`, `alias`, adresses, types), voir le fichier `3_declarations en bmau.md`.
