"""Logger — classe instance : la clé est donnée au constructeur.

Aucun texte métier traduit ici : le message est toujours passé en entrée.
Pas de singleton : chaque logger garde sa clé et ses réglages dans ``self``.
"""

from __future__ import annotations

import json
import os
import sys

from src.bm_logger import key_const as K
from src.bm_utils.fileManag import append_text, read_text

# Couleurs ANSI par niveau : succès/notice vert, info cyan, warning jaune, erreur rouge.
_COLOR_BY_LEVEL = {
    K.NOTICE: "\x1b[32m",
    K.INFO: "\x1b[36m",
    K.WARNING: "\x1b[33m",
    K.ERROR: "\x1b[31m",
}
_RESET = "\x1b[0m"
_vt_checked = False


def _enable_virtual_terminal() -> None:
    """Active les séquences ANSI dans la console Windows (best effort, une fois)."""
    global _vt_checked
    if _vt_checked:
        return
    _vt_checked = True
    if os.name != "nt":
        return
    try:
        import ctypes

        kernel32 = ctypes.windll.kernel32
        handle = kernel32.GetStdHandle(-11)  # STD_OUTPUT_HANDLE
        mode = ctypes.c_uint32()
        if kernel32.GetConsoleMode(handle, ctypes.byref(mode)):
            kernel32.SetConsoleMode(handle, mode.value | 0x0004)
    except Exception:
        pass


def colors_enabled(stream=None) -> bool:
    """Couleurs si la sortie est un terminal, hors NO_COLOR/CLICOLOR=0/TERM=dumb."""
    if os.environ.get("NO_COLOR") is not None:
        return False
    if os.environ.get("CLICOLOR") == "0":
        return False
    if os.environ.get("TERM") == "dumb":
        return False
    target = stream if stream is not None else sys.stdout
    try:
        if not target.isatty():
            return False
    except Exception:
        return False
    _enable_virtual_terminal()
    return True


def colorize(line: str, level: str, stream=None) -> str:
    """Enveloppe la ligne dans la couleur du niveau, si les couleurs sont actives."""
    color = _COLOR_BY_LEVEL.get(level)
    if color and colors_enabled(stream):
        return f"{color}{line}{_RESET}"
    return line


