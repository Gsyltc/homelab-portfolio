---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: ""
superseded_by: ""
---

# Barème 80/10/10 et gate ≥ 80 % de la checklist calculés par script

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : `architecture-checklist.md`, section 3, définit un calcul entièrement déterministe ([ADR-0043](0043-checklist-architecture-avancement-en-pourcentage-bareme-80-10-10.md)) : barème 80/10/10, dénominateur dynamique (sections mandatory, `couverts / total` des Besoins, Arrimages 5 ou 6 rôles selon la Loi 25), arrondi à l'entier, moyennes par section et globale, gate `≥ 80 %`. Le coordinateur l'applique à la main et recopie les % dans `documentation/00-checklist-architecture.md`.
- **Problème** : le sensor `checklist-progress` lit ces % sans les recalculer ([ADR-0048](0048-sensor-checklist-progress-gate-granulaire-construction.md)). Un % mal calculé ou recopié passe le gate granulaire de Construction sans être vu.
- **Problème** : deux règles manquent. L'arrondi n'est pas précisé (l'arrondi bancaire de Python donne `82,5 → 82`). Le gate ne dit pas sur quel % il porte.
- **Technique** : les faits d'entrée existent déjà. Les colonnes du fichier d'état portent la conformité constatée (`n / total`, `couverts / total`, `conforme`, `k / N rôles`) et l'acceptation. La part revue pair et l'acceptant enregistré sont rendus par `peer_review.py lire` ([ADR-0142](0142-revue-pair-constatee-par-script.md)). L'activation de la Loi 25 est le pack `loi-25` de `impacts_securite.json`.
- **Tension** : la conformité d'une section reste un jugement vérifié (« ne jamais deviner », section 6) et assisté par les sensors de sections. Le script calcule à partir de ce jugement, il ne le remplace pas.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Même fichier d'état, même `revue_pair.json` ⇒ mêmes % et même verdict | must |
| CRI-002 | Fail-closed : fait illisible ou absent ⇒ part à 0 et gate `bloque` | must |
| CRI-003 | Un % porté différent du % calculé est signalé au gate | must |
| CRI-004 | La formule et la politique restent écrites une seule fois, dans le protocole | must |
| CRI-005 | Aucune écriture dans le fichier d'état ; le sensor reste advisory ; le lancement reste une décision humaine | must |

## Décision

Les % de la checklist et le verdict du gate sont **calculés** par `core/scripts/checklist_score.py calculer --projet P --issue I`, en lecture seule. Le coordinateur reporte dans le fichier d'état les % rendus, il ne les calcule plus.

1. **Faits lus** (le script ne juge aucune conformité) :

   | Part | Source | Fait non lisible |
   | --- | --- | --- |
   | 80 %, Livrables | colonne « Sections conformes » `n / total` | total nul, `n > total`, valeur inconnue : part 0, `non_evalue` |
   | 80 %, Besoins | colonne « Couverts / total » ; `Sans objet` ⇒ 80 | `0 / 0` sans « Sans objet » : part 0 |
   | 80 %, Cadrage, Projets sauf Arrimages | colonne « Conformité » `conforme` / `non conforme` | autre valeur : part 0, `non_evalue` |
   | 80 %, Arrimages | `k / N rôles` ; N attendu = 6 si le pack `loi-25` est actif dans `impacts_securite.json`, sinon 5 | fichier absent : N = 6, motif `loi25_inconnue` ; N porté ≠ N attendu : écart |
   | +10 % revue pair | `peer_review.py lire`, jamais la colonne | `revue_pair.json` absent ou modifié : 0 partout ; colonne ≠ part : écart |
   | +10 % acceptation | colonne « Acceptation humaine » `oui` / `non` | `oui` sans acceptant enregistré par `peer_review.py accepter` : part 0, écart |

2. **Calcul** : formule de la section 3 du protocole sur fraction exacte, **arrondi au demi supérieur** (`82,5 → 83`). % section = moyenne des % entiers de ses éléments ; % global = moyenne des % entiers des 15 éléments ; même arrondi.
3. **Gate** : porte sur le **% global**. `bloque` si le % global calculé est `< 80` ou si un élément est `non_evalue` ; sinon `deblocable`, toujours avec `decision_humaine_requise: true`. Le script n'autorise jamais le lancement.
4. **Sortie** : JSON (éléments, sections, global, gate, écarts entre % portés et % calculés, motifs) ; rien d'écrit. Codes : 0 calcul sans écart ; 1 écart ou élément `non_evalue` ; 2 entrée invalide (fichier d'état absent, illisible, hors projet, lien symbolique, taille au-delà de la borne).
5. **Sensor** : `checklist-progress` appelle le calcul. Il restitue les % portés, les % calculés et le verdict du gate, et émet **⚠️** quand un % porté diffère du % calculé. Il reste advisory, n'écrit rien et ne valide rien ; ⛔ inchangé pour un fichier d'état absent ou illisible.
6. **Prose** : le protocole garde la formule (une fois), l'arrondi et le périmètre du gate, et renvoie au script pour le calcul. `consolidation-handoff` cite le verdict calculé et place tout écart en `## Points bloquants`.

