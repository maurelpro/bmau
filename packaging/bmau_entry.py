"""Installed bmau entry point.

This wrapper stays outside ``src/`` so the compiler modules keep their
project-root assumptions. It locates bundled resources (conf template),
converts user paths to absolute paths, and then delegates to the existing CLI
and ``Core`` pipeline.
"""

from __future__ import annotations

import os
import sys
from dataclasses import replace
from pathlib import Path

VERSION = "1.0.0"


def _bundle_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
    return Path(__file__).resolve().parent.parent


def _absolute(value: str | None, base: Path) -> str | None:
    if value is None:
        return None
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return str(path)


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    if "--version" in argv or "-V" in argv:
        print(f"bmau {VERSION}")
        return 0

    user_cwd = Path.cwd()
    bundle = _bundle_root()

    # Core and config use paths relative to the project root. The installed
    # binary keeps that root in its bundle; user paths stay relative to the
    # directory where the user invoked bmau.
    os.chdir(bundle)
    if str(bundle) not in sys.path:
        sys.path.insert(0, str(bundle))

    from src.bm_cli.cli import (
        handle_gen_conf,
        handle_init,
        handle_install_backend,
        handle_install_default_backends,
        handle_update,
    handle_uninstall,
        parse_args,
        resolve_main_relative_paths,
    )
    from src.bm_core.core import Core
    from src.bm_logger.key_const import MAIN, PARSER
    from src.bm_logger.logger import Logger

    args = parse_args(argv)

    default_conf = (user_cwd / "conf.toml") if args.init else (bundle / "conf.toml")
    args = resolve_main_relative_paths(args, argv, user_cwd, default_conf)

    from src.bm_core.config import load_dev_mode, load_log_file

    Logger.set_dev_mode(bool(args.dev or load_dev_mode(args.conf)))
    Logger.set_log_file(load_log_file(args.conf))
    logger = Logger(MAIN)
    logger.notice("Logger initialise")
    Logger(PARSER).disable_notice()


    if args.gen_conf is not None:
        gen_target = _absolute(args.gen_conf, user_cwd) or args.gen_conf
        return handle_gen_conf(replace(args, gen_conf=gen_target))

    if args.install_backend is not None:
        backend_source = _absolute(args.install_backend, user_cwd) or args.install_backend
        return handle_install_backend(replace(args, install_backend=backend_source))

    if args.backend_path and not args.source:
        backend_test_path = _absolute(args.backend_path, user_cwd) or args.backend_path
        return Core().test_backend(backend_test_path)

    if args.install_default_backends:
        return handle_install_default_backends(args)

    if args.uninstall:
        return handle_uninstall(args)
    if args.update or args.check_update:
        return handle_update(args, VERSION)

    if args.init:
        return handle_init(args)

    if not args.source:
        print("erreur : fichier source manquant", file=sys.stderr)
        print(
            "usage : bmau <fichier.bm> [--conf conf.toml] [--out dossier]",
            file=sys.stderr,
        )
        return 2

    return Core().run(args)


if __name__ == "__main__":
    raise SystemExit(main())
