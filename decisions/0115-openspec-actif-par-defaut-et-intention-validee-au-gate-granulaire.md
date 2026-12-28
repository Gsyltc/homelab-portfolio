---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-16"
supersedes: ""
superseded_by: ""
---

# OpenSpec actif par défaut, intention validée au gate granulaire d'Inception

## Status

Accepted

## Date de création

2026-12-16

## Contexte

- **Problème** : OpenSpec est inactif sans déclaration. Le workflow demande alors à l'humain s'il faut l'activer, puis inscrit le verdict dans la description du projet. Cette question se répète projet après projet.
- **Technique** : sur impact structurant, la phase OpenSpec préalable se clôt par une gate légère d'intention avant l'ADR. L'ADR a ensuite son propre gate granulaire : deux interventions humaines en Inception.
- **Technique** : sous `express` et `poc`, aucune règle ne dit quelle profondeur OpenSpec adopter.
- **Métier** : l'humain veut OpenSpec par défaut, désactivable par la documentation du projet, sans intervention humaine supplémentaire.
- **Tension** : moins de questions ⇄ une intention rejetée est vue plus tard.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Validation humaine choix par choix préservée, y compris pour l'intention OpenSpec | must |
| CRI-002 | Aucune intervention humaine supplémentaire | must |
| CRI-003 | Activation déterministe, sans question | should |
| CRI-004 | Rejet de l'intention détecté tôt | should |

## Décision

OpenSpec est actif sauf indication contraire dans la documentation du projet. La gate légère d'intention est remplacée par la première ligne du gate granulaire de l'ADR.

1. **Activation par défaut** : sans déclaration, OpenSpec est actif, sans question à l'humain.
2. **Désactivation** : `OpenSpec: Non`, ou `Méthodologie: <autre>` (BMAD…), lu dans la description du projet puis dans le `README.md` du projet. La description fait foi ; le README n'est lu que si elle ne contient aucune déclaration. Dans une même source, la désactivation l'emporte. Le tag de méthodologie de l'issue et la demande explicite de l'humain restent des sources reconnues.
3. **Verdict** : tracé sur l'issue. Il n'est plus inscrit dans la description du projet. La lecture reste au cadrage.
4. **`express` et `poc`** : OpenSpec reste actif, proposition minimale (Depth `minimal`), sans exemption.
5. **Intention OpenSpec** : la gate légère disparaît. L'intention est la première ligne du gate granulaire de l'ADR (Keep / Modify / Redo). Modify ou Redo : proposition ajustée, ADR réexaminée si elle en dépend, ligne re-soumise. L'ADR n'est pas acceptée tant que cette ligne n'est pas Keep.
6. **Flux sans ADR** : inchangé. La spécification est validée au gate unique de Construction.

Invariants inchangés : la proposition OpenSpec précède l'ADR ; l'ADR reste obligatoire sur impact structurant ; l'ADR refusée archive la proposition sans fusion des deltas ; validation humaine choix par choix.

## Conséquences

### Positives

- **POS-001** : une seule règle d'activation, sans question ni écriture dans la description du projet.
- **POS-002** : une intervention humaine de moins en Inception sur le flux avec ADR.
- **POS-003** : les spécifications vivantes existent par défaut, ce qui renseigne la colonne « Spécifications liées » de la matrice de traçabilité.
- **POS-004** : l'intention OpenSpec reste validée par l'humain, au même gate que la décision.

### Négatives

- **NEG-001** : un projet sans déclaration bascule en OpenSpec sans question.
  - Mitigation : verdict tracé dès le cadrage ; `OpenSpec: Non` le désactive ; l'intention est visible au gate d'Inception.
- **NEG-002** : une intention rejetée au gate oblige à reprendre une partie de l'ADR et de ses revues.
  - Mitigation : l'intention et le périmètre sont déjà validés au gate léger d'Ideation ; l'ADR est réexaminée seulement si elle dépend de la partie modifiée.
- **NEG-003** : sous `express` et `poc`, les stages qui hébergent la proposition sont inactifs ; la règle est écrite sans stage qui l'exécute.
  - Mitigation : le placement par phase d'OpenSpec (stage de proposition actif sous tous les scopes) est une décision distincte, livrée à la suite.
- **NEG-004** : la règle « OpenSpec/BMAD restent conditionnels » de l'ADR-0001 est remplacée sans que l'ADR soit réécrite.
  - Mitigation : amendement daté dans l'ADR-0001, renvoyant à la présente ADR.
- **NEG-005** : sans ADR, aucune ligne d'intention en Inception ; la spécification n'est validée qu'au gate de Construction.
  - Mitigation : le placement par phase d'OpenSpec traite ce flux.
- **NEG-006** : le guide d'utilisation PDF de `core` devient obsolète.
  - Mitigation : régénération planifiée une fois les changements de structure livrés.

## Alternatives étudiées

### ALT-001 - Statu quo : inactif sans déclaration, question à l'humain, gate légère

Référence de la comparaison.

**Raison du rejet** : la question se répète à chaque projet ; deux interventions humaines pour la même phase.

### ALT-002 - Actif par défaut, gate légère conservée

Règle d'activation inchangée sur le fond, intention validée avant l'ADR.

**Raison du rejet** : conserve la seconde intervention humaine en Inception ; le critère CRI-002 n'est pas atteint.

### ALT-003 - Actif par défaut, gate légère supprimée sans remplacement

