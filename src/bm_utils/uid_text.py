"""UID -> texte lisible.

Trois espaces d'UID coexistent dans le compilateur :

- les UID de tokens/lexèmes (``RegValues``) : ``let``, ``btn``, ``++`` … ;
- les UID de types de nœuds (``kind_node``) : ``UID_LET_VAR_NODE`` … ;
- les UID de types de tokens (``kind_tok``) : ``BM_KEYWORD`` … .

Ce module centralise la résolution afin qu'aucun diagnostic n'affiche un
numéro brut. Un UID inconnu reste lisible sous la forme ``<uid:n>``.
"""

from __future__ import annotations

from src.bm_uid import kind_node as KN
from src.bm_uid import kind_tok as KT
from src.bm_utils.reg_values import NOT_EXIST_VALUE, RegValues, UID_NOT_EXIST


def _names(module, prefix: str = "") -> dict[int, str]:
    names: dict[int, str] = {}
    for name, value in vars(module).items():
        if prefix and not name.startswith(prefix):
            continue
        if not prefix and not name.isupper():
            continue
        if isinstance(value, int):
            names.setdefault(value, name)
    return names


_NODE_NAMES = _names(KN, "UID_")
_KIND_NAMES = _names(KT)


def _fallback(uid: int, default: str | None) -> str | None:
    if default is not None:
        return default
    return f"<uid:{uid}>"


def token_text(uid, default: str | None = None) -> str | None:
    """Lexème d'un UID de token, ``default`` (ou ``<uid:n>``) si inconnu."""
    if not isinstance(uid, int) or uid == UID_NOT_EXIST:
        return default
    try:
        value = RegValues.get_value(uid)
    except (KeyError, TypeError):
        return _fallback(uid, default)
    if value == NOT_EXIST_VALUE:
        return default
    return value


def node_text(uid, default: str | None = None) -> str | None:
    """Nom d'un UID de type de nœud (``kind_node``)."""
    if not isinstance(uid, int) or uid == UID_NOT_EXIST:
        return default
    return _NODE_NAMES.get(uid, _fallback(uid, default))


def kind_text(uid, default: str | None = None) -> str | None:
    """Nom d'un UID de type de token (``kind_tok``)."""
    if not isinstance(uid, int):
        return default
    return _KIND_NAMES.get(uid, _fallback(uid, default))
