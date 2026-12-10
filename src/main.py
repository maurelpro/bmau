"""Point d'entrée : la CLI récupère les arguments puis appelle le core."""

import sys
from dataclasses import replace
from pathlib import Path

from src.bm_cli.cli import (
    handle_init,
    handle_install_default_backends,
    handle_update,
    handle_uninstall,
    parse_args,
    resolve_main_relative_paths,
)
from src.bm_core.config import DEFAULT_CONF
from src.bm_core.core import Core
from src.bm_logger.key_const import MAIN, PARSER
from src.bm_logger.logger import Logger
from src.bm_text.text import EXAMPLES_DIR, list_projects, run_source

ROOT = Path(__file__).resolve().parents[1]


def main(argv=None) -> int:
    logger = Logger(MAIN)
    logger.notice("Logger initialise")
    Logger(PARSER).disable_notice()
    argv = list(sys.argv[1:] if argv is None else argv)
    args = parse_args(argv)
    if args.init:
        return handle_init(args)
    if args.uninstall:
        return handle_uninstall(args)
    if args.update or args.check_update:
        return handle_update(args)
    if args.install_default_backends:
        return handle_install_default_backends(args)

    projects = list_projects()
    if not projects:
        print(f"aucun projet dans {EXAMPLES_DIR}/", file=sys.stderr)
        return 1

    result = 0
    for name in projects:
        source = str(ROOT / EXAMPLES_DIR / name / "main.bm")
        # Le dossier du main.bm devient la base des chemins relatifs.
        run_args = resolve_main_relative_paths(
            replace(args, source=source), argv, Path.cwd(), DEFAULT_CONF
        )
        print(f"=== {name} ===")

        summary = run_source(
            source, out_dir=run_args.out, conf=run_args.conf, log=False
        )
        if summary["blocking"]:
            result = result or 1

        code = Core().run(run_args)
        if code != 0 and result == 0:
            result = code
    return result


if __name__ == "__main__":
    sys.exit(main())
