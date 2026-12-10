"""Helpers fichiers : lecture/écriture centralisées, aucune logique métier."""

import os
import shutil
import tarfile
import tempfile
import zipfile
from pathlib import Path


def ensure_dir(path: str | os.PathLike) -> Path:
    p = Path(path)
    p.mkdir(parents=True, exist_ok=True)
    return p


def read_text(path: str | os.PathLike) -> str:
    return Path(path).read_text(encoding="utf-8-sig")


def write_text(path: str | os.PathLike, content: str) -> int:
    p = Path(path)
    ensure_dir(p.parent)
    p.write_text(content, encoding="utf-8", newline="")
    return len(content)


def write_bytes(path: str | os.PathLike, content: bytes) -> int:
    p = Path(path)
    ensure_dir(p.parent)
    p.write_bytes(content)
    return len(content)


def append_text(path: str | os.PathLike, content: str) -> int:
    p = Path(path)
    ensure_dir(p.parent)
    with p.open("a", encoding="utf-8", newline="") as handle:
        handle.write(content)
    return len(content)


def copy_file(src: str | os.PathLike, dst: str | os.PathLike) -> None:
    ensure_dir(Path(dst).parent)
    shutil.copy2(src, dst)


def make_temp_dir(prefix: str = "bmau-") -> str:
    return tempfile.mkdtemp(prefix=prefix)


def resolve_path(path: str | os.PathLike) -> str:
    """Résolution absolue unique, sans appeler Path.resolve() ailleurs."""
    return str(Path(path).resolve())


def parent_path(path: str | os.PathLike) -> str:
    return str(Path(path).parent)


def join_path(base: str | os.PathLike, *parts) -> str:
    return str(Path(base).joinpath(*parts))


def canonical_path(path: str | os.PathLike) -> str:
    """Clé unique d'un chemin : une seule normalisation pour tout le projet."""
    return os.path.normcase(os.path.realpath(os.fspath(path))).replace("\\", "/")


def remove_dir(path: str | os.PathLike):
    shutil.rmtree(path, ignore_errors=True)


def path_exists(path: str | os.PathLike) -> bool:
    return Path(path).exists()


def is_dir(path: str | os.PathLike) -> bool:
    return Path(path).is_dir()


def is_file(path: str | os.PathLike) -> bool:
    return Path(path).is_file()


def copy_tree(src: str | os.PathLike, dst: str | os.PathLike) -> None:
    """Copie un arbre (hors caches Python) vers dst, en créant les parents."""
    shutil.copytree(
        src,
        dst,
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        dirs_exist_ok=True,
    )


def list_dir(path: str | os.PathLike) -> list[str]:
    """Noms des entrées d'un dossier (triés)."""
    return sorted(os.listdir(path))


def extract_zip(archive: str | os.PathLike, dest: str | os.PathLike) -> None:
    """Extrait une archive zip dans dest (créé au besoin)."""
    ensure_dir(dest)
    with zipfile.ZipFile(archive) as zf:
        zf.extractall(dest)


def extract_tar_gz(archive: str | os.PathLike, dest: str | os.PathLike) -> None:
    """Extrait une archive .tar.gz dans dest (créé au besoin)."""
    ensure_dir(dest)
    with tarfile.open(archive, "r:gz") as tf:
        tf.extractall(dest, filter="data")
