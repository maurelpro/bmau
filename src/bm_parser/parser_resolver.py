"""
Ce module corrige/complete l'arbre apres parsing :
- resout les alias `#define` symboliques,
- remplit les types d'expression utiles aux controles,
- valide les regles timer/counter/edge de v1 (TL-030).
"""

from __future__ import annotations

from src.bm_AST.node import AliasVarNode, LetVarNode
from src.bm_AST.treeProject import TreeProject
from src.bm_uid import kind_node as KN
from src.bm_uid import kind_tok as KT
from src.bm_uid import uid_tok as UT
from src.bm_parser.parse_msg import (
    PARSER_MSG_ALIAS_CYCLE,
    PARSER_MSG_ALIAS_DUPLICATE,
    PARSER_MSG_ALIAS_UNDEFINED,
    PARSER_MSG_AS_INCOMPATIBLE,
    PARSER_MSG_AS_INVALID_TARGET,
    PARSER_MSG_COUNTER_INT_WARNING,
    PARSER_MSG_EDGE_OPERAND_INVALID,
    PARSER_MSG_EXPRESSION_TYPE_MISMATCH,
    PARSER_MSG_EXPRESSION_TYPE_UNKNOWN,
    PARSER_MSG_TIMER_ACTION_OUTSIDE_EVENT,
    PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT,
    PARSER_MSG_TIMER_ACTION_TARGET_INVALID,
    PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED,
    PARSER_MSG_TIMER_MEMBER_READONLY,
    PARSER_MSG_TIMER_MEMBER_UNKNOWN,
    PARSER_MSG_TIMER_PRESET_LITERAL_EXPECTED,
)
from src.bm_parser.parser_map import ParserMap
from src.bm_utils.reg_values import RegValues, UID_NOT_EXIST


