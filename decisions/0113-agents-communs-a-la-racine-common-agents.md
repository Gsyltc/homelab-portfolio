---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme, Tech Lead Homelab, Architecte Solution & Intégration, Experte d'archivage
accepte_par: sylvain.rodgers
accepte_le: "2026-12-14"
supersedes: ""
superseded_by: ""
---

# Agents communs à plusieurs workflows : répertoire `common/agents/`

## Status

Accepted

## Date de création

2026-12-14

## Contexte

- **Problème** : les définitions de l'Agent de notifications et de l'Experte d'archivage vivent dans `core/agents/`, alors qu'elles servent plusieurs workflows (`core`, `homelab`). Un workflow qui les utilise renvoie vers le répertoire d'un autre workflow.
- **Technique** : la définition de l'Agent de notifications est déjà agnostique. Elle ne connaît aucun workflow et ne charge aucun workflow partagé ([ADR-0019](0019-alignement-definitions-agents-homelab-sur-ai-dlc.md) : source unique, jamais dupliquée).
- **Technique** : la définition de l'Experte d'archivage cite le conducteur de `core`, les stages `consolidation-handoff` et `delivery-handoff` et les revues de `core`. Ces règles de séquencement et de périmètre figurent déjà dans le stage `delivery-handoff` de `core`.
- **Technique** : `scripts/validate_agents.py` valide `*/agents/*.md`. Le workflow `validate-agents.yml` surveille `*/agents/**`. Ces deux motifs couvrent `common/agents/` sans changement.
- **Technique** : des références à l'ancien chemin existent : README de `core/agents` et de `homelab/agents`, protocole de gouvernance de `core`, skill `project-defaults`, ADR-0008 et ADR-0019.
- **Tension** : source unique de la définition ⇄ cloisonnement des workflows.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Une seule définition par agent commun | must |
| CRI-002 | Définition agnostique de tout workflow | must |
| CRI-003 | Les validations existantes couvrent le nouvel emplacement | must |
| CRI-004 | Aucune référence cassée | must |
| CRI-005 | Peu de fichiers modifiés | should |

## Décision

Les agents utilisés par plusieurs workflows vivent dans `common/agents/`, à la racine du dépôt. Chaque définition est agnostique d'un workflow.

1. **Répertoire** : `common/agents/`, avec un `README.md` qui liste les agents communs.
2. **Agents déplacés** : `notification-agent.md` et `archiving-agent.md` quittent `core/agents/` pour `common/agents/` (déplacement avec historique git). La définition de l'Agent de notifications est inchangée.
3. **Agnosticisation de l'Experte d'archivage** : retirer le renvoi au conducteur de `core`, aux stages `consolidation-handoff` et `delivery-handoff` et aux revues de `core`. Le séquencement (après réalisation, revue et validation) reste porté par le coordinateur de chaque workflow : l'agent exécute une tâche dont les paramètres sont résolus, avec accord humain explicite. Ses règles propres sont conservées : périmètre au niveau hunk, aucun push sur `main` / `master`, aucune fusion, aucun secret. La capacité Git couvre la PR / MR et le push seul d'un dépôt externe. La publication de pièce jointe se décrit par la primitive de la plateforme, sans commande.
4. **Règle** : un agent est commun quand au moins deux workflows le mobilisent. Sa définition ne cite aucun workflow, stage, protocole ni scope. Le déplacement d'un autre agent commun relève d'une décision distincte.
5. **Références** : les README des workflows (`core/agents`, `homelab/agents`) et les fichiers qui citent l'agent renvoient vers `common/agents/`. Aucun workflow ne garde de copie.
6. **Validation** : `validate_agents.py` et le workflow de CI couvrent `common/agents/` par leurs motifs actuels, sans modification de code. Un test vérifie ce périmètre.
7. **Historique** : l'ADR-0008 et l'ADR-0019 reçoivent un amendement qui signale le nouvel emplacement.

## Conséquences

### Positives

- **POS-001** : l'emplacement dit que l'agent n'appartient à aucun workflow.
- **POS-002** : la définition reste unique.
- **POS-003** : validation et CI inchangées.

### Négatives

- **NEG-001** : un répertoire de premier niveau de plus.
  - Mitigation : un `README` y décrit la règle.
- **NEG-002** : des renvois à mettre à jour, dont des skills hors des workflows.
  - Mitigation : recherche `grep` du chemin avant et après le déplacement.
- **NEG-003** : réécrire l'Experte d'archivage peut perdre une règle que `core` n'écrit nulle part ailleurs.
  - Mitigation : comparer sa définition à `delivery-handoff` avant la réécriture ; toute règle absente du stage y est ajoutée.
- **NEG-004** : la définition des agents `core` change de lieu pour l'Experte d'archivage, et le guide `core` la cite.
  - Mitigation : mise à jour des renvois (IMP-003).

## Alternatives étudiées

### ALT-001 - Laisser l'agent dans `core/agents/`

**Raison du rejet** : demande humaine explicite de le déplacer. L'emplacement fait croire que `core` le possède.

### ALT-002 - Dupliquer la définition dans chaque workflow

**Raison du rejet** : deux sources divergentes (ADR-0019).

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | −3 |
| CRI-002 | 3 | 0 | −2 | 0 |
| CRI-004 | 3 | 0 | +1 | 0 |
| CRI-005 | 2 | 0 | +2 | −2 |
| **Total** | | **0** | **+1** | **−5** |

La référence est la décision retenue. ALT-001 a un total supérieur mais contredit la demande et le critère CRI-002.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `git mv core/agents/notification-agent.md common/agents/notification-agent.md` et `git mv core/agents/archiving-agent.md common/agents/archiving-agent.md` ; créer `common/agents/README.md`.
- **IMP-002** : réécrire `common/agents/archiving-agent.md` selon la décision 3. Comparer à `core/common/stages/construction/delivery-handoff.md` : y reporter toute règle perdue.
- **IMP-003** : mettre à jour les renvois : `core/agents/README.md`, `homelab/agents/README.md`, `core/common/protocols/governance-security.md`, `plugins/architecture-assistant/skills/project-defaults/SKILL.md` (deux lignes : Alfred et Nina), `README.md`, `CONTRIBUTING.md`, `AGENTS.md` (liste des emplacements d'agents).
- **IMP-004** : ajouter un test de `validate_agents.py` sur `common/agents/`.
- **IMP-005** : amender les ADR-0008 et ADR-0019 (historique des amendements).
- **IMP-006** : `CHANGELOG.md`. `python3 scripts/validate_agents.py` et tests sans écart ; `grep` sans occurrence de l'ancien chemin hors historique.

## Références

- **REF-001** : [ADR-0008 - Alignement des définitions d'agents sur AI-DLC](0008-alignement-definitions-agents-sur-ai-dlc.md)
- **REF-002** : [ADR-0019 - Alignement des définitions d'agents Homelab sur AI-DLC](0019-alignement-definitions-agents-homelab-sur-ai-dlc.md)