Hors périmètre : la conformité des sections (contrats `required-sections-architecture`, `data-lifecycle`, `traceability`), la part revue pair (ADR-0142), le gabarit d'état (inchangé). Invariants inchangés : acceptation humaine seul chemin vers 100 %, gate nécessaire et non suffisant, sensors advisory, aucune note de méta-production dans le fichier d'état.

## Conséquences

### Positives

- **POS-001** : un % recopié devient vérifiable : tout écart est vu au gate.
- **POS-002** : arrondi, dénominateurs et agrégations sont écrits une fois, dans du code testé.
- **POS-003** : la part revue pair n'est jamais lue dans une colonne saisie par un agent.

### Négatives

- **NEG-001** : une colonne de conformité fausse donne un % faux mais cohérent.
  - Mitigation : la conformité reste vérifiée par les sensors de sections ; revue pair et acceptation ne sont jamais lues dans la colonne seule.
- **NEG-002** : un gabarit d'état modifié (titres, colonnes) n'est plus lisible.
  - Mitigation : en-têtes reconnus exactement, sinon `non_evalue` et gate `bloque`.
- **NEG-003** : avant `impacts_securite.json`, Arrimages est compté sur 6 rôles.
  - Mitigation : effet limité aux phases antérieures à Inception ; motif `loi25_inconnue` rendu.
- **NEG-004** : un rejet après acceptation laisse l'acceptant enregistré.
  - Mitigation : la colonne `non` met la part à 0 ; seule la combinaison `oui` sans acceptant est refusée.
- **NEG-005** : le sensor émet désormais ⚠️, ce que l'ADR-0048 excluait.
  - Mitigation : remplacement partiel tracé dans l'historique d'amendements de l'ADR-0048 ; le sensor reste advisory.

## Alternatives étudiées

### ALT-001 - Statu quo : calcul à la main, sensor en lecture

Référence de la comparaison.

**Raison du rejet** : un % faux passe le gate sans être vu ; arrondi et périmètre du gate non définis.

### ALT-002 - Script sans changement du sensor

**Raison du rejet** : aucun contrôle au gate ; écarté par l'humain.

### ALT-003 - Gate sur le % global et chaque Livrable ≥ 80 %

**Raison du rejet** : change la politique de l'ADR-0043 ; écarté par l'humain.

### ALT-004 - Script qui écrit le fichier d'état

**Raison du rejet** : le changement de % doit être tracé sur l'issue avant report ; un script qui écrit contourne cette piste d'audit.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +3 | +3 |
| CRI-002 | 3 | 0 | +3 | +3 | +3 | +3 |
| CRI-003 | 3 | 0 | 0 | +3 | +3 | +3 |
| CRI-004 | 3 | 0 | +3 | +2 | +3 | +3 |
| CRI-005 | 3 | 0 | +3 | +3 | 0 | +3 |
| **Total** | | **0** | **+36** | **+42** | **+36** | **+45** |

