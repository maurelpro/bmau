"""Configuration — arguments CLI, annuaire backend et fichier TOML.

Aucune I/O directe : tout passe par bm_utils.fileManag.
"""

from __future__ import annotations

import json
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from src.bm_utils.fileManag import join_path, parent_path, read_text, resolve_path

DEFAULT_CONF = "conf.toml"
BACKEND_INDEX = "Backend/res_Backend.json"
DEFAULT_OUT = "build/out"

# Section [types] : choix de la représentation concrète par famille de types.
# Valeurs autorisées au niveau du langage ; le backend déclare ensuite celles
# qu'il sait réellement produire dans describe().
INT_SIZES = (
    "int8_t", "int16_t", "int32_t", "int64_t",
    "uint8_t", "uint16_t", "uint32_t", "uint64_t",
)
FLOAT_SIZES = ("float_32", "float_64")
TIMER_INT_UNITS = ("INT_MS", "INT_SEC", "INT_MIN", "INT_H")
TYPES_DEFAULTS = {"int": "int16_t", "float": "float_32", "timer": "INT_MS"}
TYPES_OPTIONS = {
    "int": INT_SIZES,
    "float": FLOAT_SIZES,
    "timer": TIMER_INT_UNITS,
}


@dataclass(frozen=True)
class CliArgs:
    source: str | None = None
    conf: str = DEFAULT_CONF
    out: str | None = None
    init: bool = False
    interactive: bool = False
    force: bool = False
    dev: bool = False
    gen_conf: str | None = None
    install_backend: str | None = None
    backend_name: str | None = None
    backend_path: str | None = None
    install_default_backends: bool = False
    update: bool = False
    check_update: bool = False
    uninstall: bool = False
    unknown: tuple[str, ...] = ()


@dataclass(frozen=True)
class Config:
    target_name: str
    target_model: str | None
    folder: str
    out: str
    verbose: bool = False
    dev: bool = False
    log_file: str | None = None
    ide: dict[str, Any] | None = None
    types: dict[str, str] | None = None


def load_index() -> dict[str, Any]:
    """Lit l'annuaire des backends (seule source de vérité des targetName)."""
    return json.loads(read_text(BACKEND_INDEX))


def _fold(value: Any) -> str:
    return str(value).strip().lower()


def families(index: dict[str, Any]) -> list[str]:
    return list(index.get("automates", {}).keys())


def models_for(index: dict[str, Any], target_name: str) -> list[str]:
    entry = index.get("automates", {}).get(target_name, {})
    return list(entry.get("list_modelsAutomate", []))


def resolve_backend(
    index: dict[str, Any],
    target_name: str | None = None,
    model: str | None = None,
) -> tuple[str, dict[str, Any]]:
    """targetName (ou targetModel, insensible à la casse) → (clé annuaire, entrée)."""
    automates = index.get("automates", {})
    if target_name:
        for key, entry in automates.items():
            if (
                _fold(key) == _fold(target_name)
                or _fold(entry.get("targetName", "")) == _fold(target_name)
                or _fold(entry.get("folder", "")) == _fold(target_name)
            ):
                return key, entry
        raise ValueError(f"targetName inconnu : {target_name}")
    if model:
        for key, entry in automates.items():
            for candidate in entry.get("list_modelsAutomate", []):
                if _fold(candidate) == _fold(model):
                    return key, entry
        raise ValueError(f"modèle inconnu : {model}")
    default = index.get("default")
    if default not in automates:
        raise ValueError("backend par défaut absent de l'annuaire")
    return default, automates[default]


def _resolve_out(config_path: str, out: str) -> str:
    """Résout ``output.dir`` depuis le dossier du fichier de configuration."""
    if Path(out).is_absolute():
        return str(Path(out))
    base = parent_path(resolve_path(config_path))
    return join_path(base, out)


def load_output_dir(path: str, default: str = DEFAULT_OUT) -> str:
    """Lit ``[output] dir`` sans charger le backend ; chemin résolu."""
    data = tomllib.loads(read_text(path))
    out = str(data.get("output", {}).get("dir", default))
    return _resolve_out(path, out)


