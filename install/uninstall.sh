#!/usr/bin/env bash
# Désinstalle bmau de Linux ou macOS.
# Les fichiers de configuration et les sorties utilisateur sont conservés.

set -euo pipefail

INSTALL_DIR="${BMAU_INSTALL_DIR:-${XDG_DATA_HOME:-$HOME/.local/share}/bmau}"
BIN_DIR="${BMAU_BIN_DIR:-${XDG_BIN_HOME:-$HOME/.local/bin}}"
DRY_RUN=0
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
fail() {
    printf 'Erreur : %s\n' "$*" >&2
    pause_if_needed
    exit 1
}

usage() {
    cat <<'EOF'
Usage : uninstall.sh [options]

Options :
  --install-dir DIR     dossier d'installation
  --bin-dir DIR         dossier du lien bmau
  --dry-run             afficher les actions sans désinstaller
  --no-pause            ne pas attendre une touche à la fin
  -h, --help            afficher cette aide
EOF
}

while [ "$#" -gt 0 ]; do
    case "$1" in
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
        --dry-run)
            DRY_RUN=1
            shift
            ;;
        --no-pause)
            PAUSE_AT_END=0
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

[ -n "${HOME:-}" ] || fail "HOME non défini."

if [ "$DRY_RUN" -eq 1 ]; then
    echo "DryRun : aucune modification ne sera faite."
    echo "  dossier : $INSTALL_DIR"
    echo "  lien    : $BIN_DIR/bmau"
    echo "  profils : retrait du bloc bmau"
    exit 0
fi

if [ -e "$BIN_DIR/bmau" ] || [ -L "$BIN_DIR/bmau" ]; then
    rm -f "$BIN_DIR/bmau"
    info "Lien supprimé : $BIN_DIR/bmau"
else
    info "Lien déjà absent : $BIN_DIR/bmau"
fi

if [ -d "$INSTALL_DIR" ]; then
    rm -rf "$INSTALL_DIR"
    info "Dossier supprimé : $INSTALL_DIR"
else
    info "Dossier déjà absent : $INSTALL_DIR"
fi

remove_path_block() {
    profile="$1"
    [ -f "$profile" ] || return 0
    if ! grep -qF '# >>> bmau >>>' "$profile"; then
        return 0
    fi
    temp="$(mktemp "${TMPDIR:-/tmp}/bmau-profile.XXXXXX")"
    awk '
        /# >>> bmau >>>/ { skip = 1; next }
        /# <<< bmau <<</ { skip = 0; next }
        !skip { print }
    ' "$profile" > "$temp"
    mv "$temp" "$profile"
    info "Bloc PATH retiré de $profile"
}

SHELL_NAME="$(basename "${SHELL:-}")"
PROFILES="$HOME/.profile"
case "$SHELL_NAME" in
    zsh)
        PROFILES="$PROFILES $HOME/.zshrc"
        ;;
    bash)
        PROFILES="$PROFILES $HOME/.bashrc"
        if [ "$(uname -s)" = "Darwin" ]; then
            PROFILES="$PROFILES $HOME/.bash_profile"
        fi
        ;;
esac
for profile in $PROFILES; do
    remove_path_block "$profile"
done

echo ''
echo 'bmau désinstallé.'
echo 'Les fichiers de configuration et les sorties utilisateur sont conservés.'

pause_if_needed
