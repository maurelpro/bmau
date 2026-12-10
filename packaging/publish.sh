#!/usr/bin/env bash
# Prepare la publication bmau : transfere les developpements separes
# (backends dans bmau_Backend, exemples dans Bmau_Project Examples)
# dans le depot bmau (Backend/, Examples/). Aucun appel git.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PARENT="$(dirname "$ROOT")"
BACKEND_SOURCE="$PARENT/bmau_Backend"
EXAMPLES_SOURCE="$PARENT/Bmau_Project Examples"
DRY_RUN=0

while [ "$#" -gt 0 ]; do
    case "$1" in
        --dry-run) DRY_RUN=1; shift ;;
        --backend-source)
            [ "$#" -ge 2 ] || { echo "Option --backend-source sans valeur" >&2; exit 2; }
            BACKEND_SOURCE="$2"; shift 2 ;;
        --backend-source=*) BACKEND_SOURCE="${1#*=}"; shift ;;
        --examples-source)
            [ "$#" -ge 2 ] || { echo "Option --examples-source sans valeur" >&2; exit 2; }
            EXAMPLES_SOURCE="$2"; shift 2 ;;
        --examples-source=*) EXAMPLES_SOURCE="${1#*=}"; shift ;;
        -h|--help)
            echo "Usage : packaging/publish.sh [--dry-run] [--backend-source DIR] [--examples-source DIR]"
            exit 0 ;;
        *) echo "Option inconnue : $1" >&2; exit 2 ;;
    esac
done

sync_children() {
    label="$1"
    source="$2"
    dest="$3"
    if [ ! -d "$source" ]; then
        echo "IGNORE ($label) : source absente : $source"
        return 0
    fi
    for child in "$source"/*/; do
        [ -d "$child" ] || continue
        name="$(basename "$child")"
        [ "$name" = "__pycache__" ] && continue
        count="$(find "$child" -type f ! -path '*/__pycache__/*' ! -name '*.pyc' ! -path '*/out/*' | wc -l | tr -d ' ')"
        echo "$label $name -> $dest/$name ($count fichiers)"
        [ "$DRY_RUN" -eq 1 ] && continue
        mkdir -p "$dest/$name"
        (cd "$child" && find . -type f ! -path './__pycache__/*' ! -name '*.pyc' ! -path './out/*' -print0 |
            while IFS= read -r -d '' f; do
                mkdir -p "$dest/$name/$(dirname "$f")"
                cp "$f" "$dest/$name/$f"
            done)
    done
}

echo "==> Backends séparés -> Backend/"
sync_children "backend" "$BACKEND_SOURCE" "$ROOT/Backend"
echo "==> Exemples séparés -> Examples/"
sync_children "exemple" "$EXAMPLES_SOURCE" "$ROOT/Examples"
if [ "$DRY_RUN" -eq 1 ]; then
    echo "DryRun : aucune copie effectuee."
else
    echo "Transfert termine. Relisez (git status) avant tout commit/push."
fi
