---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: ""
superseded_by: ""
---

# Une ADR non acceptée bloque la suite dans les trois workflows

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : seul `homelab` vérifiait par script qu'une ADR est `Accepted` avant d'engager la suite.
- **Métier** : le même mécanisme doit exister dans tous les workflows, avec duplication du code.
- **Technique** : un workflow ne dépend ni d'un autre workflow ni d'une skill.
- **Tension** : une copie par workflow ⇄ risque de divergence des copies.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Même comportement dans les trois workflows | must |
| CRI-002 | Aucune dépendance entre workflows | must |

## Décision

Chaque workflow porte sa copie de `scripts/adr_status.py`, identique aux autres. Rien qui s'appuie sur une ADR n'est engagé tant que le script ne renvoie pas 0.

- ADR de projet (`decisions/`) pour `core` et `matching-cv-ao`, ADR de service (`architecture/decisions/`) pour `homelab`.
- Un test du dépôt vérifie que les copies sont identiques.

## Conséquences

### Positives

- **POS-001** : une ADR `Proposed` ou `Rejected` arrête la suite partout.

### Négatives

- **NEG-001** : trois copies à maintenir.
  - Mitigation : test d'identité.
- **NEG-002** : le lancement repose sur l'agent qui suit le protocole.
  - Mitigation : message du script consigné sur l'issue.

## Alternatives étudiées

### ALT-001 - Script commun au dépôt

**Raison du rejet** : le mécanisme doit être propre à chaque workflow, par duplication du code.

## Notes d'implémentation

- **IMP-001** : rendre le script autonome et le copier dans les trois workflows.
- **IMP-002** : brancher la condition dans les protocoles et avant la création des sous-issues de livrable de `core`.
- **IMP-003** : dans `core`, faire inscrire `Accepted` ou `Rejected` dans l'ADR à la décision humaine, puis contrôler le statut avant les sous-issues de livrable et avant d'appliquer l'ADR de méthodologie.
- **IMP-004** : tester le comportement et l'identité des copies.

## Références

- **REF-001** : [ADR-0145 - Contrôles déterministes du Cadrage](0145-controles-deterministes-du-cadrage-homelab.md) — complète
- **REF-002** : [ADR-0150 - Une seule règle de forme des ADR](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md) — dépend de
