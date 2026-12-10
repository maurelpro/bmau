# Installation de bmau

Dépôt GitHub : **https://github.com/maurelpro/bmau**

**Aucun `pip`, aucun Python requis pour installer.** Les scripts copient un
exécutable déjà présent dans le dépôt, ou téléchargent la release GitHub
correspondante à votre système. (`pip` ne sert qu'au développeur qui
recompile l'exécutable depuis les sources : `packaging/build.ps1` /
`packaging/build.sh`.)

> État du dépôt : le dossier local est préparé pour GitHub (`main`, remote
> `origin` = `https://github.com/maurelpro/bmau.git`). Tant que le dépôt
> n'a pas été créé/poussé sur GitHub et qu'aucune release n'y est attachée,
> le mode *online* ne peut rien télécharger : utilisez le mode *local*
> ci-dessous (exécutable présent dans `release/<plateforme>/`), qui ne
> dépend pas de GitHub.

## Dossiers spéciaux

| Dossier | Rôle |
| --- | --- |
| `install/` | Scripts de configuration / installation (`install.cmd`, `install.ps1`, `install.sh`, désinstalleurs) |
| `release/windows/`, `release/linux/`, `release/macos/` | Exécutables et archives par plateforme |
| `packaging/` | Configuration de compilation PyInstaller (développeur uniquement) |

Les dossiers générés (`build/`, `dist/`, `Examples/*/out/`, `__pycache__/`)
ne font pas partie du dépôt : ils sont ignorés par Git et supprimés après
chaque construction.

## Installation en ligne (une commande)

### Windows — PowerShell (dans une session déjà ouverte)

```powershell
irm https://raw.githubusercontent.com/maurelpro/bmau/main/install/install.ps1 | iex
```

### Windows — cmd (même fenêtre)

```cmd
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/maurelpro/bmau/main/install/install.ps1 | iex"
```

Puis rouvrez le terminal (ou rafraîchissez le PATH, voir plus bas) :
`bmau` n'est reconnu que dans les nouvelles sessions, sauf si vous passez
par `install\install.cmd` ci-dessous, qui rafraîchit la session courante.

### Linux / macOS

```bash
curl -fsSL https://raw.githubusercontent.com/maurelpro/bmau/main/install/install.sh | bash
```

### Depuis les assets de la release

Les scripts sont aussi attachés à chaque release GitHub :

```powershell
# Windows
irm https://github.com/maurelpro/bmau/releases/latest/download/install.ps1 | iex
```

```bash
# Linux / macOS
curl -fsSL https://github.com/maurelpro/bmau/releases/latest/download/install.sh | bash
```

## Installation locale (dépôt téléchargé)

Téléchargez le dépôt complet (ZIP GitHub ou `git clone`), dézippez-le, puis
lancez l'installateur **depuis le dossier dézippé**. Aucun `pip` :

### Windows

Double-clic sur **`install\install.cmd`** — la fenêtre reste ouverte et
attend une touche pour se fermer. Ou, depuis `cmd` (même fenêtre, pas
d'autre fenêtre ouverte) :

```cmd
cd C:\chemin\vers\bmau
install\install.cmd
bmau --version
bmau Examples\Counter_simpleV0\main.bm
```

`install.cmd` rafraîchit le PATH de la session `cmd` courante : `bmau`
fonctionne immédiatement dans cette même fenêtre. Sans cela, « `'bmau'
n'est pas reconnu » est normal : fermez et rouvrez le terminal.

Ne lancez **pas** `install.sh` directement sous Windows : c'est le script
Linux/macOS. (Depuis Git Bash, `install.sh` détecte Windows et délègue
automatiquement à `install.cmd`.)

### Linux / macOS

```bash
cd bmau
./install/install.sh
# puis rouvrez le terminal, ou : source ~/.profile
bmau --version
```

Si votre terminal est interactif, le script attend une touche avant de se
terminer (utile en double-clic). `--no-pause` (ou `BMAU_NO_PAUSE=1`)
désactive ce comportement.

### Comment le mode local choisit l'exécutable

Dans l'ordre, sans télécharger ni compiler :

1. `release/windows/bmau.exe` (Windows), `release/linux/bmau` ou
   `release/macos/bmau`
2. `dist/bmau.exe` / `dist/bmau`
3. `build/package/<plateforme>/bmau[.exe]`

Si aucun n'existe, l'installateur bascule en mode *online* et télécharge la
dernière release GitHub. `-LocalOnly` (Windows) / `--local-only` (Unix)
interdit ce repli et échoue avec un message explicite.

## Ce que fait l'installateur

1. Détecte l'OS et l'architecture (mode local) ou prépare le téléchargement
   de la release (mode online).
2. Mode online uniquement : télécharge l'archive et `SHA256SUMS`, vérifie
   le SHA256 avant toute installation.
3. Installe le binaire et ses ressources :
   - Windows utilisateur : `%LOCALAPPDATA%\Programs\bmau`
   - Windows machine : `%ProgramFiles%\bmau` (UAC, `-Scope Machine`)
   - Linux/macOS : `${XDG_DATA_HOME:-$HOME/.local/share}/bmau`
   - lien Unix : `${XDG_BIN_HOME:-$HOME/.local/bin}/bmau`
4. Ajoute le dossier au PATH :
   - Windows : PATH utilisateur par défaut, sans admin
   - Linux/macOS : bloc `# >>> bmau >>>` dans `.profile` et dans le rc du
     shell (`.bashrc`, `.zshrc`, `.bash_profile` sur macOS)
5. Vérifie `bmau --version`, `bmau --help` et compile un exemple pour
   produire un `program.awl`.

## Options utiles

### Windows

```powershell
# Voir ce qui serait fait, sans rien installer (aucun pip, aucun reseau si local)
.\install\install.cmd -DryRun

# Installation machine (UAC : ouvre une fenetre elevee, cas explicite)
.\install\install.ps1 -Scope Machine

# Ne pas modifier le PATH
.\install\install.ps1 -NoPath

# Version precise
$env:BMAU_VERSION = '1.0.0'
```

### Linux / macOS

```bash
./install/install.sh --dry-run
./install/install.sh --local-only
./install/install.sh --version 1.0.0
./install/install.sh --no-path --no-pause
```

Le dépôt par défaut est `maurelpro/bmau` ; il peut être surchargé par
`BMAU_REPO` / `--repo` / `-Repo` pour un fork ou un miroir.

## Mise à jour

Après une installation depuis une release publiée, le binaire installé se
met à jour lui-même :

```bash
bmau --check-update   # vérifie seulement si une nouvelle version existe
bmau --update         # télécharge l'archive de la plateforme, vérifie son SHA256, remplace le binaire
```

- L'archive téléchargée est celle de votre plateforme (Windows `.zip`,
  Linux/macOS `.tar.gz`) depuis la dernière release du dépôt
  (`BMAU_REPO` peut changer de dépôt, comme pour les installateurs).
