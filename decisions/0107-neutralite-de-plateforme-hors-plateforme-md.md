---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Neutralité de plateforme : mécanismes concrets dans `plateforme.md` seulement

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : des fiches de stage, des protocoles et l'agent Tech Lead nomment des mécanismes de la plateforme d'exécution : option `--stage 1`, lien `mention://agent/<uuid>`, champ `trigger_outcomes`, outil de notification, 46 identifiants de statut littéraux (`in_progress`, `in_review`, `blocked`, `done`).
- **Technique** : `plateforme.md` définit des primitives neutres (déclenchement, statut, jointure d'étape) et se déclare seul lieu des mécanismes concrets. Les textes qui citent ces mécanismes contredisent cette règle et se lient à une seule plateforme.
- **Technique** : la primitive « Statut » est décrite en termes neutres (à faire, en cours, en revue, bloqué, terminé) ; les fiches emploient pourtant les identifiants de la plateforme.
- **Tension** : un vocabulaire lisible partout ⇄ un identifiant exact pour l'agent qui exécute la commande.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun nom d'outil ni syntaxe de plateforme hors `plateforme.md` | must (3) |
| CRI-002 | Chaque terme neutre a une correspondance exacte et unique dans `plateforme.md` | must (3) |
| CRI-003 | Aucun changement de comportement des agents | must (3) |
| CRI-004 | Contrôle par recherche textuelle simple | should (2) |
| CRI-005 | Coût de migration faible | nice-to-have (1) |

## Décision

Les fiches, protocoles et agents emploient des primitives neutres ; les mécanismes concrets vivent dans `plateforme.md`.

1. **Primitives** : « Accusé de déclenchement » (accepté, refusé, regroupé, différé) et « Notification » s'ajoutent à la table de `plateforme.md`. Déclenchement, jointure d'étape et pièce jointe sont déjà définis.
2. **Statuts** : cinq termes neutres, **à faire**, **en cours**, **en revue**, **bloqué**, **terminé**. La table de correspondance vers les identifiants de la plateforme est dans la section dédiée de `plateforme.md`.
3. **Mentions** : les textes disent « mention active » ; la syntaxe du lien et la résolution de l'identifiant sont dans `plateforme.md`.
4. **Contrôle** : une recherche textuelle ne trouve, hors `plateforme.md`, ni nom d'outil, ni option de commande, ni syntaxe de lien, ni identifiant de statut.
5. **Exceptions** : les identifiants de serveurs d'outils métier (MCP n8n, Home Assistant, Kestra), les noms de sensors et les fixtures de tests restent.

Justification : la section de la plateforme concernée est le seul fichier à modifier pour changer de plateforme.

## Conséquences

### Positives

- **POS-001** : changer de plateforme ne touche que `plateforme.md`.
- **POS-002** : les fiches se lisent sans connaître la plateforme.
- **POS-003** : contrôle par une recherche textuelle.

### Négatives

- **NEG-001** : un agent doit lire `plateforme.md` pour exécuter une commande. *Mitigation* : renvoi explicite depuis chaque primitive.
- **NEG-002** : le terme neutre « bloqué » ou « terminé » se confond avec un mot courant. *Mitigation* : table de correspondance unique, termes en gras à la définition.

## Alternatives étudiées

### ALT-001 - Accepter les identifiants de statut littéraux

Garder `in_progress`, `in_review`, `blocked`, `done` comme vocabulaire du workflow.

**Raison du rejet** : le workflow reste lié aux identifiants d'une plateforme ; la primitive « Statut » neutre est contredite.

| Critère | Poids | Référence | ALT-001 |
| --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 |
| CRI-002 | 3 | 0 | −3 |
| CRI-003 | 3 | 0 | 0 |
| CRI-004 | 2 | 0 | −2 |
| CRI-005 | 1 | 0 | +1 |
| **Total** | | **0** | **−7** |

La référence est la décision retenue.

## Notes d'implémentation

- **IMP-001** : `plateforme.md` (primitives, correspondance des statuts et de l'accusé de déclenchement), agent Tech Lead, agents spécialistes, `governance-security.md`, `stage-protocol.md`, `output-format.md`, `producer-report.md`, `report-format.md`, `conductor.md`, fiches de stage, gates, sensors.
- **IMP-002** : consigner au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Références

- **REF-001** : [ADR-0087](0087-human-gate-sollicitation-emise.md) - `human_gate` décrit la sollicitation émise par le stage
