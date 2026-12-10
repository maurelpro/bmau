"""Parser — chef d'orchestre de tout le parsing.

`Parser` pilote le lexer, le parsing (`ParseTreeFunc`), la construction de l'arbre
(`BuilderTree`), l'analyse (`ParserAnalyserTree`) et la purification post-parse
(`ParserResolver`). `build_TreeProject()` renvoie l'`ItemTree` racine attendu
par `src/bm_text/` ; `parse_project()` renvoie le `TreeProject` final résolu.
"""

from __future__ import annotations

from scripts.init_compiler import init_registry

from src.bm_AST.ast_treeBuilder import BuilderTree, BuilderTreeError
from src.bm_lexer.lexer import Lexer
from src.bm_logger import key_const as K
from src.bm_logger.diagnostic import DiagnosticBoard
from src.bm_logger.key_const import LEXER, PARSER
from src.bm_logger.logger import Logger
from src.bm_parser.parseTree_func import ParseTreeFunc
from src.bm_parser.parse_msg import (
    PARSER_MSG_EXPECTED_INCLUDE_PATH,
    PARSER_MSG_EXPECTED_TOKEN,
    PARSER_MSG_TREE_INVALID,
    PARSER_MSG_UNEXPECTED_TOKEN,
)
from src.bm_parser.parserAnalyserTree import ParserAnalyserTree
from src.bm_parser.parser_map import ParserMap
from src.bm_uid import kind_tok as KT
from src.bm_uid import uid_tok as UT
from src.bm_utils.fileManag import join_path, parent_path, resolve_path
from src.bm_utils.reg_values import RegValues, UID_NOT_EXIST


