## 1. Utiliser bmau — créer ton projet

Ce chapitre explique comment passer d'un dossier vide à un programme bmau compilé, en parlant simplement : la structure d'un projet, les commandes qui facilitent la tâche, et ce qui se passe jusqu'au code final.

### 1.1 La structure d'un projet bmau

Un projet bmau tient en trois fichiers que tu écris, plus le dossier de sortie que bmau remplit pour toi :

```
mon_projet/
  main.bm        le programme : la logique, dans func bm__main()
  vars.bm        les déclarations : entrées, sorties, constantes
  conf.toml      la configuration : quel backend, où écrire le résultat
  out/           généré par la compilation (voir 1.4)
```

- **`main.bm`** contient la logique. Il commence par inclure les déclarations : `#include "vars.bm"` (voir `2_inclusion de fichier.md`), puis la fonction principale `bm__main()` qui s'exécute à chaque cycle de l'automate.
- **`vars.bm`** contient les déclarations (`alias` pour les constantes et les adresses, `let` pour les entrées/sorties — voir `3_declarations en bmau.md`).
- **`conf.toml`** dit à bmau quel backend utiliser et où écrire le résultat (détail en 1.3).
- **Le backend** qui traduira ton programme pour ton automate s'installe dans le dossier `Backend/` du dépôt bmau — ou se teste sans installation avec `--backend-path` / `--pathBackend` (voir 1.2).

### 1.2 Les commandes clés

Ce sont les commandes qui facilitent la tâche au quotidien :

| Commande | À quoi ça sert |
| --- | --- |
| `bmau --gen-conf` | génère un `conf.toml` complet et commenté (tous les réglages, valeurs par défaut) dans le dossier courant — ou `bmau --gen-conf mon.toml` |
| `bmau --init` | génère un `conf.toml` minimal |
| `bmau mon_programme.bm` | compile ton programme : le code final arrive dans le dossier de sortie |
| `bmau mon_programme.bm --conf autre.toml --out mon_dossier` | choisit un autre fichier de configuration et/ou un autre dossier de sortie |
| `bmau --install-backend <dossier-ou-zip>` | installe un backend bmau (dossier contenant `plc_backend.py`) |
| `bmau --install-default-backends` | installe les backends par défaut déclarés dans l'annuaire (liens GitHub) |
| `bmau mon_programme.bm --backend-path <dossier>` | teste un backend séparé **sans l'installer** ; sans fichier, valide seulement son contrat (alias exact : `--pathBackend`) |
| `bmau --dev` | mode développeur (messages techniques) — prioritaire sur le `conf.toml` |
| `bmau --check-update` / `bmau --update` | vérifie / applique la mise à jour du binaire installé |

### 1.2.1 Où bmau cherche les fichiers (chemins relatifs)

Dès que le `main.bm` est trouvé, **son dossier** devient la base des chemins
relatifs :

- `--conf` explicite relatif -> à côté du `main.bm` ;
- `--out` explicite relatif -> à côté du `main.bm` ;
- `--conf` absent -> `conf.toml` du dossier du `main.bm` s'il existe, sinon la
  configuration fournie avec bmau ;
- les `#include "..."` du `main.bm` sont résolus depuis le dossier du `main.bm`.

Cela permet de lancer la compilation depuis n'importe quel dossier :

```bash
bmau /chemin/vers/mon_projet/main.bm
```

L'option `--backend-path` / `--pathBackend` est un **outil** : si son chemin est
relatif, il est résolu depuis le dossier d'où la commande est lancée, pas depuis
le `main.bm`.

### 1.3 Créer ton premier projet, pas à pas

1. **Génère la configuration** : `bmau --gen-conf` écrit un `conf.toml` commenté dans le dossier courant. Tu n'as normalement rien à y changer pour démarrer.
2. **Écris `vars.bm`** — les adresses en `alias`, puis les entrées/sorties en `let` :

   ```bm
   alias adr_BtnM1 = "I0.0"
   let btn_M1 : INPUT @ adr_BtnM1
   let motor_M1 : OUTPUT @ "Q0.0"
   ```

3. **Écris `main.bm`** — l'inclusion, puis la logique en blocs événementiels :

   ```bm
   #include "vars.bm"

   func bm__main() {
       btn_M1 ---> {
           SET motor_M1;
       }
   }
   ```

4. **Installe le backend de ton automate** : `bmau --install-backend <dossier>` — ou teste-le sans l'installer avec `--backend-path <dossier>` sur la commande de compilation.
5. **Compile** : `bmau main.bm`. S'il y a un problème, bmau affiche un résumé clair avec le fichier, la ligne et le mot fautif (voir `8_erreurs.md`) ; sinon, le dossier de sortie reçoit le code final.

### 1.4 Le fichier de configuration, en un coup d'œil

Le `conf.toml` généré par `--gen-conf` contient toutes les options. Les principales :

```toml
[target]
targetName = "siemens_s7"    # le backend installé à utiliser (son nom dans l'annuaire)
targetModel = "S7-1500"      # le modèle de l'automate

[output]
dir = "out"                  # le dossier qui recevra le code final

[options]
verbose = false              # true = affiche la configuration à la fin
dev = false                  # true = messages techniques (mode développeur)
log = false                  # false = console seule ; true = journal dans bmau.log ;
                             # "fichier.log" = journal dans ce fichier (en plus de la console)

[ide]
name = "STEP7"               # le logiciel de développement de l'automate
sdf = true                   # générer aussi la table des variables
table_file = "symbols.sdf"   # nom du fichier de table, AVEC son extension
                             # (vérifiée contre celles que le backend sélectionné supporte)
```

### 1.5 Le backend produit le code final

C'est le backend installé qui transforme ton programme en code pour ton automate. Dans le dossier de sortie configuré (`[output] dir`), tu trouves :

- **le programme en version IL** (liste d'instructions — la forme recommandée : chaque instruction se relit une par une et s'importe directement dans le logiciel de développement) ;
- **la table des variables** compatible avec ce logiciel (`symbols.sdf` quand `[ide] sdf = true`), avec un nom pour chaque variable — y compris celles que le backend a dû créer lui-même.

Tu ouvres ensuite ton logiciel de développement, tu importes le code IL et la table des variables, et ton programme bm est prêt à être chargé dans l'automate — sans avoir jamais écrit une ligne du langage de la machine.
