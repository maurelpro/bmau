# Feuille de route bmau

Suivi des fonctionnalités : `- [x]` fait et vérifié, `- [ ]` à venir.

## Fait

- [x] Lexer complet : littéraux (entiers, préfixés `D#`/`B#`/`H#`/`O#`, flottants, chaînes, booléens, temporels `T#`), identifiants, commentaires et méta-commentaires, inclusions `#include "vars.bm"`
- [x] Parser et AST : déclarations `let`/`alias`/`func`/`@func`, expressions, blocs conditionnels `condition ---> actions` y compris imbriqués (récursifs)
- [x] Types de base : `bool`, `char`, `int8_t`/`int16_t`/`int32_t`, `uint8_t`/`uint16_t`/`uint32_t`, `float`, `bitField` (déclaration), `INPUT`, `OUTPUT`, `COUNTER`
- [x] Compteurs `COUNTER` : `++`/`--`, preset littéral `0..999`, reset, lecture du bit compteur
- [ ] (refonte en cours) Temporisations `TON`/`TOF`/`TP` : `START_TIMER`/`RESET_TIMER` en bloc ?v?nementiel, membres `PT`/`Q`/`ET`, litt?raux `T#` (spec doc r??crite ; impl?mentation ? aligner)
- [x] Fronts `RISING_EDGE` / `FALLING_EDGE` en racine de condition
- [x] Alias constants : chaînes (adresses), booléens, entiers, temporels — résolus par le parser et le backend
- [x] Fonctions : `func bm__main()` (chaque cycle), `func bm__firstCycle()` (démarrage), `@func <nom>()` (interruption, générée si le backend le supporte) ; `func <nom>()` simple reconnue et réservée en v1
- [x] Test d'un backend sans installation (`--backend-path` / `--pathBackend`) ; chemins relatifs au dossier du `main.bm` (`--conf`, `--out`, `conf.toml` par défaut)
- [x] Backend de référence STL : `SD`/`SF`/`SE`, `CU`/`CD`, `FP`/`FN`, `JCN` + label `NOP` pour les imbriqués, presets S5TIME exacts ou diagnostic
- [x] Variables générées toujours nommées et uniques (ex. mémoires de front `Edge_btn1`), table des symboles `.sdf` du backend configurable via `[ide]`
- [x] Architecture séparée : cœur bmau universel sans backend intégré ; backends développés séparément, installables via `bmau --install-backend <dossier-ou-zip>`, retransférés dans le dépôt par `packaging/publish.ps1` / `publish.sh` au moment de la publication
- [x] Diagnostics en lexèmes réels, rendu final unique, mode développeur configurable (`[options] dev`, `--dev`)
- [x] Installation sans Python ni `pip` (Windows `install.cmd`, Linux/macOS `install.sh`), ajout au PATH, `--gen-conf`
- [x] Exemples validés octet par octet : `Counter_simpleV0`, `Ctrl_simpleV0`, `Ctrl_simpleV1`, `Edge_simpleV0`, `EventBlocks_simpleV0`, `Timer_simpleV0`
- [x] Binaire Windows packagé + workflow CI multi-plateforme (Windows, Linux x86_64, macOS Intel/ARM)

## À venir

- [ ] Conditions `match` / `MATCH`
- [ ] Gestion complète des types : `int`, `real`, `uint16_t`, `float`, …
- [ ] Implémentation avancée des alias
- [ ] Implémentation de `bitField`
- [ ] Inclusion de librairies : `#include <utils/math.bm>`
- [ ] Publication du dépôt GitHub et des releases multi-plateformes
