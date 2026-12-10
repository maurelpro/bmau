"""text — textes du lexer et du parser, sans golden.

Un seul fichier porte tout le module :

- ``python -m src.bm_text`` ou ``python src/bm_text/text.py`` traite
  directement tous les projets de ``Examples/`` ;
- ``python -m src.bm_text <fichier.bm>`` traite un seul fichier ;
- les tokens, l'arbre et les diagnostics passent par le logger ;
- les fichiers collectés sont écrits dans ``[output] dir`` du ``conf.toml``
  local du projet, ou dans ``build/out`` si aucun fichier de configuration
  n'est trouvé.

Aucun fichier golden n'est produit ni lu.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.init_compiler import init_registry

from src.bm_AST.ast_treeBuilder import ItemTree
from src.bm_core.config import (
    DEFAULT_CONF,
    DEFAULT_OUT,
    load_dev_mode,
    load_log_file,
    load_output_dir,
)
from src.bm_lexer.lexer import Lexer
from src.bm_lexer.tok_def import TokenDef
from src.bm_logger import key_const as K
from src.bm_logger.diagnostic import DiagnosticBoard, format_diagnostic, is_warning
from src.bm_logger.key_const import LEXER, MAIN, PARSER, TOKENIZER
from src.bm_logger.logger import Logger
from src.bm_parser.parser import Parser
from src.bm_utils.fileManag import join_path, write_text
from src.bm_utils.reg_values import RegValues

DEFAULT_SOURCE = "Examples/Ctrl_simpleV1/main.bm"
EXAMPLES_DIR = "Examples"
DEFAULT_TREE_DIR = DEFAULT_OUT

CODE_START = "START"
CODE_TOKEN = "TOKEN"
CODE_NODE = "NODE"
CODE_DIAG = "DIAG"
CODE_SUMMARY = "SUMMARY"


def token_lines(tokens: list[TokenDef]) -> list[str]:
    """Rend une ligne stable par token (kind, uid, texte, ligne, colonne)."""
    lines: list[str] = []
    for token in tokens:
        text = RegValues.get_value(token.uid_name)
        span = token.span
        line = getattr(span, "line", "?")
        col = getattr(span, "col", "?")
        lines.append(
            f"kind={token.uid_kind} uid={token.uid_name} text={text!r} "
            f"line={line} col={col}"
        )
    return lines


def reg_val_lines() -> list[str]:
    """Table UID -> valeur du registre, une ligne par UID.

    Les autres fichiers (``lexer.txt``, ``tree.txt``, ...) n'exposent que des
    UID : ce fichier permet de retrouver le lexème associé.
    """
    lines = ["# uid\tvalue"]
    for uid, value in enumerate(RegValues.list_str):
        lines.append(f"{uid}\t{value!r}")
    return lines


def _lines(lines: list[str]) -> str:
    return "\n".join(lines) + ("\n" if lines else "")


def _resolve(path: str) -> str:
    candidate = Path(path)
    if not candidate.is_absolute():
        candidate = ROOT / candidate
    return str(candidate)


def _diag_lines(diagnostics: list[dict]) -> list[str]:
    """Une ligne lisible par diagnostic, UID résolus en lexèmes."""
    lines: list[str] = []
    for diag in diagnostics:
        text = format_diagnostic(diag)
        code = diag.get("code")
        lines.append(f"{code} {text}".rstrip() if code else text)
    return lines


def _lex(path: str, log: bool = True) -> tuple[list[TokenDef], list[dict]]:
    """Lexe un fichier .bm, affiche les tokens + collecte les diagnostics."""
    init_registry()
    lexer_logger = Logger(LEXER)
    tokenizer_logger = Logger(TOKENIZER)

    lexer = Lexer()
    lexer.start(path)
    tokens = lexer.tokenStream.flatten()
    diagnostics = lexer.getDiagnostic()

    if log:
        for text in token_lines(tokens):
            lexer_logger.notice(text, CODE_TOKEN)

    for diag in diagnostics:
        DiagnosticBoard.add(
            tokenizer_logger,
            K.WARNING,
            diag.get("code", "LEX_MSG"),
            diag,
        )
    return tokens, diagnostics


def _parse_tree(
    path: str, out_path: str, log: bool = True
) -> tuple[ItemTree, list[dict]]:
    """Parse un fichier .bm, affiche l'arbre + collecte les diagnostics et l'écrit."""
    parser_logger = Logger(PARSER)

    parser = Parser()
    tree = parser.build_TreeProject(path)
    diagnostics = parser.get_allDiagnostic()

    text_tree = parser.builderTree.renderer(str_path=out_path)
    if log:
        for line in text_tree.splitlines():
            parser_logger.notice(line, CODE_NODE)

    return tree, diagnostics


def _count_nodes(item: ItemTree) -> int:
    total = 1
    for child in item.children:
        total += _count_nodes(child)
    return total


def list_projects(folder: str = EXAMPLES_DIR) -> list[str]:
    """Noms des sous-dossiers de ``folder`` contenant ``main.bm``, triés."""
    examples = Path(folder)
    if not examples.is_absolute():
        examples = ROOT / examples
    if not examples.is_dir():
        return []
    return sorted(
        child.name
        for child in examples.iterdir()
        if child.is_dir() and (child / "main.bm").is_file()
    )


def _conf_for(source: str) -> str:
    """``conf.toml`` local du projet, sinon le fichier standard de la racine."""
    local = Path(source).parent / DEFAULT_CONF
    if local.is_file():
        return str(local)
    default = ROOT / DEFAULT_CONF
    if default.is_file():
        return str(default)
    return ""


def _out_dir(source: str, conf: str, out_override: str | None) -> str:
    if out_override:
        return _resolve(out_override)
    if conf:
        try:
            return load_output_dir(conf)
        except (OSError, ValueError):
            pass
    return join_path(str(ROOT), DEFAULT_OUT)


def run_source(
    source: str = DEFAULT_SOURCE,
    out_dir: str | None = None,
    conf: str | None = None,
    log: bool = True,
    dev: bool | None = None,
) -> dict[str, int]:
    """Traite un fichier source et renvoie les compteurs affichés."""
    source_path = _resolve(source)
    conf_path = _resolve(conf) if conf else _conf_for(source_path)
    Logger.DEV_MODE = dev if dev is not None else load_dev_mode(conf_path)
    Logger.set_log_file(load_log_file(conf_path))
    out_path = _out_dir(source_path, conf_path, out_dir)

    DiagnosticBoard.reset()
    Logger(MAIN).notice(f"text : {source}", CODE_START)

    tokens, lex_diags = _lex(source_path, log=log)
    tree_path = join_path(out_path, "tree.txt")
    tree, parse_diags = _parse_tree(source_path, tree_path, log=log)

    write_text(join_path(out_path, "lexer.txt"), _lines(token_lines(tokens)))
    write_text(join_path(out_path, "reg_val.txt"), _lines(reg_val_lines()))

    diagnostics = _diag_lines(lex_diags)
    diagnostics += _diag_lines(parse_diags)
    write_text(join_path(out_path, "diagnostics.txt"), _lines(diagnostics))

    nodes = _count_nodes(tree) - 1
    blocking = sum(1 for diag in list(lex_diags) + list(parse_diags) if not is_warning(diag))
    summary = {
        "tokens": len(tokens),
        "nodes": nodes,
        "lexer_diagnostics": len(lex_diags),
        "parser_diagnostics": len(parse_diags),
        "blocking": blocking,
        "reg_val_entries": len(RegValues.list_str),
    }

    summary_lines = [
        f"source={source}",
        f"out={out_path}",
        f"conf={conf_path or 'defaut'}",
        f"tokens={len(tokens)}",
        f"nodes={nodes}",
        f"lexer_diagnostics={len(lex_diags)}",
        f"parser_diagnostics={len(parse_diags)}",
        f"diagnostics={len(diagnostics)}",
        f"reg_val_entries={len(RegValues.list_str)}",
    ]
    write_text(join_path(out_path, "summary.txt"), _lines(summary_lines))

    Logger(MAIN).notice(
        f"source={source} tokens={len(tokens)} nodes={nodes} "
        f"diagnostics={len(diagnostics)} out={out_path}",
        CODE_SUMMARY,
    )
    if log:
        DiagnosticBoard.flush()
    else:
        DiagnosticBoard.reset()
    return summary


def main(argv=None) -> int:
    """Point d'entrée du module : un source, ou tous les Examples/."""
    parser = argparse.ArgumentParser(
        prog="python -m src.bm_text",
        description="Textes du lexer et du parser bmau (sans golden)",
    )
    parser.add_argument(
        "source",
        nargs="?",
        default=None,
        help="fichier .bm (défaut : tous les projets de Examples/)",
    )
    parser.add_argument(
        "--out",
        "--tree-dir",
        dest="out",
        default=None,
        help=f"dossier de sortie (défaut : [output] dir du conf.toml, sinon {DEFAULT_OUT})",
    )
    parser.add_argument(
        "--conf",
        default=None,
        help="fichier de configuration TOML (défaut : conf.toml local, sinon la racine)",
    )
    parser.add_argument(
        "--dev",
        action="store_true",
        help="mode développeur du logger (prioritaire sur [options] dev du conf.toml)",
    )
    args = parser.parse_args(argv)

    dev_override = True if args.dev else None

    if args.source:
        run_source(args.source, out_dir=args.out, conf=args.conf, dev=dev_override)
        return 0

    projects = list_projects()
    if not projects:
        print(f"aucun projet dans {EXAMPLES_DIR}/", file=sys.stderr)
        return 1
    for name in projects:
        run_source(
            join_path(EXAMPLES_DIR, name, "main.bm"),
            out_dir=args.out,
            conf=args.conf,
            dev=dev_override,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
