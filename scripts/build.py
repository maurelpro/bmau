"""Construit le binaire BMAU et prépare le dossier de release.

Le dossier de release contient volontairement deux éléments :
    bmau.exe (ou bmau sur Linux/macOS)
    Backend/   <- scripts, modifiables sans recompiler
"""

import argparse
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", default="bmau")
    args = ap.parse_args()

    dist = ROOT / "dist"
    staged = dist / "Bmau"
    if staged.exists():
        shutil.rmtree(staged)
    staged.mkdir(parents=True)

    subprocess.run(
        [sys.executable, "-m", "PyInstaller", "--onefile", "--clean",
         "--noconfirm", "--name", args.name, str(ROOT / "src" / "main.py")],
        cwd=str(ROOT), check=True,
    )

    exe_name = args.name + (".exe" if platform.system() == "Windows" else "")
    exe = dist / exe_name
    if not exe.is_file():
        raise SystemExit(f"binaire introuvable: {exe}")
    shutil.copy2(exe, staged / exe_name)
    shutil.copytree(ROOT / "Backend", staged / "Backend")

    system = platform.system().lower()
    machine = platform.machine().lower().replace("amd64", "x64").replace("arm64", "arm64")
    artifact = f"bmau-{system}-{machine}"
    (dist / "artifact_name.txt").write_text(artifact, encoding="utf-8")

    print(f"Release prête: {staged}")
    print(f"Artifact: {artifact}")
    print("Contenu:", ", ".join(p.name for p in staged.iterdir()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
