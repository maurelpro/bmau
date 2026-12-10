"""
builder_tree.py
================

Constructeur d'arbre de projet pour un langage de programmation.

Deux classes :

    - ItemTree    : noeud de l'arbre (repere + haveBranch + node)
    - BuilderTree : constructeur maintenant un pointeur de branche courante

Le REPERE
---------
Le repere est un CHEMIN hierarchique de la forme "10-1-2" :

    "10"     : 10e enfant de la racine
    "10-1"   : 1er enfant du noeud "10"
    "10-1-2" : 2e enfant du noeud "10-1"

La racine porte la sentinelle "0" (convention, non affichee comme prefixe).
Les enfants directs de la racine sont numerotes "1", "2", "3", ...

Proprietes du repere (cf. spec §1) :
    P1 unicite
    P2 auto-description
    P3 tout prefixe est le repere d'un ancetre
    P4 hierarchie reconstructible par decoupage sur "-"
    P5 immuabilite
    P6 stabilite inter-passes
    P7 separateur unique "-"
    P8 index monotones (jamais reutilises)

Aucune notion de scope / portee / resolution de noms n'apparait ici :
le repere porte deja toute l'information structurelle.
"""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from src.bm_utils.fileManag import write_text


# =====================================================================
# Exceptions
# =====================================================================

class BuilderTreeError(Exception):
    """Erreur generique du builder."""


class LeafParentError(BuilderTreeError):
    """Tentative d'ajouter un enfant a un noeud feuille (haveBranch == False)."""


class AlreadyRootError(BuilderTreeError):
    """Tentative de quitBranch() alors que la branche courante est la racine."""


class RepereNotFoundError(BuilderTreeError):
    """Lookup d'un repere inexistant."""


# =====================================================================
# ItemTree
# =====================================================================

class ItemTree:
    """
    Noeud de l'arbre de projet.

    Champs
    ------
    repere       : str        chemin hierarchique (§1), immuable
    haveBranch   : bool       True = conteneur, False = feuille
    node         : Any        charge utile AST (type, valeur, donnees metier)
    children     : list       enfants directs, ordonnes par index du repere
    parent       : ItemTree   cache du parent (None pour la racine)
    closed       : bool       True si la branche a ete fermee via quitBranch

    Invariants (cf. spec §2.4)
    --------------------------
    I1  repere immuable
    I2  haveBranch == False  =>  children vide
    I3  children[i].repere == self.repere + "-" + (i+1)   (sauf racine)
    I4  parent coherent avec repere
    I5  pas de lien transverse
    """

    __slots__ = ("_repere", "_haveBranch", "_node", "_children", "_parent", "_closed")

    def __init__(
        self,
        repere: str,
        haveBranch: bool,
        node: Any,
        parent: Optional["ItemTree"] = None,
    ) -> None:
        self._repere = repere
        self._haveBranch = haveBranch
        self._node = node
        self._children: List["ItemTree"] = []
        self._parent = parent
        self._closed = False

    # --- accesseurs en lecture -------------------------------------

    @property
    def repere(self) -> str:
        return self._repere

    @property
    def haveBranch(self) -> bool:
        return self._haveBranch

    @property
    def node(self) -> Any:
        return self._node

    @property
    def children(self) -> List["ItemTree"]:
        return self._children

    @property
    def parent(self) -> Optional["ItemTree"]:
        return self._parent

    @property
    def closed(self) -> bool:
        return self._closed

    # --- predicats --------------------------------------------------

    def isLeaf(self) -> bool:
        return not self._haveBranch

    def isClosed(self) -> bool:
        return self._closed

    def isRoot(self) -> bool:
        return self._parent is None

    # --- navigation -------------------------------------------------

    def ancestors(self) -> List["ItemTree"]:
        """
        Chaine des ancetres via le cache `parent` (racine incluse a la fin).
        Pour une version purement 'repere', voir BuilderTree.ancestorsOf().
        """
        chain: List["ItemTree"] = []
        node: Optional["ItemTree"] = self._parent
        while node is not None:
            chain.append(node)
            node = node._parent
        return chain

    def depth(self) -> int:
        if self.isRoot():
            return 0
        return len(self._repere.split("-"))

    # --- representation --------------------------------------------

    def __repr__(self) -> str:
        kind = "branch" if self._haveBranch else "leaf"
        extra = ", closed" if self._closed else ""
        label = self._node if self._node is not None else "<root>"
        return f"ItemTree(repere={self._repere!r}, {kind}{extra}, node={label!r})"