def load_dev_mode(path: str, default: bool = False) -> bool:
    """Lit ``[options] dev`` (alias ``developer_mode``) sans charger le backend."""
    try:
        data = tomllib.loads(read_text(path))
    except (OSError, ValueError):
        return default
    options = data.get("options", {})
    if "dev" in options:
        return bool(options.get("dev"))
    return bool(options.get("developer_mode", default))


def _log_file_value(options: dict[str, Any]) -> str | None:
    """Valeur [options] log : false/absent = None, true = bmau.log, texte = chemin."""
    raw = options.get("log", False)
    if raw is True:
        return "bmau.log"
    if isinstance(raw, str) and raw.strip() and raw.strip().lower() != "false":
        return raw.strip()
    return None


def resolve_types(data: dict[str, Any]) -> dict[str, str]:
    """Lit ``[types]`` et valide les valeurs contre TYPES_OPTIONS.

    Valeur absente = défaut de TYPES_DEFAULTS ; clé inconnue ou valeur hors
    liste = ValueError explicite (jamais de repli silencieux).
    """
    section = data.get("types", {})
    if not isinstance(section, dict):
        raise ValueError("[types] doit être une table TOML")
    resolved = dict(TYPES_DEFAULTS)
    for key, value in section.items():
        allowed = TYPES_OPTIONS.get(str(key))
        if allowed is None:
            raise ValueError(
                f"[types] clé inconnue : {key!r} (attendu {', '.join(TYPES_OPTIONS)})"
            )
        text = str(value).strip()
        if text not in allowed:
            raise ValueError(
                f"[types] {key} = {text!r} invalide (attendu {' | '.join(allowed)})"
            )
        resolved[str(key)] = text
    return resolved


def resolve_log_file(config_path: str, log_value: str | None) -> str | None:
    """Chemin du fichier journal, relatif au dossier du conf.toml s'il est relatif."""
    if not log_value:
        return None
    if Path(log_value).is_absolute():
        return str(Path(log_value))
    return join_path(parent_path(resolve_path(config_path)), log_value)


def load_log_file(path: str, default: bool = False) -> str | None:
    """Lit [options] log sans charger le backend ; chemin résolu (ou None)."""
    try:
        data = tomllib.loads(read_text(path))
    except (OSError, ValueError):
        return "bmau.log" if default else None
    options = data.get("options", {}) if isinstance(data, dict) else {}
    return resolve_log_file(path, _log_file_value(options if isinstance(options, dict) else {}))


def load_config(path: str, index: dict[str, Any] | None = None) -> Config:
    data = tomllib.loads(read_text(path))
    index = index or load_index()
    target = data.get("target", {})
    # targetName/targetModel canoniques ; ref_PLC/model acceptés en lecture (ancien format).
    target_name = target.get("targetName", target.get("ref_PLC"))
    model = target.get("targetModel", target.get("model"))
    family, entry = resolve_backend(index, target_name, model)
    output = data.get("output", {})
    options = data.get("options", {})
    return Config(
        target_name=family,
        target_model=str(model) if model is not None else None,
        folder=str(entry["folder"]),
        out=_resolve_out(path, str(output.get("dir", DEFAULT_OUT))),
        verbose=bool(options.get("verbose", False)),
        dev=bool(options.get("dev", options.get("developer_mode", False))),
        log_file=resolve_log_file(path, _log_file_value(options)),
        ide=dict(data.get("ide", {})) if isinstance(data.get("ide", {}), dict) else {},
        types=resolve_types(data),
    )


def load_backend_section(path: str, target_name: str) -> dict[str, Any]:
    data = tomllib.loads(read_text(path))
    return dict(data.get("backend", {}).get(target_name, {}))


