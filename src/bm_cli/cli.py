"""CLI — arguments et questions interactives. Aucune logique métier."""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import platform
import re
import subprocess
import sys
import urllib.error
import urllib.request
from dataclasses import replace
from pathlib import Path

from src.bm_cli.config_builder import Cli_ConfigBuilder
from src.bm_core.config import (
    BACKEND_INDEX,
    CliArgs,
    DEFAULT_CONF,
    DEFAULT_OUT,
    config_exists,
    families,
    load_index,
    models_for,
)
from src.bm_utils.fileManag import (
    copy_file,
    copy_tree,
    ensure_dir,
    extract_tar_gz,
    extract_zip,
    is_dir,
    is_file,
    join_path,
    list_dir,
    make_temp_dir,
    path_exists,
    read_text,
    remove_dir,
    write_bytes,
    write_text,
)

# Version courante (à garder en phase avec packaging/bmau_entry.py VERSION).
CURRENT_VERSION = "1.0.0"
UPDATE_REPO = "maurelpro/bmau"


def parse_args(argv=None) -> CliArgs:
    parser = argparse.ArgumentParser(prog="bmau", description="Compilateur bm")
    parser.add_argument("source", nargs="?", help="fichier source .bm")
    parser.add_argument(
        "--conf", default=DEFAULT_CONF,
        help=f"fichier de configuration TOML (défaut : {DEFAULT_CONF})",
    )
    parser.add_argument(
        "--out", default=None,
        help="dossier de sortie (écrase output.dir de la configuration)",
    )
    parser.add_argument(
        "--init", action="store_true",
        help="écrire un fichier de configuration",
    )
    parser.add_argument(
        "--interactive", action="store_true",
        help="questions numérotées, avec --init",
    )
    parser.add_argument(
        "--force", action="store_true",
        help="écraser une configuration existante",
    )
    parser.add_argument(
        "--dev", action="store_true",
        help="mode développeur du logger (prioritaire sur [options] dev du conf.toml)",
    )
    parser.add_argument(
        "--gen-conf", "--genConf",
        dest="gen_conf",
        nargs="?",
        const=DEFAULT_CONF,
        default=None,
        metavar="FICHIER",
        help="générer une configuration complète commentée (défaut : conf.toml dans le dossier courant)",
    )
    parser.add_argument(
        "--install-backend",
        dest="install_backend",
        default=None,
        metavar="SOURCE",
        help="installer un backend bmau depuis un dossier ou un zip contenant plc_backend.py",
    )
    parser.add_argument(
        "--backend-name",
        dest="backend_name",
        default=None,
        metavar="NOM",
        help="nom d'installation du backend (défaut : nom du dossier source)",
    )
    parser.add_argument(
        "--backend-path", "--pathBackend",
        dest="backend_path",
        default=None,
        metavar="DOSSIER",
        help="tester un backend externe sans l'installer (dossier contenant plc_backend.py) ; sans fichier source, valide seulement le contrat",
    )
    parser.add_argument(
        "--install-default-backends", "--install-backends",
        dest="install_default_backends",
        action="store_true",
        help="installer les backends par défaut déclarés dans l'annuaire (champ source)",
    )
    parser.add_argument(
        "--update", action="store_true",
        help="mettre à jour bmau vers la dernière version publiée (binaire packagé uniquement)",
    )
    parser.add_argument(
        "--check-update", action="store_true",
        help="v?rifier seulement si une nouvelle version est disponible",
    )
    parser.add_argument(
        "--uninstall", action="store_true",
        help="d?sinstaller bmau de cette machine (supprime le binaire install? et nettoie le PATH utilisateur)",
    )
    ns, unknown = parser.parse_known_args(argv)
    return CliArgs(
        source=ns.source,
        conf=ns.conf,
        out=ns.out,
        init=ns.init,
        interactive=ns.interactive,
        force=ns.force,
        dev=ns.dev,
        gen_conf=ns.gen_conf,
        install_backend=ns.install_backend,
        backend_name=ns.backend_name,
        backend_path=ns.backend_path,
        install_default_backends=ns.install_default_backends,
        update=ns.update,
        check_update=ns.check_update,
        uninstall=ns.uninstall,
        unknown=tuple(unknown),
    )


