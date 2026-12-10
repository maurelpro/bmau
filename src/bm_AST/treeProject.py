"""Lecture seule d'un arbre `ItemTree` déjà construit.

`TreeProject` indexe l'arbre existant pour un accès rapide. Il ne parse rien,
ne résout aucun alias, n'émet aucun diagnostic et ne reconstruit rien.
Toutes les identités exposées sont des UID entiers stables ; les chaînes de
nom ne sont utilisées que comme requêtes `RegValues`, jamais comme stockage.
"""

from __future__ import annotations

from src.bm_AST.ast_treeBuilder import BuilderTree, ItemTree
from src.bm_AST.node import (
    FUNC_KIND_EVENT,
    FUNC_KIND_FIRST_CYCLE,
    FUNC_KIND_MAIN,
    FUNC_KIND_SIMPLE,
    AliasVarNode,
    FunctionNode,
    LetVarNode,
    itemNode,
)
from src.bm_lexer.tok_def import Span
from src.bm_uid import kind_node as KN
from src.bm_utils.reg_values import RegValues, UID_NOT_EXIST

INDEX_MAIN_FUNC_NODE = 0
INDEX_FIRST_CYCLE_FUNC_NODE = 1


class TreeProject:
    """Arbre projet + index de lecture ; aucune méthode statique."""

    def __init__(self, tree: ItemTree | BuilderTree) -> None:
        root = tree.getTree() if isinstance(tree, BuilderTree) else tree
        if not isinstance(root, ItemTree):
            raise TypeError("TreeProject attend une racine ItemTree ou un BuilderTree.")

        self._root = root
        self._items: list[ItemTree] = []
        self._by_repere: dict[str, ItemTree] = {}
        self._by_uid_node: dict[int, list[itemNode]] = {}
        self._by_name_uid: dict[int, list[itemNode]] = {}
        self._functions: list[FunctionNode] = []
        self._aliases: list[AliasVarNode] = []
        self._lets: list[LetVarNode] = []

        self._index_tree(root)

    def root(self) -> ItemTree:
        return self._root

    def items(self) -> list[ItemTree]:
        return list(self._items)

    def nodes(self) -> list[itemNode]:
        return [item.node for item in self._items if getattr(item.node, "uid_node", None) is not None]

    def list_functions(self) -> list[FunctionNode]:
        return list(self._functions)

    def list_main_functions(self) -> list[FunctionNode]:
        """`FUNC_KIND_MAIN`."""
        return [f for f in self.list_functions() if getattr(f, "func_kind", FUNC_KIND_SIMPLE) == FUNC_KIND_MAIN]

    def list_first_cycle_functions(self) -> list[FunctionNode]:
        """`FUNC_KIND_FIRST_CYCLE`. `FUNC_KIND_FIRST_CYCLE`."""
        return [f for f in self.list_functions() if getattr(f, "func_kind", FUNC_KIND_SIMPLE) == FUNC_KIND_FIRST_CYCLE]

    def list_event_functions(self) -> list[FunctionNode]:
        """`FUNC_KIND_EVENT`. @func event."""
        return [f for f in self.list_functions() if getattr(f, "func_kind", FUNC_KIND_SIMPLE) == FUNC_KIND_EVENT]

    def list_simple_functions(self) -> list[FunctionNode]:
        """`FUNC_KIND_SIMPLE`."""
        return [f for f in self.list_functions() if getattr(f, "func_kind", FUNC_KIND_SIMPLE) == FUNC_KIND_SIMPLE]

    def getMainFuncNode(self) -> FunctionNode | None:
        """Première `FUNC_KIND_MAIN`, ou None. Ordre source conservé."""
        functions = self.list_main_functions()
        return functions[0] if functions else None

    def getFirstCycleFuncNode(self) -> FunctionNode | None:
        """Première `FUNC_KIND_FIRST_CYCLE`, ou None. Ordre source conservé."""
        functions = self.list_first_cycle_functions()
        return functions[0] if functions else None

    def getlistEventFuncNode(self) -> list[FunctionNode]:
        """Fonctions événementielles `FUNC_KIND_EVENT`, ordre source. Compatibilité."""
        return self.list_event_functions()

    def list_aliases(self) -> list[AliasVarNode]:
        return list(self._aliases)

    def list_lets(self) -> list[LetVarNode]:
        return list(self._lets)

    def functions(self) -> list[FunctionNode]:
        return self.list_functions()

    def aliases(self) -> list[AliasVarNode]:
        return self.list_aliases()

    def lets(self) -> list[LetVarNode]:
        return self.list_lets()

    def find_functions(self, uid_or_name: int | str) -> list[FunctionNode]:
        return [
            node
            for node in self._find_named_nodes(uid_or_name, KN.UID_FUNCTION_NODE)
            if isinstance(node, FunctionNode)
        ]

    def find_function(self, uid_or_name: int | str) -> FunctionNode | None:
        matches = self.find_functions(uid_or_name)
        return matches[0] if matches else None

    def find_aliases(self, uid_or_name: int | str) -> list[AliasVarNode]:
        return [
            node
            for node in self._find_named_nodes(uid_or_name, KN.UID_ALIAS_VAR_NODE)
            if isinstance(node, AliasVarNode)
        ]

    def find_alias(self, uid_or_name: int | str) -> AliasVarNode | None:
        matches = self.find_aliases(uid_or_name)
        return matches[0] if matches else None

    def find_lets(self, uid_or_name: int | str) -> list[LetVarNode]:
        return [
            node
            for node in self._find_named_nodes(uid_or_name, KN.UID_LET_VAR_NODE)
            if isinstance(node, LetVarNode)
        ]

    def find_let(self, uid_or_name: int | str) -> LetVarNode | None:
        matches = self.find_lets(uid_or_name)
        return matches[0] if matches else None

    def find_by_uid(
        self,
        uid: int,
        uid_node: int | None = None,
        uid_name: int | None = None,
    ) -> list[itemNode]:
        matches = list(self._by_uid_node.get(uid, []))
        if uid_node is not None:
            matches = [node for node in matches if node.uid_node == uid_node]
        if uid_name is not None:
            matches = [
                node
                for node in matches
                if getattr(node, "uid_name", None) == uid_name
            ]
        return matches

    def find_by_name(
        self,
        name_uid_or_name: int | str,
        uid_node: int | None = None,
    ) -> list[itemNode]:
        name_uid = self._name_uid(name_uid_or_name)
        if name_uid == UID_NOT_EXIST:
            return []
        matches = list(self._by_name_uid.get(name_uid, []))
        if uid_node is not None:
            matches = [node for node in matches if node.uid_node == uid_node]
        return matches

    def get_by_repere(self, repere: str) -> ItemTree | None:
        return self._by_repere.get(repere)

    def item_at_repere(self, repere: str) -> ItemTree | None:
        return self.get_by_repere(repere)

    def node_at_repere(self, repere: str) -> itemNode | None:
        item = self.get_by_repere(repere)
        if item is None or getattr(item.node, "uid_node", None) is None:
            return None
        return item.node

    def items_at_line(self, line: int, uid_file: int | None = None) -> list[ItemTree]:
        return [
            item
            for item in self._items
            if self._item_covers_line(item, line, uid_file)
        ]

    def item_at_line(self, line: int, uid_file: int | None = None) -> ItemTree | None:
        matches = self.items_at_line(line, uid_file)
        return matches[0] if matches else None

    def node_at_line(self, line: int, uid_file: int | None = None) -> itemNode | None:
        item = self.item_at_line(line, uid_file)
        if item is None or getattr(item.node, "uid_node", None) is None:
            return None
        return item.node

    def nodes_at_line(self, line: int, uid_file: int | None = None) -> list[itemNode]:
        return [
            item.node
            for item in self.items_at_line(line, uid_file)
            if getattr(item.node, "uid_node", None) is not None
        ]

    def is_global(self, target: ItemTree | itemNode) -> bool:
        """Vrai si `target` est enfant direct de la racine, selon `repere` seul."""
        if getattr(target, "uid_node", None) is not None:
            item = next((candidate for candidate in self._items if candidate.node is target), None)
            if item is None:
                return False
        else:
            item = target

        repere = item.repere
        root_repere = self._root.repere
        return repere != root_repere and "-" not in repere

    def is_local(self, target: ItemTree | itemNode) -> bool:
        """Vrai si `target` est descendant, selon `repere` seul."""
        if getattr(target, "uid_node", None) is not None:
            item = next((candidate for candidate in self._items if candidate.node is target), None)
            if item is None:
                return False
        else:
            item = target

        repere = item.repere
        root_repere = self._root.repere
        return repere != root_repere and "-" in repere

    def _find_named_nodes(
        self,
        uid_or_name: int | str,
        uid_node: int,
    ) -> list[itemNode]:
        name_uid = self._name_uid(uid_or_name)
        if name_uid == UID_NOT_EXIST:
            return []

        matches = list(self.find_by_name(name_uid, uid_node=uid_node))
        if isinstance(uid_or_name, int):
            by_uid = self.find_by_uid(uid_or_name, uid_node=uid_node)
            seen = {id(node) for node in matches}
            matches.extend(node for node in by_uid if id(node) not in seen)
        return matches

    def _name_uid(self, name_uid_or_name: int | str) -> int:
        if isinstance(name_uid_or_name, int):
            return name_uid_or_name
        return RegValues.get_uid(name_uid_or_name)

    def _index_tree(self, item: ItemTree) -> None:
        self._items.append(item)
        self._by_repere[item.repere] = item

        node = item.node
        if getattr(node, "uid_node", None) is not None:
            self._by_uid_node.setdefault(getattr(node, "uid_node"), []).append(node)
            name_uid = getattr(node, "uid_name", None)
            if isinstance(name_uid, int):
                self._by_name_uid.setdefault(name_uid, []).append(node)
            if isinstance(node, FunctionNode):
                self._functions.append(node)
            elif isinstance(node, AliasVarNode):
                self._aliases.append(node)
            elif isinstance(node, LetVarNode):
                self._lets.append(node)

        for child in item.children:
            self._index_tree(child)

    def _item_covers_line(
        self,
        item: ItemTree,
        line: int,
        uid_file: int | None,
    ) -> bool:
        node = item.node
        if getattr(node, "uid_node", None) is None:
            return False

        start = node.spanStart
        end = node.spanEnd
        if start is None:
            return False

        if uid_file is not None and start.uid_file != uid_file:
            return False

        start_line = start.line
        end_line = self._span_line(end, start_line)
        return start_line <= line <= end_line

    def _span_line(self, span: Span | None, default: int) -> int:
        if span is None:
            return default
        return span.line
