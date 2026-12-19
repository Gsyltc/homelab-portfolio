---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-16"
supersedes: ""
superseded_by: ""
---

# Gate granulaire unique en Construction, Initialization en un stage

## Status

Accepted

## Date de création

2026-12-16

## Contexte

- **Problème** : la Construction sollicite l'humain à quatre stages (`walking-skeleton`, `detailed-deliverables`, `consolidation-handoff`, `delivery-handoff`) et pose un choix `gated` / `autonome` qui ne fait que regrouper ces validations.
- **Technique** : `detailed-deliverables` s'exécute une fois par unité de travail. En mode `gated` (défaut), chaque unité sollicite l'humain.
- **Technique** : le sensor `checklist-progress` est rattaché aux quatre stages à gate granulaire.
- **Technique** : Initialization compte quatre stages déterministes sans gate. Operation porte `maintenance-support`, un stage sans produit ni consommateur.
- **Métier** : l'humain veut valider choix par choix, une seule fois, en fin de Construction.
- **Tension** : moins de sollicitations ⇄ défaut vu plus tard.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Validation choix par choix, contrôle sécurité et piste d'audit préservés | must |
| CRI-002 | Une seule intervention humaine par lot de Construction | must |
| CRI-003 | Défauts détectés tôt | should |
| CRI-004 | Point de décision explicite et distinct pour « commit + PR » | should |

## Décision

Un seul gate granulaire en Construction, en fin de phase. Initialization devient un stage. `maintenance-support` est supprimé.

1. **Gate unique** : `consolidation-handoff` reste `granular`. `walking-skeleton`, `detailed-deliverables` et `delivery-handoff` passent à `none`.
2. **Contenu du gate** : une ligne par livrable et par choix restant, walking skeleton compris, puis les candidats-règles. La dernière ligne, distincte et jamais fusionnée avec les précédentes, pose « commit + PR : oui ou non ? ».
3. **Autorisation de livraison** : `consolidation-handoff` produit `autorisation_livraison` (`commit_pr` ou `archivage`). `delivery-handoff` la consomme (`required: true`) et ne pose plus de question. Un livrable modifié après la réponse annule l'autorisation : la ligne est reposée.
4. **Mode d'exécution supprimé** : le choix `gated` / `autonome` et l'artefact `mode_execution_choisi` disparaissent. Le halt-and-ask reste : échec d'un livrable, écart ou contrôle de sécurité requis, sensor en écart ou `⛔ indisponible`, décision structurante non cadrée, action à impact.
5. **Sensor** : `checklist-progress` est rattaché au seul gate unique. Le +10 % d'acceptation humaine de la checklist se donne à ce gate.
6. **Initialization** : `project-bootstrap` remplace `directory-check`, `git-detection`, `brownfield-greenfield-detection` et `audit-trail-init`. Aucune question en parcours nominal. Répertoire introuvable ou ambigu : halt-and-ask avec mention de l'humain, issue `blocked`, ce qui n'est pas un gate.
7. **Operation** : `maintenance-support` est supprimé.

Invariants inchangés : validation humaine choix par choix, jamais « tout ou rien » ; contrôle sécurité non différé ; piste d'audit sur l'issue ; aucune action à impact sans validation explicite (Operation).

## Conséquences

### Positives

- **POS-001** : trois gates en moins en Construction. `detailed-deliverables` ne sollicite plus l'humain à chaque unité de travail.
- **POS-002** : un paramètre et un artefact en moins (`mode_execution_choisi`) ; un seul comportement au lieu de deux modes.
- **POS-003** : Initialization tient en une fiche ; un stage vide en moins (23 stages deviennent 19).
- **POS-004** : l'accord de livraison est un artefact distinct de la validation des livrables, vérifiable par `consumes`.

### Négatives

- **NEG-001** : un défaut du walking skeleton ou d'un livrable n'apparaît qu'au gate final ; la reprise coûte plus cher.
  - Mitigation : halt-and-ask inchangé ; revues et sensors à l'écriture conservés.
- **NEG-002** : le gate unique porte beaucoup de lignes.
  - Mitigation : lignes distinctes, réponse « Keep sauf Dn » possible.
- **NEG-003** : la décision 2 de l'ADR-0006 et la décision 3 de l'ADR-0048 sont remplacées sans que ces ADR soient réécrites.
  - Mitigation : amendement daté dans chacune, renvoyant à la présente ADR.
- **NEG-004** : des ADR `Accepted` gardent des liens vers des fiches supprimées (ADR-0007, 0010, 0042, 0047, 0048).
  - Mitigation : ces ADR sont historiques et immuables ; l'amendement de l'ADR-0047 nomme le nouveau stage.
- **NEG-005** : le guide d'utilisation PDF de `core` devient obsolète.
  - Mitigation : régénération planifiée une fois les changements de structure livrés.