## Notes d'implémentation

- **IMP-001** : `core/scripts/checklist_score.py` : `calculer` (décisions 1 à 4) et `elements` ; réutilise `peer_review.read_state` et la liste des 15 éléments ; lecture confinée au projet, taille bornée, aucun extrait de contenu en sortie.
- **IMP-002** : tests `core/scripts/tests/test_checklist_score.py` : chaque ligne du tableau de la décision 1, arrondi (82,5 ; 79,5), gate à 79 / 80, Loi 25 (5 ↔ 6), `revue_pair.json` absent ou modifié, acceptation sans acceptant, écart porté / calculé, entrée invalide.
- **IMP-003** : `checklist_progress.py`, manifeste `checklist-progress.md`, `core/sensors/README.md` et `test_sensors.py` : décision 5.
- **IMP-004** : `architecture-checklist.md` sections 3 à 5 : calcul par le script, arrondi, gate sur le % global ; le coordinateur reporte les % rendus.
- **IMP-005** : `consolidation-handoff.md` : verdict calculé et écarts dans le message du gate.
- **IMP-006** : ADR-0048 : entrée datée dans `Historique des amendements` (remplacement partiel par la décision 5) ; `adr_index.py add 0143`, `valider 0048`, `check` ; entrées `CHANGELOG` et `CONTRIBUTING`.
- **IMP-007** : contrôles avant livraison : `workflow_check.py core`, `stage_lint`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, deux revues indépendantes (cohérence, sécurité).

## Historique des amendements

- **2026-12-27** — Précisions de l'implémentation, avant livraison ; décision inchangée :
  - décision 1 : les colonnes sont reconnues par leur en-tête exact (sans casse ni emphase) ; ligne, tableau ou colonne absents ⇒ `non_evalue` ; `0 / 0` d'un livrable ⇒ `non_evalue` (total nul) ; les titres `###` d'un élément (sous-tableaux des Livrables et d'Arrimages) sont comparés au % calculé ;
  - décision 3 : le gate compare le % global arrondi (`79,53 → 80` ⇒ `deblocable`), comme le % présenté à l'humain ;
  - décision 5 : le sensor calcule pour chaque `.a-valider/<issue>/` qui porte `revue_pair.json` ou `impacts_securite.json` ; aucune ⇒ issue par défaut (revue pair à 0, Loi 25 inconnue). Calcul impossible (fichier refusé) ⇒ ⛔.
  - décision 4 (revue de sécurité) : la lecture ne crée aucun répertoire ; `revue_pair.json` et `impacts_securite.json` ne sont lus que s'ils existent, sans lien symbolique sur le chemin (sinon revue pair à 0, Loi 25 inconnue).

## Références

- **REF-001** : [ADR-0043 - Checklist d'architecture — avancement en pourcentage par élément (barème 80/10/10, suivi par section)](0043-checklist-architecture-avancement-en-pourcentage-bareme-80-10-10.md) — complète
- **REF-002** : [ADR-0048 - Sensor `checklist-progress` de catégorie `progress` attaché au gate granulaire de Construction](0048-sensor-checklist-progress-gate-granulaire-construction.md) — remplace
- **REF-003** : [ADR-0142 - Part « revue pair » de la checklist constatée par script sur l'enregistrement du commentaire](0142-revue-pair-constatee-par-script.md) — dépend de
- **REF-004** : [ADR-0122 - Registre besoins / exigences, couverture de la solution, matrice de traçabilité et checklist par couverture](0122-registre-besoins-exigences-couverture-de-la-solution-et-matrice-de-tracabilite.md) — dépend de
- **REF-005** : [ADR-0047 - Gabarit d'état de la checklist porté par la skill `architecture-solution-gabarits`, sans couplage `core → plugin`](0047-checklist-gabarit-porte-par-la-skill-sans-couplage-core-plugin.md) — dépend de
