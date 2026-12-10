bmau 1.0.0 - langage multi-backend orienté industriel
=====================================================

Contenu
-------
  bmau.exe (Windows) ou bmau (Linux/macOS)
  examples/hello.bm       exemple compilable
  conf.toml.example       configuration de référence du backend par défaut
  logo-bm.svg             logo bmau (source, version finale)
  logo-bm.png             logo bmau (transparent)
  logo-bm-app.png         logo bmau (application)
  logo-bm.ico / .icns     icônes système du logo bmau

Utilisation rapide
------------------
  bmau --version
  bmau --help
  bmau examples/hello.bm
  bmau --init
  bmau mon_projet.bm --out build/out

La configuration par défaut embarquée cible le backend par défaut de l'annuaire.
La sortie par défaut est build/out relativement au dossier courant.
bmau --init écrit un conf.toml dans le dossier courant.

Installation dans le PATH
-------------------------
Depot GitHub : https://github.com/maurelpro/bmau
Installation sans pip ni Python : copier un executable present dans le
depot, ou telecharger la release GitHub (SHA256 verifie en mode online).
Les installateurs ajoutent bmau au PATH utilisateur et lancent une
compilation de verification.

  Windows : install\install.cmd   (double-clic ou cmd, meme fenetre ;
            la fenetre attend une touche si lancee par double-clic)
            install\install.ps1   (PowerShell)
  Linux/macOS : install/install.sh

En ligne (une commande) :
  PowerShell : irm https://raw.githubusercontent.com/maurelpro/bmau/main/install/install.ps1 | iex
  Linux/macOS : curl -fsSL https://raw.githubusercontent.com/maurelpro/bmau/main/install/install.sh | bash

Apres l'installation, si le terminal etait deja ouvert, rouvrez-le
(install.cmd rafraichit le PATH de sa propre session cmd).
Detail : install/README.md

Desinstallation
---------------
  Windows : install\uninstall.cmd (ou uninstall.ps1)
  Unix    : install/uninstall.sh

Les fichiers de configuration et les sorties utilisateur sont conservés.
