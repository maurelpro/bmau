"""Core — orchestration. Ne connaît ni sys.argv ni argparse."""

from __future__ import annotations

import importlib
import re
import sys
import types
from dataclasses import replace

from src.bm_cli.config_builder import Cli_ConfigBuilder
from src.bm_core.cli_manager import CliManager
from src.bm_core.config import (
    CliArgs,
    load_backend_section,
    load_config,
    load_index,
)
from src.bm_logger.diagnostic import DiagnosticBoard, has_blocking
from src.bm_logger.key_const import CORE
from src.bm_logger.logger import Logger
from src.bm_parser.parser import Parser
from src.bm_uid import kind_node as KN
from src.bm_utils.fileManag import is_file, join_path, read_text, resolve_path
from src.bm_utils.reg_values import RegValues, UID_NOT_EXIST

BACKEND_ROOT = "Backend"
BACKEND_FILE = "plc_backend.py"
MODULE_FILE = BACKEND_FILE[:-3]
REQUIRED_FUNCTIONS = ("describe", "handle_args", "validate", "generate")

# Correspondance [types] -> clé déclarée par le backend dans describe().
_TYPE_DECLARATIONS = {
    "int": "int_sizes",
    "float": "float_sizes",
    "timer": "timer_int_units",
}


class Core:
    def __init__(self):
        self.last_config = None
        self.last_backend: dict = {}
        self.last_project = None
        self._backend_family = ""

    def check_adressFormat(self, let_node) -> tuple[bool, str]:
        """Vérifie la forme d'une adresse de LetVarNode, côté core."""
        if getattr(let_node, "uid_node", None) != KN.UID_LET_VAR_NODE:
            return False, "nœud let attendu"
        address = getattr(let_node, "uid_address", UID_NOT_EXIST)
        if address == UID_NOT_EXIST:
            return False, "adresse absente"
        text = RegValues.get_value(address).strip().strip("\"'")
        if not re.fullmatch(r"[A-Za-z][A-Za-z0-9]*(?:\.\d+)?", text):
            return False, f"adresse invalide : {text!r}"
        return True, ""

    def _resolve_types_with_backend(
        self,
        types: dict[str, str],
        described: dict,
        cli_manager: CliManager,
    ) -> dict[str, str]:
        """Vérifie [types] contre les tailles réellement supportées par le backend.

        Une valeur non supportée n'est jamais remplacée en silence : elle est
        soumise à ``ask_user`` (terminal) ou rejetée avec un message clair
        (hors terminal), via ``ValueError`` remontée par l'appelant.
        """
        resolved = dict(types)
        if not isinstance(described, dict):
            return resolved
        logger = Logger(CORE)
        for family, declared_key in _TYPE_DECLARATIONS.items():
            declared = described.get(declared_key)
            if not declared:
                continue
            allowed = [str(value) for value in declared]
            current = resolved.get(family)
            if current in allowed:
                continue
            choice = cli_manager.ask_user(
                f"type [{family}] {current!r} non supporté par la cible "
                f"(supportés : {', '.join(allowed)})",
                allowed,
            )
            resolved[family] = choice
            logger.notice(f"type [{family}] retenu : {choice} (cible : {current!r} non supporté)")
        return resolved

    def _load_backend(self, folder: str):
        """Localise le dossier, vérifie le pont et son contrat ; sinon None."""
        path = join_path(BACKEND_ROOT, folder, BACKEND_FILE)
        try:
            read_text(path)
        except OSError as exc:
            print(f"backend introuvable : {path} ({exc.strerror})", file=sys.stderr)
            return None

        try:
            backend = importlib.import_module(f"Backend.{folder}.{MODULE_FILE}")
        except ImportError as exc:
            print(f"import backend impossible : {folder} ({exc})", file=sys.stderr)
            return None

        missing = [
            name for name in REQUIRED_FUNCTIONS
            if not callable(getattr(backend, name, None))
        ]
        if missing:
            print(f"contrat backend incomplet : {', '.join(missing)}", file=sys.stderr)
            return None
        return backend

    def _load_backend_from_path(self, path: str):
        """Charge un backend externe sans l'installer (package temporaire).

        Le dossier doit contenir plc_backend.py ; le nom du package est
        Backend.<nom du dossier>, enregistré avec __path__ sur ce dossier
        pour que ses imports absolus Backend.<nom>.* y résolvent. Dans un
        processus déjà chargé, un module Backend.<nom> existant est réutilisé :
        relancer le processus pour tester un autre chemin.
        """
        root = resolve_path(path)
        folder = re.split(r"[\\/]+", root.rstrip("\\/"))[-1]
        module_file = join_path(root, MODULE_FILE + ".py")
        if not is_file(module_file):
            print(f"backend introuvable : {module_file}", file=sys.stderr)
            return None
        pkg_name = f"Backend.{folder}"
        if pkg_name not in sys.modules:
            pkg = types.ModuleType(pkg_name)
            pkg.__path__ = [root]  # type: ignore[attr-defined]
            sys.modules[pkg_name] = pkg
        try:
            backend = importlib.import_module(f"{pkg_name}.{MODULE_FILE}")
        except Exception as exc:
            print(f"import backend impossible : {root} ({exc})", file=sys.stderr)
            return None
        missing = [
            name for name in REQUIRED_FUNCTIONS
            if not callable(getattr(backend, name, None))
        ]
        if missing:
            print(f"contrat backend incomplet : {', '.join(missing)}", file=sys.stderr)
            return None
        self._backend_family = folder
        return backend

    def test_backend(self, path: str) -> int:
        """Valide un backend externe sans l'installer (contrat + describe)."""
        backend = self._load_backend_from_path(path)
        if backend is None:
            return 1
        try:
            describe = backend.describe()
        except Exception as exc:
            print(f"describe() impossible : {exc}", file=sys.stderr)
            return 1
        print(f"backend testé : {resolve_path(path)}")
        print(f"contrat OK : {', '.join(REQUIRED_FUNCTIONS)}")
        print(f"describe : {describe}")
        return 0

    def run(self, args: CliArgs) -> int:
        DiagnosticBoard.reset()
        if not args.source:
            print("erreur : fichier source manquant", file=sys.stderr)
            return 2

        try:
            index = load_index()
            config = load_config(args.conf, index)
        except (OSError, ValueError) as exc:
            print(f"erreur de configuration : {exc}", file=sys.stderr)
            return 1

        if args.out:
            config = replace(config, out=args.out)
        Logger.set_dev_mode(bool(config.dev or args.dev))
        Logger.set_log_file(config.log_file)

        self._backend_family = config.target_name
        if args.backend_path:
            backend = self._load_backend_from_path(args.backend_path)
        else:
            backend = self._load_backend(config.folder)
        if backend is None:
            return 1

        try:
            described = backend.describe()
        except Exception:
            described = {}

        # Configuration utilisateur exposée au backend + questions interactives.
        types = dict(config.types or {})
        cli_manager = CliManager({
            "targetName": config.target_name,
            "targetModel": config.target_model,
            "out": config.out,
            "dev": bool(config.dev),
            "verbose": bool(config.verbose),
            "ide": dict(config.ide or {}),
            "types": types,
        })
        try:
            types = self._resolve_types_with_backend(types, described, cli_manager)
        except ValueError as exc:
            print(f"types incompatibles avec la cible : {exc}", file=sys.stderr)
            return 2
        cli_manager.set_config("types", types)

        # Extension de la table des symboles vérifiée contre le backend sélectionné.
        ide_cfg = config.ide or {}
        if ide_cfg.get("sdf"):
            table_file = str(ide_cfg.get("table_file") or ide_cfg.get("sdf_file") or "symbols.sdf")
            ext = "." + table_file.rsplit(".", 1)[-1].lower() if "." in table_file else ""
            declared = None
            if isinstance(described, dict):
                declared = described.get("table_extensions")
            if declared is not None and ext not in [str(e).lower() for e in declared]:
                print(
                    f"extension de table non supportée par le backend {config.target_name} : {table_file!r}",
                    file=sys.stderr,
                )
                return 2

        try:
            section = load_backend_section(args.conf, config.target_name)
            backend_cfg = backend.handle_args(list(args.unknown), section)
        except (OSError, ValueError) as exc:
            print(f"arguments backend refusés : {exc}", file=sys.stderr)
            return 2

        resolved = {
            "targetName": config.target_name,
            "targetModel": config.target_model or backend_cfg.get("targetModel") or backend_cfg.get("model"),
            "ref_PLC": config.target_name,
            "model": config.target_model or backend_cfg.get("model"),
            **backend_cfg,
            "ide": config.ide or {},
            "types": dict(types),
            "cli_manager": cli_manager,
            "config_builder": Cli_ConfigBuilder(),
        }
        ok, message = backend.validate(resolved)
        if not ok:
            print(f"configuration backend invalide : {message}", file=sys.stderr)
            return 2

        parser = Parser(self)
        try:
            project = parser.parse_project(args.source)
        except OSError as exc:
            print(f"lecture impossible : {exc}", file=sys.stderr)
            return 1

        diagnostics = parser.get_allDiagnostic()
        if has_blocking(diagnostics):
            DiagnosticBoard.flush()
            return 1

        resolved["tree_project"] = project
        try:
            backend.generate(resolved, config.out)
        except ValueError:
            # Les diagnostics backend sont déjà dans le board (Analyser/Transformer).
            DiagnosticBoard.flush()
            return 1
        except OSError as exc:
            print(f"écriture impossible : {exc}", file=sys.stderr)
            DiagnosticBoard.flush()
            return 1

        self.last_config = config
        self.last_backend = resolved
        self.last_project = project
        print(
            f"source={args.source} targetName={config.target_name} "
            f"folder={config.folder} targetModel={resolved['targetModel']} "
            f"out={config.out} backend={backend_cfg} types={resolved['types']}"
        )
        if config.verbose:
            print(f"configuration : {args.conf}")
        DiagnosticBoard.flush()
        return 0