## Alternatives étudiées

### ALT-001 - Statu quo : quatre gates et choix `gated` / `autonome`

Référence de la comparaison.

**Raison du rejet** : plusieurs sollicitations pour les mêmes livrables ; le mode `autonome` ne fait que regrouper des validations.

### ALT-002 - Deux gates : après le walking skeleton et en fin de Construction

Détection plus précoce d'un défaut d'ossature.

**Raison du rejet** : deux interventions par lot ; le critère d'une seule intervention n'est pas atteint.

### ALT-003 - Aucun gate en Construction, halt-and-ask seul

**Raison du rejet** : la validation choix par choix et la ligne « commit + PR » disparaissent ; contraire à l'invariant.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | Retenue |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | 0 | +3 | +3 |
| CRI-003 | 2 | 0 | 0 | −2 | −2 |
| CRI-004 | 2 | 0 | 0 | −2 | 0 |
| **Total** | | **0** | **0** | **−4** | **+1** |

## Notes d'implémentation

- **IMP-001** : créer `core/common/stages/initialization/project-bootstrap.md` (Steps : répertoire, présence de la checklist, Git, brownfield / greenfield, piste d'audit, règles toujours actives et chargement léger) ; supprimer les quatre fiches fusionnées et `core/common/stages/operation/maintenance-support.md` ; `intent-capture` requiert `project-bootstrap`.
- **IMP-002** : `walking-skeleton` et `detailed-deliverables` : `human_gate: none`, sans `mode_execution_choisi`, Steps de choix de mode supprimés, `checklist-progress` retiré de `sensors:` et de `Imports:`.
- **IMP-003** : `consolidation-handoff` : Step 1 réécrit selon la décision 2, `produces` complété de `autorisation_livraison`. `delivery-handoff` : `human_gate: none`, `consumes` complété, Step 1 en lecture de l'autorisation, `checklist-progress` retiré.
- **IMP-004** : aligner le conducteur (tableau des phases, diagrammes, amorçage, boucle Keep / Modify / Redo, checklist), `stage-protocol.md` § 6 et halt-and-ask, `stage-definition.md` (table `human_gate`, règle : stage à `none` qui exécute une action à impact ⇒ autorisation en `consumes` requis), la matrice de `scopes-and-axes.md`, `architecture-checklist.md`, `deliverables-breakdown.md`, le manifeste et le README du sensor `checklist-progress`.
- **IMP-005** : remplace, dans l'[ADR-0006](0006-passage-5-phases-et-mode-autonomie-construction.md), la décision 2 (walking skeleton validé granulairement, question `gated` / `autonome`, validation regroupée) ; la structure à 5 phases et les garde-fous de la décision 3 restent en vigueur. Remplace, dans l'[ADR-0048](0048-sensor-checklist-progress-gate-granulaire-construction.md), la décision 3 (rattachement aux quatre stages). Précise, dans l'[ADR-0047](0047-checklist-gabarit-porte-par-la-skill-sans-couplage-core-plugin.md), que la vérification de présence de la checklist est portée par `project-bootstrap`. Ajouter un amendement daté dans chacune.
- **IMP-006** : corriger le nom du stage dans la skill `architecture-solution-gabarits` ; ajouter une entrée `CHANGELOG`.
- **IMP-007** : contrôles avant livraison : `stage_lint.py` sans écart nouveau sur `core`, `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, carte `workflow_map.py core` après le changement jointe avec ses différences.

## Historique des amendements

- 2026-12-19 : le verdict d'éligibilité CDAE-IA devient un step de `project-bootstrap`, calculé par un script sur contrat Laya sans question à l'humain ; le stage `cdae-ai-eligibility` est supprimé (voir [ADR-0125](0125-eligibilite-cdae-ia-calculee-par-laya-en-initialization.md)). La décision 6 (Initialization en un seul stage, sans question en parcours nominal) reste en vigueur.

## Références

- **REF-001** : [ADR-0006 - Passage à 5 phases et mode d'autonomie en Construction](0006-passage-5-phases-et-mode-autonomie-construction.md)
- **REF-002** : [ADR-0048 - Sensor `checklist-progress` attaché au gate granulaire de Construction](0048-sensor-checklist-progress-gate-granulaire-construction.md)
- **REF-003** : [ADR-0047 - Gabarit d'état de la checklist porté par la skill](0047-checklist-gabarit-porte-par-la-skill-sans-couplage-core-plugin.md)
- **REF-004** : [ADR-0043 - Checklist d'architecture, avancement en pourcentage](0043-checklist-architecture-avancement-en-pourcentage-bareme-80-10-10.md)
- **REF-005** : [ADR-0086 - Deux interventions humaines en Production](0086-deux-interventions-humaines-en-production.md), patron de suppression du choix `gated` / `autonome` dans `homelab`.
