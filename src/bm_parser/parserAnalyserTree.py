"""parserAnalyserTree — analyse de l'arbre et diagnostics du parser.

Le module possède sa propre liste de diagnostics, ses fonctions liées à chaque
code, et un accès direct à `parser`. Il ne parse pas : il vérifie la cohérence
des `ItemTree` / nœuds avec `ParserMap`, transforme les constats bruts de
`ParseTreeFunc` en diagnostics et demande à `ParserResolver` de clarifier les alias
et les types d'expression.
"""

from __future__ import annotations

from src.bm_AST.node import LetVarNode
from src.bm_AST.treeProject import TreeProject
from src.bm_uid import kind_node as KN
from src.bm_logger import key_const as K
from src.bm_logger.diagnostic import DiagnosticBoard
from src.bm_logger.key_const import PARSER_ANALYSER
from src.bm_logger.logger import Logger
from src.bm_parser.parse_msg import (
    PARSER_MSG_ALIAS_CYCLE,
    PARSER_MSG_ALIAS_DUPLICATE,
    PARSER_MSG_ALIAS_UNDEFINED,
    PARSER_MSG_EDGE_NOT_AT_CONDITION_ROOT,
    PARSER_MSG_EXPRESSION_TYPE_MISMATCH,
    PARSER_MSG_EXPECTED_ADDRESS,
    PARSER_MSG_EXPRESSION_TYPE_UNKNOWN,
    PARSER_MSG_GLOBAL_INIT,
    PARSER_MSG_INVALID_UID,
    PARSER_MSG_LOCAL_TYPE_FORBIDDEN,
    PARSER_MSG_TIMER_ACTION_TARGET_INVALID,
    PARSER_MSG_TIMER_MEMBER_READONLY,
    PARSER_MSG_TIMER_MEMBER_UNKNOWN,
    PARSER_MSG_TIMER_PRESET_LITERAL_EXPECTED,
    PARSER_MSG_TREE_INVALID,
    PARSER_MSG_AS_INVALID_TARGET,
    PARSER_MSG_AS_INCOMPATIBLE,
    PARSER_MSG_COUNTER_INT_WARNING,
    PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED,
    PARSER_MSG_SPECIAL_FUNC_SIGNATURE,
    PARSER_MSG_RESERVED_FUNC_NAME,
    PARSER_MSG_DUPLICATE_FUNC_NAME,
    PARSER_MSG_TIMER_ACTION_OUTSIDE_EVENT,
    PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT,
)
from src.bm_parser.parser_map import ParserMap
from src.bm_parser.parser_resolver import ParserResolver
from src.bm_utils.reg_values import UID_NOT_EXIST