# =====================================================================
# BuilderTree
# =====================================================================

class BuilderTree:
    """
    Constructeur de l'arbre complet du projet.

    Etat interne
    ------------
    _root     : ItemTree    racine (Programme), repere sentinelle "0"
    _current  : ItemTree    branche courante ; toujours haveBranch == True
    _index    : dict        repere -> ItemTree  (lookup O(1))

    Cycle de vie
    ------------
    __init__ / reset()  cree la racine et y place _current
    finish()            verifie les invariants et retourne la racine

    Insertion
    ---------
    addNode(node)       ajoute une FEUILLE chez _current ; _current inchange
    openBranch(node)    ajoute une BRANCHE chez _current et y descend
    quitBranch()        ferme _current et remonte au parent

    Le repere d'un enfant est calcule automatiquement par prefixation :
        racine           ->  "1", "2", "3", ...
        noeud "10"       ->  "10-1", "10-2", ...
        noeud "10-1"     ->  "10-1-1", "10-1-2", ...
    """

    ROOT_REPERE = "0"

    # --- cycle de vie ----------------------------------------------

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        """Reinitialise l'arbre : une racine vide, _current = racine."""
        self._root = ItemTree(
            repere=self.ROOT_REPERE,
            haveBranch=True,
            node=None,
            parent=None,
        )
        self._current: ItemTree = self._root
        self._index: Dict[str, ItemTree] = {self.ROOT_REPERE: self._root}

    def finish(self) -> ItemTree:
        """
        Clot la construction.
        Pre  : toutes les branches ouvertes ont ete fermees (_current == racine)
        Post : retourne la racine
        Err  : BuilderTreeError si une branche est encore ouverte ou si un
               invariant est viole
        """
        if self._current is not self._root:
            raise BuilderTreeError(
                f"Branche encore ouverte : {self._current.repere}. "
                f"Appelez quitBranch() avant finish()."
            )
        errors = self.validate()
        if errors:
            raise BuilderTreeError(
                "Invariants violes :\n  - " + "\n  - ".join(errors)
            )
        return self._root

    # --- introspection de l'etat -----------------------------------

    def root(self) -> ItemTree:
        return self._root

    def getTree(self) -> ItemTree:
        """Retourne la racine `ItemTree` du projet ; utiliser `finish()` pour valider."""
        return self._root

    def currentBranch(self) -> ItemTree:
        return self._current

    def currentRepere(self) -> str:
        return self._current.repere

    def isEmpty(self) -> bool:
        return len(self._root._children) == 0

    def size(self) -> int:
        """Nombre d'items hors racine."""
        return len(self._index) - 1

    # --- insertion --------------------------------------------------

    def _makeChildRepere(self, parent: ItemTree, idx: int) -> str:
        """Fabrique le repere d'un enfant selon la regle de prefixation."""
        if parent is self._root:
            return str(idx)
        return f"{parent.repere}-{idx}"

    def nextChildIndex(self) -> int:
        """Index du prochain enfant de la branche courante (1-based)."""
        return len(self._current._children) + 1

    def addNode(self, node: Any) -> ItemTree:
        """
        Ajoute une FEUILLE (haveBranch = False) chez la branche courante.
        Post : _current inchange ; retourne l'ItemTree cree.
        Err  : LeafParentError si _current est une feuille.
        """
        if self._current.isLeaf():
            raise LeafParentError(
                f"Impossible d'ajouter un enfant a la feuille {self._current.repere!r}."
            )
        idx = self.nextChildIndex()
        repere = self._makeChildRepere(self._current, idx)
        item = ItemTree(
            repere=repere,
            haveBranch=False,
            node=node,
            parent=self._current,
        )
        self._current._children.append(item)
        self._index[repere] = item
        return item

    def openBranch(self, node: Any) -> ItemTree:
        """
        Ajoute une BRANCHE (haveBranch = True) chez la branche courante
        ET la designe comme nouvelle branche courante.
        Post : _current = nouvel item ; retourne l'ItemTree cree.
        Err  : LeafParentError si _current est une feuille.
        """
        if self._current.isLeaf():
            raise LeafParentError(
                f"Impossible d'ouvrir une branche sous la feuille {self._current.repere!r}."
            )
        idx = self.nextChildIndex()
        repere = self._makeChildRepere(self._current, idx)
        item = ItemTree(
            repere=repere,
            haveBranch=True,
            node=node,
            parent=self._current,
        )
        self._current._children.append(item)
        self._index[repere] = item
        self._current = item
        return item

    def quitBranch(self) -> ItemTree:
        """
        Ferme la branche courante et remonte au parent.
        Post : _current = parent ; retourne le nouveau _current.
        Err  : AlreadyRootError si _current est deja la racine.
        """
        if self._current.isRoot():
            raise AlreadyRootError(
                "quitBranch() appele alors que la branche courante est la racine."
            )
        self._current._closed = True
        self._current = self._current._parent  # type: ignore[assignment]
        return self._current

    # --- lookup par repere ------------------------------------------

    def getByRepere(self, repere: str) -> ItemTree:
        try:
            return self._index[repere]
        except KeyError as exc:
            raise RepereNotFoundError(f"Repere inconnu : {repere!r}") from exc

    def parentOf(self, repere: str) -> Optional[ItemTree]:
        """Parent d'un item (None pour la racine)."""
        return self.getByRepere(repere)._parent

    def ancestorsOf(self, repere: str) -> List[ItemTree]:
        """
        Ancetres d'un item, calcules par DECOUPAGE PUR du repere.
        La racine n'est pas incluse (sentinelle implicite).
        Demonstration de la propriete P4 : aucun parcours de l'arbre.
        """
        if repere == self.ROOT_REPERE:
            return []
        parts = repere.split("-")
        result: List[ItemTree] = []
        for i in range(1, len(parts)):
            prefix = "-".join(parts[:i])
            result.append(self.getByRepere(prefix))
        return result

    # --- parcours ---------------------------------------------------

    def walk(
        self,
        callback: Callable[[ItemTree], None],
        order: str = "prefix",
    ) -> None:
        """Parcours recursif (prefixe ou suffixe) de tout l'arbre, racine incluse."""
        if order not in ("prefix", "postfix"):
            raise ValueError("order doit etre 'prefix' ou 'postfix'")

        def _walk(item: ItemTree) -> None:
            if order == "prefix":
                callback(item)
            for child in item._children:
                _walk(child)
            if order == "postfix":
                callback(item)

        _walk(self._root)

    def walkBranch(self, callback: Callable[[ItemTree], None]) -> None:
        """Parcours des seuls noeuds conteneurs (haveBranch == True)."""
        def _walk(item: ItemTree) -> None:
            if item.haveBranch:
                callback(item)
            for child in item._children:
                _walk(child)

        _walk(self._root)

    def walkLeaves(self, callback: Callable[[ItemTree], None]) -> None:
        """Parcours des seules feuilles (haveBranch == False)."""
        def _walk(item: ItemTree) -> None:
            if item.isLeaf():
                callback(item)
            for child in item._children:
                _walk(child)

        _walk(self._root)

    # --- verification ----------------------------------------------

    def validate(self) -> List[str]:
        """Verifie les invariants globaux. Retourne la liste des erreurs (vide = OK)."""
        errors: List[str] = []
        seen: set = set()

        def _check(item: ItemTree) -> None:
            if item.repere in seen:
                errors.append(f"Repere duplique : {item.repere!r}")
            seen.add(item.repere)

            if item.isLeaf() and item._children:
                errors.append(f"Feuille avec enfants : {item.repere!r}")

            if item.haveBranch and item is not self._root:
                for child in item._children:
                    if child.parent is not item:
                        errors.append(
                            f"Cache parent incoherent chez {child.repere!r}"
                        )

            for i, child in enumerate(item._children):
                expected = self._makeChildRepere(item, i + 1)
                if child.repere != expected:
                    errors.append(
                        f"Ordre incoherent : {child.repere!r} (attendu {expected!r})"
                    )
                _check(child)

        _check(self._root)

        if not self._current.haveBranch:
            errors.append(
                f"_current doit toujours etre une branche, pas {self._current.repere!r}"
            )
        if self._current.repere not in self._index:
            errors.append(f"_current absent de l'index : {self._current.repere!r}")

        return errors

    # --- dump -------------------------------------------------------

    def dump(self) -> str:
        """Representation textuelle indentee de l'arbre complet."""
        lines: List[str] = []

        def _dump(item: ItemTree, level: int) -> None:
            pad = "  " * level
            kind = "branch" if item.haveBranch else "leaf"
            close = " [closed]" if item.closed else ""
            label = item.node if item.node is not None else "<root>"
            lines.append(f"{pad}{item.repere or '0'} [{kind}]{close}  {label}")
            for child in item._children:
                _dump(child, level + 1)

        _dump(self._root, 0)
        return "\n".join(lines)

    def renderer(
        self,
        tree: Optional[Any] = None,
        str_path: Optional[str] = None,
        mode: str = "tree",
        show_repere: bool = True,
        show_kind: bool = True,
        show_closed: bool = True,
    ) -> str:
        """
        Convertit l'arbre en chaine de caracteres.

        `renderer` est une methode de BuilderTree, pas une fonction externe.
        `tree` optionnel : racine ItemTree ou BuilderTree ; defaut = self.
        `str_path` optionnel : base de sortie ; defaut `tree_render.txt`.
        `mode` : "tree" indente ou "flat" pre-ordre pour la chaine retournee.
        Toujours ecrit DEUX fichiers UTF-8 via `fileManag.write_text` :
        `<stem>.txt` (tree) et `<stem>_flat.txt` (flat).
        """
        if mode not in ("tree", "flat"):
            raise ValueError(f"mode inconnu : {mode!r} (attendu 'tree' ou 'flat')")

        root = _resolve_root(self if tree is None else tree)

        tree_text = _render_tree(root, show_repere, show_kind, show_closed)
        flat_text = _render_flat(root, show_repere, show_kind, show_closed)
        text = tree_text if mode == "tree" else flat_text

        render_path = str_path or "tree_render.txt"
        if render_path.endswith("_flat.txt"):
            stem = render_path[:-len("_flat.txt")]
        elif render_path.endswith(".txt"):
            stem = render_path[:-len(".txt")]
        else:
            stem = render_path
        write_text(stem + ".txt", tree_text)
        write_text(stem + "_flat.txt", flat_text)
        return text

