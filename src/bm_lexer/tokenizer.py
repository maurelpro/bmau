"""Tokenizer — produit les TokenDef d'un contenu.

Le tokenizer utilise tokUid_map (indexé par la valeur du kind) et RegValues
pour résoudre les chaînes des tokens statiques. Aucun lexème n'est stocké
dans TokenDef : le texte source se récupère via RegValues.get_value(uid).
"""

from src.bm_uid import kind_tok
from src.bm_uid import uid_tok
from src.bm_uid.tokUid_map import tokUid_map
from src.bm_utils.reg_values import RegValues
from src.bm_lexer.tok_def import Span, TokenDef
from src.bm_lexer import lex_msg


class Tokenizer:
    def __init__(self, lexer):
        self.lexer = lexer
        self.listDiagnostic = []
        self.current_content = ""
        self.current_pos = 0
        self.current_line = 1
        self.current_col = 1
        self.current_n = 0
        self.current_uid_file = 0
        self._static_text_by_kind = {}
        self._build_static_lookups()

    # ----- lookups statiques depuis tokUid_map -----
    def _build_static_lookups(self):
        """Construit texte -> uid pour les kinds statiques via tokUid_map."""
        static_kinds = [
            kind_tok.BM_KEYWORD,
            kind_tok.LIT_BOOL,
            kind_tok.OPERATOR,
            kind_tok.DELIMITER,
            kind_tok.COMPIL_TOK,
        ]
        for kind in static_kinds:
            mapping = {}
            for uid in tokUid_map[kind]:
                text = RegValues.get_value(uid)
                mapping[text] = uid
            self._static_text_by_kind[kind] = mapping

    def _text_for_uid(self, uid: int) -> str:
        return RegValues.get_value(uid)

    # ----- diagnostics -----
    def buildDiagnostic(self, code, **ctx):
        return {
            "code": code,
            "line": self.current_line,
            "col": self.current_col,
            "uid_file": self.current_uid_file,
            **ctx,
        }

    def addDiagnostic(self, code, **ctx):
        diag = self.buildDiagnostic(code, **ctx)
        self.listDiagnostic.append(diag)
        if hasattr(self.lexer, "listDiagnostic"):
            self.lexer.listDiagnostic.append(diag)

    # ----- helpers caractères -----
    @staticmethod
    def is_space(c):
        return c in " \t\r"

    @staticmethod
    def is_digit(c):
        return "0" <= c <= "9"

    @staticmethod
    def is_ident_start(c):
        return c.isalpha() or c == "_"

    @staticmethod
    def is_ident_char(c):
        return c.isalnum() or c == "_"

    # ----- mouvement -----
    def advance(self, size=1):
        for _ in range(size):
            if self.current_pos >= self.current_n:
                return
            ch = self.current_content[self.current_pos]
            self.current_pos += 1
            if ch == "\n":
                self.current_line += 1
                self.current_col = 1
            else:
                self.current_col += 1

    def _make_span(self, line, col):
        return Span(line, col, self.current_uid_file)

    def _make_token(self, uid_kind, uid_name, line, col):
        return TokenDef(uid_name=uid_name, uid_kind=uid_kind, span=self._make_span(line, col))

    def _match_static(self, kind):
        mapping = self._static_text_by_kind.get(kind, {})
        # match le plus long d'abord
        for text, uid in sorted(mapping.items(), key=lambda kv: -len(kv[0])):
            if text and self.current_content.startswith(text, self.current_pos):
                return uid, len(text)
        return None

    # ----- matchers -----
    def match_compil_tok(self):
        found = self._match_static(kind_tok.COMPIL_TOK)
        if found is None:
            return None
        uid, size = found
        line, col = self.current_line, self.current_col
        self.advance(size)
        return self._make_token(kind_tok.COMPIL_TOK, uid, line, col)

    def match_comment_line(self):
        if not self.current_content.startswith("//", self.current_pos):
            return None
        line, col = self.current_line, self.current_col
        start = self.current_pos
        while self.current_pos < self.current_n and self.current_content[self.current_pos] not in "\n\r":
            self.advance(1)
        text = self.current_content[start:self.current_pos]
        uid = RegValues.get_uid(text)
        return self._make_token(kind_tok.COMMENT_LINE, uid, line, col)

    def match_metaComment(self):
        if not self.current_content.startswith("/**", self.current_pos):
            return None
        line, col = self.current_line, self.current_col
        start = self.current_pos
        self.advance(3)
        closed = False
        while self.current_pos < self.current_n:
            if self.current_content.startswith("*/", self.current_pos):
                self.advance(2)
                closed = True
                break
            self.advance(1)
        if not closed:
            self.addDiagnostic(lex_msg.TOK_MSG_UNTERMINATED)
            return None
        text = self.current_content[start:self.current_pos]
        uid = RegValues.get_uid(text)
        return self._make_token(kind_tok.META_COMMENTAIRE, uid, line, col)

    def match_comment_network(self):
        if not self.current_content.startswith("/*", self.current_pos):
            return None
        line, col = self.current_line, self.current_col
        start = self.current_pos
        self.advance(2)
        closed = False
        while self.current_pos < self.current_n:
            if self.current_content.startswith("*/", self.current_pos):
                self.advance(2)
                closed = True
                break
            self.advance(1)
        if not closed:
            self.addDiagnostic(lex_msg.TOK_MSG_UNTERMINATED)
            return None
        text = self.current_content[start:self.current_pos]
        uid = RegValues.get_uid(text)
        return self._make_token(kind_tok.COMMENT_NETWORK, uid, line, col)

    def match_lit_string(self):
        if self.current_content[self.current_pos] != '"':
            return None
        line, col = self.current_line, self.current_col
        start = self.current_pos
        self.advance(1)
        while self.current_pos < self.current_n:
            c = self.current_content[self.current_pos]
            if c == "\\" and self.current_pos + 1 < self.current_n:
                self.advance(2)
            elif c == '"':
                self.advance(1)
                text = self.current_content[start:self.current_pos]
                uid = RegValues.get_uid(text)
                return self._make_token(kind_tok.LIT_STRING, uid, line, col)
            elif c in "\n\r":
                self.addDiagnostic(lex_msg.TOK_MSG_UNTERMINATED)
                return None
            else:
                self.advance(1)
        self.addDiagnostic(lex_msg.TOK_MSG_UNTERMINATED)
        return None

    def match_lit_char(self):
        if self.current_content[self.current_pos] != "'":
            return None
        line, col = self.current_line, self.current_col
        start = self.current_pos
        self.advance(1)  # opening '
        if self.current_pos < self.current_n and self.current_content[self.current_pos] == "\\":
            self.advance(2)
        elif self.current_pos < self.current_n:
            self.advance(1)
        if self.current_pos >= self.current_n or self.current_content[self.current_pos] != "'":
            self.addDiagnostic(lex_msg.TOK_MSG_UNTERMINATED)
            return None
        self.advance(1)
        text = self.current_content[start:self.current_pos]
        uid = RegValues.get_uid(text)
        return self._make_token(kind_tok.LIT_CHAR, uid, line, col)

    # ----- littéral temporel T# -----
    # Ordre grammatical imposé : h puis m puis s puis ms, chaque unité au
    # plus une fois (rang strictement décroissant). La sélection du préfixe
    # le plus long garantit que "ms" n'est pas lu comme "m" + "s".
    _TEMPO_UNITS = (("h", 3), ("m", 2), ("s", 1), ("ms", 0))

    def _tempo_candidate_end(self, start):
        """Fin du candidat littéral (préfixe + alnum/_ ) pour une invalide."""
        end = start + 2
        while end < self.current_n:
            c = self.current_content[end]
            if c.isalnum() or c == "_":
                end += 1
            else:
                break
        return end

    def _parse_lit_tempo(self, start):
        """Retourne (fin, valide) du littéral temporel commençant à start."""
        content = self.current_content
        n = self.current_n
        idx = start + 2  # T#
        last_rank = 4    # avant tout composant
        while True:
            if idx >= n or not self.is_digit(content[idx]):
                return self._tempo_candidate_end(start), False
            while idx < n and (self.is_digit(content[idx]) or content[idx] == "_"):
                idx += 1
            if content[idx - 1] == "_":
                return self._tempo_candidate_end(start), False
            unit = None
            rank = None
            for candidate, candidate_rank in self._TEMPO_UNITS:
                if content.startswith(candidate, idx):
                    # Préfixe le plus long : "ms" prime sur "m" + "s".
                    if unit is None or len(candidate) > len(unit):
                        unit, rank = candidate, candidate_rank
            if unit is None:
                return self._tempo_candidate_end(start), False
            idx += len(unit)
            if rank >= last_rank:
                return self._tempo_candidate_end(start), False
            last_rank = rank
            if idx >= n:
                return idx, True
            c = content[idx]
            if c == "_":
                idx += 1
                if idx >= n or not self.is_digit(content[idx]):
                    return self._tempo_candidate_end(start), False
                continue
            if self.is_digit(c):
                continue
            return idx, True

    def match_lit_tempo(self):
        content = self.current_content
        pos = self.current_pos
        if not content.startswith("T#", pos):
            return None
        line, col = self.current_line, self.current_col
        end, valid = self._parse_lit_tempo(pos)
        if not valid:
            # Pas de token partiel : on consomme tout le candidat et on
            # signale une seule fois le littéral invalide.
            self.addDiagnostic(lex_msg.TOK_MSG_INVALID_NUMBER)
            self.advance(end - pos)
            return None
        raw = content[pos:end]
        uid = RegValues.get_uid(raw)
        self.advance(end - pos)
        return self._make_token(kind_tok.LIT_TIMER, uid, line, col)

    def match_lit_bool(self):
        found = self._match_static(kind_tok.LIT_BOOL)
        if found is None:
            return None
        uid, size = found
        line, col = self.current_line, self.current_col
        self.advance(size)
        return self._make_token(kind_tok.LIT_BOOL, uid, line, col)

    def match_lit_prefixed(self, prefixes, kind):
        if self.current_pos + 2 > self.current_n:
            return None
        prefix = self.current_content[self.current_pos : self.current_pos + 2].lower()
        if prefix not in prefixes:
            return None
        line, col = self.current_line, self.current_col
        start = self.current_pos
        self.advance(2)
        digit_start = self.current_pos
        while self.current_pos < self.current_n:
            c = self.current_content[self.current_pos]
            if c.isalnum() or c == "_":
                self.advance(1)
            else:
                break
        if self.current_pos == digit_start:
            self.addDiagnostic(lex_msg.TOK_MSG_INVALID_NUMBER)
            return None
        raw = self.current_content[start:self.current_pos]
        digits = self.current_content[digit_start:self.current_pos].replace("_", "")
        if digits == "0":
            uid = uid_tok.UID_LIT_INT_ZERO
        elif digits == "1":
            uid = uid_tok.UID_LIT_INT_ONE
        else:
            uid = RegValues.get_uid(raw)
        return self._make_token(kind, uid, line, col)

    def match_lit_decimal(self):
        return self.match_lit_prefixed(("d#",), kind_tok.LIT_DECIMAL)

    def match_lit_binary(self):
        return self.match_lit_prefixed(("b#",), kind_tok.LIT_BINARY)

    def match_lit_hex(self):
        return self.match_lit_prefixed(("h#",), kind_tok.LIT_HEX)

    def match_lit_octal(self):
        return self.match_lit_prefixed(("o#",), kind_tok.LIT_OCTAL)

    def match_number(self):
        c = self.current_content[self.current_pos]
        if not self.is_digit(c):
            return None
        line, col = self.current_line, self.current_col
        start = self.current_pos
        while self.current_pos < self.current_n and self.is_digit(self.current_content[self.current_pos]):
            self.advance(1)
        if (
            self.current_pos < self.current_n
            and self.current_content[self.current_pos] == "."
            and self.current_pos + 1 < self.current_n
            and self.is_digit(self.current_content[self.current_pos + 1])
        ):
            self.advance(1)  # '.'
            while self.current_pos < self.current_n and self.is_digit(self.current_content[self.current_pos]):
                self.advance(1)
            text = self.current_content[start:self.current_pos]
            uid = RegValues.get_uid(text)
            return self._make_token(kind_tok.LIT_FLOAT, uid, line, col)
        text = self.current_content[start:self.current_pos]
        if text == "0":
            uid = uid_tok.UID_LIT_INT_ZERO
        elif text == "1":
            uid = uid_tok.UID_LIT_INT_ONE
        else:
            uid = RegValues.get_uid(text)
        return self._make_token(kind_tok.LIT_INT, uid, line, col)

    def match_ident(self):
        c = self.current_content[self.current_pos]
        if not self.is_ident_start(c):
            return None
        line, col = self.current_line, self.current_col
        start = self.current_pos
        self.advance(1)
        while self.current_pos < self.current_n and self.is_ident_char(self.current_content[self.current_pos]):
            self.advance(1)
        text = self.current_content[start:self.current_pos]
        keyword_uid = self._static_text_by_kind.get(kind_tok.BM_KEYWORD, {}).get(text)
        if keyword_uid is not None:
            return self._make_token(kind_tok.BM_KEYWORD, keyword_uid, line, col)
        uid = RegValues.get_uid(text)
        return self._make_token(kind_tok.IDENT_NAME, uid, line, col)

    def match_operator(self):
        found = self._match_static(kind_tok.OPERATOR)
        if found is None:
            return None
        uid, size = found
        # "@func" n'est valide que suivi d'un non-identifiant : sinon on
        # retombe sur l'operateur "@" (ex. "@funcx" -> "@" + "funcx").
        if uid == uid_tok.UID_AT_FUNC:
            end = self.current_pos + size
            if end < self.current_n and self.is_ident_char(self.current_content[end]):
                uid, size = uid_tok.UID_AT, 1
        line, col = self.current_line, self.current_col
        self.advance(size)
        return self._make_token(kind_tok.OPERATOR, uid, line, col)

    def match_delimiter(self):
        found = self._match_static(kind_tok.DELIMITER)
        if found is None:
            return None
        uid, size = found
        line, col = self.current_line, self.current_col
        self.advance(size)
        return self._make_token(kind_tok.DELIMITER, uid, line, col)

    # ----- tokenization -----
    def tokenize(self, content, uid_file=0) -> list[TokenDef]:
        self.current_content = content
        self.current_pos = 0
        self.current_line = 1
        self.current_col = 1
        self.current_n = len(content)
        self.current_uid_file = uid_file

        tokens = []
        while self.current_pos < self.current_n:
            c = self.current_content[self.current_pos]
            if self.is_space(c):
                self.advance(1)
                continue

            matched = None
            consumed_invalid = False
            for matcher in (
                self.match_compil_tok,
                self.match_comment_line,
                self.match_metaComment,
                self.match_comment_network,
                self.match_lit_string,
                self.match_lit_char,
                self.match_lit_tempo,
                self.match_lit_bool,
                self.match_lit_decimal,
                self.match_lit_binary,
                self.match_lit_hex,
                self.match_lit_octal,
                self.match_number,
                self.match_ident,
                self.match_operator,
                self.match_delimiter,
            ):
                before = self.current_pos
                matched = matcher()
                if matched is not None:
                    break
                # Forme invalide consommée avec diagnostic (littéral
                # temporel, chaîne/commentaire non terminé) : on s'arrête,
                # sinon les matchers suivants liraient hors du contenu.
                if self.current_pos != before:
                    consumed_invalid = True
                    break
            if matched is not None:
                tokens.append(matched)
                continue
            if consumed_invalid:
                continue

            self.addDiagnostic(lex_msg.TOK_MSG_UNKNOWN_CHAR, char=c)
            self.advance(1)

        tokens.append(
            self._make_token(kind_tok.COMPIL_TOK, uid_tok.UID_EOF, self.current_line, self.current_col)
        )
        return tokens
