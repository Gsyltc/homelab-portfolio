---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-30"
supersedes: ""
superseded_by: ""
---

# matching-cv-ao : options de validation nommées et Rejeter sans autre proposition

## Status

Accepted

## Date de création

2026-12-30

## Contexte

- **Problème** : une alternative écrite dans le texte ne correspond à aucune réponse identifiable.
- **Métier** : le demandeur veut que `Rejeter` annule ou refuse, et que le texte libre serve à demander autre chose.
- **Technique** : `matching-cv-ao` ne décrit aucune question à choix, et `Rejeter` y fait présenter une autre proposition.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque bouton dit ce qui sera retenu | must |
| CRI-002 | Un même mot garde un seul sens | must |

## Décision

Dans `matching-cv-ao`, chaque décision se répond ainsi, et sur Multica elle est posée en question à choix avec ces options :

- `Accepter` : retient la proposition.
- `Corriger : <alternative>` : retient cette alternative, sans saisie. Une option par alternative, aucune sans alternative.
- `Rejeter` : rejette la décision, sans autre proposition. Sur la ligne d'intention, il annule la demande.
- Texte libre (« Autres ») : écarte la proposition ; l'humain dit ce qu'il veut.
- **Élément rejeté mais nécessaire à la suite** : l'humain est sollicité.
- **Question en oui / non** : `Rejeter` vaut « non ».
- **Profils** : `Rejeter` écarte le profil.

## Conséquences

### Positives

- **POS-001** : une alternative se retient en un choix.

### Négatives

- **NEG-001** : un rejet n'amène plus de proposition de remplacement.
  - Mitigation : le texte libre permet de demander autre chose.
- **NEG-002** : une question porte 6 options au plus, soit 4 alternatives.
  - Mitigation : réduire les alternatives avant de poser la question.

## Alternatives étudiées

### ALT-001 - Garder les trois options fixes avec une explication

**Raison du rejet** : retenir une alternative oblige à la ressaisir.

### ALT-002 - `Rejeter` fait présenter une autre proposition

**Raison du rejet** : le demandeur réserve `Rejeter` à l'annulation ou au refus.

## Notes d'implémentation

- **IMP-001** : ajouter la question à choix au protocole de plateforme de `matching-cv-ao`.
- **IMP-002** : redéfinir `Rejeter` à chaque point de validation.
- **IMP-003** : réussite si aucune alternative ne demande de saisie.

## Références

- **REF-001** : [ADR-0153 - Réponses de validation](0153-reponses-de-validation-accepter-corriger-rejeter.md) — dépend de
