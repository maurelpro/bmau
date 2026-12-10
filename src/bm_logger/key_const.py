"""Constantes du logger : clés, niveaux, identité. Aucun texte métier.

Les traductions (fr, en, de, …) seront ajoutées ailleurs : le logger ne
stocke que des clés et reçoit toujours son message déjà formé.
"""

MAIN = "MAIN"
BMAU = "BMAU"
CORE = "CORE"
PARSER = "PARSER"
PARSER_FUNC = "PARSER_FUNC"
PARSER_ANALYSER = "PARSER_ANALYSER"
LEXER = "LEXER"
TOKENIZER = "TOKENIZER"
PROJECT_BUILDER = "PROJECT_BUILDER"
TRANSFORMER = "TRANSFORMER"
TRANS_BACKEND = "TRANS_BACKEND"

NOTICE = "NOTICE"
INFO = "INFO"
WARNING = "WARNING"
ERROR = "ERROR"
LEVELS = (NOTICE, INFO, WARNING, ERROR)

DEV_MODE = False
NO_CODE = "NO_CODE"