# =====================================================================
# Renderer : convertit l'arbre en chaine, et optionnellement en fichier
# =====================================================================

def _resolve_root(tree) -> ItemTree:
    """Accepte un BuilderTree ou un ItemTree, retourne la racine ItemTree."""
    if isinstance(tree, BuilderTree):
        return tree.root()
    if isinstance(tree, ItemTree):
        return tree
    raise TypeError(
        f"renderer() attend un BuilderTree ou un ItemTree, "
        f"recu {type(tree).__name__}"
    )


def _fmt_label(item: ItemTree) -> str:
    return str(item.node) if item.node is not None else "<root>"


def _render_tree(
    root: ItemTree,
    show_repere: bool,
    show_kind: bool,
    show_closed: bool,
) -> str:
    """Rendu indenté : la hiérarchie est visible par l'indentation."""
    lines: List[str] = []

    def _walk(item: ItemTree, level: int) -> None:
        parts: List[str] = ["  " * level]
        if show_repere:
            parts.append(f"[{item.repere}] ")
        if show_kind:
            kind = "branch" if item.haveBranch else "leaf"
            parts.append(f"({kind}) ")
        parts.append(_fmt_label(item))
        if show_closed and item.closed:
            parts.append("  [closed]")
        lines.append("".join(parts))
        for child in item.children:
            _walk(child, level + 1)

    _walk(root, 0)
    return "\n".join(lines)


