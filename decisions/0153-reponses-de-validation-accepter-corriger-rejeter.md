---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: multica.gaston
accepte_le: "2026-12-27"
supersedes: "0007, 0152"
superseded_by: ""
---

# Réponses de validation : Accepter, Corriger, Rejeter

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : les validations humaines emploient `Keep`, `Modify`, `Redo`, et la décision sur une ADR un second jeu de réponses.
- **Métier** : un seul vocabulaire, pour limiter la prose et la redondance.
- **Technique** : des scripts d'un autre workflow que `core` lisent ces mots.
- **Organisation / humain** : un refus d'ADR déclenche un commit, un push et une PR sans question.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un seul jeu de réponses à toutes les validations | must |
| CRI-002 | Une demande de changement vise un seul workflow | must |

## Décision

Toute validation humaine se répond `Accepter`, `Corriger` ou `Rejeter`, y compris la décision sur une ADR.

- `Accepter` : l'élément est validé.
- `Corriger` : l'élément est ajusté puis présenté à nouveau.
- `Rejeter` : l'élément est écarté, sans alternative proposée. S'il est nécessaire à la suite, l'humain est sollicité.
- À la validation d'une ADR, `Rejeter` sur la décision, sur un choix ou sur un impact de sécurité refuse l'ADR. Sur une autre ligne, il écarte le seul élément.
- `core` l'applique d'abord. Chaque autre workflow l'applique par une demande séparée.
- Les ADR acceptées ne sont pas réécrites.

## Conséquences

### Positives

- **POS-001** : un seul vocabulaire à apprendre et à documenter.

### Négatives

- **NEG-001** : les workflows emploient des mots différents tant que les demandes séparées ne sont pas livrées.
  - Mitigation : une demande ouverte par workflow.
- **NEG-002** : un `Rejeter` sur un seul choix refuse toute l'ADR et la publie.
  - Mitigation : la conséquence est annoncée à la validation ; `Corriger` reste disponible.

## Alternatives étudiées

### ALT-001 - Proposer une alternative après `Rejeter`

**Raison du rejet** : refusé par le demandeur.

### ALT-002 - Changer les trois workflows en une fois

**Raison du rejet** : une demande vise un seul workflow.

## Notes d'implémentation

- **IMP-001** : remplacer les trois mots dans `core` et dans la règle d'éligibilité CDAE-IA qu'il emploie, schémas et exemples compris.
- **IMP-002** : supprimer le jeu de réponses propre à la décision sur une ADR.
- **IMP-003** : limiter le refus d'ADR aux lignes nommées dans la décision.
- **IMP-004** : réussite si aucune réponse ancienne ne reste dans `core` et si son contrôle passe.

## Historique des amendements

- `2026-12-27` — Le remplacement des ADR-0007 et ADR-0152 est partiel : il porte sur les seuls mots des réponses. Dans les ADR-0062 et ADR-0081, lire `Accepter` pour Keep, `Corriger` pour Modify et `Rejeter` pour Redo, dans `core`.
- `2026-12-27` — Remplacée en partie par [ADR-0154](0154-rejeter-propose-une-alternative.md) : l'effet de `Rejeter` hors refus d'ADR.

## Références

- **REF-001** : [ADR-0007 - Modèle conducteur, stages et protocoles](0007-adaptation-modele-conductor-stages-protocols.md) — remplace
- **REF-002** : [ADR-0152 - Passage de main et ADR refusée](0152-passage-de-main-apres-la-decision-et-conservation-d-une-adr-refusee.md) — remplace
- **REF-003** : [ADR-0062 - Gate d'ouverture et réponse groupée](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md) — complète
- **REF-004** : [ADR-0081 - Capture des candidats-règles](0081-capture-des-candidats-regles-a-l-arbitrage.md) — complète
