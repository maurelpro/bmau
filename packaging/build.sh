#!/usr/bin/env bash
# Construit et empaquette bmau pour Linux ou macOS, sans publier.
# Depose le binaire, la configuration et l'archive dans release/<plateforme>.
# Les dossiers temporaires build/ et dist/ sont supprimes a la fin.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

SKIP_SMOKE=0
NO_PACKAGE=0
KEEP_WORK=0
while [ "$#" -gt 0 ]; do
    case "$1" in
        --skip-smoke) SKIP_SMOKE=1; shift ;;
        --no-package) NO_PACKAGE=1; shift ;;
        --keep-work) KEEP_WORK=1; shift ;;
        -h|--help)
            echo "Usage : packaging/build.sh [--skip-smoke] [--no-package] [--keep-work]"
            exit 0
            ;;
        *) echo "Option inconnue : $1" >&2; exit 2 ;;
    esac
done

OS="$(uname -s)"
ARCH="$(uname -m)"
case "$OS:$ARCH" in
    Linux:x86_64|Linux:amd64)
        PLATFORM=linux
        ASSET=bmau-linux-x86_64.tar.gz
        ;;
    Darwin:arm64|Darwin:aarch64)
        PLATFORM=macos
        ASSET=bmau-macos-arm64.tar.gz
        ;;
    Darwin:x86_64|Darwin:amd64)
        PLATFORM=macos
        ASSET=bmau-macos-x86_64.tar.gz
        ;;
    *)
        echo "Plateforme non supportee : $OS/$ARCH" >&2
        exit 1
        ;;
esac

RELEASE_DIR="release/$PLATFORM"
SUCCEEDED=0

cleanup() {
    if [ "$SUCCEEDED" -eq 1 ] && [ "$KEEP_WORK" -eq 0 ]; then
        rm -rf build dist
    fi
}
trap cleanup EXIT

echo "==> Verification de Python"
PYTHON=""
for candidate in ${BMAU_PYTHON:-python3 python}; do
    command -v "$candidate" >/dev/null 2>&1 || continue
    if "$candidate" -c "import PyInstaller, PIL" >/dev/null 2>&1; then
        PYTHON="$candidate"
        break
    fi
done
if [ -z "$PYTHON" ]; then
    echo "PyInstaller et Pillow sont requis : python3 -m pip install --upgrade pyinstaller pillow" >&2
    exit 1
fi

echo "==> Generation des icones"
"$PYTHON" packaging/make_icons.py

echo "==> PyInstaller"
"$PYTHON" -m PyInstaller --clean --noconfirm packaging/bmau.spec

if [ "$SKIP_SMOKE" -eq 0 ]; then
    echo "==> Verification du binaire"
    ./dist/bmau --version
    ./dist/bmau --help >/dev/null
    rm -rf build/smoke
    ./dist/bmau Examples/Ctrl_simpleV0/main.bm --out build/smoke
    [ -f build/smoke/program.awl ] || { echo "program.awl absent de la verification." >&2; exit 1; }
    echo "==> Verification OK"
fi

if [ "$NO_PACKAGE" -eq 1 ]; then
    SUCCEEDED=1
    echo "==> Empaquetage ignore (--no-package)"
    exit 0
fi

echo "==> Preparation de $RELEASE_DIR"
mkdir -p "$RELEASE_DIR/examples"
cp dist/bmau "$RELEASE_DIR/bmau"
cp packaging/README.txt "$RELEASE_DIR/README.txt"
cp conf.toml "$RELEASE_DIR/conf.toml.example"
cp Examples/Ctrl_simpleV0/main.bm "$RELEASE_DIR/examples/hello.bm"
cp assets/logo-bm.svg assets/logo-bm.png assets/logo-bm-app.png "$RELEASE_DIR/"
if [ -f assets/logo-bm.icns ]; then
    cp assets/logo-bm.icns "$RELEASE_DIR/"
fi

ARCHIVE="$RELEASE_DIR/$ASSET"
SUM_FILE="$RELEASE_DIR/SHA256SUMS"
SIG_FILE="$ARCHIVE.sha256"
rm -f "$ARCHIVE" "$SUM_FILE" "$SIG_FILE"

TMP_ARCHIVE="${TMPDIR:-/tmp}/bmau-$$.tar.gz"
tar -C "$RELEASE_DIR" -czf "$TMP_ARCHIVE" .
mv "$TMP_ARCHIVE" "$ARCHIVE"

if command -v sha256sum >/dev/null 2>&1; then
    HASH="$(sha256sum "$ARCHIVE" | awk '{print $1}')"
else
    HASH="$(shasum -a 256 "$ARCHIVE" | awk '{print $1}')"
fi
printf '%s  %s\n' "$HASH" "$ASSET" > "$SUM_FILE"
printf '%s  %s\n' "$HASH" "$ASSET" > "$SIG_FILE"

SUCCEEDED=1
echo ''
echo "Paquet $PLATFORM pret :"
echo "  dossier : $RELEASE_DIR"
echo "  archive : $ARCHIVE"
echo "  sommes  : $SUM_FILE"
echo 'Aucune publication GitHub effectuee.'
