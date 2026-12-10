
# ============================================================
# BM_TOKEN_MAP
# Kind name  →  { UID_name : token_str }
#
# Regroupement des UIDs par "kind" (cf. BM_KEYWORD, LIT_INT,
# OPERATOR, DELIMITER, …).
#
# Règle pour les littéraux (LIT_DECIMAL, LIT_BINARY, LIT_HEX,
# LIT_OCTAL) : on n'expose QUE les exemples 0 et 1 (`UID_LIT_INT_ZERO`
# et `UID_LIT_INT_ONE`). Les UIDs sont générés, jamais écrits en dur.
# Toutes les autres valeurs littérales seront dynamiques
# (générées par le lexer).
# ============================================================

BM_TOKEN_MAP = {

    # --------------------------------------------------------
    # BM_KEYWORD — mots-clés réservés
    # --------------------------------------------------------
    "BM_KEYWORD": {
        "UID_ALIAS":           "alias",
        "UID_LET":             "let",
        "UID_FUNC":            "func",
        "UID_ELSE":            "else",
        "UID_ASSIGN":          "ASSIGN",
        "UID_SET":             "SET",
        "UID_RESET":           "RESET",

        "UID_UINT8_T":         "uint8_t",
        "UID_UINT16_T":        "uint16_t",
        "UID_UINT32_T":        "uint32_t",
        "UID_INT8_T":          "int8_t",
        "UID_INT16_T":         "int16_t",
        "UID_INT32_T":         "int32_t",
        "UID_INT":             "int",
        "UID_BOOL":            "bool",
        "UID_CHAR":            "char",
        "UID_FLOAT":           "float",
        "UID_TIMER":           "TIMER",

        "UID_COUNTER":         "COUNTER",
        "UID_INPUT":           "INPUT",
        "UID_OUTPUT":          "OUTPUT",

        "UID_BITFIELD":        "bitField",
        "UID_MATCH_EXCL":      "match",
        "UID_MATCH_PERMISSIF": "MATCH",

        "UID_UP_COUNT":        "UP_COUNT",
        "UID_DOWN_COUNT":      "DOWN_COUNT",

        # Actions / frontieres timer (les membres IN/PT/Q/ET restent des
        # IDENT_NAME apres le point, jamais des tokens).
        "UID_START":           "START",
        "UID_START_TON":       "START_TON",
        "UID_START_TOF":       "START_TOF",
        "UID_START_TP":        "START_TP",
        "UID_RISING_EDGE":     "RISING_EDGE",
        "UID_FALLING_EDGE":    "FALLING_EDGE",

        # Conversion de type : expression as Type.
        "UID_AS":              "as",

        # Refonte timer 2026-12-09 (spec TL-030) : types IEC et actions.
        # Les anciens tokens TIMER/START/START_TON/START_TOF/START_TP et
        # RESET restent en compatibilite transitoire jusqu'a migration des
        # exemples officiels (lot G) ; le parser D retirera TIMER declarable.
        "UID_TON":             "TON",
        "UID_TOF":             "TOF",
        "UID_TP":              "TP",
        "UID_START_TIMER":     "START_TIMER",
        "UID_RESET_TIMER":     "RESET_TIMER",
    },

    # --------------------------------------------------------
    # LIT_INT — littéral entier (catégorie générique)
    # Exemples : uniquement 0 et 1
    # --------------------------------------------------------
    "LIT_INT": {
        "UID_LIT_INT_ZERO":    "0",
        "UID_LIT_INT_ONE":     "1",
    },

    # --------------------------------------------------------
    # LIT_BOOL — littéral booléen
    # --------------------------------------------------------
    "LIT_BOOL": {
        "UID_TRUE":            "true",
        "UID_FALSE":           "false",
    },

    # --------------------------------------------------------
    # LIT_DECIMAL — D#0, D#1  (exemples 0, 1 uniquement)
    # --------------------------------------------------------
    "LIT_DECIMAL": {
        "UID_LIT_INT_ZERO":    "D#0",
        "UID_LIT_INT_ONE":     "D#1",
    },

    # --------------------------------------------------------
    # LIT_BINARY — B#0, B#1  (exemples 0, 1 uniquement)
    # --------------------------------------------------------
    "LIT_BINARY": {
        "UID_LIT_INT_ZERO":    "B#0",
        "UID_LIT_INT_ONE":     "B#1",
    },

    # --------------------------------------------------------
    # LIT_HEX — H#0, H#1  (exemples 0, 1 uniquement)
    # --------------------------------------------------------
    "LIT_HEX": {
        "UID_LIT_INT_ZERO":    "H#0",
        "UID_LIT_INT_ONE":     "H#1",
    },

    # --------------------------------------------------------
    # LIT_OCTAL — O#0, O#1  (exemples 0, 1 uniquement)
    # --------------------------------------------------------
    "LIT_OCTAL": {
        "UID_LIT_INT_ZERO":    "O#0",
        "UID_LIT_INT_ONE":     "O#1",
    },

    # --------------------------------------------------------
    # LIT_FLOAT / LIT_CHAR / LIT_STRING / LIT_TIMER
    # (aucun UID statique — traités dynamiquement par le lexer)
    # --------------------------------------------------------
    "LIT_FLOAT":  {},
    "LIT_CHAR":   {},
    "LIT_STRING": {},
    "LIT_TIMER":  {},

    # --------------------------------------------------------
    # IDENT_NAME — identifiants (dynamique)
    # --------------------------------------------------------
    "IDENT_NAME": {},

    # --------------------------------------------------------
    # OPERATOR — opérateurs
    # --------------------------------------------------------
    "OPERATOR": {
        "UID_AT":              "@",
        "UID_AT_LINK":         "@link",
        "UID_PLUS_PLUS":       "++",
        "UID_MINUS_MINUS":     "--",
        "UID_TILDE":           "~",
        "UID_BANG":            "!",

        "UID_STAR_STAR":       "**",
        "UID_STAR":            "*",
        "UID_SLASH":           "/",
        "UID_PERCENT":         "%",
        "UID_PLUS":            "+",
        "UID_MINUS":           "-",

        "UID_AMP":             "&",
        "UID_PIPE":            "|",
        "UID_CARET":           "^",
        "UID_LT_LT":           "<<",
        "UID_GT_GT":           ">>",

        "UID_LT":              "<",
        "UID_GT":              ">",
        "UID_EQ_EQ":           "==",
        "UID_BANG_EQ":         "!=",
        "UID_LT_EQ":           "<=",
        "UID_GT_EQ":           ">=",

        "UID_AMP_AMP":         "&&",
        "UID_PIPE_PIPE":       "||",

        "UID_EQ":              "=",
        "UID_PLUS_EQ":         "+=",
        "UID_MINUS_EQ":        "-=",
        "UID_STAR_EQ":         "*=",
        "UID_SLASH_EQ":        "/=",
        "UID_PERCENT_EQ":      "%=",
        "UID_AMP_EQ":          "&=",
        "UID_PIPE_EQ":         "|=",
        "UID_CARET_EQ":        "^=",
        "UID_LT_LT_EQ":        "<<=",
        "UID_GT_GT_EQ":        ">>=",

        "UID_ARROW":           "--->",

        # Fonction d'interruption : "@func" est un seul token, sans espace.
        "UID_AT_FUNC":         "@func",
    },

    # --------------------------------------------------------
    # DELIMITER — délimiteurs
    # --------------------------------------------------------
    "DELIMITER": {
        "UID_LPAREN":          "(",
        "UID_LBRACE":          "{",
        "UID_LBRACKET":        "[",
        "UID_RPAREN":          ")",
        "UID_RBRACE":          "}",
        "UID_RBRACKET":        "]",
        "UID_COMMA":           ",",
        "UID_SEMICOLON":       ";",
        "UID_COLON":           ":",
        "UID_DOT":             ".",
        "UID_RANGE":           "..",
        "UID_NEWLINE":         "\n",
    },

    # --------------------------------------------------------
    # COMMENT_LINE / COMMENT_NETWORK — dynamiques
    # --------------------------------------------------------
    "COMMENT_LINE":    {},
    "COMMENT_NETWORK": {},

    # --------------------------------------------------------
    # COMPIL_TOK — tokens spéciaux du compilateur
    # --------------------------------------------------------
    "COMPIL_TOK": {
        "UID_SHARP_INCLUDE":   "#include",
        "UID_EOF":             "EOF",
    },

    # --------------------------------------------------------
    # META_COMMENTAIRE — méta-commentaires (dynamiques)
    # --------------------------------------------------------
    "META_COMMENTAIRE": {},
}