---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: "0153"
superseded_by: "0165"
---

# Rejeter propose une alternative, sauf au refus d'une ADR

## Status

Superseded par [ADR-0165](0165-core-options-de-validation-nommees.md)

## Date de création

2026-12-27

## Contexte

- **Problème** : `Rejeter` écarte l'élément sans rien proposer, alors que la réponse qu'il remplace ouvrait sur une alternative.
- **Métier** : le demandeur attend une alternative après un rejet.
- **Technique** : sur une ADR, un rejet déclenche un commit, un push et une PR sans question.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un rejet ne laisse pas l'élément sans suite | must |
| CRI-002 | Le refus d'une ADR reste une réponse sans ambiguïté | must |

## Décision

`Rejeter` écarte la proposition et en fait présenter une autre pour le même élément, qui reste à valider.

- **ADR** : `Rejeter` sur la décision, un choix ou un impact de sécurité refuse l'ADR.
- **Autres lignes** (besoin, spécification, couverture, livrable, cadrage) : une alternative est proposée, y compris quand elles accompagnent une ADR.
- **Question en oui / non** : un rejet vaut « non ».
- Les trois réponses `Accepter`, `Corriger`, `Rejeter` sont inchangées.

## Conséquences

### Positives

- **POS-001** : un rejet fait avancer la discussion.

### Négatives

- **NEG-001** : des alternatives peuvent se succéder.
  - Mitigation : `Corriger` permet de dicter la valeur attendue.
- **NEG-002** : un rejet sur un seul choix refuse toute l'ADR.
  - Mitigation : conséquence annoncée à la validation.

## Alternatives étudiées

### ALT-001 - Écarter l'élément sans alternative

**Raison du rejet** : le demandeur veut une alternative.

### ALT-002 - Proposer une alternative aussi pour un choix d'ADR

**Raison du rejet** : le demandeur veut que ce rejet refuse l'ADR.

## Notes d'implémentation

- **IMP-001** : dans `core`, redéfinir `Rejeter` à chaque point de validation.
- **IMP-002** : conserver le déroulé du refus d'une ADR.
- **IMP-003** : réussite si aucun point de validation n'écarte un élément sans proposer d'alternative, hors refus d'ADR et questions en oui / non.

## Références

- **REF-001** : [ADR-0153 - Réponses de validation](0153-reponses-de-validation-accepter-corriger-rejeter.md) — remplace
- **REF-002** : [ADR-0152 - Passage de main et ADR refusée](0152-passage-de-main-apres-la-decision-et-conservation-d-une-adr-refusee.md) — dépend de
