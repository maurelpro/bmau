"""bm_parser/parser_map.py — classifications, validation et règles UID.

Le module ne parse rien et n'émet aucun diagnostic. Il dit si un `TokenDef`,
un UID ou un nœud appartient à une catégorie connue, et vérifie la cohérence
de base utilisée par `parseTree_func.py`, `parserAnalyserTree.py` et
`parser_resolver.py`. Aucun lexème n'est stocké ici : le texte vient de
`RegValues`.
"""

from __future__ import annotations

from src.bm_lexer.tok_def import TokenDef
from src.bm_uid import kind_node as KN
from src.bm_uid import kind_tok as KT
from src.bm_uid import uid_tok as UT
from src.bm_utils.reg_values import RegValues, UID_NOT_EXIST


def _uid_values(module, prefix: str) -> frozenset[int]:
    """Collecte les UID entiers d'un module `uid_tok`/`kind_node`."""
    return frozenset(
        value
        for name, value in vars(module).items()
        if name.startswith(prefix) and isinstance(value, int) and not isinstance(value, bool)
    )


def _int_values(module) -> frozenset[int]:
    """Collecte toutes les constantes entières d'un module de kinds."""
    return frozenset(
        value
        for name, value in vars(module).items()
        if not name.startswith("_")
        and isinstance(value, int)
        and not isinstance(value, bool)
    )


META_PREFIX = "/**"


