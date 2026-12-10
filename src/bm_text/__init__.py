"""bm_text — textes du lexer et du parser, sans golden.

Tout le module est dans ``text.py``. Les fonctions publiques sont
``main``, ``run_source`` et ``list_projects``.
"""

from __future__ import annotations

from src.bm_text.text import (
    DEFAULT_SOURCE,
    DEFAULT_TREE_DIR,
    EXAMPLES_DIR,
    list_projects,
    main,
    run_source,
    token_lines,
)

__all__ = [
    "DEFAULT_SOURCE",
    "DEFAULT_TREE_DIR",
    "EXAMPLES_DIR",
    "list_projects",
    "main",
    "run_source",
    "token_lines",
]