- Le remplacement se fait après le contrôle du SHA256 ; sous Windows, un
  petit script détaché attend la fin du processus en cours puis remplace
  le fichier : relancez `bmau` quelques secondes plus tard.
- En mode source (lancement depuis le dépôt), la commande indique de
  re-télécharger le dépôt plutôt que de se remplacer elle-même.

## Backends par défaut

L'annuaire (`Backend/res_Backend.json`) déclare le lien GitHub des backends
par défaut (champ `source` de chaque entrée) :

- **siemens_s7** — https://github.com/maurelpro/bmau_Backend

À la fin d'une installation interactive, l'installateur vous demande si vous
voulez les installer maintenant. Si vous répondez non, la commande suivante
les installera à tout moment :

```bash
bmau --install-default-backends
```

(--force réinstalle par-dessus un backend déjà présent.)

## Désinstallation

```cmd
install\uninstall.cmd
```

```bash
./install/uninstall.sh
```

La désinstallation retire le binaire, le lien et l'entrée PATH. Les fichiers
de configuration et les sorties de l'utilisateur sont conservés.

## Vérification manuelle

```bash
bmau --version
bmau --help
bmau --init
bmau mon_projet.bm
```

La configuration par défaut embarquée cible Siemens S7. `bmau --init` écrit
un `conf.toml` dans le dossier courant.

## Sécurité

- En mode online, le SHA256 est obligatoire par défaut.
  `BMAU_SKIP_CHECKSUM=1` ne doit servir qu'à un test local ou à un miroir
  de confiance.
- En mode local, l'exécutable vient du dossier que vous venez de télécharger
  ou de construire : vérifiez son origine.
- Les binaires ne sont pas signés cryptographiquement pour l'instant.
  Windows SmartScreen ou macOS Gatekeeper peuvent afficher un
  avertissement.

## Architectures publiées

| OS | Archive | Construite où ? |
| --- | --- | --- |
| Windows x64 | `bmau-windows-x64.zip` | Windows (`packaging/build.ps1` ou CI) |
| Linux x86_64 | `bmau-linux-x86_64.tar.gz` | Linux uniquement (`packaging/build.sh` ou CI) |
| macOS Intel | `bmau-macos-x86_64.tar.gz` | macOS uniquement (CI) |
| macOS Apple Silicon | `bmau-macos-arm64.tar.gz` | macOS uniquement (CI) |

PyInstaller ne cross-compile pas : un exécutable Linux/macOS ne peut pas
être produit depuis Windows. Le workflow GitHub
(`.github/workflows/release.yml`) construit les quatre archives sur les
runners adaptés à chaque tag `v*`. Les dossiers `release/linux/` et
`release/macos/` contiennent donc uniquement un `.gitkeep` tant qu'aucune
construction locale (sur cet OS) ou release CI n'y a déposé de binaire.

Windows ARM64 exécute le binaire x64 via émulation. Linux ARM64 n'est pas
encore publié.