class Parser:

    def __init__(self, master=None):
        self.master = master  # from core
        init_registry()
        self.lexer = Lexer()
        self.Parse_tree_func = ParseTreeFunc(self)
        # Ancien nom conservé pour les appelants existants.
        self.Parse_func = self.Parse_tree_func
        self.analyser = ParserAnalyserTree(self)
        self.parserResolver = self.analyser.Resolver
        self.logger = Logger(PARSER)
        self.lexer_logger = Logger(LEXER)
        self.listDiagnostic = []
        self.builderTree = BuilderTree()
        self.pathFolderMain = ""
        self.init_register()

    def init_register(self):
        self.register = {
            UT.UID_LET: self.parse_let_global,
            UT.UID_FUNC: self.parse_func_node,
            UT.UID_AT_FUNC: self.parse_func_node,
            UT.UID_ALIAS: self.parse_alias_node,
            UT.UID_SHARP_INCLUDE: self.include_handler,
        }

    # ----- navigation de tokens -----
    def peekToken(self):
        return self.lexer.tokenStream.peek_token(0)

    def consumeToken(self):
        return self.lexer.tokenStream.next_token()

    def expectToken(self, expected, msg=""):
        token = self.peekToken()
        if token is None or token.uid_name != expected:
            self.build_diagnotic(
                PARSER_MSG_EXPECTED_TOKEN, token, expected=expected, message=msg
            )
            return None
        return self.consumeToken()

    # ----- diagnostics -----
    def log_diagnostic(self, logger, code, diag):
        """Mémorise le diagnostic pour le rendu final (aucun affichage immédiat)."""
        level = K.ERROR if code in (
            PARSER_MSG_UNEXPECTED_TOKEN,
            PARSER_MSG_EXPECTED_INCLUDE_PATH,
            PARSER_MSG_TREE_INVALID,
        ) else K.WARNING
        DiagnosticBoard.add(logger, level, code, diag)

    def build_diagnotic(self, code, token=None, **ctx):
        diag = {"code": code, **ctx}
        if token is not None:
            diag.update({
                "uid_name": token.uid_name,
                "uid_kind": token.uid_kind,
                "line": token.span.line,
                "col": token.span.col,
            })
        self.listDiagnostic.append(diag)
        self.log_diagnostic(self.logger, code, diag)
        return diag

    def log_lexer_diagnostics(self):
        for diag in self.lexer.getDiagnostic():
            self.log_diagnostic(self.lexer_logger, diag.get("code", "LEX_MSG"), diag)

    def _diagnostic_key(self, diag):
        keys = ("code", "line", "col", "uid_name", "name_uid", "expected", "field")
        return tuple((key, repr(diag.get(key))) for key in keys)

    def _merge_diagnostics(self, groups):
        merged = []
        seen = set()
        for group in groups:
            for diag in group:
                key = self._diagnostic_key(diag)
                if key in seen:
                    continue
                seen.add(key)
                merged.append(diag)
        return merged

    def get_allDiagnostic(self):
        """Agrège Parser, analyser, constats `ParseTreeFunc` et lexer, sans doublons."""
        return self._merge_diagnostics((
            self.listDiagnostic,
            self.analyser.get_allDiagnostic(),
            self.Parse_tree_func.get_allIssue(),
            self.lexer.getDiagnostic(),
        ))

    # ----- handlers du registre -----
    def parse_let_global(self):
        node = self.Parse_tree_func.parse_let_var_declaration(is_global=True)
        if node is not None:
            self.builderTree.addNode(node)

    def parse_alias_node(self):
        node = self.Parse_tree_func.parse_alias()
        if node is not None:
            self.builderTree.addNode(node)

    def parse_func_node(self):
        node = self.Parse_tree_func.parse_function()
        if node is not None:
            self.builderTree.openBranch(node)
            for child in node.list_node:
                self.builderTree.addNode(child)
            self.builderTree.quitBranch()

    def include_handler(self):
        self.consumeToken()  # #include
        token = self.consumeToken()
        if token is None or not ParserMap.is_string_literal(token):
            self.build_diagnotic(PARSER_MSG_EXPECTED_INCLUDE_PATH, token)
            return

        clean_path = RegValues.get_value(token.uid_name).strip('"\'')
        is_relative = "/" in clean_path or "\\" in clean_path
        getter = getattr(self.master, "getFull_linkLibPath", None)

        if is_relative:
            full_path = join_path(self.pathFolderMain, clean_path.replace("\\", "/"))
        elif getter is not None:
            full_path = getter(clean_path)
        else:
            # Un nom simple est relatif au dossier du .bm principal.
            full_path = join_path(self.pathFolderMain, clean_path)

        self.lexer.include(full_path)

    # ----- projet -----
    def build_TreeProject(self, mainPathProject):
        """Construit, analyse et purifie l'arbre ; retourne l'`ItemTree` racine."""
        self.pathFolderMain = parent_path(resolve_path(mainPathProject))
        self.lexer.start(mainPathProject)
        self.log_lexer_diagnostics()

        while True:
            token = self.peekToken()
            if token is None or token.uid_name in (UID_NOT_EXIST, UT.UID_EOF):
                break
            if (
                ParserMap.is_comment(token)
                or ParserMap.is_meta_comment(token)
                or token.uid_kind == KT.META_COMMENTAIRE
                or token.uid_name == UT.UID_NEWLINE
            ):
                self.consumeToken()
                continue
            handler = self.register.get(token.uid_name)
            if handler is not None:
                handler()
                continue
            self.build_diagnotic(PARSER_MSG_UNEXPECTED_TOKEN, token)
            break

        try:
            root = self.builderTree.finish()
        except BuilderTreeError as exc:
            self.build_diagnotic(PARSER_MSG_TREE_INVALID, message=str(exc))
            root = self.builderTree.getTree()

        self.analyser.analyse(root)
        return root

    # ----- post-parse -----
    def parse_project(self, mainPathProject, render_path: str | None = None):
        """Point d'entrée complet : arbre, analyse, puis projet final résolu."""
        tree_project = self.build_TreeProject(mainPathProject)
        project_node = self.parserResolver.getFinalProjectNode(tree_project)
        if render_path is not None:
            self.parserResolver.getRender(render_path)
        return project_node

    def get_treeProject(self):
        """Vue read-only utilisée par l'analyseur (aucune mutation de structure)."""
        return self.analyser.project

    def getRender(self, path_File: str | None = None) -> str:
        return self.parserResolver.getRender(path_File)
