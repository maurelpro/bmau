# -*- mode: python ; coding: utf-8 -*-
"""PyInstaller one-file build for the bmau CLI."""

import sys
from pathlib import Path

ROOT = Path(SPECPATH).resolve().parent

hiddenimports = []
for base in (ROOT / "src",):
    if not base.exists():
        continue
    for module_file in sorted(base.rglob("*.py")):
        if "__pycache__" in module_file.parts:
            continue
        relative = module_file.relative_to(ROOT).with_suffix("")
        hiddenimports.append(".".join(relative.parts))

datas = []
for rel, dest in [
    ("conf.toml", "."),
    ("assets/logo-bm.svg", "assets"),
    ("assets/logo-bm.png", "assets"),
    ("assets/logo-bm-app.png", "assets"),
]:
    candidate = ROOT / rel
    if candidate.exists():
        datas.append((str(candidate), dest))


def _first_existing(*names: str):
    for name in names:
        candidate = ROOT / "assets" / name
        if candidate.exists():
            return candidate
    return None


icon = None
if sys.platform.startswith("win"):
    icon = _first_existing("logo-bm.ico")
elif sys.platform == "darwin":
    icon = _first_existing("logo-bm.icns")

a = Analysis(
    [str(ROOT / "packaging" / "bmau_entry.py")],
    pathex=[str(ROOT)],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        "tkinter",
        "matplotlib",
        "numpy",
        "pandas",
        "scipy",
        "pytest",
        "setuptools",
        "pip",
    ],
    noarchive=False,
)

pyz = PYZ(a.pure)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="bmau",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    icon=str(icon) if icon is not None else None,
)