class ParserAnalyserTree:
    """Analyse post-construction ; diagnostics propres et accès à `parser`."""

    ERROR_CODES = frozenset((
        PARSER_MSG_EXPECTED_ADDRESS,
        PARSER_MSG_GLOBAL_INIT,
        PARSER_MSG_INVALID_UID,
        PARSER_MSG_LOCAL_TYPE_FORBIDDEN,
        PARSER_MSG_TREE_INVALID,
        PARSER_MSG_ALIAS_UNDEFINED,
        PARSER_MSG_ALIAS_CYCLE,
        PARSER_MSG_ALIAS_DUPLICATE,
        PARSER_MSG_EXPRESSION_TYPE_MISMATCH,
        PARSER_MSG_TIMER_ACTION_TARGET_INVALID,
        PARSER_MSG_EDGE_NOT_AT_CONDITION_ROOT,
        PARSER_MSG_TIMER_MEMBER_UNKNOWN,
        PARSER_MSG_TIMER_MEMBER_READONLY,
        PARSER_MSG_TIMER_PRESET_LITERAL_EXPECTED,
        PARSER_MSG_AS_INVALID_TARGET,
        PARSER_MSG_AS_INCOMPATIBLE,
        PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED,
        PARSER_MSG_SPECIAL_FUNC_SIGNATURE,
        PARSER_MSG_RESERVED_FUNC_NAME,
        PARSER_MSG_DUPLICATE_FUNC_NAME,
        PARSER_MSG_TIMER_ACTION_OUTSIDE_EVENT,
        PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT,
    ))

    def __init__(self, parser) -> None:
        self.parser = parser
        self.logger = Logger(PARSER_ANALYSER)
        self.listDiagnostic: list[dict] = []
        self.Resolver = ParserResolver(self, parser)
        self.project: TreeProject | None = None

    # ----- diagnostics -----

    def node_ctx(self, node) -> dict:
        ctx: dict = {}
        span = getattr(node, "spanStart", None)
        if span is not None:
            ctx.update({"line": span.line, "col": span.col, "uid_file": span.uid_file})
        return ctx

    def problem_ctx(self, problem: dict) -> dict:
        return {key: value for key, value in problem.items() if key != "code"}

    def build_diagnotic(self, code, token=None, node=None, **ctx):
        diag = {"code": code, **ctx}
        if token is not None:
            diag.update({
                "uid_name": token.uid_name,
                "uid_kind": token.uid_kind,
                "line": token.span.line,
                "col": token.span.col,
            })
        elif node is not None:
            diag.update(self.node_ctx(node))
        self.listDiagnostic.append(diag)
        self.log_diagnostic(code, diag)
        return diag

    def log_diagnostic(self, code, diag):
        """Mémorise le diagnostic pour le rendu final (aucun affichage immédiat)."""
        level = K.ERROR if code in self.ERROR_CODES else K.WARNING
        # Certains diagnostics sont des avertissements explicites.
        if diag.get("warning") is True:
            level = K.WARNING
        DiagnosticBoard.add(self.logger, level, code, diag)

    def get_allDiagnostic(self):
        return list(self.listDiagnostic)

    # ----- fonctions liées aux diagnostics -----

    def diag_expected_address(self, node=None, **ctx):
        return self.build_diagnotic(PARSER_MSG_EXPECTED_ADDRESS, node=node, **ctx)

    def diag_global_init(self, ctx):
        return self.build_diagnotic(PARSER_MSG_GLOBAL_INIT, **ctx)

    def diag_local_type_forbidden(self, ctx):
        return self.build_diagnotic(PARSER_MSG_LOCAL_TYPE_FORBIDDEN, **ctx)

    def diag_invalid_uid(self, ctx):
        return self.build_diagnotic(PARSER_MSG_INVALID_UID, **ctx)

    def diag_tree_invalid(self, ctx):
        return self.build_diagnotic(PARSER_MSG_TREE_INVALID, **ctx)

    def diag_alias_undefined(self, ctx):
        return self.build_diagnotic(PARSER_MSG_ALIAS_UNDEFINED, **ctx)

    def diag_alias_cycle(self, ctx):
        return self.build_diagnotic(PARSER_MSG_ALIAS_CYCLE, **ctx)

    def diag_alias_duplicate(self, ctx):
        return self.build_diagnotic(PARSER_MSG_ALIAS_DUPLICATE, **ctx)

    def diag_expression_type_unknown(self, ctx):
        return self.build_diagnotic(PARSER_MSG_EXPRESSION_TYPE_UNKNOWN, **ctx)

    def diag_expression_type_mismatch(self, ctx):
        return self.build_diagnotic(PARSER_MSG_EXPRESSION_TYPE_MISMATCH, **ctx)

    def diag_as_invalid_target(self, ctx):
        return self.build_diagnotic(PARSER_MSG_AS_INVALID_TARGET, **ctx)

    def diag_as_incompatible(self, ctx):
        return self.build_diagnotic(PARSER_MSG_AS_INCOMPATIBLE, **ctx)

    def diag_counter_int_warning(self, ctx):
        return self.build_diagnotic(PARSER_MSG_COUNTER_INT_WARNING, **ctx)

    def diag_timer_int_orienter_required(self, ctx):
        return self.build_diagnotic(PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED, **ctx)

    def diag_special_func_signature(self, ctx):
        return self.build_diagnotic(PARSER_MSG_SPECIAL_FUNC_SIGNATURE, **ctx)

    def diag_reserved_func_name(self, ctx):
        return self.build_diagnotic(PARSER_MSG_RESERVED_FUNC_NAME, **ctx)

    def diag_duplicate_func_name(self, ctx):
        return self.build_diagnotic(PARSER_MSG_DUPLICATE_FUNC_NAME, **ctx)

    def diag_timer_action_outside_event(self, ctx):
        return self.build_diagnotic(PARSER_MSG_TIMER_ACTION_OUTSIDE_EVENT, **ctx)

    def diag_counter_action_outside_event(self, ctx):
        return self.build_diagnotic(PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT, **ctx)

    def diagnostic_functions(self):
        """Table code → fonction : chaque diagnostic a sa fonction dédiée."""
        return {
            PARSER_MSG_EXPECTED_ADDRESS: self.diag_expected_address,
            PARSER_MSG_GLOBAL_INIT: self.diag_global_init,
            PARSER_MSG_LOCAL_TYPE_FORBIDDEN: self.diag_local_type_forbidden,
            PARSER_MSG_INVALID_UID: self.diag_invalid_uid,
            PARSER_MSG_TREE_INVALID: self.diag_tree_invalid,
            PARSER_MSG_ALIAS_UNDEFINED: self.diag_alias_undefined,
            PARSER_MSG_ALIAS_CYCLE: self.diag_alias_cycle,
            PARSER_MSG_ALIAS_DUPLICATE: self.diag_alias_duplicate,
            PARSER_MSG_EXPRESSION_TYPE_UNKNOWN: self.diag_expression_type_unknown,
            PARSER_MSG_EXPRESSION_TYPE_MISMATCH: self.diag_expression_type_mismatch,
            PARSER_MSG_AS_INVALID_TARGET: self.diag_as_invalid_target,
            PARSER_MSG_AS_INCOMPATIBLE: self.diag_as_incompatible,
            PARSER_MSG_COUNTER_INT_WARNING: self.diag_counter_int_warning,
            PARSER_MSG_TIMER_INT_ORIENTER_REQUIRED: self.diag_timer_int_orienter_required,
            PARSER_MSG_SPECIAL_FUNC_SIGNATURE: self.diag_special_func_signature,
            PARSER_MSG_RESERVED_FUNC_NAME: self.diag_reserved_func_name,
            PARSER_MSG_DUPLICATE_FUNC_NAME: self.diag_duplicate_func_name,
            PARSER_MSG_TIMER_ACTION_OUTSIDE_EVENT: self.diag_timer_action_outside_event,
            PARSER_MSG_COUNTER_ACTION_OUTSIDE_EVENT: self.diag_counter_action_outside_event,
        }

    def emit_problem(self, problem: dict):
        ctx = self.problem_ctx(problem)
        handler = self.diagnostic_functions().get(problem.get("code"))
        if handler is not None:
            return handler(ctx)
        return self.build_diagnotic(problem.get("code", "PARSER_MSG_UNKNOWN"), **ctx)

    # ----- analyse -----

    def analyse(self, tree_or_project=None):
        """Analyse complète : cohérence, règles, resolver, constats bruts."""
        self.listDiagnostic = []

        if isinstance(tree_or_project, TreeProject):
            project = tree_or_project
        elif tree_or_project is not None:
            project = TreeProject(tree_or_project)
        elif self.parser is not None:
            project = TreeProject(self.parser.builderTree.root())
        else:
            return self.get_allDiagnostic()

        self.project = project
        self.check_parse_issues()
        self.check_tree(project)
        self.check_global_init(project)
        self.check_local_declarations(project)
        self.check_resolutions(project)
        self.check_edge_condition_root(project)
        self.check_special_functions(project)
        # Après le resolver : `uid_address` est l'adresse résolue attendue par
        # le miroir core, pas encore l'UID du nom d'alias.
        self.check_adresses(project)
        return self.get_allDiagnostic()

    def check_adresses(self, project: TreeProject):
        """Délègue au core la validation de la forme des adresses des `let`."""
        parser = self.parser
        master = getattr(parser, "master", None) if parser is not None else None
        checker = getattr(master, "check_adressFormat", None)
        if not callable(checker):
            # Sans master (tests/sondes parser seuls), rien à valider côté core.
            return self.get_allDiagnostic()

        for let_node in project.list_lets():
            if ParserMap.node_uid(let_node) != KN.UID_LET_VAR_NODE:
                continue
            is_valid, _message = checker(let_node)
            if is_valid:
                continue
            name_uid = getattr(let_node, "uid_name", UID_NOT_EXIST)
            self.diag_expected_address(node=let_node, name_uid=name_uid)
        return self.get_allDiagnostic()

    def check_parse_issues(self):
        """Transforme les constats bruts de `ParseTreeFunc` en diagnostics."""
        parse_tree_func = getattr(self.parser, "Parse_tree_func", None)
        if parse_tree_func is None:
            # Ancien nom conservé pour les appelants existants.
            parse_tree_func = getattr(self.parser, "Parse_func", None)
        if parse_tree_func is None:
            return []
        emitted = []
        for issue in parse_tree_func.get_allIssue():
            ctx = self.problem_ctx(issue)
            emitted.append(self.build_diagnotic(issue.get("code", "PARSER_MSG_UNKNOWN"), **ctx))
        return emitted

    def check_tree(self, project: TreeProject):
        """Vérifie la cohérence structurelle des items et des nœuds."""
        for item in project.items():
            node = item.node
            if not ParserMap.is_node(node):
                continue

            ctx = self.node_ctx(node)
            ctx.update({"repere": item.repere})
            if not ParserMap.is_uid_node(node.uid_node):
                self.diag_invalid_uid({**ctx, "field": "uid_node", "uid": node.uid_node})
            if ParserMap.is_node_of(node, KN.UID_LITTERAL_NODE):
                kind_literal = getattr(node, "kind_literal", UID_NOT_EXIST)
                if not ParserMap.is_litteral_node_kind(kind_literal):
                    self.diag_invalid_uid({
                        **ctx, "field": "kind_literal", "uid": kind_literal,
                    })
            if item.haveBranch and not ParserMap.is_node_of(node, KN.UID_FUNCTION_NODE):
                self.diag_tree_invalid({**ctx, "field": "haveBranch"})
            if item.isLeaf() and item.children:
                self.diag_tree_invalid({**ctx, "field": "leafWithChildren"})
            if item.repere != project.root().repere and "-" in item.repere and item.parent is None:
                self.diag_tree_invalid({**ctx, "field": "parent"})
        return self.get_allDiagnostic()

    def check_global_init(self, project: TreeProject):
        """Règle : un `let` global ne porte pas d'initialisation `=`."""
        for let_node in project.list_lets():
            is_global = project.is_global(let_node)
            if ParserMap.is_global_init(let_node, is_global):
                self.diag_global_init(self.node_ctx(let_node))
        return self.get_allDiagnostic()

    def is_local_target(self, project: TreeProject, target) -> bool:
        """Utilise `TreeProject.is_local` si disponible, sinon le repère brut."""
        is_local = getattr(project, "is_local", None)
        if callable(is_local):
            return bool(is_local(target))
        return ParserMap.is_local_target(target)

    def local_let_nodes(self, project: TreeProject) -> list[LetVarNode]:
        """Déclarations `let` portées par une fonction, ou à repère local."""
        nodes: list[LetVarNode] = []
        seen: set[int] = set()

        def add(node) -> None:
            if ParserMap.is_node_of(node, KN.UID_LET_VAR_NODE) and id(node) not in seen:
                seen.add(id(node))
                nodes.append(node)

        for let_node in project.list_lets():
            if self.is_local_target(project, let_node):
                add(let_node)
        for function in project.list_functions():
            for statement in getattr(function, "list_node", []):
                # Le corps d'une fonction est une portée locale, même si la
                # fonction elle-même est un enfant direct de la racine.
                add(statement)
        return nodes

    def check_local_declarations(self, project: TreeProject):
        """INPUT/OUTPUT/COUNTER/TEMPO/TON/TOF sont interdits en local."""
        forbidden = ParserMap.forbidden_local_type_uids()
        for let_node in self.local_let_nodes(project):
            uid_type = getattr(let_node, "uid_type", UID_NOT_EXIST)
            if uid_type not in forbidden:
                continue
            ctx = self.node_ctx(let_node)
            ctx.update({
                "name_uid": getattr(let_node, "uid_name", UID_NOT_EXIST),
                "uid_type": uid_type,
            })
            self.diag_local_type_forbidden(ctx)
        return self.get_allDiagnostic()

    def check_resolutions(self, project: TreeProject):
        """Demande au resolver les points peu clairs, puis les diagnostique."""
        for problem in self.Resolver.resolve(project):
            self.emit_problem(problem)
        return self.get_allDiagnostic()

    def check_special_functions(self, project: TreeProject):
        """Valide les fonctions selon func_kind (pose par le parser).

        Regles (v1, sans cond_event):
        - func bm__main()      -> MAIN, sans parametre, nom reserve.
        - func bm__firstCycle()-> FIRST_CYCLE, sans parametre, nom reserve.
        - @func <nom>()        -> EVENT, sans parametre ; nom reserve interdit.
        - func <nom>()         -> SIMPLE, reservee (non generee) ; prefixe bm__ interdit.
        - doublon de nom (toutes categories) interdit.
        """
        from src.bm_utils.reg_values import RegValues
        from src.bm_AST.node import (
            FUNC_KIND_MAIN,
            FUNC_KIND_FIRST_CYCLE,
            FUNC_KIND_EVENT,
            FUNC_KIND_SIMPLE,
        )

        seen_names: dict[str, object] = {}
        for fn in project.list_functions():
            name_uid = getattr(fn, 'uid_name', UID_NOT_EXIST)
            name = RegValues.get_value(name_uid)
            kind = getattr(fn, 'func_kind', FUNC_KIND_SIMPLE)
            params = getattr(fn, 'list_param', []) or []
            label = name if isinstance(name, str) else '<fonction>'

            # Doublon de nom (toutes categories confondues).
            if isinstance(name, str):
                if name in seen_names:
                    self.build_diagnotic(
                        PARSER_MSG_DUPLICATE_FUNC_NAME,
                        node=fn,
                        name=name,
                    )
                else:
                    seen_names[name] = fn

            if kind == FUNC_KIND_MAIN:
                if name != 'bm__main' or len(params) != 0:
                    # nom/signature MAIN invalide
                    if name != 'bm__main':
                        self.build_diagnotic(PARSER_MSG_RESERVED_FUNC_NAME, node=fn, name=label)
                    if len(params) != 0:
                        self.build_diagnotic(PARSER_MSG_SPECIAL_FUNC_SIGNATURE, node=fn, name=label, expected='()')
                continue

            if kind == FUNC_KIND_FIRST_CYCLE:
                if name != 'bm__firstCycle' or len(params) != 0:
                    if name != 'bm__firstCycle':
                        self.build_diagnotic(PARSER_MSG_RESERVED_FUNC_NAME, node=fn, name=label)
                    if len(params) != 0:
                        self.build_diagnotic(PARSER_MSG_SPECIAL_FUNC_SIGNATURE, node=fn, name=label, expected='()')
                continue

            if kind == FUNC_KIND_EVENT:
                # @func : condition d'entr?e obligatoire, nom libre hors reserves/prefixe bm__.
                if not isinstance(name, str) or name in ('bm__main', 'bm__firstCycle', 'main', 'firstCycle') or name.startswith('bm__'):
                    self.build_diagnotic(PARSER_MSG_RESERVED_FUNC_NAME, node=fn, name=label)
                cond = getattr(fn, 'cond', None)
                if cond is None or len(params) != 0:
                    self.build_diagnotic(PARSER_MSG_SPECIAL_FUNC_SIGNATURE, node=fn, name=label, expected='(<condition>)')
                continue

            # SIMPLE (func sans @) : reservee v1, prefixe bm__ interdit.
            if isinstance(name, str) and name.startswith('bm__'):
                self.build_diagnotic(PARSER_MSG_RESERVED_FUNC_NAME, node=fn, name=label)
            if len(params) != 0:
                # pas de params en v1 pour les fonctions simples
                self.build_diagnotic(PARSER_MSG_SPECIAL_FUNC_SIGNATURE, node=fn, name=label, expected='()')

        return self.get_allDiagnostic()

    def check_edge_condition_root(self, project: TreeProject):
        """RISING_EDGE/FALLING_EDGE : racine de condition v1 uniquement."""
        def walk(node, in_condition_root=False):
            if node is None or not ParserMap.is_node(node):
                return
            uid_node = ParserMap.node_uid(node)
            if uid_node == KN.UID_EVENT_BLOCK_NODE:
                cond = getattr(node, "condEvent", None)
                if ParserMap.is_node(cond):
                    # edge allowed only as root condition node (v1)
                    if ParserMap.node_uid(cond) == KN.UID_UNARY_OPERATION_NODE and getattr(cond, "operator", None) in ParserMap.KEYWORD_EDGE_ACTION:
                        # allowed at root; but do not allow nested edge inside operand
                        self._walk_forbidden_nested_edge(getattr(cond, "operand", None))
                    else:
                        self._walk_forbidden_nested_edge(cond)
                for action in getattr(node, "listAction", []):
                    walk(action, False)
                return
            # walk children generically
            for key, value in list(node.__dict__.items()):
                if key.startswith("uid_") or key in ("spanStart", "spanEnd"):
                    continue
                if ParserMap.is_node(value):
                    # outside condition root, edge operator forbidden anywhere
                    if ParserMap.node_uid(value) == KN.UID_UNARY_OPERATION_NODE and getattr(value, "operator", None) in ParserMap.KEYWORD_EDGE_ACTION:
                        self.build_diagnotic(PARSER_MSG_EDGE_NOT_AT_CONDITION_ROOT, node=value, operator=getattr(value, "operator", None))
                    walk(value, False)
                elif isinstance(value, list):
                    for item in value:
                        if ParserMap.is_node(item):
                            if ParserMap.node_uid(item) == KN.UID_UNARY_OPERATION_NODE and getattr(item, "operator", None) in ParserMap.KEYWORD_EDGE_ACTION:
                                self.build_diagnotic(PARSER_MSG_EDGE_NOT_AT_CONDITION_ROOT, node=item, operator=getattr(item, "operator", None))
                            walk(item, False)

        for item in project.items():
            node = getattr(item, "node", None)
            if ParserMap.node_uid(node) == KN.UID_EVENT_BLOCK_NODE:
                walk(node, True)
        return self.get_allDiagnostic()

    def _walk_forbidden_nested_edge(self, node):
        if node is None or not ParserMap.is_node(node):
            return
        if ParserMap.node_uid(node) == KN.UID_UNARY_OPERATION_NODE and getattr(node, "operator", None) in ParserMap.KEYWORD_EDGE_ACTION:
            self.build_diagnotic(PARSER_MSG_EDGE_NOT_AT_CONDITION_ROOT, node=node, operator=getattr(node, "operator", None))
            # continue walking operand to report nested ones too
        for key, value in list(node.__dict__.items()):
            if key.startswith("uid_") or key in ("spanStart", "spanEnd"):
                continue
            if ParserMap.is_node(value):
                self._walk_forbidden_nested_edge(value)
            elif isinstance(value, list):
                for item in value:
                    if ParserMap.is_node(item):
                        self._walk_forbidden_nested_edge(item)