def template(
    target_name: str,
    model: str | None,
    out: str,
    verbose: bool = False,
    dev: bool = False,
    types: dict[str, str] | None = None,
) -> str:
    values = dict(TYPES_DEFAULTS)
    values.update(types or {})
    lines = [
        "# Configuration bmau — générée par --init",
        "[target]",
        f'targetName = "{target_name}"',
    ]
    if model:
        lines.append(f'targetModel = "{model}"')
    lines.extend([
        "",
        "[output]",
        f'dir = "{out}"',
        "",
        "[options]",
        f"verbose = {str(bool(verbose)).lower()}",
        f"dev = {str(bool(dev)).lower()}",
        "log = false",
        "",
        f"[backend.{target_name}]",
        "",
        "[types]",
        f'int = "{values["int"]}"',
        f'float = "{values["float"]}"',
        f'timer = "{values["timer"]}"',
    ])
    return "\n".join(lines) + "\n"


def complete_template(
    target_name: str,
    model: str | None,
    out: str,
    verbose: bool = False,
    dev: bool = False,
    types: dict[str, str] | None = None,
) -> str:
    """Configuration complète commentée (--gen-conf) : toutes les options, valeurs par défaut."""
    values = dict(TYPES_DEFAULTS)
    values.update(types or {})
    lines = [
        "# Configuration bmau — générée par --gen-conf (toutes les options, défauts remplis)",
        "",
        "[target]",
        "# Backend cible : targetName ou dossier dans Backend/res_Backend.json (insensible à la casse).",
        f'targetName = "{target_name}"',
        "# Modèle de l'automate (optionnel : None/absent = défaut du backend).",
        f'targetModel = "{model}"' if model else "# targetModel = None",
        "",
        "[output]",
        "# Dossier de sortie, relatif au dossier de ce fichier s'il n'est pas absolu.",
        f'dir = "{out}"',
        "",
        "[options]",
        "# verbose : affiche la configuration retenue en fin de compilation.",
        f"verbose = {str(bool(verbose)).lower()}",
        "# dev : true = clés techniques du logger (MAIN, TRANS_BACKEND, ...) ;",
        "#       false = console « BMAU » face au nom du backend (ex. SIEMENS).",
        "#       La CLI --dev reste prioritaire sur cette valeur.",
        f"dev = {str(bool(dev)).lower()}",
        "# log : false = console seule ; true = journal dans bmau.log ;",
        "#       \"chemin.log\" = journal dans ce fichier (relatif au conf.toml).",
        "#       Le journal reçoit en plus de la console les mêmes messages.",
        "log = false",
        "",
        f"[backend.{target_name}]",
        "# Options propres au backend, transmises par handle_args (clés libres,",
        "# exemples Siemens via arguments --s7-<nom> <valeur> en CLI).",
        "# Aucune option backend par défaut : section volontairement vide.",
        "",
        "[ide]",
        "# Logiciel de développement cible pour les fichiers liés (table des symboles).",
        '# name = "STEP7" : génération de la table des symboles par le backend sélectionné.',
        'name = "STEP7"',
        "# sdf : true = générer la table des symboles avec la sortie.",
        "sdf = true",
        "# table_file : nom AVEC extension du fichier de table écrit dans le dossier de sortie ;",
        "# l'extension est vérifiée contre celles déclarées par le backend sélectionné.",
        'table_file = "symbols.sdf"',
        "",
        "[types]",
        "# Représentation concrète des familles de types, choisie par le projet.",
        "# Un backend peut n'en supporter qu'une partie : il le déclare dans describe()",
        "# (int_sizes, float_sizes, timer_int_units) et bmau demande alors la décision.",
        "# int   : " + " | ".join(INT_SIZES),
        f'int = "{values["int"]}"',
        "# float : " + " | ".join(FLOAT_SIZES),
        f'float = "{values["float"]}"',
        "# timer : " + " | ".join(TIMER_INT_UNITS) + " (orienteur timer -> entier)",
        f'timer = "{values["timer"]}"',
        "",
    ]
    return "\n".join(lines)


def config_exists(path: str) -> bool:
    """Existence sans accès fichier direct : on passe par read_text."""
    try:
        read_text(path)
    except OSError:
        return False
    return True
