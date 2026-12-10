"""src/bm_parser/parseTree_func.py — parsing seul de l'arbre.

Ce module consomme les `TokenDef` exposés par `Parser` et fabrique les nœuds
`src/bm_AST/node.py`. Il ne vérifie aucune règle sémantique, n'émet aucun
diagnostic et n'écrit aucun log : les constats bruts de parsing sont déposés
dans `listIssue` et seront transformés en diagnostics par
`parserAnalyserTree.py`. Les classifications `TokenDef` passent par
`ParserMap`. Aucune méthode statique.
"""

from __future__ import annotations

from src.bm_AST.node import (
    ActionNode,
    AliasVarNode,
    AsNode,
    AssignNode,
    BinaryOperationNode,
    EventBlock,
    FunctionNode,
    itemNode,
    LitteralNode,
    LetVarNode,
    MemberAccessNode,
    UnaryOperationNode,
    FUNC_KIND_MAIN,
    FUNC_KIND_FIRST_CYCLE,
    FUNC_KIND_EVENT,
    FUNC_KIND_SIMPLE,
)
from src.bm_parser.parse_msg import (
    PARSER_MSG_EXPECTED_ADDRESS,
    PARSER_MSG_EXPECTED_EQ,
    PARSER_MSG_EXPECTED_IDENT,
    PARSER_MSG_EXPECTED_TOKEN,
    PARSER_MSG_EXPECTED_TYPE,
    PARSER_MSG_EXPECTED_VALUE,
    PARSER_MSG_INVALID_UID,
    PARSER_MSG_META_POSITION,
    PARSER_MSG_UNCLOSED_FUNCTION,
    PARSER_MSG_UNEXPECTED_TOKEN,
    PARSER_MSG_AS_INVALID_TARGET,
    PARSER_MSG_TIMER_ACTION_OUTSIDE_EVENT,
    PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT,
)
from src.bm_parser.parser_map import ParserMap
from src.bm_uid import kind_node as KN
from src.bm_uid import uid_tok as UT
from src.bm_utils.reg_values import UID_NOT_EXIST

ADDRESS_SYMBOLS = ParserMap.ADDRESS_SYMBOLS

# Précédence des opérateurs binaires (du plus faible au plus fort).
# Tout est UID : les clés sont des UID de `uid_tok`, validés par `ParserMap`.
# `as` (conversion explicite) est postfixe et lie plus fort que les operateurs binaires.
BINARY_PRECEDENCE = {
    UT.UID_PIPE_PIPE: 1,
    UT.UID_AMP_AMP: 2,
    UT.UID_PIPE: 3,
    UT.UID_CARET: 3,
    UT.UID_AMP: 3,
    UT.UID_EQ_EQ: 4,
    UT.UID_BANG_EQ: 4,
    UT.UID_LT: 5,
    UT.UID_GT: 5,
    UT.UID_LT_EQ: 5,
    UT.UID_GT_EQ: 5,
    UT.UID_LT_LT: 6,
    UT.UID_GT_GT: 6,
    UT.UID_PLUS: 7,
    UT.UID_MINUS: 7,
    UT.UID_STAR: 8,
    UT.UID_SLASH: 8,
    UT.UID_PERCENT: 8,
    UT.UID_STAR_STAR: 9,
    UT.UID_AS: 10,
}