def _has_option(argv: list[str], name: str) -> bool:
    return any(arg == name or arg.startswith(name + "=") for arg in argv)


def _absolute(value: str | None, base: Path) -> str | None:
    if value is None:
        return None
    path = Path(value).expanduser()
    if not path.is_absolute():
        path = base / path
    return str(path)


def resolve_main_relative_paths(
    args: CliArgs,
    argv: list[str],
    cwd: str | Path,
    default_conf: str | Path = DEFAULT_CONF,
) -> CliArgs:
    """Résout les chemins de la CLI par rapport au dossier du ``main.bm``.

    - ``source`` devient absolu (depuis le dossier d'invocation) ;
    - le dossier du ``main.bm`` devient la base des chemins relatifs ;
    - ``--conf`` explicite relatif -> ``<dossier_main>/<conf>`` ;
    - ``--out`` explicite relatif  -> ``<dossier_main>/<out>`` ;
    - ``--conf`` absent -> ``<dossier_main>/conf.toml`` s'il existe, sinon
      ``default_conf`` (configuration du bundle) ;
    - ``--backend-path``/``--pathBackend`` est un outil : un chemin relatif est
      résolu depuis le dossier d'invocation, pas depuis le ``main.bm``.
    """
    base_cwd = Path(cwd)
    explicit_conf = _has_option(argv, "--conf")
    explicit_out = _has_option(argv, "--out")

    source = _absolute(args.source, base_cwd)
    main_dir = Path(source).parent if source else base_cwd

    if explicit_conf:
        conf = _absolute(args.conf, main_dir)
    elif source and (main_dir / DEFAULT_CONF).is_file():
        conf = str(main_dir / DEFAULT_CONF)
    else:
        conf = str(default_conf)

    out = _absolute(args.out, main_dir) if explicit_out else args.out
    backend_path = _absolute(args.backend_path, base_cwd) if args.backend_path else None

    return replace(
        args,
        source=source,
        conf=conf,
        out=out,
        backend_path=backend_path,
    )



    print(title)
    for number, value in enumerate(options, 1):
        print(f"  {number}) {value}")
    raw = input(f"Choix [{default_index}] : ").strip() or str(default_index)
    if raw.isdigit() and 1 <= int(raw) <= len(options):
        return options[int(raw) - 1]
    return options[default_index - 1]


def ask_interactive() -> tuple[str, str | None, str, bool]:
    index = load_index()
    refs = families(index)
    ref = _choose("targetName :", refs, 1)
    models = models_for(index, ref)
    model = _choose(f"Modèle {ref} :", models, len(models)) if models else None
    out = input(f"Dossier de sortie [{DEFAULT_OUT}] : ").strip() or DEFAULT_OUT
    verbose = input("Verbose ? 1=oui 2=non [2] : ").strip() == "1"
    return ref, model, out, verbose


_BACKEND_CONTRACT = ("describe", "handle_args", "validate", "generate")
_BACKEND_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")


def _base_name(path: str) -> str:
    return re.split(r"[\\/]+", path.rstrip("\\/"))[-1]


def _find_backend_root(base: str) -> str | None:
    if is_file(join_path(base, "plc_backend.py")):
        return base
    try:
        entries = list_dir(base)
    except OSError:
        return None
    for entry in entries:
        candidate = join_path(base, entry)
        if is_dir(candidate) and is_file(join_path(candidate, "plc_backend.py")):
            return candidate
    return None