def _render_flat(
    root: ItemTree,
    show_repere: bool,
    show_kind: bool,
    show_closed: bool,
) -> str:
    """Rendu plat : une ligne par noeud, en pre-ordre."""
    lines: List[str] = []

    def _walk(item: ItemTree) -> None:
        parts: List[str] = []
        if show_repere:
            parts.append(f"{item.repere:<10}")
            parts.append("| ")
        if show_kind:
            kind = "branch" if item.haveBranch else "leaf"
            parts.append(f"{kind:<8}")
            parts.append("| ")
        parts.append(_fmt_label(item))
        if show_closed and item.closed:
            parts.append("  [closed]")
        lines.append("".join(parts))
        for child in item.children:
            _walk(child)

    _walk(root)
    return "\n".join(lines)


# =====================================================================
# Demonstration : construction + rendu + ecriture fichier
# =====================================================================

if __name__ == "__main__":

    b = BuilderTree()

    # --- 9 declarations I/O ------------------------------------------
    b.addNode('let btnMarche_M1 : INPUT  @ "I0.0"')   # "1"
    b.addNode('let btnStopp_M1  : INPUT  @ "I0.1"')   # "2"
    b.addNode('let def_KM_M1    : INPUT  @ "I0.2"')   # "3"
    b.addNode('let btnMarche_M2 : INPUT  @ "I0.3"')   # "4"
    b.addNode('let btnStopp_M2  : INPUT  @ "I0.4"')   # "5"
    b.addNode('let def_KM_M2    : INPUT  @ "I0.5"')   # "6"
    b.addNode('let btnStart_all : INPUT  @ "I0.6"')   # "7"
    b.addNode('let KM_M1         : OUTPUT @ "Q0.0"')  # "8"
    b.addNode('let KM_M2         : OUTPUT @ "Q0.1"')  # "9"

    # --- fonction bm__main -------------------------------------------
    b.openBranch("func bm__main")                     # "10"

    b.openBranch("btnStart_all ---> {")               # "10-1"
    b.addNode("SET KM_M1")                            # "10-1-1"
    b.addNode("SET KM_M2")                            # "10-1-2"
    b.quitBranch()

    b.addNode("btnMarche_M1 ---> SET KM_M1")          # "10-2"
    b.addNode("btnStopp_M1  ---> RESET KM_M1")        # "10-3"
    b.addNode("def_KM_M1    ---> RESET KM_M1")        # "10-4"
    b.addNode("btnMarche_M2 ---> SET KM_M2")          # "10-5"
    b.addNode("btnStopp_M2  ---> RESET KM_M2")        # "10-6"
    b.addNode("def_KM_M2    ---> RESET KM_M2")        # "10-7"

    b.quitBranch()

    # --- cloture -----------------------------------------------------
    b.finish()

    # --- 1) rendu en chaine (sans fichier) ---------------------------
    print("=== mode='tree' (chaine seulement) ===")
    print(b.renderer())
    print()

    # --- 2) rendu + ecriture fichier ---------------------------------
    out_path = "tree_render.txt"
    text = b.renderer(str_path=out_path, mode="tree")
    print(f"=== ecrit dans {out_path!r} : {len(text)} caracteres ===")
    print()

    # --- 3) rendu plat compact, sans marqueurs ----------------------
    print("=== mode='flat', sans kind ni closed ===")
    print(b.renderer(mode="flat", show_kind=False, show_closed=False))
    print()

    # --- 4) fichier depuis un ItemTree directement ------------------
    # renderer accepte aussi la racine toute seule :
    root_item = b.root()
    b.renderer(root_item, str_path="tree_render_flat.txt", mode="flat")
    print("=== ecrit dans 'tree_render_flat.txt' ===")