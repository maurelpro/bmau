"""Rendu unique des diagnostics, avec lexèmes réels.

Les diagnostics circulent sous deux formes :

- dictionnaire (lexer, parser) ;
- dataclass (``AnalysisIssue`` / ``TransformerDiagnostic``).

Ce module fournit :

- ``format_diagnostic`` : une ligne lisible, sans UID brut ;
- ``DiagnosticBoard`` : collecte dédupliquée des diagnostics d'un run ;
- ``DiagnosticBoard.flush`` : rendu final sur la console.

La résolution UID -> texte passe exclusivement par ``uid_text`` (donc
``RegValues`` pour les lexèmes).
"""

from __future__ import annotations

from typing import Any

from src.bm_logger import key_const as K
from src.bm_logger.logger import Logger
from src.bm_utils.uid_text import kind_text, node_text, token_text

DIAGNOSTICS_CODE = "DIAGNOSTICS"

# Champs déjà rendus avant les champs libres.
_HANDLED = frozenset((
    "code",
    "message",
    "msg",
    "uid_file",
    "line",
    "col",
    "name_uid",
    "uid_name",
    "uid_type",
    "expected",
    "uid_node",
    "node_uid",
    "uid",
    "field",
    "repere",
))

_TOKEN_UID_KEYS = frozenset((
    "name_uid",
    "uid_name",
    "uid_type",
    "uid_action",
    "uid_address",
    "operator",
    "target_uid",
))
_NODE_UID_KEYS = frozenset(("uid_node", "node_uid"))
_KIND_TOK_KEYS = frozenset(("kind_literal", "uid_kind", "kind_tok"))


def _get(diag: Any, key: str, default: Any = None) -> Any:
    if isinstance(diag, dict):
        return diag.get(key, default)
    return getattr(diag, key, default)


def _is_uid(value: Any) -> bool:
    return isinstance(value, int) and value != 0


def _extra_dict(diag: Any) -> dict:
    extra = _get(diag, "extra", None)
    return extra if isinstance(extra, dict) else {}


def _format_value(key: str, value: Any, field: Any = None) -> str:
    if key in _NODE_UID_KEYS or (key == "uid" and field in _NODE_UID_KEYS):
        return node_text(value, default=str(value)) or str(value)
    if key in _KIND_TOK_KEYS or (key == "uid" and field in _KIND_TOK_KEYS):
        return kind_text(value, default=str(value)) or str(value)
    if key in _TOKEN_UID_KEYS or key == "uid":
        return token_text(value, default=str(value)) or str(value)
    return str(value)


def is_warning(diag: Any) -> bool:
    """Un diagnostic est un warning s'il est marqué ``warning`` ou codé ``*_WARNING``.

    Les warnings sont prévus par la spec (bool<->int, COUNTER, timer nu) : ils
    s'affichent mais ne bloquent pas la génération.
    """
    if _get(diag, "warning", False) is True:
        return True
    code = _get(diag, "code", "")
    return isinstance(code, str) and code.endswith("_WARNING")


def has_blocking(diagnostics: Any) -> bool:
    """Vrai si la liste contient au moins un diagnostic bloquant (non warning)."""
    return any(not is_warning(diag) for diag in diagnostics)


def format_diagnostic(diag: Any) -> str:
    """Convertit un diagnostic en message lisible, lexèmes résolus."""
    parts: list[str] = []

    uid_file = _get(diag, "uid_file")
    if _is_uid(uid_file):
        path = token_text(uid_file)
        if path:
            parts.append(f"fichier={path}")

    line = _get(diag, "line")
    col = _get(diag, "col")
    if line is not None:
        parts.append(f"ligne={line}")
    if col is not None:
        parts.append(f"colonne={col}")

    for key in ("name_uid", "uid_name"):
        value = _get(diag, key)
        if _is_uid(value):
            parts.append(f"lexeme={token_text(value, default=f'<uid:{value}>')!r}")
            break

    value = _get(diag, "uid_type")
    if _is_uid(value):
        parts.append(f"type={token_text(value, default=f'<uid:{value}>')!r}")

    value = _get(diag, "expected")
    if _is_uid(value):
        parts.append(f"attendu={token_text(value, default=f'<uid:{value}>')!r}")
    elif isinstance(value, str) and value:
        parts.append(f"attendu={value!r}")

    for key in ("uid_node", "node_uid"):
        value = _get(diag, key)
        if _is_uid(value):
            parts.append(f"noeud={node_text(value, default=f'<uid:{value}>')}")
            break

    field = _get(diag, "field")
    if field:
        parts.append(f"champ={field}")

    value = _get(diag, "uid")
    if _is_uid(value):
        parts.append(f"uid={_format_value('uid', value, field)}")

    repere = _get(diag, "repere")
    if repere is not None and repere != "":
        parts.append(f"repere={repere}")

    for key, value in _extra_dict(diag).items():
        if key in _HANDLED or value is None or value == "":
            continue
        parts.append(f"{key}={_format_value(key, value)}")

    message = _get(diag, "message", None)
    if not message:
        message = _get(diag, "msg", "")
    if message:
        parts.append(str(message))

    return " ".join(parts)


class DiagnosticBoard:
    """Collecte les diagnostics d'un run et les rend une seule fois à la fin."""

    _entries: list[tuple[Logger, str, str, Any]] = []
    _seen: set = set()

    @classmethod
    def reset(cls) -> None:
        cls._entries = []
        cls._seen = set()

    @classmethod
    def add(cls, logger: Logger, level: str, code: str, diag: Any) -> None:
        key = (code, _get(diag, "line"), _get(diag, "col"), repr(diag))
        if key in cls._seen:
            return
        cls._seen.add(key)
        cls._entries.append((logger, level, code, diag))

    @classmethod
    def entries(cls) -> list[tuple[Logger, str, str, Any]]:
        return list(cls._entries)

    @classmethod
    def flush(cls) -> int:
        """Affiche le rendu final puis vide le board. Renvoie le nombre affiché."""
        count = len(cls._entries)
        if count:
            Logger(K.MAIN).notice(
                f"rendu final : {count} diagnostic(s)", DIAGNOSTICS_CODE
            )
            for logger, level, code, diag in cls._entries:
                logger.log(level, format_diagnostic(diag), code)
        cls.reset()
        return count