def _load_backend_contract(root: str, name: str) -> dict:
    """Charge plc_backend.py de la source et vérifie le contrat (4 fonctions).

    Le package Backend.<name> est enregistré temporairement sur la source
    pour que ses imports absolus Backend.<name>.* fonctionnent avant
    installation ; l'état de sys.modules est restauré ensuite.
    """
    import types

    module_path = join_path(root, "plc_backend.py")
    pkg_name = f"Backend.{name}"
    saved = {key: value for key, value in sys.modules.items() if key == pkg_name or key.startswith(pkg_name + ".")}
    added: list[str] = []
    try:
        pkg = types.ModuleType(pkg_name)
        pkg.__path__ = [root]  # type: ignore[attr-defined]
        sys.modules[pkg_name] = pkg
        added.append(pkg_name)
        spec = importlib.util.spec_from_file_location(f"{pkg_name}.plc_backend", module_path)
        if spec is None or spec.loader is None:
            raise ValueError("plc_backend.py illisible")
        module = importlib.util.module_from_spec(spec)
        before = set(sys.modules)
        spec.loader.exec_module(module)
        added.extend(key for key in sys.modules if key not in before)
        missing = [n for n in _BACKEND_CONTRACT if not callable(getattr(module, n, None))]
        if missing:
            raise ValueError(f"contrat backend incomplet : {', '.join(missing)}")
        try:
            data = module.describe()
        except Exception:
            data = {}
        return data if isinstance(data, dict) else {}
    finally:
        for key in added:
            sys.modules.pop(key, None)
        sys.modules.update(saved)


def _install_backend_root(root: str, name: str, force: bool, source_url: str | None = None) -> int:
    """Valide, copie et enregistre un backend déjà localisé (racine avec plc_backend.py)."""
    if not _BACKEND_NAME_RE.match(name):
        print(f"erreur : nom de backend invalide : {name!r}", file=sys.stderr)
        return 2
    target = join_path("Backend", name)
    if path_exists(target) and not force:
        print(f"backend déjà installé : {target} (utiliser --force)")
        return 2
    try:
        describe = _load_backend_contract(root, name)
    except Exception as exc:
        print(f"erreur : backend refusé : {exc}", file=sys.stderr)
        return 2
    try:
        if path_exists(target):
            remove_dir(target)
        copy_tree(root, target)

        index = json.loads(read_text(BACKEND_INDEX))
        automates = index.setdefault("automates", {})
        existing = automates.get(name, {}) if isinstance(automates.get(name, {}), dict) else {}
        entry = {
            "targetName": existing.get("targetName") or describe.get("targetName") or describe.get("name_plc") or name,
            "folder": name,
            "list_modelsAutomate": describe.get("models") or existing.get("list_modelsAutomate", []),
        }
        source_value = source_url or existing.get("source")
        if source_value:
            entry["source"] = source_value
        automates[name] = entry
        if index.get("default") not in automates:
            index["default"] = name
        write_text(BACKEND_INDEX, json.dumps(index, indent=4, ensure_ascii=False) + "\n")
    except (OSError, ValueError) as exc:
        print(f"erreur : installation du backend impossible : {exc}", file=sys.stderr)
        return 2

    print(f"backend installé : {name} ({target})")
    print(f'sélection : targetName = "{name}" dans [target] de votre conf.toml')
    return 0


def handle_install_backend(args: CliArgs) -> int:
    """Installe un backend bmau (dossier ou zip avec plc_backend.py) dans Backend/."""
    source = args.install_backend or ""
    staging: str | None = None
    try:
        is_zip = is_file(source) and source.lower().endswith(".zip")
        if is_zip:
            stem = _base_name(source)[:-4]
            staging = join_path("Backend", f".install-{stem}-tmp")
            remove_dir(staging)
            ensure_dir(staging)
            extract_zip(source, staging)
            root = _find_backend_root(staging)
            default_name = stem
        elif is_dir(source):
            root = _find_backend_root(source)
            default_name = _base_name(root) if root else ""
        else:
            print(f"erreur : source backend introuvable : {source}", file=sys.stderr)
            return 2
        if root is None:
            print("erreur : plc_backend.py introuvable dans la source", file=sys.stderr)
            return 2

        name = args.backend_name or default_name
        return _install_backend_root(root, name, args.force)
    except (OSError, ValueError) as exc:
        print(f"erreur : installation du backend impossible : {exc}", file=sys.stderr)
        return 2
    finally:
        if staging:
            remove_dir(staging)


