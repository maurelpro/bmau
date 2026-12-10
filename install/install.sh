#!/usr/bin/env bash
# Installe la CLI bmau sur Linux ou macOS, sans pip.
#
# Deux modes, dans cet ordre :
#   1. local  : si un executable est deja present dans ce depot
#      (release/<plateforme>/bmau, dist/bmau ou build/package/<plateforme>/bmau),
#      il est copie tel quel. Aucun telechargement, aucun Python, aucun pip.
#   2. online : sinon, l'archive de la derniere release GitHub est
#      telechargee, son SHA256 est verifie, puis installee.
#
# Installation utilisateur, sans sudo :
#   - binaire et ressources dans ${XDG_DATA_HOME:-$HOME/.local/share}/bmau
#   - lien dans ${XDG_BIN_HOME:-$HOME/.local/bin}/bmau
#   - bloc PATH ajoute au profil du shell
#
# Sur Windows (Git Bash / MSYS / Cygwin), ce script delegue a
# install/install.cmd : tout se fait dans la meme fenetre.
#
# Si la fenetre est un terminal, le script attend une touche avant de
# se terminer (double-clic compris) : --no-pause ou BMAU_NO_PAUSE=1
# desactive ce comportement.
#
# Exemples :
#   curl -fsSL https://raw.githubusercontent.com/maurelpro/bmau/main/install/install.sh | bash
#   curl -fsSL https://raw.githubusercontent.com/maurelpro/bmau/main/install/install.sh | BMAU_REPO=maurelpro/bmau bash

set -euo pipefail

REPO="${BMAU_REPO:-maurelpro/bmau}"
VERSION="${BMAU_VERSION:-latest}"
BASE_URL="${BMAU_BASE_URL:-}"
INSTALL_DIR="${BMAU_INSTALL_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/bmau}"
BIN_DIR="${BMAU_BIN_DIR:-${XDG_BIN_HOME:-$HOME/.local/bin}}"
NO_PATH=0
DRY_RUN=0
LOCAL_ONLY=0
NO_BACKEND_PROMPT=0
PAUSE_AT_END=1
[ "${BMAU_NO_PAUSE:-0}" = "1" ] && PAUSE_AT_END=0
[ -t 0 ] || PAUSE_AT_END=0

pause_if_needed() {
    [ "$PAUSE_AT_END" -eq 1 ] || return 0
    printf '\nAppuyez sur une touche pour fermer cette fenetre...'
    read -r -n 1 _pause_key || true
    printf '\n'
}

info() { printf '==> %s\n' "$*"; }
warn() { printf 'Attention : %s\n' "$*" >&2; }
fail() {
    printf 'Erreur : %s\n' "$*" >&2
    pause_if_needed
    exit 1
}