class ParserResolver:
    """Resolution post-parse ; expose les constats a l'analyseur."""

    def __init__(self, analyser, parser) -> None:
        self.analyser = analyser
        self.parser = parser
        self.problems: list[dict] = []
        self.alias_types: dict[int, int] = {}
        self._reported_unknown: set[int] = set()
        self.project = None
        self._resolved_project = None

    # ----- problemes -----

    def add_problem(self, code, node=None, **ctx):
        problem = {"code": code, **ctx}
        if node is not None:
            problem.setdefault("node", node)
            problem.update({
                key: value
                for key, value in self.analyser.node_ctx(node).items()
                if key not in problem
            })
        self.problems.append(problem)
        return problem

    def resolve(self, project: TreeProject):
        self.problems = []
        self._reported_unknown = set()
        self.project = project
        self.symbols = self.build_symbol_table(project)
        self.alias_types = self.resolve_aliases(project)
        self.resolve_let_addresses(project)
        self.resolve_expression_types(project)
        self.check_event_actions_context(project)
        self._resolved_project = project
        return list(self.problems)

    def resolve_let_addresses(self, project: TreeProject):
        """R?sout les adresses de let quand elles r?f?rencent un alias.

        Exemple: `alias adr = "I0.0"; let x: INPUT @ adr` -> uid_address
        devient l'UID du litt?ral string de l'alias (valeur attendue par Core).
        """
        aliases: dict[int, AliasVarNode] = {}
        for alias in project.list_aliases():
            uid = getattr(alias, "uid_name", UID_NOT_EXIST)
            if uid != UID_NOT_EXIST:
                aliases[uid] = alias

        def resolve_addr(uid: int, visiting: set[int] | None = None) -> int:
            if visiting is None:
                visiting = set()
            if uid in visiting:
                return uid
            alias = aliases.get(uid)
            if alias is None:
                return uid
            expr = self.first_expression(alias)
            if expr is None:
                return uid
            uid_node = ParserMap.node_uid(expr)
            # alias -> identifiant (cha?ne d'alias)
            if uid_node == KN.UID_ITEM_NODE and ParserMap.is_identifier_kind(getattr(expr, "uid_kind", UID_NOT_EXIST)):
                next_uid = getattr(expr, "uid_name", UID_NOT_EXIST)
                if next_uid in aliases:
                    visiting.add(uid)
                    return resolve_addr(next_uid, visiting)
                return next_uid if next_uid != UID_NOT_EXIST else uid
            # alias -> litt?ral string/adresse
            if uid_node == KN.UID_LITTERAL_NODE:
                lit_uid = getattr(expr, "uid_value", UID_NOT_EXIST)
                if not isinstance(lit_uid, int) or lit_uid == UID_NOT_EXIST:
                    lit_uid = getattr(expr, "uid_name", UID_NOT_EXIST)
                return lit_uid if isinstance(lit_uid, int) and lit_uid != UID_NOT_EXIST else uid
            return uid

        for let_node in project.list_lets():
            addr = getattr(let_node, "uid_address", UID_NOT_EXIST)
            if addr == UID_NOT_EXIST:
                continue
            if addr in aliases:
                let_node.uid_address = resolve_addr(addr)

    # ----- alias / define -----

    def build_symbol_table(self, project: TreeProject) -> dict[int, int]:
        symbols: dict[int, int] = {}
        for let_node in project.list_lets():
            uid_name = getattr(let_node, "uid_name", UID_NOT_EXIST)
            uid_type = getattr(let_node, "uid_type", UID_NOT_EXIST)
            if uid_name != UID_NOT_EXIST and ParserMap.is_type_uid(uid_type):
                symbols[uid_name] = uid_type
        return symbols

    def first_expression(self, alias: AliasVarNode):
        expressions = getattr(alias, "listExp", None)
        if isinstance(expressions, list) and expressions:
            return expressions[0]
        return None

    def alias_name(self, alias: AliasVarNode):
        uid_name = getattr(alias, "uid_name", UID_NOT_EXIST)
        return uid_name, RegValues.get_value(uid_name)

    def resolve_aliases(self, project: TreeProject):
        alias_nodes = project.list_aliases()
        by_uid: dict[int, AliasVarNode] = {}

        for alias in alias_nodes:
            uid_name, _name = self.alias_name(alias)
            if uid_name == UID_NOT_EXIST:
                continue
            if uid_name in by_uid:
                self.add_problem(PARSER_MSG_ALIAS_DUPLICATE, alias, uid_name=uid_name)
                continue
            by_uid[uid_name] = alias

        alias_types: dict[int, int] = {}
        visiting: set[int] = set()
        done: dict[int, int] = {}

        def resolve_uid(uid_name: int, origin: AliasVarNode) -> int:
            if uid_name in done:
                return done[uid_name]
            if uid_name in visiting:
                self.add_problem(PARSER_MSG_ALIAS_CYCLE, origin, uid_name=uid_name)
                return UID_NOT_EXIST
            alias = by_uid.get(uid_name)
            if alias is None:
                return UID_NOT_EXIST

            visiting.add(uid_name)
            expression = self.first_expression(alias)
            resolved = self.resolve_expression(alias, expression, by_uid, visiting)
            uid_type = self.type_of(resolved) if resolved is not None else UID_NOT_EXIST
            alias_types[uid_name] = uid_type
            done[uid_name] = uid_type
            visiting.remove(uid_name)
            return uid_type

        for alias in alias_nodes:
            uid_name, _name = self.alias_name(alias)
            if uid_name == UID_NOT_EXIST:
                continue
            resolve_uid(uid_name, alias)

        return alias_types

    def resolve_expression(self, origin: AliasVarNode, node, by_uid, visiting: set[int]):
        if node is None:
            return None
        uid_node = ParserMap.node_uid(node)

        if uid_node == KN.UID_ITEM_NODE and ParserMap.is_identifier_kind(getattr(node, "uid_kind", UID_NOT_EXIST)):
            uid_name = getattr(node, "uid_name", UID_NOT_EXIST)
            if uid_name in by_uid:
                if uid_name in visiting:
                    self.add_problem(PARSER_MSG_ALIAS_CYCLE, origin, uid_name=uid_name)
                    return node
                self.resolve_alias_expression(uid_name, origin, by_uid, visiting)
                return self.clone_node(self.first_expression(by_uid[uid_name]))
            if self.symbols.get(uid_name, UID_NOT_EXIST) == UID_NOT_EXIST:
                self.add_problem(PARSER_MSG_ALIAS_UNDEFINED, node, uid_name=uid_name)
            return node

        for key, child in self.child_nodes(node):
            replacement = self.resolve_expression(origin, child, by_uid, visiting)
            if replacement is not child:
                self.set_child(node, key, replacement)
        return node

    def resolve_alias_expression(self, uid_name: int, origin: AliasVarNode, by_uid, visiting: set[int]):
        if uid_name in visiting:
            return
        alias = by_uid.get(uid_name)
        if alias is None:
            return
        visiting.add(uid_name)
        expression = self.first_expression(alias)
        self.resolve_expression(alias, expression, by_uid, visiting)
        visiting.remove(uid_name)

    def clone_node(self, node):
        if node is None:
            return None
        if not ParserMap.is_node(node):
            return node
        clone = type(node)(
            uid_node=node.uid_node,
            spanStart=node.spanStart,
            spanEnd=node.spanEnd,
        )
        for key, value in node.__dict__.items():
            if key in ("uid_node", "spanStart", "spanEnd"):
                continue
            if ParserMap.is_node(value):
                setattr(clone, key, self.clone_node(value))
            elif isinstance(value, list):
                setattr(clone, key, [self.clone_node(item) for item in value])
            else:
                setattr(clone, key, value)
        return clone

    def child_nodes(self, node):
        if node is None:
            return
        for key, value in list(node.__dict__.items()):
            if key.startswith("uid_") or key in ("spanStart", "spanEnd"):
                continue
            if ParserMap.is_node(value):
                yield key, value
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    if ParserMap.is_node(item):
                        yield (key, index), item

    def set_child(self, node, key, replacement):
        if isinstance(key, tuple):
            attr, index = key
            values = getattr(node, attr)
            if 0 <= index < len(values):
                values[index] = replacement
        else:
            setattr(node, key, replacement)

    def expression_uids(self, node) -> tuple[int, ...]:
        """Empreinte UID plate d'une expression, sans texte."""
        if node is None:
            return ()
        uid_node = ParserMap.node_uid(node)
        if uid_node == KN.UID_LITTERAL_NODE:
            return (node.uid_value,)
        if uid_node == KN.UID_UNARY_OPERATION_NODE:
            return (node.operator,) + self.expression_uids(node.operand)
        if uid_node == KN.UID_BINARY_OPERATION_NODE:
            return (
                (node.operator,)
                + self.expression_uids(node.left)
                + self.expression_uids(node.right)
            )
        if uid_node == KN.UID_MEMBER_ACCESS_NODE:
            return self.expression_uids(node.object) + (UT.UID_DOT,) + self.expression_uids(node.member)
        if uid_node == KN.UID_AS_NODE:
            return self.expression_uids(getattr(node, "value", None)) + (UT.UID_AS, getattr(node, "uid_type_target", UID_NOT_EXIST))
        uid_name = getattr(node, "uid_name", UID_NOT_EXIST)
        return (uid_name,) if uid_name != UID_NOT_EXIST else ()

    # ----- types d'expressions -----

    def resolve_expression_types(self, project: TreeProject):
        for alias in project.list_aliases():
            expression = self.first_expression(alias)
            if expression is not None:
                uid_type = self.type_of(expression)
                alias.uid_type_resolved = uid_type

        for function in project.list_functions():
            for statement in getattr(function, "list_node", []):
                self.type_of(statement)
        return self.alias_types

    def type_of(self, node) -> int:
        if node is None:
            return UID_NOT_EXIST

        uid_type = UID_NOT_EXIST
        uid_node = ParserMap.node_uid(node)
        if uid_node == KN.UID_LITTERAL_NODE:
            uid_type = ParserMap.type_from_literal_kind(node.kind_literal)
        elif uid_node == KN.UID_MEMBER_ACCESS_NODE:
            uid_type = self.type_of_member(node)
        elif uid_node == KN.UID_AS_NODE:
            uid_type = self.type_of_as(node)
        elif uid_node == KN.UID_UNARY_OPERATION_NODE:
            operand_type = self.type_of(node.operand)
            if node.operator in (UT.UID_RISING_EDGE, UT.UID_FALLING_EDGE):
                if (
                    operand_type != UID_NOT_EXIST
                    and not ParserMap.is_bool_like_type_uid(operand_type)
                    and operand_type not in ParserMap.KEYWORD_TIMER_TYPES
                ):
                    self.add_problem(PARSER_MSG_EDGE_OPERAND_INVALID, node, uid_type=operand_type)
                uid_type = UT.UID_BOOL
            else:
                uid_type = ParserMap.unary_result_type(node.operator, operand_type)
        elif uid_node == KN.UID_BINARY_OPERATION_NODE:
            left_type = self.type_of(node.left)
            right_type = self.type_of(node.right)
            self.check_types(node, left_type, right_type)
            # Comparaison COUNTER <-> entier : accepte comme int mais warning dedie.
            if node.operator in ParserMap.OPERATOR_COMPARISON:
                if (left_type == UT.UID_COUNTER and right_type in ParserMap.NUMERIC_TYPES) or (
                    right_type == UT.UID_COUNTER and left_type in ParserMap.NUMERIC_TYPES
                ):
                    self.add_problem(
                        PARSER_MSG_COUNTER_INT_WARNING,
                        node,
                        left_uid_type=left_type,
                        right_uid_type=right_type,
                        warning=True,
                    )
            uid_type = ParserMap.binary_result_type(node.operator, left_type, right_type)
        elif uid_node == KN.UID_ASSIGN_NODE:
            target_type = self.type_of(node.target)
            value_type = self.type_of(node.value)
            self.check_timer_assignment(node, target_type, value_type)
            self.check_types(node, target_type, value_type)
            uid_type = value_type
        elif uid_node == KN.UID_EVENT_BLOCK_NODE:
            self.type_of(node.condEvent)
            for action in getattr(node, "listAction", []):
                self.type_of(action)
            uid_type = self.symbols.get(
                getattr(node.condEvent, "uid_name", UID_NOT_EXIST),
                UID_NOT_EXIST,
            )
        elif uid_node == KN.UID_ACTION_NODE:
            uid_type = self.type_of(node.target)
            self.check_timer_action(node, uid_type)
        elif uid_node == KN.UID_LET_VAR_NODE:
            declared_type = getattr(node, "uid_type", UID_NOT_EXIST)
            uid_type = declared_type if ParserMap.is_type_uid(declared_type) else UID_NOT_EXIST
        elif ParserMap.is_node(node):
            uid_name = getattr(node, "uid_name", UID_NOT_EXIST)
            uid_type = self.symbols.get(uid_name, UID_NOT_EXIST)
            if uid_type == UID_NOT_EXIST:
                uid_type = self.alias_types.get(uid_name, UID_NOT_EXIST)
            if uid_type == UID_NOT_EXIST and id(node) not in self._reported_unknown:
                self._reported_unknown.add(id(node))
                self.add_problem(
                    PARSER_MSG_EXPRESSION_TYPE_UNKNOWN,
                    node,
                    name_uid=uid_name,
                )

        if uid_type != UID_NOT_EXIST:
            node.uid_type_resolved = uid_type
        return uid_type

    def member_name(self, node) -> str:
        member = getattr(node, "member", None)
        return RegValues.get_value(getattr(member, "uid_name", UID_NOT_EXIST))

    def type_of_as(self, node) -> int:
        """Type de `value as target`.
        TL-030: source timer (TON/TOF/TP ou valeur temporelle ET/PT) -> INT_* via orienteur.
        """
        value = getattr(node, "value", None)
        target = getattr(node, "uid_type_target", UID_NOT_EXIST)
        src_type = self.type_of(value)
        if not ParserMap.is_as_target_uid(target):
            self.add_problem(PARSER_MSG_AS_INVALID_TARGET, node, uid_type_target=target)
            return UID_NOT_EXIST

        # orienteur timer -> entier
        if ParserMap.is_as_int_timer_name(target):
            if src_type == UT.UID_TIMER or src_type in ParserMap.KEYWORD_TIMER_TYPES or src_type == UID_NOT_EXIST:
                return UT.UID_INT
            self.add_problem(PARSER_MSG_AS_INCOMPATIBLE, node, uid_type=src_type, uid_type_target=target)
            return UID_NOT_EXIST

        # cible = type connu
        if src_type == UID_NOT_EXIST:
            return target
        if src_type == target:
            return target

        # timer/tempo value -> type entier explicite non-orienteur : exiger orienteur INT_*
        if src_type == UT.UID_TIMER or src_type in ParserMap.KEYWORD_TIMER_TYPES:
            if target in ParserMap.NUMERIC_TYPES:
                self.add_problem(PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED, node, uid_type=src_type, uid_type_target=target)
                return UID_NOT_EXIST
            self.add_problem(PARSER_MSG_AS_INCOMPATIBLE, node, uid_type=src_type, uid_type_target=target)
            return UID_NOT_EXIST

        # int <-> float
        if src_type in ParserMap.NUMERIC_TYPES and target in ParserMap.NUMERIC_TYPES:
            return target

        # bool <-> int (warning)
        if (src_type in ParserMap.BOOL_LIKE_TYPES and target in ParserMap.NUMERIC_TYPES) or (
            src_type in ParserMap.NUMERIC_TYPES and target in ParserMap.BOOL_LIKE_TYPES
        ):
            self.add_problem(PARSER_MSG_AS_INCOMPATIBLE, node, uid_type=src_type, uid_type_target=target, warning=True)
            return target

        # COUNTER -> int explicite
        if src_type == UT.UID_COUNTER and target in ParserMap.NUMERIC_TYPES:
            self.add_problem(PARSER_MSG_COUNTER_INT_WARNING, node, uid_type=src_type, uid_type_target=target)
            return target

        self.add_problem(PARSER_MSG_AS_INCOMPATIBLE, node, uid_type=src_type, uid_type_target=target)
        return UID_NOT_EXIST

    def type_of_member(self, node) -> int:
        """Type d'un acces membre timer (PT/Q/ET). IN supprime (TL-030)."""
        obj = getattr(node, "object", None)
        obj_type = self.type_of(obj)
        name = self.member_name(node)
        if name not in ("PT", "Q", "ET"):
            self.add_problem(PARSER_MSG_TIMER_MEMBER_UNKNOWN, node, member=name)
            return UID_NOT_EXIST
        if obj_type != UID_NOT_EXIST and obj_type not in ParserMap.KEYWORD_TIMER_TYPES:
            self.add_problem(PARSER_MSG_TIMER_MEMBER_UNKNOWN, node, member=name, uid_type=obj_type)
            return UID_NOT_EXIST
        if name == "Q":
            return UT.UID_BOOL
        # PT / ET : valeur temporelle
        return UT.UID_TIMER

    def check_timer_assignment(self, node, target_type: int, value_type: int):
        target = getattr(node, "target", None)
        # Bare timer assignment rejected: ecrire via PT ou actions START_TIMER/RESET_TIMER en bloc evenementiel.
        if target_type in ParserMap.KEYWORD_TIMER_TYPES and ParserMap.node_uid(target) != KN.UID_MEMBER_ACCESS_NODE:
            self.add_problem(PARSER_MSG_TIMER_MEMBER_READONLY, node, member="Q")
            return
        if ParserMap.node_uid(target) != KN.UID_MEMBER_ACCESS_NODE:
            return
        obj_type = self.type_of(getattr(target, "object", None))
        if obj_type != UID_NOT_EXIST and obj_type not in ParserMap.KEYWORD_TIMER_TYPES:
            return
        name = self.member_name(target)
        if name in ("Q", "ET", "IN"):
            # IN n'existe plus; Q/ET en lecture seule.
            self.add_problem(PARSER_MSG_TIMER_MEMBER_READONLY, node, member=name)
            return
        if name == "PT":
            value = getattr(node, "value", None)
            if ParserMap.node_uid(value) != KN.UID_LITTERAL_NODE or getattr(value, "kind_literal", None) != KT.LIT_TIMER:
                self.add_problem(PARSER_MSG_TIMER_PRESET_LITERAL_EXPECTED, node, member=name)

    def check_timer_action(self, node, target_type: int):
        action = getattr(node, "uid_action", UID_NOT_EXIST)
        target = getattr(node, "target", None)
        is_member = ParserMap.node_uid(target) == KN.UID_MEMBER_ACCESS_NODE
        is_timer_target = target_type in ParserMap.KEYWORD_TIMER_TYPES
        is_timer_member = False
        if is_member:
            obj_type = self.type_of(getattr(target, "object", None))
            is_timer_member = obj_type in ParserMap.KEYWORD_TIMER_TYPES

        timer_start_actions = getattr(ParserMap, "KEYWORD_TIMER_START_ACTION", set())
        timer_actions = getattr(ParserMap, "KEYWORD_TIMER_ACTION", set())
        if is_timer_target and not is_member:
            if action not in timer_actions:
                # action hors START_TIMER/RESET_TIMER sur timer nu -> lecture seule
                self.add_problem(PARSER_MSG_TIMER_MEMBER_READONLY, node, uid_action=action)
            return

        if action in timer_start_actions:
            if is_timer_target or is_timer_member:
                return
            self.add_problem(PARSER_MSG_TIMER_ACTION_TARGET_INVALID, node, uid_action=action, uid_type=target_type)
            return

        if action in getattr(ParserMap, "KEYWORD_TIMER_RESET_ACTION", set()):
            if is_timer_target or is_timer_member:
                return
            self.add_problem(PARSER_MSG_TIMER_ACTION_TARGET_INVALID, node, uid_action=action, uid_type=target_type)
            return

        # Action RESET (bool) legacy sur membre timer -> invalide
        if action == UT.UID_RESET and is_timer_member:
            self.add_problem(PARSER_MSG_TIMER_ACTION_TARGET_INVALID, node, uid_action=action, uid_type=target_type)
            return

    def check_types(self, node, left_type: int, right_type: int):
        # Timer nu en contexte numerique : warning (orienteur par defaut INT_MS).
        left_is_bare_timer = left_type in ParserMap.KEYWORD_TIMER_TYPES and ParserMap.node_uid(getattr(node, 'left', None)) != KN.UID_MEMBER_ACCESS_NODE and ParserMap.node_uid(getattr(node, 'target', None)) != KN.UID_MEMBER_ACCESS_NODE
        right_is_bare_timer = right_type in ParserMap.KEYWORD_TIMER_TYPES and ParserMap.node_uid(getattr(node, 'right', None)) != KN.UID_MEMBER_ACCESS_NODE and ParserMap.node_uid(getattr(node, 'value', None)) != KN.UID_MEMBER_ACCESS_NODE
        # valeur temporelle (ET/PT) en numerique direct -> exiger conversion explicite
        left_is_time_value = left_type == UT.UID_TIMER and not left_is_bare_timer
        right_is_time_value = right_type == UT.UID_TIMER and not right_is_bare_timer
        if (left_is_time_value and right_type in ParserMap.NUMERIC_TYPES) or (right_is_time_value and left_type in ParserMap.NUMERIC_TYPES):
            self.add_problem(
                PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED,
                node,
                left_uid_type=left_type,
                right_uid_type=right_type,
                warning=False,
                default_orienter="INT_MS",
            )
        if (left_is_bare_timer and right_type in ParserMap.NUMERIC_TYPES) or (right_is_bare_timer and left_type in ParserMap.NUMERIC_TYPES):
            self.add_problem(
                PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED,
                node,
                left_uid_type=left_type,
                right_uid_type=right_type,
                warning=True,
                default_orienter="INT_MS",
            )
        if not ParserMap.are_types_coherent(left_type, right_type):
            self.add_problem(
                PARSER_MSG_EXPRESSION_TYPE_MISMATCH,
                node,
                left_uid_type=left_type,
                right_uid_type=right_type,
            )

    def check_event_actions_context(self, project: TreeProject):
        """TL-030: compteur ++/-- et preset (= litt?ral) uniquement dans bloc evenementiel."""
        for fn in project.list_functions():
            for stmt in getattr(fn, "list_node", []) or []:
                if stmt is None:
                    continue
                uid = ParserMap.node_uid(stmt)
                # action directe (ne devrait pas arriver) compteur
                if uid == KN.UID_ACTION_NODE:
                    action = getattr(stmt, "uid_action", UID_NOT_EXIST)
                    if action in ParserMap.KEYWORD_COUNT_ACTION:
                        self.add_problem(PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT, stmt, uid_action=action)
                    if action in getattr(ParserMap, "KEYWORD_TIMER_ACTION", set()):
                        self.add_problem(PARSER_MSG_TIMER_ACTION_OUTSIDE_EVENT, stmt, uid_action=action)
                # assignation directe sur compteur => preset hors bloc
                if uid == KN.UID_ASSIGN_NODE:
                    target = getattr(stmt, "target", None)
                    ttype = self.type_of(target)
                    if ttype == UT.UID_COUNTER:
                        self.add_problem(PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT, stmt)
                    # timer assign direct already handled by check_timer_assignment

    # ----- rendu / rapport -----

    def _status_name(self, status: int) -> str:
        names = {
            KN.CHECK_PENDING: "pending",
            KN.CHECK_IN_PROGRESS: "in_progress",
            KN.CHECK_DONE: "done",
        }
        return names.get(status, "unknown")

    def _node_payload(self, node) -> dict | None:
        if node is None or not ParserMap.is_node(node):
            return None
        payload = {
            "uid_node": getattr(node, "uid_node", UID_NOT_EXIST),
            "uid_name": getattr(node, "uid_name", UID_NOT_EXIST),
            "uid_name_text": RegValues.get_value(getattr(node, "uid_name", UID_NOT_EXIST)),
            "status": self._status_name(getattr(node, "status", KN.CHECK_PENDING)),
            "spanStart": getattr(node, "spanStart", None),
            "spanEnd": getattr(node, "spanEnd", None),
        }
        for attr in ("uid_type", "uid_type_resolved", "uid_address", "uid_value"):
            value = getattr(node, attr, None)
            if value is not None:
                payload[attr] = value
        return payload

    def _relation_fields(self, node) -> dict[str, object]:
        relations: dict[str, object] = {}
        if node is None:
            return relations
        for key, value in node.__dict__.items():
            if key.startswith("uid_") or key in ("spanStart", "spanEnd", "status"):
                continue
            if ParserMap.is_node(value):
                relations[key] = self._node_payload(value)
            elif isinstance(value, list):
                relations[key] = [self._node_payload(item) for item in value if ParserMap.is_node(item)]
            else:
                relations[key] = value
        return relations

    def _tree_item(self, item) -> dict[str, object]:
        node = item.node
        name_uid = getattr(node, "uid_name", UID_NOT_EXIST) if ParserMap.is_node(node) else UID_NOT_EXIST
        data = {
            "repere": item.repere,
            "kind": "node" if ParserMap.is_node(node) else "marker",
            "node": self._node_payload(node),
            "name": RegValues.get_value(name_uid) if name_uid != UID_NOT_EXIST else None,
            "hasBranch": item.haveBranch,
            "parent": item.parent.repere if item.parent is not None else None,
            "children": [child.repere for child in item.children],
        }
        data.update(self._relation_fields(node))
        return data

    def build_render_report(self) -> dict[str, object]:
        """Construit un rapport separe de l'arbre (etat, liens, spans)."""
        project = self.analyser.project
        items = project.items() if project is not None else []
        problems = list(self.analyser.get_allDiagnostic())
        return {
            "items": [self._tree_item(item) for item in items],
            "aliases": [
                self._node_payload(alias)
                for alias in (project.list_aliases() if project is not None else [])
            ],
            "problems": problems,
            "summary": {
                "items": len(items),
                "aliases": len(project.list_aliases()) if project is not None else 0,
                "problems": len(problems),
            },
        }

    def getFinalProjectNode(self, tree_or_project=None):
        """Projet final apr├¿s purification : la vue `TreeProject` r├®solue.

        Accepte l'`ItemTree` racine rendu par `BuilderTree.finish()`, un
        `TreeProject` d├®j├á construit, ou rien (le projet du parser est alors
        utilis├®). La r├®solution n'est faite qu'une fois par projet.
        """
        if isinstance(tree_or_project, TreeProject):
            project = tree_or_project
        elif tree_or_project is not None and self.project is not None \
                and self.project.root() is tree_or_project:
            # M├¬me racine que le projet d├®j├á analys├® : on r├®utilise sa vue.
            project = self.project
        elif tree_or_project is not None:
            project = TreeProject(tree_or_project)
        elif self.project is not None:
            project = self.project
        elif self.parser is not None:
            project = TreeProject(self.parser.builderTree.root())
        else:
            return None

        if self._resolved_project is not project:
            self.resolve(project)
        return project

    def getRender(self, path_File: str | None = None) -> str:
        """Construit le rendu separe ; ne modifie jamais le rapport/etat en place."""
        report = self.build_render_report()
        if path_File:
            from src.bm_utils.render import Render

            # JSON ecrit par Render ; le retour reste la representation texte stable.
            Render.from_dict(report).save_json(path_File)
        return repr(report)