def handle_install_default_backends(args: CliArgs) -> int:
    """Installe les backends par défaut déclarés dans l'annuaire (champ source)."""
    index = json.loads(read_text(BACKEND_INDEX))
    automates = index.get("automates", {}) if isinstance(index, dict) else {}
    defaults = [
        (key, entry)
        for key, entry in automates.items()
        if isinstance(entry, dict) and entry.get("source")
    ] if isinstance(automates, dict) else []
    if not defaults:
        print("aucun backend par défaut configuré dans l'annuaire")
        return 0

    failed = False
    for key, entry in defaults:
        source = str(entry["source"])
        name = str(entry.get("folder") or key)
        print(f"backend par défaut : {entry.get('targetName', key)} ({source})")
        staging: str | None = None
        try:
            if "://" in source or source.lower().endswith(".zip"):
                url = source if source.lower().endswith(".zip") else (
                    source.rstrip("/").removesuffix(".git") + "/archive/refs/heads/main.zip"
                )
                staging = join_path("Backend", f".install-{name}-tmp")
                remove_dir(staging)
                ensure_dir(staging)
                archive = join_path(staging, "archive.zip")
                write_bytes(archive, _download_bytes(url))
                extract_zip(archive, staging)
                root = _find_backend_root(staging)
            else:
                root = _find_backend_root(source)
            if root is None:
                print(f"erreur : plc_backend.py introuvable pour {name} ({source})", file=sys.stderr)
                failed = True
                continue
            if _install_backend_root(root, name, args.force, source_url=source) != 0:
                failed = True
        except Exception as exc:
            print(f"erreur : backend par défaut {name} impossible ({exc})", file=sys.stderr)
            failed = True
        finally:
            if staging:
                remove_dir(staging)
    return 1 if failed else 0


def _version_tuple(text: str) -> tuple[int, ...]:
    parts: list[int] = []
    for chunk in re.split(r"[.\-+_]", text.strip().lstrip("vV")):
        match = re.match(r"\d+", chunk)
        parts.append(int(match.group()) if match else 0)
    return tuple(parts) or (0,)


def _update_asset() -> str | None:
    machine = platform.machine().lower()
    if sys.platform.startswith("win"):
        return "bmau-windows-x64.zip"
    if sys.platform.startswith("linux"):
        return "bmau-linux-x86_64.tar.gz" if machine in ("x86_64", "amd64") else None
    if sys.platform == "darwin":
        if machine in ("arm64", "aarch64"):
            return "bmau-macos-arm64.tar.gz"
        if machine in ("x86_64", "amd64"):
            return "bmau-macos-x86_64.tar.gz"
    return None


def _download_bytes(url: str) -> bytes:
    request = urllib.request.Request(url, headers={"User-Agent": f"bmau-update/{CURRENT_VERSION}"})
    with urllib.request.urlopen(request, timeout=30) as response:
        return response.read()