class Logger:
    MIN_LEVEL = K.NOTICE
    DEV_MODE = K.DEV_MODE
    NAME_PLC = "PLC"
    NAME_PLC_FIELDS = ("targetName", "folder")
    BACKEND_INDEX = "Backend/res_Backend.json"
    _disabled_notices: set[str] = set()
    _log_path: str | None = None

    def __init__(
        self,
        key_logger: str,
        dev_mode: bool | None = None,
        name_plc: str | None = None,
        ref_plc: str | None = None,
        backend_index_path: str | None = None,
    ) -> None:
        self.key_logger = key_logger
        self.dev_mode = self.DEV_MODE if dev_mode is None else dev_mode
        self.name_plc = self.NAME_PLC
        self.name_plc_display = self.NAME_PLC
        self.backend_index_path = backend_index_path or self.BACKEND_INDEX
        if name_plc is not None:
            self.set_NamePlc(name_plc)
        elif self.key_logger in (K.TRANSFORMER, K.TRANS_BACKEND):
            self.set_NamePlc(ref_plc)
        else:
            self.set_NamePlc(self.NAME_PLC)

    @classmethod
    def set_dev_mode(cls, enabled: bool) -> None:
        """Mode développeur par défaut des prochains Logger (issu de la configuration)."""
        cls.DEV_MODE = bool(enabled)

    @classmethod
    def set_log_file(cls, path: str | None) -> None:
        """Journalise aussi chaque message dans un fichier (None = console seule)."""
        cls._log_path = path or None

    def set_NamePlc(self, name: str | None = None, ref_plc: str | None = None) -> None:
        """Règle `self.name_plc`, depuis l'argument ou `Backend/res_Backend.json`."""
        explicit = name if name is not None else ref_plc
        if explicit:
            self.name_plc = explicit
        else:
            resolved = self._name_plc_from_backend_index(ref_plc)
            self.name_plc = resolved or self.NAME_PLC
        self.name_plc_display = self._backend_display_name(self.name_plc) or self.name_plc

    def _backend_display_name(self, wanted: str | None) -> str | None:
        """Nom d'affichage du backend (champ `targetName` de l'annuaire) si correspondance exacte."""
        if not wanted:
            return None
        try:
            data = json.loads(read_text(self.backend_index_path))
        except (OSError, ValueError, TypeError):
            return None
        automates = data.get("automates", {}) if isinstance(data, dict) else {}
        if not isinstance(automates, dict):
            return None
        for key, entry in automates.items():
            if not isinstance(entry, dict):
                continue
            if wanted in (key, entry.get("targetName"), entry.get("folder")):
                return self._name_from_backend_entry(key, entry)
        return None

    def _name_plc_from_backend_index(self, ref_plc: str | None = None) -> str | None:
        try:
            data = json.loads(read_text(self.backend_index_path))
        except (OSError, ValueError, TypeError):
            return None

        automates = data.get("automates", {}) if isinstance(data, dict) else {}
        wanted = ref_plc or data.get("default")
        entries = []

        if isinstance(automates, dict):
            for key, entry in automates.items():
                if isinstance(entry, dict):
                    entries.append((key, entry))
                    if wanted and (
                        key == wanted
                        or entry.get("targetName") == wanted
                        or entry.get("folder") == wanted
                    ):
                        return self._name_from_backend_entry(key, entry)

        if wanted:
            for key, entry in entries:
                if key == wanted:
                    return self._name_from_backend_entry(key, entry)

        if isinstance(wanted, str):
            for key, entry in entries:
                if key == wanted or entry.get("targetName") == wanted:
                    return self._name_from_backend_entry(key, entry)

        if entries:
            key, entry = entries[0]
            return self._name_from_backend_entry(key, entry)
        return None

    def _name_from_backend_entry(self, key: str, entry: dict) -> str | None:
        for field_name in self.NAME_PLC_FIELDS:
            value = entry.get(field_name)
            if value:
                return str(value)
        return str(key)

    def _prefix(self, level: str, code_msg: str) -> str:
        if self.dev_mode:
            return f"[{self.key_logger}][{level}][{code_msg}]"
        if self.key_logger in (K.TRANSFORMER, K.TRANS_BACKEND):
            return f"[{self.name_plc_display}][{level}][{code_msg}]"
        return f"[{K.BMAU}][{level}][{code_msg}]"

    def log(self, level: str, msg: str, code_msg: str = K.NO_CODE) -> None:
        if K.LEVELS.index(level) < K.LEVELS.index(self.MIN_LEVEL):
            return
        if level == K.NOTICE and self.key_logger in self._disabled_notices:
            return
        line = f"{self._prefix(level, code_msg)} {msg}"
        print(colorize(line, level))
        if self._log_path:
            try:
                # Le journal reste en texte brut : jamais de séquences ANSI.
                append_text(self._log_path, line + "\n")
            except OSError:
                pass

    def notice(self, msg: str, code_msg: str = K.NO_CODE) -> None:
        self.log(K.NOTICE, msg, code_msg)

    def success(self, msg: str, code_msg: str = K.NO_CODE) -> None:
        """Message de succès (même niveau que NOTICE, affiché en vert)."""
        self.log(K.NOTICE, msg, code_msg)

    def info(self, msg: str, code_msg: str = K.NO_CODE) -> None:
        self.log(K.INFO, msg, code_msg)

    def warning(self, msg: str, code_msg: str = K.NO_CODE) -> None:
        self.log(K.WARNING, msg, code_msg)

    def error(self, msg: str, code_msg: str = K.NO_CODE) -> None:
        self.log(K.ERROR, msg, code_msg)

    def disable_notice(self) -> None:
        """Garde les INFO, mais supprime les NOTICE de ``self.key_logger``."""
        self._disabled_notices.add(self.key_logger)

    def enable_notice(self) -> None:
        self._disabled_notices.discard(self.key_logger)

    def disabled_notices(self) -> tuple[str, ...]:
        return tuple(sorted(self._disabled_notices))
