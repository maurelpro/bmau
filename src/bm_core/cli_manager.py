"""CliManager — accès du backend à la configuration et questions à l'utilisateur.

Expose une vue dictionnaire de la configuration retenue (``get_config`` /
``as_dict``) et une méthode ``ask_user`` pour les conflits que seul l'utilisateur
peut trancher (type non supporté par la cible, cible contradictoire...).

Aucun choix silencieux : hors terminal interactif, ``ask_user`` n'accepte une
réponse que si elle est unique ou si un défaut explicite est fourni ; sinon il
lève ``ValueError`` avec la liste des choix.
"""

from __future__ import annotations

import sys
from typing import Any, Callable, Iterable


class CliManager:
    """Configuration utilisateur + questions interactives, injectables au backend."""

    def __init__(
        self,
        config: dict[str, Any] | None = None,
        input_fn: Callable[[str], str] | None = None,
        output_fn: Callable[[str], Any] | None = None,
        interactive: bool | None = None,
    ) -> None:
        self._config: dict[str, Any] = dict(config or {})
        self._input = input_fn or input
        self._output = output_fn or (lambda text: print(text))
        self._interactive = interactive

    # ----- configuration -----

    def get_config(self, key: str | None = None, default: Any = None) -> Any:
        """Valeur de configuration (toute la table si ``key`` est None)."""
        if key is None:
            return dict(self._config)
        return self._config.get(key, default)

    def set_config(self, key: str, value: Any) -> None:
        self._config[key] = value

    def as_dict(self) -> dict[str, Any]:
        """Copie superficielle de la configuration, pour lecture par le backend."""
        return dict(self._config)

    # ----- interactions -----

    def is_interactive(self) -> bool:
        if self._interactive is not None:
            return bool(self._interactive)
        stream = getattr(sys, "stdin", None)
        return bool(getattr(stream, "isatty", lambda: False)())

    def ask_user(
        self,
        message: str,
        choices: Iterable[str],
        default: str | None = None,
    ) -> str:
        """Demande un choix parmi ``choices`` et le retourne.

        - un seul choix : il est retenu sans question (aucune ambiguïté) ;
        - hors terminal interactif : ``default`` s'il est fourni, sinon
          ``ValueError`` (jamais de choix silencieux parmi plusieurs options) ;
        - terminal interactif : menu numéroté ; réponse vide = ``default``
          s'il est fourni, sinon la question est reposée ; fin d'entrée sans
          défaut = ``ValueError`` (aucun repli silencieux).
        """
        ordered = [str(choice) for choice in choices]
        if not ordered:
            raise ValueError(f"aucun choix disponible pour : {message}")
        if len(ordered) == 1:
            return ordered[0]

        if not self.is_interactive():
            if default is not None and str(default) in ordered:
                return str(default)
            raise ValueError(
                f"{message} — choix requis parmi {ordered} (aucun terminal interactif)"
            )

        self._output(message)
        for index, choice in enumerate(ordered, start=1):
            marker = " (défaut)" if default is not None and choice == str(default) else ""
            self._output(f"  {index}. {choice}{marker}")
        fallback = str(default) if default is not None and str(default) in ordered else None

        while True:
            try:
                raw = self._input(f"choix [1-{len(ordered)}] ({fallback or '?'}) : ").strip()
            except EOFError:
                if fallback is not None:
                    return fallback
                raise ValueError(
                    f"{message} — fin d'entrée sans réponse ; choix requis parmi {ordered}"
                ) from None
            if not raw:
                if fallback is not None:
                    return fallback
                self._output("réponse requise : tape un numéro ou le nom du choix")
                continue
            if raw.isdigit() and 1 <= int(raw) <= len(ordered):
                return ordered[int(raw) - 1]
            if raw in ordered:
                return raw
            self._output(f"réponse invalide : {raw!r}")