usage() {
    cat <<'EOF'
Usage : install.sh [options]

Options :
  --repo OWNER/REPO     depot GitHub (defaut : maurelpro/bmau, ou BMAU_REPO)
  --version VERSION     version a installer, ou latest (ou BMAU_VERSION)
  --base-url URL        base des assets, pour un miroir ou un test local
  --install-dir DIR     dossier d'installation
  --bin-dir DIR         dossier du lien bmau
  --local-only          exiger un executable deja present dans le depot
  --no-path             ne pas modifier les profils de shell
  --no-pause            ne pas attendre une touche a la fin
  --no-backend-prompt   ne pas proposer les backends par defaut a la fin
  --dry-run             afficher les actions sans installer
  -h, --help            afficher cette aide

Sans pip : l'installation copie un executable existant ou telecharge
la release GitHub. pip n'est requis que pour reconstruire un
executable depuis les sources (packaging/build.sh).
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
        --repo)
            [ "$#" -ge 2 ] || fail "--repo attend une valeur"
            REPO="$2"
            shift 2
            ;;
        --repo=*)
            REPO="${1#*=}"
            shift
            ;;
        --version)
            [ "$#" -ge 2 ] || fail "--version attend une valeur"
            VERSION="$2"
            shift 2
            ;;
        --version=*)
            VERSION="${1#*=}"
            shift
            ;;
        --base-url)
            [ "$#" -ge 2 ] || fail "--base-url attend une valeur"
            BASE_URL="$2"
            shift 2
            ;;
        --base-url=*)
            BASE_URL="${1#*=}"
            shift
            ;;
        --install-dir)
            [ "$#" -ge 2 ] || fail "--install-dir attend une valeur"
            INSTALL_DIR="$2"
            shift 2
            ;;
        --install-dir=*)
            INSTALL_DIR="${1#*=}"
            shift
            ;;
        --bin-dir)
            [ "$#" -ge 2 ] || fail "--bin-dir attend une valeur"
            BIN_DIR="$2"
            shift 2
            ;;
        --bin-dir=*)
            BIN_DIR="${1#*=}"
            shift
            ;;
        --local-only)
            LOCAL_ONLY=1
            shift
            ;;
        --no-path)
            NO_PATH=1
            shift
            ;;
        --no-pause)
            PAUSE_AT_END=0
            shift
            ;;
        --no-backend-prompt)
            NO_BACKEND_PROMPT=1
            shift
            ;;
        --dry-run)
            DRY_RUN=1
            shift
            ;;
        -h|--help)
            usage
            exit 0
            ;;
        *)
            fail "option inconnue : $1"
            ;;
    esac
done

[ -n "${HOME:-}" ] || fail "HOME non defini."

