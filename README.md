<div align="center">

<img src="assets/logo-bm.svg" alt="bmau" width="160">

<h1>bmau</h1>

**Un langage simple pour écrire la logique automate, puis générer le programme pour votre cible.**

</div>

---

## Pourquoi j'utilise bmau

Quand on écrit une logique d'automatisme, on pense en entrées, sorties, défauts, temporisations, compteurs et conditions de marche. bmau permet d'écrire cette logique clairement dans un fichier `.bm`, puis de générer le programme attendu par le backend de l'automate cible.

L'objectif est pratique : partir d'un besoin terrain (moteur, voyant, arrêt d'urgence, tempo, comptage) et obtenir un code exploitable pour l'outil automate.

## Exemple

```bm
#include "vars.bm"

func bm__main() {

    /** Démarrage moteur */
    btn_marche ---> SET moteur;

    /** Arrêt moteur */
    btn_arret ---> RESET moteur;
}

/** Interruption : arrêt d'urgence (condition d'entrée) */
@func arret_urgence(btn_urgence) {
    RESET moteur;
    SET voyant_defaut;
}
```

`condition ---> actions` : si la condition est vraie, les actions sont exécutées. Sinon, les sorties gardent leur état.

## Ce que bmau gère

- **Entrées / sorties** : déclaration avec adresse automate (`let btn : INPUT @ "I0.0";`).
- **Logique événementielle** : `condition ---> { ... }`, blocs imbriqués.
- **Temporisations** : types `TON`, `TOF`, `TP` ; `START_TIMER` / `RESET_TIMER` dans un bloc événementiel ; `PT`, `Q`, `ET`.
- **Compteurs** : `COUNTER`, `++/--`, preset, reset.
- **Fronts** : `RISING_EDGE`, `FALLING_EDGE`.
- **Fonctions** : `func bm__main()` (cycle), `func bm__firstCycle()` (premier cycle), `@func nom(condition)` (interruption avec condition d'entrée).

## Comment ça marche (bmau + backend)

bmau ne génère pas seul le code final de l'automate. Il analyse votre programme `.bm`, puis délègue la génération au **backend** de la cible.

```text
Projet .bm (main.bm + vars/conf)
              |
              v
      +---------------+
      |     bmau      |  analyse la logique
      +---------------+
              |
              v
      +---------------+
      |    backend    |  traduction vers la cible
      | (automate/IDE)|
      +---------------+
              |
              +--> Code de sortie (style assembleur recommandé : AWL/STL/IL...)
              +--> Table d'adresses / symboles (I/Q/M/T/C, commentaires)
```

Le backend est responsable du format final attendu par l'outil de l'automate (par exemple un code type assembleur/listing + une table d'adresses/symboles).

## Installation

### Windows (cmd)

```cmd
curl -fsSL https://github.com/maurelpro/bmau/releases/latest/download/install.cmd -o "%TEMP%\install_bmau.cmd" && "%TEMP%\install_bmau.cmd" && del "%TEMP%\install_bmau.cmd"
```

### Windows (PowerShell)

```powershell
irm https://github.com/maurelpro/bmau/releases/latest/download/install.ps1 | iex
```

### Linux / macOS

```bash
curl -fsSL https://github.com/maurelpro/bmau/releases/latest/download/install.sh | bash
```

Vérification :

```bash
bmau --version
bmau --help
```

## Installer un backend

bmau a besoin d'un backend pour produire le code final. Vous pouvez installer un backend depuis un **dossier** ou un **fichier ZIP**.

```bash
# Installer depuis un dossier
bmau --install-backend ./mon_backend

# Installer depuis un ZIP
bmau --install-backend ./mon_backend.zip

# Donner un nom au backend installé
bmau --install-backend ./mon_backend.zip --backend-name siemens_s7

# Installer les backends par défaut déclarés (si disponibles)
bmau --install-default-backends
```

Pour tester un backend sans l'installer (dossier contenant `plc_backend.py`) :

```bash
bmau --pathBackend=D:\backends\siemens_s7 main.bm
```

## Utilisation

Compiler un projet :

```bash
bmau --pathBackend=D:\bmau_Backend\siemens_s7 main.bm
```

Commandes utiles :

```bash
bmau --conf conf.toml main.bm
bmau --out out main.bm
bmau --gen-conf
bmau --check-update
bmau --update
bmau --uninstall
bmau --install-backend ./backend.zip
bmau --pathBackend=D:\backends\siemens_s7 main.bm
```

`--uninstall` désinstalle le binaire installé et nettoie le PATH utilisateur.

## Configuration

`conf.toml` définit la cible, la sortie et les options :

```toml
[target]
name = "siemens_s7"
model = "S7-1500"

[output]
dir = "out"

[options]
verbose = false
```

Générer un modèle complet :

```bash
bmau --gen-conf
```

## Documentation

- [Utiliser bmau](docs/1_utiliser_bmau.md)
- [Grammaire](docs/grammar.md)
- [Déclarations](docs/3_declarations%20en%20bmau.md)
- [Fonctions](docs/11_fonctions.md)
- [Temporisations](docs/10_temporisations.md)
- [Compteurs](docs/9_compteurs.md)
- [Erreurs](docs/8_erreurs.md)

## Licence

MPL-2.0. Voir `LICENSE`.