class ParseTreeFunc:
    """Parsing de l'arbre : aucune règle, aucun diagnostic, aucun log."""

    def __init__(self, parser):
        self.parser = parser
        self.listIssue = []

    # ----- constats bruts (pas des diagnostics) -----
    def issue(self, code, token=None, **ctx):
        entry = {"code": code, **ctx}
        if token is not None:
            entry.update({
                "uid_name": token.uid_name,
                "uid_kind": token.uid_kind,
                "line": token.span.line,
                "col": token.span.col,
            })
        self.listIssue.append(entry)
        return entry

    def get_allIssue(self):
        return list(self.listIssue)

    def issue_uid(self, uid, token=None, **ctx):
        """Constat brut d'un UID invalide ; transformé ensuite en diagnostic."""
        return self.issue(PARSER_MSG_INVALID_UID, token, uid=uid, **ctx)

    def valid_uid_name(self, uid, token=None) -> bool:
        if ParserMap.is_uid_name(uid):
            return True
        self.issue_uid(uid, token, field="uid_name")
        return False

    def valid_node_uids(self, uid_node, uid_kind=None, token=None) -> bool:
        if ParserMap.is_valid_node_uids(uid_node, uid_kind):
            return True
        self.issue_uid(
            uid_node,
            token,
            field="uid_node",
            uid_kind=uid_kind,
        )
        return False

    # ----- navigation -----
    def peek(self):
        return self.parser.peekToken()

    def consume(self):
        return self.parser.consumeToken()

    # ----- fabrique de nœuds -----
    def make_litteral_node(self, token):
        if not self.valid_node_uids(KN.UID_LITTERAL_NODE, token.uid_kind, token):
            return None
        if not ParserMap.is_litteral_node_kind(token.uid_kind):
            self.issue_uid(token.uid_kind, token, field="kind_literal")
            return None
        if not self.valid_uid_name(token.uid_name, token):
            return None
        node = LitteralNode(
            uid_node=KN.UID_LITTERAL_NODE,
            spanStart=token.span,
            spanEnd=token.span,
        )
        node.kind_literal = token.uid_kind
        node.uid_value = token.uid_name
        return node

    def make_item_node(self, token):
        """Fabrique un nœud selon le bm_node réécrit (un UID de type clair)."""
        if ParserMap.is_literal(token) or ParserMap.is_meta_comment(token):
            return self.make_litteral_node(token)
        # `UID_IDENTIFIER_NODE` n'existe plus dans kind_node : les identifiants
        # et les divers partagent `UID_ITEM_NODE` (tri par `uid_kind` côté token).
        uid_node = KN.UID_ITEM_NODE
        if not self.valid_node_uids(uid_node, token.uid_kind, token):
            return None
        if not self.valid_uid_name(token.uid_name, token):
            return None
        node = itemNode(
            uid_node=uid_node,
            spanStart=token.span,
            spanEnd=token.span,
        )
        node.uid_name = token.uid_name
        node.uid_kind = token.uid_kind
        return node

    # ----- expressions -----
    def parse_primary(self):
        token = self.peek()
        if token is None:
            self.issue(PARSER_MSG_EXPECTED_VALUE, token)
            return None
        allow_member = False
        if token.uid_name == UT.UID_LPAREN:
            self.consume()
            node = self.parse_expression(0)
            after = self.peek()
            if after is None or after.uid_name != UT.UID_RPAREN:
                self.issue(PARSER_MSG_EXPECTED_TOKEN, after, expected=UT.UID_RPAREN)
                return None
            self.consume()
        elif ParserMap.is_literal(token) or ParserMap.is_identifier(token):
            allow_member = ParserMap.is_identifier(token)
            node = self.make_item_node(self.consume())
            if node is None:
                return None
        else:
            self.issue(PARSER_MSG_EXPECTED_VALUE, token)
            return None

        # Acces membre timer (TL-030): t.PT / t.Q / t.ET (IN supprime).
        # v1: acces membre apres identifiant uniquement (pas apres parentheses/litteral).
        while allow_member and ParserMap.is_node_of(node, KN.UID_ITEM_NODE):
            dot = self.peek()
            if dot is None or dot.uid_name != UT.UID_DOT:
                break
            self.consume()
            member_token = self.peek()
            if member_token is None or not ParserMap.is_identifier(member_token):
                self.issue(PARSER_MSG_EXPECTED_IDENT, member_token)
                return None
            member = self.make_item_node(self.consume())
            if member is None:
                return None
            access = MemberAccessNode(
                uid_node=KN.UID_MEMBER_ACCESS_NODE,
                spanStart=node.spanStart,
                spanEnd=member.spanEnd,
            )
            access.object = node
            access.member = member
            node = access
            break
        return node

    def parse_unary(self):
        token = self.peek()
        if token is not None and (ParserMap.is_unary_operator(token) or ParserMap.is_edge_action(token)):
            op = self.consume()
            operand = self.parse_unary()
            if operand is None:
                return None
            node = UnaryOperationNode(
                uid_node=KN.UID_UNARY_OPERATION_NODE,
                spanStart=op.span,
                spanEnd=operand.spanEnd,
            )
            node.operator = op.uid_name
            node.operand = operand
            node.is_prefix = True
            return node
        return self.parse_primary()

    def parse_expression(self, min_precedence=0):
        left = self.parse_unary()
        if left is None:
            return None
        while True:
            token = self.peek()
            if token is None:
                break
            # Conversion explicite postfixe: expr as Type / expr as INT_MS
            if ParserMap.is_as_operator(token):
                precedence = BINARY_PRECEDENCE.get(token.uid_name, 10)
                if precedence < min_precedence:
                    break
                op = self.consume()
                target_token = self.peek()
                if target_token is None or not ParserMap.is_as_target_uid(target_token.uid_name):
                    self.issue(PARSER_MSG_AS_INVALID_TARGET, target_token)
                    return None
                consumed_target = self.consume()
                node = AsNode(
                    uid_node=KN.UID_AS_NODE,
                    spanStart=left.spanStart,
                    spanEnd=consumed_target.span,
                )
                node.value = left
                node.uid_type_target = consumed_target.uid_name
                left = node
                continue
            if not ParserMap.is_binary_operator(token):
                break
            precedence = BINARY_PRECEDENCE.get(token.uid_name)
            if precedence is None or precedence < min_precedence:
                break
            op = self.consume()
            right = self.parse_expression(precedence + 1)
            if right is None:
                return None
            node = BinaryOperationNode(
                uid_node=KN.UID_BINARY_OPERATION_NODE,
                spanStart=left.spanStart,
                spanEnd=right.spanEnd,
            )
            node.operator = op.uid_name
            node.left = left
            node.right = right
            left = node
        return left

    def parse_action(self):
        """Action apres `--->` : SET/RESET/ASSIGN, START_TIMER/RESET_TIMER, assignation, compteur."""
        token = self.peek()
        if token is None:
            return None
        # TL-030: START_TIMER / RESET_TIMER uniquement en bloc evenementiel (appele depuis make_event_block).
        if ParserMap.is_timer_action(token):
            keyword = self.consume()
            target = self.parse_primary()
            if target is None:
                return None
            node = ActionNode(
                uid_node=KN.UID_ACTION_NODE,
                spanStart=keyword.span,
                spanEnd=target.spanEnd,
            )
            node.uid_action = keyword.uid_name
            node.target = target
            return node
        if ParserMap.is_assignment_keyword(token):
            keyword = self.consume()
            target = self.parse_primary()
            if target is None:
                return None
            node = ActionNode(
                uid_node=KN.UID_ACTION_NODE,
                spanStart=keyword.span,
                spanEnd=target.spanEnd,
            )
            node.uid_action = keyword.uid_name
            node.target = target
            return node

        target = self.parse_primary()
        if target is None:
            return None
        postfix = self.peek()
        if postfix is not None and ParserMap.is_postfix_count_operator(postfix):
            consumed = self.consume()
            node = ActionNode(
                uid_node=KN.UID_ACTION_NODE,
                spanStart=target.spanStart,
                spanEnd=consumed.span,
            )
            node.uid_action = ParserMap.POSTFIX_COUNT_DIRECTIONS[consumed.uid_name]
            node.target = target
            return node
        op = self.peek()
        if op is not None and ParserMap.is_assignment_operator(op):
            self.consume()
            value = self.parse_expression()
            if value is None:
                return None
            node = AssignNode(
                uid_node=KN.UID_ASSIGN_NODE,
                spanStart=target.spanStart,
                spanEnd=value.spanEnd,
            )
            node.operator = op.uid_name
            node.target = target
            node.value = value
            return node

        # `cond ---> target` : assignation implicite (UID_ASSIGN).
        node = ActionNode(
            uid_node=KN.UID_ACTION_NODE,
            spanStart=target.spanStart,
            spanEnd=target.spanEnd,
        )
        node.uid_action = UT.UID_ASSIGN
        node.target = target
        return node

    def parse_action_from_target(self, target):
        """Construit une action a partir d'une cible deja parsee (sans mot-cle)."""
        postfix = self.peek()
        if postfix is not None and ParserMap.is_postfix_count_operator(postfix):
            consumed = self.consume()
            node = ActionNode(
                uid_node=KN.UID_ACTION_NODE,
                spanStart=target.spanStart,
                spanEnd=consumed.span,
            )
            node.uid_action = ParserMap.POSTFIX_COUNT_DIRECTIONS[consumed.uid_name]
            node.target = target
            return node
        op = self.peek()
        if op is not None and ParserMap.is_assignment_operator(op):
            self.consume()
            value = self.parse_expression()
            if value is None:
                return None
            node = AssignNode(
                uid_node=KN.UID_ASSIGN_NODE,
                spanStart=target.spanStart,
                spanEnd=value.spanEnd,
            )
            node.operator = op.uid_name
            node.target = target
            node.value = value
            return node
        node = ActionNode(
            uid_node=KN.UID_ACTION_NODE,
            spanStart=target.spanStart,
            spanEnd=target.spanEnd,
        )
        node.uid_action = UT.UID_ASSIGN
        node.target = target
        return node

    def make_event_block(self, cond, arrow):
        """Actions après `--->`, avec ou sans bloc `{ ... }`."""
        list_action = []
        token = self.peek()
        in_brace = token is not None and token.uid_name == UT.UID_LBRACE
        if in_brace:
            self.consume()
        end_span = arrow.span

        while True:
            token = self.peek()
            if token is None or token.uid_name == UT.UID_EOF:
                self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
                return None
            if token.uid_name == UT.UID_RBRACE:
                end_span = self.consume().span
                if not in_brace:
                    self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
                    return None
                break
            if token.uid_name in (UT.UID_SEMICOLON, UT.UID_NEWLINE):
                if not in_brace:
                    break
                end_span = self.consume().span
                continue
            if in_brace and (ParserMap.is_comment(token) or ParserMap.is_meta_comment(token)):
                end_span = self.consume().span
                continue

            # Mot-cle d'action : timer/SET/RESET/ASSIGN (TL-030: timer actions only inside event block).
            if ParserMap.is_timer_action(token) or ParserMap.is_assignment_keyword(token):
                action = self.parse_action()
            else:
                # Expression puis dispatch : evenement imbrique / assign / compteur / ASSIGN implicite.
                left = self.parse_expression()
                if left is None:
                    return None
                next_token = self.peek()
                if next_token is not None and next_token.uid_name == UT.UID_ARROW:
                    action = self.make_event_block(left, self.consume())
                else:
                    action = self.parse_action_from_target(left)
            if action is None:
                return None
            list_action.append(action)
            end_span = action.spanEnd

            # Hors bloc, une seule action est attendue.
            if not in_brace:
                break

        node = EventBlock(
            uid_node=KN.UID_EVENT_BLOCK_NODE,
            spanStart=cond.spanStart,
            spanEnd=end_span,
        )
        node.condEvent = cond
        node.listAction = list_action
        return node

    def parse_statement(self):
        """Une ligne logique : `cond ---> actions` ou `cible = expression`.

        TL-030: START_TIMER/RESET_TIMER/++/-- compteur sont des actions d'evenement
        uniquement. En statement nu, on emet un diagnostic clair.
        """
        token = self.peek()
        if token is not None and ParserMap.is_timer_action(token):
            # action timer hors bloc evenementiel
            self.issue(PARSER_MSG_TIMER_ACTION_OUTSIDE_EVENT, token)
            self.consume()
            # consommer la cible si presente pour limiter la cascade
            tgt = self.peek()
            if tgt is not None and (ParserMap.is_identifier(tgt) or tgt.uid_name == UT.UID_LPAREN):
                self.parse_primary()
            return None

        left = self.parse_expression()
        if left is None:
            return None
        token = self.peek()
        if token is None:
            return None
        if token.uid_name == UT.UID_ARROW:
            return self.make_event_block(left, self.consume())
        # compteur ++/-- hors bloc evenementiel
        if token.uid_name in ParserMap.POSTFIX_COUNT_DIRECTIONS:
            self.issue(PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT, token)
            self.consume()
            return None
        if ParserMap.is_assignment_operator(token):
            op = self.consume()
            right = self.parse_expression()
            if right is None:
                return None
            node = AssignNode(
                uid_node=KN.UID_ASSIGN_NODE,
                spanStart=left.spanStart,
                spanEnd=right.spanEnd,
            )
            node.operator = op.uid_name
            node.target = left
            node.value = right
            return node
        self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
        return None

    # ----- unités de parsing -----
    def parse_Ident(self):
        token = self.peek()
        if token is None or not ParserMap.is_identifier(token):
            self.issue(PARSER_MSG_EXPECTED_IDENT, token)
            return UID_NOT_EXIST
        consumed = self.consume()
        if not self.valid_uid_name(consumed.uid_name, consumed):
            return UID_NOT_EXIST
        return consumed.uid_name

    def parse_TypeVar(self):
        token = self.peek()
        if token is None or not ParserMap.is_any_type(token):
            self.issue(PARSER_MSG_EXPECTED_TYPE, token)
            return UID_NOT_EXIST
        consumed = self.consume()
        if not ParserMap.is_type_uid(consumed.uid_name):
            self.issue_uid(consumed.uid_name, consumed, field="uid_type")
            return UID_NOT_EXIST
        return consumed.uid_name

    def parse_AdressVar(self, token):
        if token is None or token.uid_name not in ADDRESS_SYMBOLS:
            self.issue(PARSER_MSG_EXPECTED_ADDRESS, token)
            return UID_NOT_EXIST
        value = self.peek()
        if value is None or not (
            ParserMap.is_identifier(value) or ParserMap.is_string_literal(value)
        ):
            self.issue(PARSER_MSG_EXPECTED_ADDRESS, value, symbol=token.uid_name)
            return UID_NOT_EXIST
        consumed = self.consume()
        if not self.valid_uid_name(consumed.uid_name, consumed):
            return UID_NOT_EXIST
        return consumed.uid_name

    def parse_value_token(self):
        token = self.peek()
        if token is None or not ParserMap.is_value(token):
            self.issue(PARSER_MSG_EXPECTED_VALUE, token)
            return None
        consumed = self.consume()
        if not self.valid_uid_name(consumed.uid_name, consumed):
            return None
        return consumed

    def parse_Value(self):
        token = self.parse_value_token()
        return UID_NOT_EXIST if token is None else token.uid_name

    # ----- déclarations -----
    def parse_alias(self):
        """Un alias est un `#define` générique : son expression est parsée."""
        keyword = self.consume()
        uid_name = self.parse_Ident()
        if uid_name == UID_NOT_EXIST:
            return None
        if not self.valid_uid_name(uid_name, keyword):
            return None

        token = self.peek()
        if token is None or token.uid_name != UT.UID_EQ:
            self.issue(PARSER_MSG_EXPECTED_EQ, token)
            return None
        self.consume()

        expression = self.parse_expression()
        if expression is None or not ParserMap.is_expression_node(expression):
            return None
        end_span = expression.spanEnd

        token = self.peek()
        if ParserMap.is_meta_comment(token):
            end_span = self.consume().span  # ignoré pour alias

        span_start = keyword.span if keyword is not None else expression.spanStart
        if not self.valid_node_uids(KN.UID_ALIAS_VAR_NODE, token=None):
            return None
        node = AliasVarNode(
            uid_node=KN.UID_ALIAS_VAR_NODE,
            spanStart=span_start,
            spanEnd=end_span,
        )
        node.uid_name = uid_name
        node.listExp = [expression]
        return node

    def parse_let_var_declaration(self, is_global=False):
        """Parse un `let`. `is_global` est ignoré : la règle est à l'analyseur."""
        keyword = self.consume()
        start_line = keyword.span.line if keyword is not None else 0
        end_token = keyword

        uid_name = self.parse_Ident()
        if uid_name == UID_NOT_EXIST:
            return None
        if not self.valid_uid_name(uid_name, keyword):
            return None

        uid_type = UID_NOT_EXIST
        uid_address = UID_NOT_EXIST
        uid_value = UID_NOT_EXIST
        uid_meta = UID_NOT_EXIST
        semicolon_seen = False
        meta_seen = False

        while True:
            token = self.peek()
            if token is None or token.uid_name in (UT.UID_EOF, UID_NOT_EXIST):
                break
            if token.uid_name == UT.UID_NEWLINE or token.span.line > start_line:
                break

            if ParserMap.is_meta_comment(token):
                if not meta_seen:
                    consumed = self.consume()
                    uid_meta = consumed.uid_name
                    if not self.valid_uid_name(uid_meta, consumed):
                        return None
                    meta_seen = True
                    end_token = token
                else:
                    end_token = self.consume()
                continue
            if ParserMap.is_comment(token):
                end_token = self.consume()
                continue

            if token.uid_name == UT.UID_SEMICOLON:
                if semicolon_seen:
                    self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
                    return None
                end_token = self.consume()
                semicolon_seen = True
                continue
            if semicolon_seen or meta_seen:
                self.issue(PARSER_MSG_META_POSITION, token)
                return None

            if token.uid_name == UT.UID_COLON:
                self.consume()
                uid_type = self.parse_TypeVar()
                if uid_type == UID_NOT_EXIST:
                    return None
                end_token = token
            elif token.uid_name in ADDRESS_SYMBOLS:
                symbol = self.consume()
                uid_address = self.parse_AdressVar(symbol)
                if uid_address == UID_NOT_EXIST:
                    return None
                end_token = token
            elif token.uid_name == UT.UID_EQ:
                self.consume()
                uid_value = self.parse_Value()
                if uid_value == UID_NOT_EXIST:
                    return None
                end_token = token
            else:
                self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
                return None

        span_start = keyword.span if keyword is not None else end_token.span
        if not self.valid_node_uids(KN.UID_LET_VAR_NODE, token=None):
            return None
        node = LetVarNode(
            uid_node=KN.UID_LET_VAR_NODE,
            spanStart=span_start,
            spanEnd=end_token.span,
        )
        node.uid_name = uid_name
        node.uid_type = uid_type
        node.uid_address = uid_address
        node.meta_commentaire = uid_meta
        node.uid_value = uid_value
        return node

    # ----- fonction -----
    def _func_kind_for(self, keyword_uid: int, name: str) -> int:
        """Classe la fonction par mot-cle + nom (TL-026). Pas d'inference."""
        if keyword_uid == UT.UID_AT_FUNC:
            return FUNC_KIND_EVENT
        if name == "bm__main":
            return FUNC_KIND_MAIN
        if name == "bm__firstCycle":
            return FUNC_KIND_FIRST_CYCLE
        return FUNC_KIND_SIMPLE

    def parse_function(self):
        keyword = self.consume()
        uid_name = self.parse_Ident()
        if uid_name == UID_NOT_EXIST:
            return None
        if not self.valid_uid_name(uid_name, keyword):
            return None
        from src.bm_utils.reg_values import RegValues
        func_name = RegValues.get_value(uid_name)
        func_kind = self._func_kind_for(keyword.uid_name if keyword is not None else UID_NOT_EXIST, func_name if isinstance(func_name, str) else "")

        token = self.peek()
        if token is None or token.uid_name != UT.UID_LPAREN:
            # @func/bm__main/bm__firstCycle : signature explicite demandee par TL-026
            if func_kind in (FUNC_KIND_EVENT, FUNC_KIND_MAIN, FUNC_KIND_FIRST_CYCLE):
                self.issue(PARSER_MSG_SPECIAL_FUNC_SIGNATURE, token)
            else:
                self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
            return None
        self.consume()

        list_param = []
        cond_expr = None
        token = self.peek()
        # @func : condition d'entr?e entre parenth?ses (expression). Ex: @func f(btn) { }
        if func_kind == FUNC_KIND_EVENT:
            if token is not None and token.uid_name not in (UT.UID_RPAREN, UT.UID_EOF):
                cond_expr = self.parse_expression()
                if cond_expr is None:
                    return None
                token = self.peek()
            if token is None or token.uid_name != UT.UID_RPAREN:
                self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
                return None
            self.consume()
        else:
            while (
                token is not None
                and token.uid_name not in (UT.UID_RPAREN, UT.UID_EOF)
            ):
                if ParserMap.is_comment(token):
                    self.consume()
                elif ParserMap.is_identifier(token):
                    consumed = self.consume()
                    if not self.valid_uid_name(consumed.uid_name, consumed):
                        return None
                    param_name = consumed.uid_name
                    param_value = None
                    next_tok = self.peek()
                    if next_tok is not None and next_tok.uid_name == UT.UID_EQ:
                        self.consume()
                        param_value = self.parse_expression()
                        if param_value is None:
                            return None
                    # Conserve compat: identifiant seul => uid; forme cond_event=expr => dict.
                    if param_value is None:
                        list_param.append(param_name)
                    else:
                        list_param.append({"name": param_name, "value": param_value})
                elif token.uid_name == UT.UID_COMMA:
                    self.consume()
                else:
                    self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
                    return None
                token = self.peek()

            if token is None or token.uid_name != UT.UID_RPAREN:
                self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
                return None
            self.consume()

        token = self.peek()
        if token is None or token.uid_name != UT.UID_LBRACE:
            self.issue(PARSER_MSG_UNEXPECTED_TOKEN, token)
            return None
        self.consume()

        list_node = []
        depth = 1
        end_token = token
        end_span = end_token.span
        while True:
            token = self.peek()
            if token is None or token.uid_name == UT.UID_EOF:
                self.issue(PARSER_MSG_UNCLOSED_FUNCTION, token)
                return None
            if token.uid_name == UT.UID_RBRACE:
                end_token = self.consume()
                depth -= 1
                if depth == 0:
                    break
                continue
            if token.uid_name == UT.UID_LBRACE:
                end_token = self.consume()
                depth += 1
                continue
            if (
                ParserMap.is_comment(token)
                or ParserMap.is_meta_comment(token)
                or token.uid_name in (UT.UID_NEWLINE, UT.UID_SEMICOLON)
            ):
                end_token = self.consume()
                continue

            statement = None
            if token.uid_name == UT.UID_LET:
                statement = self.parse_let_var_declaration(is_global=False)
            if statement is None:
                statement = self.parse_statement()
            if statement is None:
                # Un constat brut a déjà été enregistré : on avance pour progresser.
                end_token = self.consume()
                continue
            list_node.append(statement)
            end_span = statement.spanEnd

        span_start = keyword.span if keyword is not None else end_token.span
        if not self.valid_node_uids(KN.UID_FUNCTION_NODE, token=None):
            return None
        node = FunctionNode(
            uid_node=KN.UID_FUNCTION_NODE,
            spanStart=span_start,
            spanEnd=end_span if list_node else end_token.span,
        )
        node.uid_name = uid_name
        node.list_param = list_param
        node.list_node = list_node
        node.func_kind = func_kind
        node.cond = cond_expr
        return node