def _ps_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def handle_update(args: CliArgs, current_version: str = CURRENT_VERSION) -> int:
    """Met à jour le binaire packagé depuis la dernière release publiée (dépôt BMAU_REPO)."""
    repo = os.environ.get("BMAU_REPO") or UPDATE_REPO
    asset = _update_asset()
    if asset is None:
        print("erreur : plateforme non supportée pour la mise à jour automatique", file=sys.stderr)
        return 2
    try:
        release = json.loads(
            _download_bytes(f"https://api.github.com/repos/{repo}/releases/latest").decode("utf-8")
        )
    except Exception as exc:
        print(f"erreur : vérification de mise à jour impossible ({exc})", file=sys.stderr)
        return 1
    latest = str(release.get("tag_name") or "").lstrip("vV")
    if not latest or _version_tuple(latest) <= _version_tuple(current_version):
        print(f"bmau est déjà à jour ({current_version})")
        return 0
    print(f"nouvelle version disponible : {latest} (actuelle : {current_version})")
    if args.check_update:
        return 0
    if not getattr(sys, "frozen", False):
        print(
            "mode source : mise à jour automatique désactivée — "
            "téléchargez la nouvelle version publiée ou mettez à jour le dépôt",
            file=sys.stderr,
        )
        return 1

    url = None
    for entry in release.get("assets", []) if isinstance(release.get("assets"), list) else []:
        if isinstance(entry, dict) and entry.get("name") == asset:
            url = entry.get("browser_download_url")
            break
    if not url:
        url = f"https://github.com/{repo}/releases/latest/download/{asset}"

    tmp = make_temp_dir("bmau-update-")
    detached = False
    try:
        data = _download_bytes(url)
        sums_url = f"https://github.com/{repo}/releases/latest/download/SHA256SUMS"
        try:
            sums = _download_bytes(sums_url).decode("utf-8", "replace")
        except Exception as exc:
            print(f"erreur : sommes de contrôle indisponibles ({exc})", file=sys.stderr)
            return 1
        expected = next(
            (line.split()[0].lower() for line in sums.splitlines() if line.strip().endswith(asset)),
            None,
        )
        if not expected or hashlib.sha256(data).hexdigest().lower() != expected:
            print("erreur : contrôle SHA256 en échec, mise à jour refusée", file=sys.stderr)
            return 1

        archive = join_path(tmp, asset)
        write_bytes(archive, data)
        extract_dir = join_path(tmp, "extract")
        ensure_dir(extract_dir)
        if asset.endswith(".zip"):
            extract_zip(archive, extract_dir)
            exe_name = "bmau.exe"
        else:
            extract_tar_gz(archive, extract_dir)
            exe_name = "bmau"
        candidates = [join_path(extract_dir, exe_name)]
        try:
            candidates += [join_path(extract_dir, name, exe_name) for name in list_dir(extract_dir)]
        except OSError:
            pass
        new_exe = next((c for c in candidates if is_file(c)), None)
        if new_exe is None:
            print("erreur : binaire introuvable dans la release téléchargée", file=sys.stderr)
            return 1

        target = sys.executable
        if sys.platform.startswith("win"):
            script = join_path(tmp, "update.ps1")
            lines = [
                f"$src = {_ps_quote(new_exe)}",
                f"$dst = {_ps_quote(target)}",
                f"while (Get-Process -Id {os.getpid()} -ErrorAction SilentlyContinue) {{ Start-Sleep -Milliseconds 200 }}",
                "Copy-Item -LiteralPath $src -Destination $dst -Force",
                f"Remove-Item -LiteralPath {_ps_quote(extract_dir)} -Recurse -Force -ErrorAction SilentlyContinue",
                f"Remove-Item -LiteralPath {_ps_quote(archive)} -Force -ErrorAction SilentlyContinue",
            ]
            write_text(script, "\r\n".join(lines) + "\r\n")
            flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0
            )
            subprocess.Popen(
                ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script],
                creationflags=flags,
                close_fds=True,
            )
            detached = True
            print(f"mise à jour vers {latest} démarrée : relancez bmau dans quelques secondes")
            return 0

        copy_file(new_exe, target)
        print(f"bmau mis à jour vers {latest}")
        return 0
    except Exception as exc:
        print(f"erreur : mise à jour impossible ({exc})", file=sys.stderr)
        return 1
    finally:
        if not detached:
            remove_dir(tmp)




