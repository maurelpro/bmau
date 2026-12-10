"""RegValues — registre UID.

Tout est UID (int) : conversion str <-> UID unique. Deux listes parallèles :
    list_str[i]  <->  list_uid[i]

L'index 0 est réservé à "pas de valeur" (UID_NOT_EXIST = 0). Les tokens
statiques de BM_TOKEN_MAP sont enregistrés dans l'ordre du dictionnaire,
donc leurs UID sont reproductibles.

Le texte n'est stocké QUE ici : aucun TokenDef ne porte de lexème, on
appelle RegValues.get_value(uid) pour le récupérer.
"""

UID_NOT_EXIST = 0
NOT_EXIST_VALUE = "bm__bm__NOT_EXIST__"


class RegValues:
    list_str = [NOT_EXIST_VALUE]
    list_uid = [UID_NOT_EXIST]
    _index = {NOT_EXIST_VALUE: UID_NOT_EXIST}
    _token_map = {}

    # ----- registre -----
    @classmethod
    def initRegister(cls, token_map):
        cls.list_str = [NOT_EXIST_VALUE]
        cls.list_uid = [UID_NOT_EXIST]
        cls._index = {NOT_EXIST_VALUE: UID_NOT_EXIST}
        cls._token_map = token_map or {}
        for entries in cls._token_map.values():
            for uid_name, lexeme in entries.items():
                # L'UID reste celui du nom (aligné sur uid_tok / tokUid_map),
                # mais get_value(uid) renvoie le lexème : tout est UID.
                uid = cls.get(uid_name)
                cls.list_str[uid] = lexeme
                cls._index[lexeme] = uid
        return cls

    @classmethod
    def get(cls, str_name: str) -> int:
        """Renvoie l'UID d'une chaîne ; l'alloue si elle est nouvelle."""
        if str_name in cls._index:
            return cls._index[str_name]
        uid = len(cls.list_uid)
        cls.list_str.append(str_name)
        cls.list_uid.append(uid)
        cls._index[str_name] = uid
        return uid

    @classmethod
    def get_uid(cls, text: str) -> int:
        """Interning : str -> uid (alloue si absent)."""
        return cls.get(text)

    @classmethod
    def get_value(cls, uid: int) -> str:
        """Résolution : uid -> str."""
        if not isinstance(uid, int) or uid < 0 or uid >= len(cls.list_uid):
            raise KeyError(f"UID inconnu: {uid}")
        return cls.list_str[uid]