L'intention OpenSpec n'est validée que par les décisions de l'ADR.

**Raison du rejet** : l'intention n'est plus validée choix par choix ; contraire à l'invariant.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | Retenue |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | 0 | +3 | +3 |
| CRI-003 | 2 | 0 | +2 | +2 | +2 |
| CRI-004 | 2 | 0 | 0 | −2 | −2 |
| **Total** | | **0** | **+2** | **0** | **+3** |

## Notes d'implémentation

- **IMP-001** : `core/common/conductor.md` : réécrire « Activation conditionnelle d'une méthodologie » (décisions 1 à 4), la phrase d'ouverture, la ligne d'amorçage « Déterminer si une méthodologie s'applique » et le garde-fou « ADR d'abord » (gate légère remplacée par la ligne d'intention).
- **IMP-002** : `intake-framing` Step 3 et `outputs` : lire la règle du conducteur, tracer le verdict, ni question ni `multica project update`. Artefact `verdict_methodologie` inchangé.
- **IMP-003** : `deliverables-breakdown` : trois points seulement. Retirer le halt-and-ask du pré-requis du Step 2 ; retirer la gate légère (`outputs`, encadré, diagramme, Step 3.0) et renvoyer à la ligne d'intention ; ajouter « sous `express` et `poc` : proposition minimale ».
- **IMP-004** : `design-and-decisions` : Step 4 (ligne 1, boucle Modify / Redo, verrou d'acceptation), encadré d'ouverture, Step 3 (« activé » devient « actif »).
- **IMP-005** : `core/agents/openspec-agent.md` (paragraphe « Activation »), `stage-protocol.md` (Step 1 de la production), `governance-security.md`, `deployment-under-validation` Step 5 (littéral `OpenSpec : Oui`), `CONTRIBUTING.md` (règle d'agnosticité).
- **IMP-006** : ajouter un amendement daté dans l'[ADR-0001](0001-alignement-core-workflow-sur-ai-dlc-2-0.md) : la règle « OpenSpec/BMAD restent conditionnels » est remplacée par OpenSpec actif par défaut ; l'agnosticité vis-à-vis des autres méthodologies reste.
- **IMP-007** : `python3 scripts/adr_index.py add 0115`, compléter `resume`, `mots_cles`, `portee`, `composants` ; `adr_index.py check` ; entrée `CHANGELOG`.
- **IMP-008** : contrôles avant livraison : `stage_lint.py` sans écart nouveau sur `core` (21 écarts de référence), `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), carte `workflow_map.py core` après le changement et ses différences.
- **IMP-009** : hors périmètre, à traiter ailleurs : placement par phase d'OpenSpec, skills `openspec-*`, `consolidation-handoff`, Step 5 de `deployment-under-validation` hors littéral, guide PDF.

## Historique des amendements

- 2026-12-17 : point 2, le `README.md` du projet n'est plus une source de la règle d'activation (la description du projet seule fait foi, avec l'étiquette de l'issue et la demande explicite). Point 3, le verdict est lu et tracé à l'Initialization, non plus au cadrage. Voir [ADR-0121](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md).
- 2026-12-17 : point 5, l'intention OpenSpec n'est plus la ligne 1 du gate de l'ADR. La spécification est validée ligne par ligne à son propre gate avant l'ADR ; l'ADR a ensuite son gate. NEG-001 de [ADR-0121](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md) en porte le coût.
- 2026-12-17 : point 6, le flux sans ADR valide la spécification au gate d'Inception avant toute production, non plus au gate de Construction (sauf sous `express` et `poc`, où elle est la première ligne du gate unique). NEG-003 et NEG-005 sont traités : le stage `openspec-proposal`, actif sous les huit scopes, héberge la proposition. Voir [ADR-0121](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md).
- 2026-12-19 : point 6, sous `express` et `poc`, la spécification n'est plus la première ligne du gate unique de Construction dans tous les cas : avec ADR, elle est validée au gate de l'ADR (avant l'ADR) ; sans ADR, au gate unique de Construction. Voir [ADR-0131](0131-gates-dinception-sous-poc-et-express-et-controle-final-toujours-produit.md).
- 2026-12-26 : points 1 à 3 remplacés par [ADR-0138](0138-methodologie-de-projet-decouverte-proposee-puis-tracee.md). OpenSpec n'est plus actif par défaut sans question : la méthodologie est découverte (description de projet ou section `## Méthodologie` du README, puis ADR du projet `Méthodologie de projet - <nom>`), proposée (OpenSpec) au gate léger d'Ideation si elle est inconnue, puis tracée dans le projet. Les marqueurs `OpenSpec: Non` / `Méthodologie: <autre>`, l'étiquette et la demande explicite ne sont plus des sources. Points 4 à 6 inchangés.
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : lien vers l'ADR-0001 mis à jour (fichier renommé).

## Références

- **REF-001** : [ADR-0001 - Alignement de core-workflow.md sur AI-DLC 2.0](0001-alignement-core-workflow-sur-ai-dlc-2-0.md)
- **REF-002** : [ADR-0006 - Passage à 5 phases et mode d'autonomie en Construction](0006-passage-5-phases-et-mode-autonomie-construction.md)
- **REF-003** : [ADR-0114 - Gate granulaire unique en Construction, Initialization en un stage](0114-gate-granulaire-unique-en-construction-et-initialization-en-un-stage.md)
