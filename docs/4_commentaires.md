## 4. Les commentaires

Bmau a trois formes de commentaires, chacune avec un rôle. Les exemples ci-dessous viennent des programmes d'exemple du dépôt (`Examples/`) et compilent tels quels.

### 4.1 Commentaire de ligne `//`

Pour expliquer une déclaration ou une intention, dans les fichiers de variables comme dans les programmes :

```bm
// === ENTREES ===
let btn_M1    : INPUT @ adr_BtnM1
let stop_M1   : INPUT @ adr_StopM1
```

### 4.2 Commentaire de bloc `/* … */`

Pour les explications de plusieurs lignes. Les commentaires de bloc ne sont pas imbriqués : le premier `*/` ferme le commentaire.

### 4.3 Méta-commentaire `/** === TITRE === */`

Placé juste avant une instruction, il devient le **titre du réseau** correspondant dans le code généré par le backend :

```bm
/** === DEMARRAGE MOTEUR M1 ===*/
btn_M1 ---> {
    SET motor_M1;
}
```

Le programme ci-dessus génère un réseau titré `DEMARRAGE MOTEUR M1` : le titre se relit directement dans la sortie, sans aucune configuration supplémentaire. C'est la convention utilisée dans tous les exemples du dépôt.