def handle_uninstall(args: CliArgs) -> int:
    """D?sinstalle bmau (binaire install?) et nettoie le PATH utilisateur Windows."""
    if not getattr(sys, "frozen", False):
        print(
            "mode source : d?sinstallation automatique d?sactiv?e. "
            "Supprimez manuellement le dossier d'installation bmau et son entr?e PATH.",
            file=sys.stderr,
        )
        return 1

    exe = Path(sys.executable).resolve()
    install_dir = exe.parent
    print(f"bmau d?tect? : {exe}")
    print(f"Dossier d'installation : {install_dir}")
    answer = input("Confirmer la d?sinstallation ? [o/N] : ").strip().lower()
    if answer not in ("o", "oui", "y", "yes"):
        print("D?sinstallation annul?e.")
        return 0

    if sys.platform.startswith("win"):
        # Nettoie le PATH utilisateur
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment", 0, winreg.KEY_READ) as k:
                try:
                    user_path, _ = winreg.QueryValueEx(k, "Path")
                except FileNotFoundError:
                    user_path = ""
            parts = [p for p in user_path.split(";") if p and Path(p).resolve() != install_dir]
            new_path = ";".join(parts)
            if new_path != user_path:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Environment", 0, winreg.KEY_SET_VALUE) as k:
                    winreg.SetValueEx(k, "Path", 0, winreg.REG_EXPAND_SZ, new_path)
                print("Entr?e PATH utilisateur supprim?e.")
            else:
                print("Aucune entr?e PATH utilisateur ? nettoyer.")
        except Exception as exc:
            print(f"avertissement : nettoyage PATH impossible ({exc})", file=sys.stderr)

        # Auto-suppression diff?r?e (exe verrouill?)
        tmp = make_temp_dir("bmau-uninstall-")
        script = join_path(tmp, "uninstall.ps1")
        lines = [
            "Start-Sleep -Seconds 2",
            f"Remove-Item -LiteralPath {_ps_quote(str(install_dir))} -Recurse -Force -ErrorAction SilentlyContinue",
            f"Remove-Item -LiteralPath {_ps_quote(tmp)} -Recurse -Force -ErrorAction SilentlyContinue",
        ]
        write_text(script, "\r\n".join(lines) + "\r\n")
        flags = getattr(subprocess, "DETACHED_PROCESS", 0) | getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
        subprocess.Popen(
            ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", script],
            creationflags=flags,
            close_fds=True,
        )
        print("D?sinstallation programm?e. Fermez ce terminal puis rouvrez-en un nouveau.")
        return 0

    # Linux/macOS
    try:
        remove_dir(str(install_dir))
        print(f"Dossier supprim? : {install_dir}")
        print("Si bmau a ?t? ajout? au PATH dans ~/.bashrc/~/.zshrc, retirez cette ligne manuellement.")
        return 0
    except Exception as exc:
        print(f"erreur : suppression impossible ({exc})", file=sys.stderr)
        return 1
def handle_gen_conf(args: CliArgs) -> int:
    """Génère la configuration complète commentée dans le fichier demandé."""
    target = args.gen_conf or DEFAULT_CONF
    if config_exists(target) and not args.force:
        print(f"configuration déjà présente : {target} (utiliser --force)")
        return 2
    builder = Cli_ConfigBuilder()
    builder.write_complete(target, out=DEFAULT_OUT, dev=args.dev)
    print(f"configuration complète écrite : {target}")
    return 0


def handle_init(args: CliArgs) -> int:
    if config_exists(args.conf) and not args.force:
        print(f"configuration déjà présente : {args.conf} (utiliser --force)")
        return 2
    builder = Cli_ConfigBuilder()
    if args.interactive:
        ref, model, out, verbose = ask_interactive()
        builder.write_minimal(args.conf, target=ref, model=model, out=out, verbose=verbose, dev=args.dev)
    else:
        builder.write_minimal(args.conf, model=None, out=DEFAULT_OUT, dev=args.dev)
    print(f"configuration écrite : {args.conf}")
    return 0