# --- Racine du depot (mode local) : seulement si lance depuis un fichier ---
SCRIPT_PATH="${BASH_SOURCE[0]:-}"
REPO_ROOT=""
if [ -n "$SCRIPT_PATH" ]; then
    case "$SCRIPT_PATH" in
        */*)
            SCRIPT_DIR="$(cd "$(dirname "$SCRIPT_PATH")" 2>/dev/null && pwd || true)"
            if [ -n "${SCRIPT_DIR:-}" ]; then
                CANDIDATE="$(dirname "$SCRIPT_DIR")"
                if [ -f "$CANDIDATE/packaging/bmau.spec" ] || [ -d "$CANDIDATE/release" ]; then
                    REPO_ROOT="$CANDIDATE"
                fi
            fi
            ;;
    esac
fi

OS="$(uname -s)"
ARCH="$(uname -m)"

# --- Windows via Git Bash/MSYS/Cygwin : deleguer a install.cmd ---
case "$OS" in
    MINGW*|MSYS*|CYGWIN*)
        info "Windows detecte : installation via install/install.cmd, dans la meme fenetre."
        if [ -n "$REPO_ROOT" ] && [ -f "$REPO_ROOT/install/install.cmd" ] && command -v cmd.exe >/dev/null 2>&1; then
            # Les options longues ont deja ete consommees par le parseur
            # ci-dessus : reconstruire les equivalents PowerShell.
            PS_ARGS=()
            [ "$DRY_RUN" -eq 1 ] && PS_ARGS+=("-DryRun")
            [ "$NO_PATH" -eq 1 ] && PS_ARGS+=("-NoPath")
            [ "$LOCAL_ONLY" -eq 1 ] && PS_ARGS+=("-LocalOnly")
            [ "$REPO" != "maurelpro/bmau" ] && PS_ARGS+=("-Repo" "$REPO")
            [ "$VERSION" != "latest" ] && PS_ARGS+=("-Version" "$VERSION")
            [ -n "$BASE_URL" ] && PS_ARGS+=("-BaseUrl" "$BASE_URL")
            if [ "$INSTALL_DIR" != "${XDG_DATA_HOME:-$HOME/.local/share}/bmau" ]; then
                WIN_DIR="$(cygpath -w "$INSTALL_DIR" 2>/dev/null || printf '%s' "$INSTALL_DIR")"
                PS_ARGS+=("-InstallDir" "$WIN_DIR")
            fi
            WIN_CMD="$(cygpath -w "$REPO_ROOT/install/install.cmd" 2>/dev/null || printf '%s\\install.cmd' "$REPO_ROOT/install")"
            # exec : cmd.exe partage cette console (pas de nouvelle fenetre).
            # //c : empeche Git Bash/MSYS de convertir /c en chemin Windows.
            exec cmd.exe //c "$WIN_CMD" "${PS_ARGS[@]}"
        fi
        fail "Sur Windows, lancez install\\install.cmd (double-clic ou depuis cmd), pas install.sh directement. install.sh sert a Linux et macOS."
        ;;
esac

case "$OS:$ARCH" in
    Linux:x86_64|Linux:amd64)
        PLATFORM="linux"
        ASSET="bmau-linux-x86_64.tar.gz"
        ;;
    Linux:aarch64|Linux:arm64)
        fail "Aucun binaire Linux arm64 n'est publie pour l'instant. Utilisez x86_64 ou compilez depuis les sources sur cette machine."
        ;;
    Darwin:arm64|Darwin:aarch64)
        PLATFORM="macos"
        ASSET="bmau-macos-arm64.tar.gz"
        ;;
    Darwin:x86_64|Darwin:amd64)
        PLATFORM="macos"
        ASSET="bmau-macos-x86_64.tar.gz"
        ;;
    *)
        fail "systeme non supporte : $OS/$ARCH (Windows : install/install.cmd, Linux/macOS : ce script)"
        ;;
esac

# --- Mode local : executable deja present dans le depot (sans pip) ---
LOCAL_BINARY=""
if [ -n "$REPO_ROOT" ]; then
    for CANDIDATE in \
        "$REPO_ROOT/release/$PLATFORM/bmau" \
        "$REPO_ROOT/dist/bmau" \
        "$REPO_ROOT/build/package/$PLATFORM/bmau"; do
        if [ -f "$CANDIDATE" ]; then
            LOCAL_BINARY="$CANDIDATE"
            break
        fi
    done
fi

if [ "$LOCAL_ONLY" -eq 1 ] && [ -z "$LOCAL_BINARY" ]; then
    fail "Aucun executable local trouve (release/$PLATFORM/bmau, dist/bmau, build/package/$PLATFORM/bmau). Compilez d'abord sur cette machine (packaging/build.sh, reserve au developpeur) ou retirez --local-only pour telecharger la release GitHub. Aucun pip n'est requis dans les deux cas."
fi

if [ -z "$LOCAL_BINARY" ]; then
    if [ -z "$BASE_URL" ]; then
        [ -n "$REPO" ] || fail "Depot GitHub non configure : definissez BMAU_REPO=maurelpro/bmau ou passez --repo maurelpro/bmau."
        if [ "$VERSION" = "latest" ]; then
            BASE_URL="https://github.com/$REPO/releases/latest/download"
        else
            CLEAN_VERSION="${VERSION#v}"
            BASE_URL="https://github.com/$REPO/releases/download/v$CLEAN_VERSION"
        fi
    fi
    BASE_URL="${BASE_URL%/}"
    MODE="online"
else
    MODE="local"
fi

if [ "$DRY_RUN" -eq 1 ]; then
    echo "DryRun : aucune modification ne sera faite."
    echo "  mode      : $MODE${LOCAL_BINARY:+ ($LOCAL_BINARY)}"
    echo "  systeme   : $OS/$ARCH"
    [ "$MODE" = "online" ] && echo "  URL       : $BASE_URL"
    echo "  version   : $VERSION"
    echo "  asset     : $ASSET"
    echo "  dossier   : $INSTALL_DIR"
    echo "  lien      : $BIN_DIR/bmau"
    echo "  pip       : non utilise"
    if [ "$NO_PATH" -eq 1 ]; then
        echo "  PATH      : non modifie"
    else
        echo "  PATH      : ajout de $BIN_DIR aux profils de shell"
    fi
    exit 0
fi

download() {
    url="$1"
    destination="$2"
    if command -v curl >/dev/null 2>&1; then
        curl -fL --retry 3 --connect-timeout 15 -o "$destination" "$url"
    elif command -v wget >/dev/null 2>&1; then
        wget -q -O "$destination" "$url"
    else
        fail "curl ou wget est requis pour telecharger bmau."
    fi
}

WORK_DIR="$(mktemp -d "${TMPDIR:-/tmp}/bmau-install.XXXXXX")"
cleanup() { rm -rf "$WORK_DIR"; }
trap cleanup EXIT

if [ "$MODE" = "local" ]; then
    SOURCE_ROOT="$(dirname "$LOCAL_BINARY")"
    info "Mode local : copie de $SOURCE_ROOT"
    info "Aucun telechargement, aucun Python, aucun pip."
    mkdir -p "$INSTALL_DIR" "$BIN_DIR"
    for ITEM in "$SOURCE_ROOT"/* "$SOURCE_ROOT"/.[!.]*; do
        [ -e "$ITEM" ] || continue
        NAME="$(basename "$ITEM")"
        case "$NAME" in
            *.tar.gz|*.zip|*.sha256|SHA256SUMS|.gitkeep) ;;
            *) cp -R "$ITEM" "$INSTALL_DIR/" ;;
        esac
    done
    [ -f "$INSTALL_DIR/bmau" ] || cp "$LOCAL_BINARY" "$INSTALL_DIR/bmau"
else
    info "Telechargement de $BASE_URL/$ASSET"
    download "$BASE_URL/$ASSET" "$WORK_DIR/$ASSET"

    if download "$BASE_URL/SHA256SUMS" "$WORK_DIR/SHA256SUMS" 2>/dev/null; then
        EXPECTED="$(awk -v name="$ASSET" '
            {
                n = $2
                sub(/\r$/, "", n)
                sub(/^\*/, "", n)
                sub(/^\.\//, "", n)
                if (n == name) { print $1; exit }
            }' "$WORK_DIR/SHA256SUMS")"
        [ -n "$EXPECTED" ] || fail "entree $ASSET absente de SHA256SUMS"
        if command -v sha256sum >/dev/null 2>&1; then
            ACTUAL="$(sha256sum "$WORK_DIR/$ASSET" | awk '{print $1}')"
        else
            ACTUAL="$(shasum -a 256 "$WORK_DIR/$ASSET" | awk '{print $1}')"
        fi
        [ "$EXPECTED" = "$ACTUAL" ] || fail "checksum SHA256 invalide pour $ASSET"
        info "Checksum SHA256 verifie."
    else
        if [ "${BMAU_SKIP_CHECKSUM:-0}" = "1" ]; then
            warn "SHA256SUMS indisponible ; verification ignoree (BMAU_SKIP_CHECKSUM=1)."
        else
            fail "SHA256SUMS indisponible. Definissez BMAU_SKIP_CHECKSUM=1 pour ignorer la verification (non recommande)."
        fi
    fi

    mkdir -p "$WORK_DIR/extract"
    tar -xzf "$WORK_DIR/$ASSET" -C "$WORK_DIR/extract"
    BINARY="$(find "$WORK_DIR/extract" -type f -name bmau | head -n 1)"
    [ -n "$BINARY" ] || fail "binaire bmau absent de l'archive $ASSET"
    SOURCE_ROOT="$(dirname "$BINARY")"

    mkdir -p "$INSTALL_DIR" "$BIN_DIR"
    cp -R "$SOURCE_ROOT"/. "$INSTALL_DIR"/
