"""Nœuds AST réels de bm_AST.
"""

from __future__ import annotations

from src.bm_lexer.tok_def import Span
from src.bm_uid import kind_node as KN

FUNC_KIND_MAIN = 0
FUNC_KIND_FIRST_CYCLE = 1
FUNC_KIND_EVENT = 2
FUNC_KIND_SIMPLE = 3


def _span_repr(span: Span | None) -> str:
    if span is None:
        return "None"
    return (
        f"Span(line={span.line!r}, col={span.col!r}, "
        f"uid_file={span.uid_file!r})"
    )


def _value_repr(value) -> str:
    if isinstance(value, Span):
        return _span_repr(value)
    if isinstance(value, list):
        return "[" + ", ".join(_value_repr(item) for item in value) + "]"
    if isinstance(value, tuple):
        return "(" + ", ".join(_value_repr(item) for item in value) + ")"
    return repr(value)


class itemNode:
    """Base commune de tout nœud AST réel.

    `uid_node` : UID du type de nœud, obligatoire.
    `spanStart` / `spanEnd` : `Span` de `src.bm_lexer.tok_def`, ou `None`.
    """


    def __init__(
        self,
        uid_node: int ,
        spanStart: Span ,
        spanEnd: Span ,
    ):
        self.uid_node = int(self.uid_node if uid_node is None else uid_node)
        self.spanStart = spanStart
        self.spanEnd = spanEnd

    def __repr__(self) -> str:
        """Repr lisible et stable ; jamais d'adresse mémoire `0x...`."""
        parts = [
            f"{key}={_value_repr(value)}"
            for key, value in sorted(self.__dict__.items())
        ]
        return f"{type(self).__name__}({', '.join(parts)})"


class ActionNode(itemNode):
    """Action `SET`, `RESET`, `ASSIGN`, `UP_COUNT`, `DOWN_COUNT`, `START_TIMER`, `RESET_TIMER`, ... ; `uid_action`, `target`."""
    uid_node: int = KN.UID_ACTION_NODE
    uid_action: int
    target: itemNode


class LetVarNode(itemNode):
    """Déclaration `let` ; `uid_address` désigne l'adresse ou son alias."""
    uid_node: int = KN.UID_LET_VAR_NODE
    uid_name: int
    uid_type: int
    uid_address: int
    meta_commentaire: int 


class AliasVarNode(itemNode):
    """Déclaration `alias` ; `listExp` est interne au nœud, pas `ItemTree`."""
    uid_node: int = KN.UID_ALIAS_VAR_NODE
    uid_name: int
    listExp: list[itemNode]


class LitteralNode(itemNode):
    """Littéral ; `kind_literal` donne le kind, `uid_value` la valeur."""
    uid_node: int = KN.UID_LITTERAL_NODE
    kind_literal: int
    uid_value: int


class AssignNode(itemNode):
    """Assignation ; `target` LHS, `value` RHS, `operator` UID."""
    uid_node: int = KN.UID_ASSIGN_NODE
    operator: int  # =, +=, -=, *=, /=, %=, &=, |=, ^=, <<=, >>=
    target: itemNode
    value: itemNode


class EventBlock(itemNode):
    """`condEvent ---> ...` ; `listAction` contient `AssignNode`/`ActionNode`."""
    uid_node: int = KN.UID_EVENT_BLOCK_NODE
    condEvent: itemNode
    listAction: list[itemNode]


class UnaryOperationNode(itemNode):
    """Opération unaire préfixe ; `is_prefix=True`. `operand` est conservé complet."""
    uid_node: int = KN.UID_UNARY_OPERATION_NODE
    operator: int  # -, !, ~, ++, --, @, UT.UID_RISING_EDGE, UT.UID_FALLING_EDGE
    operand: itemNode
    is_prefix: bool


class BinaryOperationNode(itemNode):
    """Opération binaire ; `left` LHS, `right` RHS, `operator` UID."""

    uid_node: int = KN.UID_BINARY_OPERATION_NODE
    operator: int  # +, -, *, /, %, **, ==, !=, <, >, <=, >=, &&, ||, &, |, ^, <<, >>
    left: itemNode
    right: itemNode


class FunctionNode(itemNode):
    """`func` / `@func` ; `func_kind`. Pour `@func`, `cond` porte la condition d'entrée."""
    uid_node: int = KN.UID_FUNCTION_NODE
    uid_name: int
    list_node :  list[itemNode]
    func_kind: int = FUNC_KIND_SIMPLE
    cond: itemNode | None = None


class MemberAccessNode(itemNode):
    """Accès membre `object.member`; `object`/`member` itemNode ; sans nouveau champ.

    Timer sans sémantique ici. Membres `PT`, `Q`, `ET`. Timer nu = `Q`.
    `Q`/`ET` lecture. `PT`.
    `member` est un `itemNode` `IDENT_NAME` ; `object` est l'itemNode identifiant timer.
    Pas de membre `IN`. Pas de `PREV`.
    """
    uid_node: int = KN.UID_MEMBER_ACCESS_NODE
    object: itemNode
    member: itemNode


class AsNode(itemNode):
    """Conversion `value as uid_type_target`. `value` expression ; `uid_type_target` type cible."""
    uid_node: int = KN.UID_AS_NODE
    value: itemNode
    uid_type_target: int