class ParserMap:
    """Table de décision : appartenance UID/kind et règles de cohérence."""

    # ----- univers UID -----

    UID_TOKENS = _uid_values(UT, "UID_") | {UID_NOT_EXIST}
    KIND_TOKENS = _int_values(KT)
    UID_NODES = _uid_values(KN, "UID_")
    KIND_NODES = UID_NODES

    # ----- types -----

    KEYWORD_INT_SIGNED_TYPES = {
        UT.UID_INT8_T,
        UT.UID_INT16_T,
        UT.UID_INT32_T,
        UT.UID_INT,
    }

    KEYWORD_UNSIGNED_TYPES = {
        UT.UID_UINT8_T,
        UT.UID_UINT16_T,
        UT.UID_UINT32_T,
    }

    KEYWORD_INT_TYPES = KEYWORD_INT_SIGNED_TYPES | KEYWORD_UNSIGNED_TYPES

    KEYWORD_FLOAT_TYPES = {UT.UID_FLOAT}
    KEYWORD_BOOL_TYPES = {UT.UID_BOOL}
    KEYWORD_CHAR_TYPES = {UT.UID_CHAR}

    KEYWORD_PRIMITIVE_TYPES = (
        KEYWORD_INT_TYPES
        | KEYWORD_FLOAT_TYPES
        | KEYWORD_BOOL_TYPES
        | KEYWORD_CHAR_TYPES
    )

    # TL-030: TON/TOF/TP sont les types de temporisation declarables. TIMER legacy retire.
    KEYWORD_TIMER_TYPES = {UT.UID_TON, UT.UID_TOF, UT.UID_TP}
    KEYWORD_COUNTER_TYPES = {UT.UID_COUNTER}
    KEYWORD_COUNT_DIRECTIONS = {UT.UID_UP_COUNT, UT.UID_DOWN_COUNT}
    KEYWORD_TIMER_START_ACTION = {
        UT.UID_START_TIMER,
    }
    KEYWORD_TIMER_RESET_ACTION = {
        UT.UID_RESET_TIMER,
    }
    KEYWORD_TIMER_ACTION = {
        UT.UID_START_TIMER,
        UT.UID_RESET_TIMER,
    }
    KEYWORD_COUNT_ACTION = {UT.UID_UP_COUNT, UT.UID_DOWN_COUNT}
    KEYWORD_EDGE_ACTION = {UT.UID_RISING_EDGE, UT.UID_FALLING_EDGE}

    # Postfixe source -> action compteur : `x++` = UP_COUNT, `x--` = DOWN_COUNT.
    POSTFIX_COUNT_DIRECTIONS = {
        UT.UID_PLUS_PLUS: UT.UID_UP_COUNT,
        UT.UID_MINUS_MINUS: UT.UID_DOWN_COUNT,
    }
    KEYWORD_IO_TYPES = {UT.UID_INPUT, UT.UID_OUTPUT}
    KEYWORD_SPECIAL_TYPES = {UT.UID_BITFIELD}

    KEYWORD_ALL_TYPES = (
        KEYWORD_PRIMITIVE_TYPES
        | KEYWORD_TIMER_TYPES
        | KEYWORD_COUNTER_TYPES
        | KEYWORD_IO_TYPES
        | KEYWORD_SPECIAL_TYPES
    )

    BOOL_LIKE_TYPES = KEYWORD_BOOL_TYPES | KEYWORD_IO_TYPES | KEYWORD_SPECIAL_TYPES
    NUMERIC_TYPES = KEYWORD_INT_TYPES | KEYWORD_FLOAT_TYPES

    TYPE_BY_LITERAL_KIND = {
        KT.LIT_BOOL: UT.UID_BOOL,
        KT.LIT_INT: UT.UID_INT,
        KT.LIT_DECIMAL: UT.UID_INT,
        KT.LIT_BINARY: UT.UID_INT,
        KT.LIT_HEX: UT.UID_INT,
        KT.LIT_OCTAL: UT.UID_INT,
        KT.LIT_FLOAT: UT.UID_FLOAT,
        KT.LIT_CHAR: UT.UID_CHAR,
        # Litteral T# : valeur temporelle (PT/ET). Pas un type declarable TON/TOF/TP.
        KT.LIT_TIMER: UT.UID_TIMER,
    }

    # ----- mots-clés -----

    KEYWORD_DECLARATIONS = {UT.UID_ALIAS, UT.UID_LET, UT.UID_FUNC}
    # RESET reste une action bool (SET/RESET/ASSIGN). RESET_TIMER est une action timer dediee.
    KEYWORD_ASSIGNMENTS = {UT.UID_ASSIGN, UT.UID_SET, UT.UID_RESET}
    KEYWORD_CONTROL_FLOW = {UT.UID_ELSE}
    KEYWORD_MATCH = {UT.UID_MATCH_EXCL, UT.UID_MATCH_PERMISSIF}

    # ----- opérateurs -----

    OPERATOR_UNARY = {
        UT.UID_TILDE,
        UT.UID_BANG,
        UT.UID_PLUS,
        UT.UID_MINUS,
        UT.UID_PLUS_PLUS,
        UT.UID_MINUS_MINUS,
    }

    OPERATOR_LOGIC = {UT.UID_AMP_AMP, UT.UID_PIPE_PIPE}

    OPERATOR_COMPARISON = {
        UT.UID_LT,
        UT.UID_GT,
        UT.UID_EQ_EQ,
        UT.UID_BANG_EQ,
        UT.UID_LT_EQ,
        UT.UID_GT_EQ,
    }

    OPERATOR_ARITHMETIC = {
        UT.UID_PLUS,
        UT.UID_MINUS,
        UT.UID_STAR,
        UT.UID_SLASH,
        UT.UID_PERCENT,
        UT.UID_STAR_STAR,
    }

    OPERATOR_BITWISE = {
        UT.UID_AMP,
        UT.UID_PIPE,
        UT.UID_CARET,
        UT.UID_LT_LT,
        UT.UID_GT_GT,
    }

    OPERATOR_ASSIGNMENT = {
        UT.UID_EQ,
        UT.UID_PLUS_EQ,
        UT.UID_MINUS_EQ,
        UT.UID_STAR_EQ,
        UT.UID_SLASH_EQ,
        UT.UID_PERCENT_EQ,
        UT.UID_AMP_EQ,
        UT.UID_PIPE_EQ,
        UT.UID_CARET_EQ,
        UT.UID_LT_LT_EQ,
        UT.UID_GT_GT_EQ,
    }

    OPERATOR_ALL = (
        OPERATOR_UNARY
        | OPERATOR_LOGIC
        | OPERATOR_COMPARISON
        | OPERATOR_ARITHMETIC
        | OPERATOR_BITWISE
        | OPERATOR_ASSIGNMENT
    )

    # --- conversion explicite `as` ---
    # `as` est un mot-cle operateur de conversion (UID_AS). Le noeud AST est AsNode.
    CONVERSION_OPERATOR = {UT.UID_AS}

    # Orienteurs timer -> entier (INT_*). Ces noms ne declarent JAMAIS un type ;
    # ils orientent uniquement une conversion `timer as INT_MS` (ou INT_SEC/MIN/H).
    # Si des UID tokens dedies sont ajoutes plus tard, les inclure ici.
    AS_INT_TIMER_UIDS = frozenset()
    AS_INT_TIMER_NAMES = frozenset(("INT_MS", "INT_SEC", "INT_MIN", "INT_H"))

    # ------------------------------------------------------------------
    # Regles de manipulation des entiers / conversions (reference parser)
    # ------------------------------------------------------------------
    # Arithmetique (+ - * / % **): operandes numeriques.
    #   int op int -> int (division entiere pour /, modulo %, puissance **)
    #   int op float / float op int -> float
    #   float op float -> float
    # Logique (&& ||) et comparaisons (== != < > <= >=) -> bool.
    # Bitwise (& | ^ << >>) -> type entier (promotion vers le type entier connu).
    # Compatibilite verifiee apres chaque operation (check_types / type_of).
    # Conversions explicites `as`:
    #   int <-> float : autorise explicitement.
    #   bool <-> int  : autorise avec warning (diagnostic explicite).
    #   timer -> INT_*: autorise uniquement via orienteur INT_MS/INT_SEC/INT_MIN/INT_H.
    #   timer nu en contexte numerique: orienteur par defaut documente = INT_MS.
    #   autres conversions: interdites (PARSER_MSG_AS_INCOMPATIBLE).
    # COUNTER compare a un entier: accepte comme int mais warning dedie.

    # ----- délimiteurs -----

    DELIMITER_OPENING = {UT.UID_LPAREN, UT.UID_LBRACE, UT.UID_LBRACKET}
    DELIMITER_CLOSING = {UT.UID_RPAREN, UT.UID_RBRACE, UT.UID_RBRACKET}
    DELIMITER_ALL = DELIMITER_OPENING | DELIMITER_CLOSING

    ADDRESS_SYMBOLS = frozenset((UT.UID_AT, UT.UID_AT_LINK))

    # ----- kinds -----

    KINDS_LITERAL = {
        KT.LIT_INT,
        KT.LIT_DECIMAL,
        KT.LIT_BINARY,
        KT.LIT_HEX,
        KT.LIT_OCTAL,
        KT.LIT_FLOAT,
        KT.LIT_CHAR,
        KT.LIT_STRING,
        KT.LIT_BOOL,
        KT.LIT_TIMER,
    }

    # `LitteralNode.kind_literal` peut aussi porter un métacommentaire.
    # Côté `TokenDef`, `is_literal()` reste réservé aux littéraux de valeur.
    LITTERAL_NODE_KINDS = frozenset(KINDS_LITERAL | {KT.META_COMMENTAIRE})

    KINDS_NUMERIC_LITERAL = {
        KT.LIT_INT,
        KT.LIT_DECIMAL,
        KT.LIT_BINARY,
        KT.LIT_HEX,
        KT.LIT_OCTAL,
        KT.LIT_FLOAT,
    }

    KINDS_INTEGER_LITERAL = {
        KT.LIT_INT,
        KT.LIT_DECIMAL,
        KT.LIT_BINARY,
        KT.LIT_HEX,
        KT.LIT_OCTAL,
    }

    EXPRESSION_NODE_UIDS = frozenset((
        KN.UID_LITTERAL_NODE,
        KN.UID_ITEM_NODE,
        KN.UID_UNARY_OPERATION_NODE,
        KN.UID_BINARY_OPERATION_NODE,
        KN.UID_MEMBER_ACCESS_NODE,
        KN.UID_AS_NODE,
    ))

    ACTION_NODE_UIDS = frozenset((
        KN.UID_ACTION_NODE,
        KN.UID_ASSIGN_NODE,
        KN.UID_EVENT_BLOCK_NODE,
    ))

    DECLARATION_NODE_UIDS = frozenset((
        KN.UID_ALIAS_VAR_NODE,
        KN.UID_LET_VAR_NODE,
        KN.UID_FUNCTION_NODE,
    ))

    # Types qui ne peuvent jamais etre declares dans une fonction locale.
    FORBIDDEN_LOCAL_TYPE_UIDS = frozenset((
        UT.UID_INPUT,
        UT.UID_OUTPUT,
        UT.UID_COUNTER,
        UT.UID_TIMER,
    ))

    # ----- validation des UID -----

    @staticmethod
    def is_uid_name(uid) -> bool:
        """Un UID de nom est un entier >= 0, y compris les UID internés."""
        return isinstance(uid, int) and not isinstance(uid, bool) and uid >= 0

    @staticmethod
    def is_uid_token(uid) -> bool:
        """Appartenance aux UID statiques de `uid_tok` (ou UID_NOT_EXIST)."""
        return uid in ParserMap.UID_TOKENS

    @staticmethod
    def is_kind_token(kind) -> bool:
        return kind in ParserMap.KIND_TOKENS

    @staticmethod
    def is_uid_node(uid) -> bool:
        return uid in ParserMap.UID_NODES

    @staticmethod
    def node_uid(node):
        """UID du nœud, sans `isinstance` : `ItemTree` n'en a pas."""
        return getattr(node, "uid_node", None)

    @staticmethod
    def is_node(node) -> bool:
        return ParserMap.node_uid(node) is not None

    @staticmethod
    def is_node_of(node, uid_node: int) -> bool:
        return ParserMap.node_uid(node) == uid_node

    @staticmethod
    def is_node_uid_in(node, uid_nodes) -> bool:
        return ParserMap.node_uid(node) in uid_nodes

    @staticmethod
    def is_kind_node(kind) -> bool:
        return kind in ParserMap.KIND_NODES

    @staticmethod
    def is_valid_node_uids(uid_node, uid_kind=None) -> bool:
        if not ParserMap.is_uid_node(uid_node):
            return False
        if uid_kind is None:
            return True
        return ParserMap.is_kind_token(uid_kind)

    @staticmethod
    def text_of(tok: TokenDef) -> str:
        if tok is None:
            return ""
        return RegValues.get_value(tok.uid_name)

    # ----- types (par UID) -----

    @staticmethod
    def is_int_signed_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_INT_SIGNED_TYPES

    @staticmethod
    def is_unsigned_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_UNSIGNED_TYPES

    @staticmethod
    def is_int_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_INT_TYPES

    @staticmethod
    def is_float_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_FLOAT_TYPES

    @staticmethod
    def is_bool_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_BOOL_TYPES

    @staticmethod
    def is_char_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_CHAR_TYPES

    @staticmethod
    def is_primitive_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_PRIMITIVE_TYPES

    @staticmethod
    def is_timer_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_TIMER_TYPES

    @staticmethod
    def is_counter_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_COUNTER_TYPES

    @staticmethod
    def is_postfix_count_operator(tok: TokenDef) -> bool:
        return tok is not None and tok.uid_name in ParserMap.POSTFIX_COUNT_DIRECTIONS

    @staticmethod
    def is_timer_action(tok: TokenDef) -> bool:
        return tok is not None and tok.uid_name in ParserMap.KEYWORD_TIMER_ACTION

    @staticmethod
    def is_timer_start_action(tok: TokenDef) -> bool:
        return tok is not None and tok.uid_name in ParserMap.KEYWORD_TIMER_START_ACTION

    @staticmethod
    def is_timer_reset_action(tok: TokenDef) -> bool:
        return tok is not None and tok.uid_name in ParserMap.KEYWORD_TIMER_RESET_ACTION

    @staticmethod
    def is_count_action(tok: TokenDef) -> bool:
        return tok is not None and tok.uid_name in ParserMap.KEYWORD_COUNT_ACTION

    @staticmethod
    def is_edge_action(tok: TokenDef) -> bool:
        return tok is not None and tok.uid_name in ParserMap.KEYWORD_EDGE_ACTION

    @staticmethod
    def is_timer_type_uid(uid) -> bool:
        return uid in ParserMap.KEYWORD_TIMER_TYPES

    @staticmethod
    def is_edge_operator_uid(uid) -> bool:
        return uid in ParserMap.KEYWORD_EDGE_ACTION

    @staticmethod
    def is_as_operator(tok: TokenDef) -> bool:
        return tok is not None and tok.uid_name == UT.UID_AS

    @staticmethod
    def is_as_int_timer_name(uid) -> bool:
        if uid in ParserMap.AS_INT_TIMER_UIDS:
            return True
        return RegValues.get_value(uid) in ParserMap.AS_INT_TIMER_NAMES

    @staticmethod
    def is_as_target_uid(uid) -> bool:
        # cible valide: un type connu OU un orienteur timer INT_* (jamais un type declarable)
        return ParserMap.is_type_uid(uid) or ParserMap.is_as_int_timer_name(uid)

    @staticmethod
    def is_io_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_IO_TYPES

    @staticmethod
    def all_type_uids() -> frozenset[int]:
        """Types connus : derives de `uid_tok`."""
        return frozenset(ParserMap.KEYWORD_ALL_TYPES)

    @staticmethod
    def is_any_type(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.all_type_uids()

    @staticmethod
    def is_type_uid(uid) -> bool:
        return uid in ParserMap.all_type_uids()

    @staticmethod
    def is_optional_type_uid(uid) -> bool:
        return uid == UID_NOT_EXIST or ParserMap.is_type_uid(uid)

    @staticmethod
    def type_from_literal_kind(kind) -> int:
        return ParserMap.TYPE_BY_LITERAL_KIND.get(kind, UID_NOT_EXIST)

    @staticmethod
    def is_numeric_type_uid(uid) -> bool:
        return uid in ParserMap.NUMERIC_TYPES

    @staticmethod
    def is_bool_like_type_uid(uid) -> bool:
        return uid in ParserMap.BOOL_LIKE_TYPES

    @staticmethod
    def are_types_coherent(left: int, right: int) -> bool:
        """Cohérence minimaliste : UID absents tolérés, sinon familles compatibles."""
        if left == UID_NOT_EXIST or right == UID_NOT_EXIST:
            return True
        if left == right:
            return True
        if left in ParserMap.BOOL_LIKE_TYPES and right in ParserMap.BOOL_LIKE_TYPES:
            return True
        if left in ParserMap.NUMERIC_TYPES and right in ParserMap.NUMERIC_TYPES:
            return True
        # `0` / `1` sont utilisés comme faux / vrai dans les exemples.
        if left in ParserMap.BOOL_LIKE_TYPES and right in ParserMap.NUMERIC_TYPES:
            return True
        if left in ParserMap.NUMERIC_TYPES and right in ParserMap.BOOL_LIKE_TYPES:
            return True
        # Timer nu = Q implicite (bool) en condition/expression.
        if left in ParserMap.KEYWORD_TIMER_TYPES and right in ParserMap.BOOL_LIKE_TYPES:
            return True
        if right in ParserMap.KEYWORD_TIMER_TYPES and left in ParserMap.BOOL_LIKE_TYPES:
            return True
        if left in ParserMap.KEYWORD_TIMER_TYPES and right in ParserMap.NUMERIC_TYPES:
            return True
        if right in ParserMap.KEYWORD_TIMER_TYPES and left in ParserMap.NUMERIC_TYPES:
            return True
        # `COUNTER` est un mot 16 bits 0..999 : preset par littéral entier.
        if left == UT.UID_COUNTER and right in ParserMap.NUMERIC_TYPES:
            return True
        if right == UT.UID_COUNTER and left in ParserMap.NUMERIC_TYPES:
            return True
        # `TIMER` (ET/PT) est un temps numerique v1 (miroir COUNTER).
        if left == UT.UID_TIMER and right in ParserMap.NUMERIC_TYPES:
            return True
        if right == UT.UID_TIMER and left in ParserMap.NUMERIC_TYPES:
            return True
        return False

    @staticmethod
    def unary_result_type(operator: int, operand_type: int) -> int:
        if operator == UT.UID_BANG:
            return UT.UID_BOOL
        return operand_type

    @staticmethod
    def binary_result_type(operator: int, left_type: int, right_type: int) -> int:
        if operator in ParserMap.OPERATOR_LOGIC or operator in ParserMap.OPERATOR_COMPARISON:
            return UT.UID_BOOL
        if operator in ParserMap.OPERATOR_ARITHMETIC:
            if UT.UID_FLOAT in (left_type, right_type):
                return UT.UID_FLOAT
            return UT.UID_INT
        if operator in ParserMap.OPERATOR_BITWISE:
            return left_type if left_type != UID_NOT_EXIST else right_type
        return UID_NOT_EXIST

    # ----- mots-clés et opérateurs -----

    @staticmethod
    def is_declaration(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_DECLARATIONS

    @staticmethod
    def is_assignment_keyword(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_ASSIGNMENTS

    @staticmethod
    def is_control_flow(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_CONTROL_FLOW

    @staticmethod
    def is_match(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.KEYWORD_MATCH

    @staticmethod
    def is_unary_operator(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.OPERATOR_UNARY

    @staticmethod
    def is_logic_operator(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.OPERATOR_LOGIC

    @staticmethod
    def is_comparison_operator(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.OPERATOR_COMPARISON

    @staticmethod
    def is_arithmetic_operator(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.OPERATOR_ARITHMETIC

    @staticmethod
    def is_bitwise_operator(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.OPERATOR_BITWISE

    @staticmethod
    def is_assignment_operator(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.OPERATOR_ASSIGNMENT

    @staticmethod
    def is_any_operator(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.OPERATOR_ALL or tok.uid_name in ParserMap.CONVERSION_OPERATOR

    @staticmethod
    def is_address_symbol(tok: TokenDef) -> bool:
        return tok is not None and tok.uid_name in ParserMap.ADDRESS_SYMBOLS

    # ----- délimiteurs -----

    @staticmethod
    def is_opening_delimiter(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.DELIMITER_OPENING

    @staticmethod
    def is_closing_delimiter(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.DELIMITER_CLOSING

    @staticmethod
    def is_any_delimiter(tok: TokenDef) -> bool:
        return tok.uid_name in ParserMap.DELIMITER_ALL

    # ----- littéraux et categories -----

    @staticmethod
    def is_literal(tok: TokenDef) -> bool:
        return tok.uid_kind in ParserMap.KINDS_LITERAL

    @staticmethod
    def is_litteral_node_kind(kind) -> bool:
        """Kind accepté dans `LitteralNode.kind_literal` (métacommentaire inclus)."""
        return kind in ParserMap.LITTERAL_NODE_KINDS

    @staticmethod
    def is_numeric_literal(tok: TokenDef) -> bool:
        return tok.uid_kind in ParserMap.KINDS_NUMERIC_LITERAL

    @staticmethod
    def is_integer_literal(tok: TokenDef) -> bool:
        return tok.uid_kind in ParserMap.KINDS_INTEGER_LITERAL

    @staticmethod
    def is_float_literal(tok: TokenDef) -> bool:
        return tok.uid_kind == KT.LIT_FLOAT

    @staticmethod
    def is_bool_literal(tok: TokenDef) -> bool:
        return tok.uid_kind == KT.LIT_BOOL

    @staticmethod
    def is_string_literal(tok: TokenDef) -> bool:
        return tok.uid_kind == KT.LIT_STRING

    @staticmethod
    def is_char_literal(tok: TokenDef) -> bool:
        return tok.uid_kind == KT.LIT_CHAR

    @staticmethod
    def is_timer_literal(tok: TokenDef) -> bool:
        return tok.uid_kind == KT.LIT_TIMER

    @staticmethod
    def is_identifier(tok: TokenDef) -> bool:
        return tok.uid_kind == KT.IDENT_NAME

    @staticmethod
    def is_eof(tok: TokenDef) -> bool:
        return tok.uid_name == UT.UID_EOF

    @staticmethod
    def is_keyword(tok: TokenDef) -> bool:
        return tok.uid_kind == KT.BM_KEYWORD

    @staticmethod
    def is_operator(tok: TokenDef) -> bool:
        return tok.uid_kind == KT.OPERATOR

    @staticmethod
    def is_delimiter(tok: TokenDef) -> bool:
        return tok.uid_kind == KT.DELIMITER

    @staticmethod
    def is_comment(tok: TokenDef) -> bool:
        return tok.uid_kind in {KT.COMMENT_LINE, KT.COMMENT_NETWORK}

    @staticmethod
    def is_meta_comment(tok: TokenDef) -> bool:
        if tok is None or tok.uid_kind != KT.META_COMMENTAIRE:
            return False
        return ParserMap.text_of(tok).startswith(META_PREFIX)

    @staticmethod
    def is_value(tok: TokenDef) -> bool:
        return ParserMap.is_literal(tok) or ParserMap.is_identifier(tok)

    @staticmethod
    def is_binary_operator(tok: TokenDef) -> bool:
        return (
            ParserMap.is_arithmetic_operator(tok)
            or ParserMap.is_logic_operator(tok)
            or ParserMap.is_comparison_operator(tok)
            or ParserMap.is_bitwise_operator(tok)
        )

    # ----- cohérence des nœuds (toujours par uid_node) -----

    @staticmethod
    def is_expression_node(node) -> bool:
        return ParserMap.is_node_uid_in(node, ParserMap.EXPRESSION_NODE_UIDS)

    @staticmethod
    def is_global_init(node, is_global: bool) -> bool:
        """Vrai si un `let` global porte une initialisation `= ...`."""
        return (
            ParserMap.is_node_of(node, KN.UID_LET_VAR_NODE)
            and bool(is_global)
            and getattr(node, "uid_value", UID_NOT_EXIST) != UID_NOT_EXIST
        )

    @staticmethod
    def is_alias_name(uid) -> bool:
        return ParserMap.is_uid_name(uid) and uid != UID_NOT_EXIST

    @staticmethod
    def is_let_name(uid) -> bool:
        return ParserMap.is_alias_name(uid)

    @staticmethod
    def is_function_name(uid) -> bool:
        return ParserMap.is_alias_name(uid)

    @staticmethod
    def is_action_node(node) -> bool:
        return ParserMap.is_node_uid_in(node, ParserMap.ACTION_NODE_UIDS)

    @staticmethod
    def is_declaration_node(node) -> bool:
        return ParserMap.is_node_uid_in(node, ParserMap.DECLARATION_NODE_UIDS)

    # ----- portée par repère -----

    @staticmethod
    def repere_of(target) -> str | None:
        return getattr(target, "repere", None)

    @staticmethod
    def _as_repere(target) -> str | None:
        if type(target) is str:
            return target
        return ParserMap.repere_of(target)

    @staticmethod
    def is_global_repere(repere, root_repere: str = "0") -> bool:
        value = ParserMap._as_repere(repere)
        return type(value) is str and value != root_repere and "-" not in value

    @staticmethod
    def is_local_repere(repere, root_repere: str = "0") -> bool:
        value = ParserMap._as_repere(repere)
        return type(value) is str and value != root_repere and "-" in value

    @staticmethod
    def is_global_target(target, root_repere: str = "0") -> bool:
        return ParserMap.is_global_repere(target, root_repere)

    @staticmethod
    def is_local_target(target, root_repere: str = "0") -> bool:
        return ParserMap.is_local_repere(target, root_repere)

    # ----- types interdits en local -----

    @staticmethod
    def forbidden_local_type_uids() -> frozenset[int]:
        """INPUT/OUTPUT/COUNTER/TIMER : global uniquement."""
        return frozenset(ParserMap.FORBIDDEN_LOCAL_TYPE_UIDS)

    @staticmethod
    def is_local_forbidden_type(uid) -> bool:
        return uid in ParserMap.forbidden_local_type_uids()