fi

chmod +x "$INSTALL_DIR/bmau"

if [ "$BIN_DIR" != "$INSTALL_DIR" ]; then
    ln -sf "$INSTALL_DIR/bmau" "$BIN_DIR/bmau"
fi
if [ "$OS" = "Darwin" ] && command -v xattr >/dev/null 2>&1; then
    xattr -d com.apple.quarantine "$INSTALL_DIR/bmau" 2>/dev/null || true
fi
info "Installe dans $INSTALL_DIR"

add_path_block() {
    profile="$1"
    [ -f "$profile" ] || touch "$profile"
    if grep -qF '# >>> bmau >>>' "$profile"; then
        return 0
    fi
    escaped="${BIN_DIR//\"/\\\"}"
    {
        echo ''
        echo '# >>> bmau >>>'
        echo 'case ":$PATH:" in'
        echo "  *\":$escaped:\"*) ;;"
        echo "  *) export PATH=\"$escaped:\$PATH\" ;;"
        echo 'esac'
        echo '# <<< bmau <<<'
    } >> "$profile"
}

if [ "$NO_PATH" -eq 0 ]; then
    SHELL_NAME="$(basename "${SHELL:-}")"
    PROFILES="$HOME/.profile"
    case "$SHELL_NAME" in
        zsh)
            PROFILES="$PROFILES $HOME/.zshrc"
            ;;
        bash)
            PROFILES="$PROFILES $HOME/.bashrc"
            if [ "$OS" = "Darwin" ]; then
                PROFILES="$PROFILES $HOME/.bash_profile"
            fi
        ;;
        fish)
            warn "fish detecte : ajoutez manuellement $BIN_DIR a fish_user_paths."
            ;;
    esac
    for profile in $PROFILES; do
        add_path_block "$profile"
        info "PATH : bloc bmau dans $profile"
    done
    export PATH="$BIN_DIR:$PATH"
