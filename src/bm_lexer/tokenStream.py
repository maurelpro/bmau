"""Flux de tokens produit par le lexer."""

from src.bm_uid import kind_tok, uid_tok
from src.bm_lexer.tok_def import TokenDef


class TokenStream:
    BLOCKED_KINDS = {
        kind_tok.COMMENT_LINE,
        kind_tok.COMMENT_NETWORK,
    }

    def __init__(self):
        self.listTokenBucket = []  # [ [TokenDef], [TokenDef], ... ]

    def _is_blocked(self, token: TokenDef) -> bool:
        return token.uid_kind in self.BLOCKED_KINDS or self._is_eof_token(token)

    def _is_eof_token(self, token: TokenDef) -> bool:
        return (
            token.uid_kind == kind_tok.COMPIL_TOK
            and token.uid_name == uid_tok.UID_EOF
        )

    def _strip_trailing_eof(self, bucket: list[TokenDef]):
        while bucket and self._is_eof_token(bucket[-1]):
            bucket.pop()

    def push(self, list_token_def: list[TokenDef]):
        bucket = list(list_token_def)
        self._strip_trailing_eof(bucket)

        if not self.listTokenBucket:
            self.listTokenBucket.append(bucket)
            self.listTokenBucket.append([self._make_eof_token(bucket)])
            return

        # Inclure avant les tokens restants du fichier courant:
        # bucket 0 contient le reste du fichier courant (partiellement consommé).
        current = self.listTokenBucket[0]
        self._strip_trailing_eof(current)
        self._strip_trailing_eof(bucket)
        self.listTokenBucket[0] = bucket
        self.listTokenBucket.insert(1, current)
        self._ensure_final_eof()

    def _make_eof_token(self, bucket: list[TokenDef]) -> TokenDef:
        if bucket:
            last = bucket[-1]
            return TokenDef(uid_tok.UID_EOF, kind_tok.COMPIL_TOK, last.span)
        return TokenDef(uid_tok.UID_EOF, kind_tok.COMPIL_TOK, None)

    def _ensure_final_eof(self):
        # Supprime les buckets vides
        self.listTokenBucket = [b for b in self.listTokenBucket if b]
        if not self.listTokenBucket:
            self.listTokenBucket = [[TokenDef(uid_tok.UID_EOF, kind_tok.COMPIL_TOK, None)]]
            return
        for b in self.listTokenBucket:
            self._strip_trailing_eof(b)
        self.listTokenBucket = [b for b in self.listTokenBucket if b]
        if not self.listTokenBucket:
            self.listTokenBucket = [[TokenDef(uid_tok.UID_EOF, kind_tok.COMPIL_TOK, None)]]
            return
        last_bucket = self.listTokenBucket[-1]
        eof = self._make_eof_token(last_bucket)
        self.listTokenBucket.append([eof])

    def flatten(self) -> list[TokenDef]:
        flat = []
        for bucket in self.listTokenBucket:
            for tok in bucket:
                if not self._is_blocked(tok):
                    flat.append(tok)
        return flat

    def peek_token(self, index: int = 0) -> TokenDef | None:
        if index < 0:
            return None
        seen = 0
        for bucket in self.listTokenBucket:
            for tok in bucket:
                if self._is_blocked(tok):
                    continue
                if seen == index:
                    return tok
                seen += 1
        return None

    def next_token(self) -> TokenDef | None:
        for bucket in self.listTokenBucket:
            while bucket:
                tok = bucket.pop(0)
                if not self._is_blocked(tok):
                    return tok
        return None

    def is_eof(self) -> bool:
        return self.peek_token(0) is None
