"""Définition d'un token — phase UID.

Un TokenDef ne porte AUCUN lexeme : le texte source n'est pas stocké dans
le token. Pour l'obtenir, on demande directement à RegValues :

    RegValues.get_value(uid_name)   -> str

Le kind_tok indique déjà de quoi il s'agit (voir src/bm_uid/kind_tok.py).

Champs :
    uid_name  : UID du token
    uid_kind  : catégorie (voir src/bm_uid/kind_tok.py)
    span      : ligne / colonne 
    uid_file  : fichier .bm d'origine , le path est dans RegValue
"""


class Span:
    def __init__(self, line: int, col: int, uid_file: int):
        self.line = line
        self.col = col
        self.uid_file = uid_file


class TokenDef:
    def __init__(self, uid_name, uid_kind, span: Span):
        self.uid_name = uid_name
        self.uid_kind = uid_kind
        self.span = span
