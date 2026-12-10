"""Lexer — point d'entrée de la phase lexicale."""

from src.bm_lexer.tokenStream import TokenStream
from src.bm_lexer.tokenizer import Tokenizer
from src.bm_lexer import lex_msg
from src.bm_utils.fileManag import read_text
from src.bm_utils.reg_values import RegValues


class Lexer:
    def __init__(self):
        self.tokenStream = TokenStream()
        self.tokenizer = Tokenizer(self)
        self.listDiagnostic = []
        self.list_UidFileSeen = []  # list[int]
        self._include_stack = []  # list[int], pile pour détecter les boucles

    def start(self, path: str):
        self.include(path)

    def include(self, path: str):
        uid_file = RegValues.get_uid(path)
        if uid_file in self._include_stack:
            loop_with = RegValues.get_value(uid_file)
            stack_paths = [RegValues.get_value(uid) for uid in self._include_stack]
            self.listDiagnostic.append(
                {
                    "code": lex_msg.TOK_MSG_INCLUDE_LOOP,
                    "path": path,
                    "loop_with": loop_with,
                    "stack": stack_paths,
                }
            )
            return
        if uid_file in self.list_UidFileSeen:
            return

        self.list_UidFileSeen.append(uid_file)
        self._include_stack.append(uid_file)
        try:
            content = read_text(path)
        except OSError as exc:
            self.listDiagnostic.append(
                {
                    "code": lex_msg.TOK_MSG_READ_ERROR,
                    "uid_file": uid_file,
                    "path": path,
                    "error": str(exc),
                }
            )
            self._include_stack.pop()
            return

        list_token_def = self.tokenizer.tokenize(content, uid_file)
        self.tokenStream.push(list_token_def)
        self._include_stack.pop()

    def getDiagnostic(self):
        return self.listDiagnostic
