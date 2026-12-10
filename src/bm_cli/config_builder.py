"""Cli_ConfigBuilder — génère la configuration bmau, complète ou minimale.

Une seule source de vérité pour le texte : les gabarits de ``bm_core.config``
(``template`` / ``complete_template``). Ce module n'en duplique pas le contenu,
il choisit les valeurs par défaut issues de l'annuaire des backends et écrit
le fichier via ``bm_utils.fileManag``.
"""

from __future__ import annotations

from src.bm_core.config import (
    DEFAULT_OUT,
    complete_template,
    families,
    load_index,
    models_for,
    template,
)
from src.bm_utils.fileManag import write_text


class Cli_ConfigBuilder:
    """Construit la configuration utilisateur à partir de l'annuaire des backends."""

    def __init__(self, index: dict | None = None) -> None:
        self.index = index if index is not None else load_index()

    # ----- valeurs par défaut -----

    def default_target(self) -> str:
        """Premier targetName de l'annuaire (ou son ``default`` s'il existe)."""
        names = families(self.index)
        return str(self.index.get("default") or (names[0] if names else ""))

    def default_model(self, target: str | None = None) -> str | None:
        """Dernier modèle déclaré pour le target (None si l'annuaire n'en liste aucun)."""
        models = models_for(self.index, target or self.default_target())
        return models[-1] if models else None

    # ----- texte de configuration -----

    def complete_text(
        self,
        target: str | None = None,
        model: str | None = None,
        out: str = DEFAULT_OUT,
        verbose: bool = False,
        dev: bool = False,
        types: dict[str, str] | None = None,
    ) -> str:
        """Configuration complète commentée (--gen-conf)."""
        target = target or self.default_target()
        model = self.default_model(target) if model is None else model
        return complete_template(target, model, out, verbose=verbose, dev=dev, types=types)

    def minimal_text(
        self,
        target: str | None = None,
        model: str | None = None,
        out: str = DEFAULT_OUT,
        verbose: bool = False,
        dev: bool = False,
        types: dict[str, str] | None = None,
    ) -> str:
        """Configuration minimale (--init) ; ``model`` None = absent du fichier."""
        target = target or self.default_target()
        return template(target, model, out, verbose=verbose, dev=dev, types=types)

    # ----- écriture -----

    def write_complete(self, path: str, **kwargs) -> str:
        write_text(path, self.complete_text(**kwargs))
        return path

    def write_minimal(self, path: str, **kwargs) -> str:
        write_text(path, self.minimal_text(**kwargs))
        return path
