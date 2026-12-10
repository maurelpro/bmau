"""Diagnostic — état en lecture seule des fondations du compilateur.

Aucune écriture, aucun test, aucun golden. Tout passe par fileManag.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.init_compiler import FOLDER_UID, init_registry
from scripts.map_Token import BM_TOKEN_MAP
from src.bm_core.config import load_index
from src.bm_logger import key_const as K
from src.bm_logger.logger import Logger
from src.bm_utils.fileManag import join_path, read_text
from src.bm_utils.reg_values import RegValues

BACKEND_FILE = "plc_backend.py"
REQUIRED_FUNCTIONS = ("describe", "handle_args", "validate", "generate")


def _column(label: str, value: object) -> None:
    print(f"{label:<28} {value}")


def _tokens() -> None:
    print("[tokens]")
    registry = init_registry()
    names = [name for entries in BM_TOKEN_MAP.values() for name in entries]
    _column("kinds", len(BM_TOKEN_MAP))
    _column("UID référencés", len(names))
    _column("UID uniques", len(set(names)))
    _column("UID registre", len(registry.list_uid) - 1)
    _column("1er kind", next(iter(BM_TOKEN_MAP)))


def _generated() -> None:
    print("[générés]")
    for name in ("kind_tok.py", "uid_tok.py", "tokUid_map.py"):
        path = join_path(str(ROOT), FOLDER_UID, name)
        try:
            text = read_text(path)
            state = f"OK ({len(text.splitlines())} lignes)"
        except OSError as exc:
            state = f"MANQUANT ({exc.strerror})"
        _column(name, state)


def _tok_uid_map() -> None:
    try:
        module = importlib.import_module("src.bm_uid.tokUid_map")
    except ImportError as exc:
        _column("tokUid_map", f"MANQUANT ({exc})")
        return
    mapping = module.tokUid_map
    first = [RegValues.get_uid(name) for name in BM_TOKEN_MAP["BM_KEYWORD"]]
    ok = bool(mapping) and mapping[0] == first
    _column("tokUid_map groupes", len(mapping))
    _column("1er = BM_KEYWORD", "OK" if ok else "INCOHÉRENT")


def _backends() -> None:
    print("[backends]")
    index = load_index()
    _column("default", index.get("default"))
    for ref, entry in index.get("automates", {}).items():
        folder = str(entry.get("folder", ""))
        path = join_path(str(ROOT), "Backend", folder, BACKEND_FILE)
        label = f"{ref} -> {folder}"
        try:
            read_text(path)
            state = "OK"
        except OSError as exc:
            _column(label, f"MANQUANT ({exc.strerror})")
            continue
        try:
            module = importlib.import_module(f"Backend.{folder}.plc_backend")
            missing = [
                name for name in REQUIRED_FUNCTIONS
                if not callable(getattr(module, name, None))
            ]
            state = "OK" if not missing else f"CONTRAT INCOMPLET : {', '.join(missing)}"
        except ImportError as exc:
            state = f"IMPORT KO ({exc})"
        _column(label, state)


def _logger() -> None:
    print("[logger]")
    Logger.DEV_MODE = True  # la clé reste visible sur la même ligne
    keys = (
        K.MAIN, K.BMAU, K.CORE, K.PARSER, K.LEXER,
        K.TOKENIZER, K.PROJECT_BUILDER, K.TRANSFORMER,
    )
    logger = Logger(keys[0])
    for key in keys:
        logger = Logger(key)
        logger.notice("notice", "CODE")
        logger.info("info", "CODE")
        logger.warning("warning", "CODE")
    state = ", ".join(logger.disabled_notices()) or "aucune"
    _column("notices desactivees", state)


def main() -> int:
    _tokens()
    _generated()
    _tok_uid_map()
    _backends()
    _logger()
    return 0


if __name__ == "__main__":
    sys.exit(main())