else
    info "PATH non modifie (--no-path)."
fi

info "Verification de l'installation"
VERSION_OUTPUT="$("$INSTALL_DIR/bmau" --version)"
printf '%s\n' "$VERSION_OUTPUT" | grep -Eq '^bmau[[:space:]]+[0-9]' \
    || fail "sortie --version inattendue : $VERSION_OUTPUT"

"$INSTALL_DIR/bmau" --help >/dev/null

SMOKE_SOURCE="$INSTALL_DIR/examples/hello.bm"
if [ ! -f "$SMOKE_SOURCE" ] && [ -n "$REPO_ROOT" ] && [ -f "$REPO_ROOT/Examples/Ctrl_simpleV0/main.bm" ]; then
    SMOKE_SOURCE="$REPO_ROOT/Examples/Ctrl_simpleV0/main.bm"
fi
SMOKE_OUT="$WORK_DIR/smoke-out"
if [ -f "$SMOKE_SOURCE" ]; then
    "$INSTALL_DIR/bmau" "$SMOKE_SOURCE" --out "$SMOKE_OUT" >/dev/null
    [ -f "$SMOKE_OUT/program.awl" ] || fail "program.awl absent de la compilation de verification"
    info "Compilation de verification OK (program.awl)."
else
    warn "examples/hello.bm absent ; compilation de verification ignoree."
fi

if [ "$NO_PATH" -eq 0 ]; then
    command -v bmau >/dev/null 2>&1 || fail "bmau n'est pas visible dans le PATH de cette session"
    info "Commande disponible : $(command -v bmau)"
fi

printf '\nInstallation terminee (mode %s) : %s\n' "$MODE" "$VERSION_OUTPUT"
printf '  dossier  : %s\n' "$INSTALL_DIR"
printf '  commande : bmau --help\n'
if [ "$NO_PATH" -eq 0 ]; then
    printf '  PATH     : %s (redemarrez le terminal ou sourcez votre profil)\n' "$BIN_DIR"
else
    printf '  PATH     : ajoutez manuellement %s\n' "$BIN_DIR"
fi

if [ "$NO_BACKEND_PROMPT" -eq 0 ] && [ -t 0 ]; then
    printf 'Installer les backend(s) par defaut maintenant ? [o/N] '
    read -r _ans || _ans=""
    case "$_ans" in
        [OoYy]*)
            "$INSTALL_DIR/bmau" --install-default-backends || warn "Installation des backends par defaut en echec — relancez : bmau --install-default-backends"
            ;;
        *)
            printf 'Vous pouvez les installer a tout moment : bmau --install-default-backends\n'
            ;;
    esac
fi

pause_if_needed
