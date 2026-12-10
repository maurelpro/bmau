"""init_compiler — fait TOUTES les initialisations du compilateur.

C'est le seul endroit qui :
  1. charge BM_TOKEN_MAP (scripts/map_Token.py) ;
  2. initialise RegValues (list_str / list_uid) ;
  3. génère src/bm_uid/kind_tok.py, uid_tok.py et tokUid_map.py.

Ne jamais éditer les fichiers générés à la main.
"""

FOLDER_UID = "src/bm_uid"

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.map_Token import BM_TOKEN_MAP
from src.bm_utils.fileManag import join_path, write_text
from src.bm_utils.reg_values import RegValues

HEADER = (
    "# Do NOT EDIT. Auto-generated.\n"
    "# Source: BM_TOKEN_MAP (scripts/map_Token.py)\n"
    "# Genere par scripts/init_compiler.py\n\n"
)


def init_registry():
    """Enregistre tous les tokens statiques dans RegValues."""
    return RegValues.initRegister(BM_TOKEN_MAP)


def gen_uid_files(output_dir=None):
    """(Re)génère kind_tok.py et uid_tok.py à partir de BM_TOKEN_MAP."""
    if output_dir is None:
        output_dir = str(ROOT)

    kinds = list(BM_TOKEN_MAP.keys())
    all_uids = [
        (kind, uid_name)
        for kind, entries in BM_TOKEN_MAP.items()
        for uid_name in entries
    ]

    width = max(len(kind) for kind in kinds)
    lines = [HEADER]
    for idx, kind in enumerate(kinds):
        lines.append(f"{kind:<{width}} = {idx}\n")
    write_text(join_path(output_dir, "kind_tok.py"), "".join(lines))

    # Un meme UID_name peut apparaitre dans plusieurs kinds : une seule
    # definition, avec la valeur unique donnee par RegValues.
    uid_names = list(dict.fromkeys(uid_name for _, uid_name in all_uids))
    width = max(len(uid) for uid in uid_names)
    lines = [HEADER]
    for uid_name in uid_names:
        lines.append(f"{uid_name:<{width}} = {RegValues.get(uid_name)}\n")
    write_text(join_path(output_dir, "uid_tok.py"), "".join(lines))

    print(f" kind_tok.py généré ({len(kinds)} kinds)")
    print(f" uid_tok.py généré ({len(uid_names)} UIDs)")


def gen_tokUid_map(output_dir=None):
    """Génère tokUid_map.py : une liste d'UID par kind, dans l'ordre du map.

    La première liste correspond à BM_KEYWORD. Un même UID peut donc
    apparaître dans plusieurs listes, comme dans BM_TOKEN_MAP.
    """
    if output_dir is None:
        output_dir = str(ROOT)

    groups = [
        [RegValues.get_uid(uid_name) for uid_name in entries]
        for entries in BM_TOKEN_MAP.values()
    ]

    lines = [HEADER, "tokUid_map = [\n"]
    for kind, group in zip(BM_TOKEN_MAP, groups):
        values = ", ".join(str(uid) for uid in group)
        lines.append(f"    [{values}],  # {kind}\n")
    lines.append("]\n")
    write_text(join_path(output_dir, "tokUid_map.py"), "".join(lines))

    print(f" tokUid_map.py généré ({len(groups)} groupes)")


def init_all():
    """Initialisation complète. À appeler avant tout lexage."""
    init_registry()
    gen_uid_files(FOLDER_UID)
    gen_tokUid_map(FOLDER_UID)


if __name__ == "__main__":
    init_all()
