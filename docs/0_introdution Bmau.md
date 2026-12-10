# Bmau — Documentation du projet

## 0. Introduction

### 0.1 Vision

**Bmau est un langage de programmation moderne et multi-automates conçu pour l'automatisation industrielle.**

Son ambition est simple à énoncer : devenir, pour les automaticiens, ce que les langages modernes sont devenus pour les développeurs — **un standard évident, choisi par défaut, parce qu'il est meilleur.**

Là où le Ladder a fait ses preuves pendant des décennies, il atteint aujourd'hui ses limites : difficile à versionner, difficile à tester, peu adapté à la logique complexe, à l'IA embarquée et aux usines connectées. Bmau est conçu pour prendre le relais, sans renier les standards existants.

À terme, Bmau doit être le langage que les automaticiens ont **naturellement à la bouche**, celui vers lequel les modèles d'IA se tournent sans hésiter, et celui que les grands industriels adoptent parce qu'il est **plus sûr, plus simple et plus puissant**.

---

### 0.2 Ce qu'est Bmau

Bmau est un **langage textuel, lisible, testable et interopérable**, destiné au contrôle et à la supervision des systèmes automatisés.

#### Aperçu rapide de la syntaxe
```bmau
let btnMarche_M1 : INPUT  @ "I0.0"; /** Bouton de marche moteur M1 */
let btnStopp_M1  : INPUT  @ "I0.1"; /** Bouton d'arrêt moteur M1 */
let KM_M1        : OUTPUT @ "Q0.0"; /** Contacteur moteur M1 */

func bm__main() {
    btnMarche_M1 ---> SET KM_M1;
    btnStopp_M1  ---> RESET KM_M1;
}
```

#### Caractéristiques clés
- **Une syntaxe claire**, pensée pour les automaticiens : mapping matériel natif (`@ "I0.0"`) et flux logique visuel (`--->`).
- **Un modèle d'exécution cyclique et déterministe**, conforme aux principes de l'automatisation industrielle.
- **Une architecture multi-cibles (Backends)** : un même programme Bmau a vocation à être compilé vers différents écosystèmes automates (à commencer par **Siemens / TIA Portal** pour la version de référence).
- **La sûreté par défaut** : typage strict, séparation stricte entre entrées et sorties, gestion explicite des erreurs.
- **L'interopérabilité native** : compatibilité avec les standards IEC 61131-3, OPC UA, MQTT et Modbus.
- **Une compatibilité avec les assistants IA**, grâce à une grammaire non ambiguë et une documentation structurée.

Bmau n'est pas seulement un langage : c'est un **écosystème** — spécification, compilateur de référence, backends matériels, bibliothèque standard et outils.

---

### 0.3 Principes de conception

Cinq principes guident le projet :

1. **Simplicité pour l'automaticien.** Écrire un premier programme utile en quelques heures, pas en quelques semaines.
2. **Sûreté par défaut.** Rendre les erreurs critiques (comme l'écriture accidentelle sur une entrée) impossibles à la compilation.
3. **Interopérabilité avant remplacement.** S'intégrer aux automates et standards existants avant de les dépasser.
4. **Ouverture de l'écosystème.** La spécification et l'interface des backends sont publiques ; chacun peut implémenter une nouvelle cible matérielle.
5. **Preuve avant promesse.** Chaque fonctionnalité est démontrée sur des cas industriels réels, avec des métriques reproductibles.

---

### 0.4 Ce que Bmau n'est pas

- **Pas un remplacement immédiat du Ladder.** Bmau complète l'existant, puis le dépasse.
- **Pas un langage généraliste.** Il est dédié à l'automatisation industrielle et aux systèmes temps réel.
- **Pas un produit fini.** Le projet est en développement actif ; la version **1.0** marquera le premier jalon public stable.
- **Pas un projet fermé.** Le langage n'est verrouillé sur aucun constructeur unique.

---

### 0.5 À qui s'adresse Bmau

- **Automaticiens et intégrateurs** — pour concevoir, versionner (Git) et tester leurs programmes plus rapidement.
- **Ingénieurs en automatisme et en sûreté** — pour fiabiliser les architectures critiques.
- **Industriels et donneurs d'ordre** — pour réduire la dépendance à un constructeur unique grâce à l'approche multi-automates.
- **Développeurs et éditeurs d'outils** — pour créer de nouveaux backends (Schneider, Codesys, Allen-Bradley), simulateurs ou extensions IDE.
- **Enseignants et étudiants** — pour apprendre la logique d'automatisation avec un outil moderne.
- **Chercheurs et équipes IA** — pour la génération et la vérification formelle de code industriel.

---

### 0.6 État du projet et feuille de route

Bmau est actuellement en **phase de développement actif (v0.x)**. Les travaux en cours portent sur :

- **Le cœur du langage :** finalisation de la spécification (grammaire, sémantique cyclique) et du compilateur de référence.
- **Le premier backend officiel (Siemens) :** génération de code compatible avec l'écosystème Siemens (TIA Portal) pour valider le langage sur matériel réel.
- **La bibliothèque standard :** création des premiers blocs fonctionnels industriels (temporisations, compteurs, gestion de défauts).
- **La documentation publique :** rédaction des guides et d'exemples reproductibles.

La version **1.0** marquera le premier jalon public stable avec une spécification figée et une interface de backend ouverte à d'autres constructeurs.

---

### 0.7 Licences et contribution

Bmau est un projet ouvert reposant sur une **stratégie de licences par composant** :

- **Spécification et compilateur de référence :** `MIT OR Apache-2.0` (adoption industrielle libre et protection brevetaire).
- **Bibliothèque standard et backends officiels :** `MPL 2.0` (les améliorations restent ouvertes sans contraindre les projets propriétaires qui les utilisent).
- **Documentation et exemples :** `CC BY 4.0` (réutilisation libre, y compris pour la formation et les modèles d'IA).

Toutes les contributions (retours d'expérience terrain, propositions d'amélioration, nouveaux backends, exemples industriels) sont les bienvenues. Les guides détaillés (`CONTRIBUTING.md`) et les modalités de soutien seront publiés avec la version 1.0.

---

### 0.8 En une phrase

**Bmau est un langage de programmation moderne et multi-automates pour l'automatisation industrielle — aussi lisible qu'un langage contemporain, aussi déterministe qu'un automate, ouvert et prêt pour l'industrie 4.0.**

