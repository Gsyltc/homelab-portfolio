---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-30"
supersedes: ""
superseded_by: ""
---

# homelab : options de validation nommées et Rejeter sans autre proposition

## Status

Accepted

## Date de création

2026-12-30

## Contexte

- **Problème** : la carte propose `Accepter`, `Corriger`, `Rejeter`, alors que son texte cite une proposition et des alternatives.
- **Métier** : le demandeur veut que `Rejeter` annule ou refuse, et que le texte libre serve à demander autre chose.
- **Technique** : les options des cartes sont fixes et les alternatives sont un texte libre.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque bouton dit ce qui sera retenu | must |
| CRI-002 | Un même mot garde un seul sens | must |

## Décision

Dans `homelab`, chaque décision se répond ainsi, et les cartes portent ces options :

- `Accepter` : retient la proposition.
- `Corriger : <alternative>` : retient cette alternative, sans saisie. Une option par alternative, aucune sans alternative.
- `Rejeter` : rejette la décision, sans autre proposition. Sur la ligne d'intention, il annule la demande.
- Texte libre (« Autres ») : écarte la proposition ; l'humain dit ce qu'il veut.
- **Élément rejeté mais nécessaire à la suite** : l'humain est sollicité.
- **Question en oui / non** : `Rejeter` vaut « non ».
- **ADR de service** : `Rejeter` sur le service, la décision ou les notes de sécurité la refuse.
- **Livraison Git** : `Commit seul` devient une alternative ; `Rejeter` ne livre rien.
- **Actions humaines** : `Accepter` (fait) et `Rejeter` (pas fait) sont inchangés.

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

- **IMP-001** : traiter les alternatives comme une liste et en faire des options de carte.
- **IMP-002** : enregistrer une alternative choisie comme `corriger` avec sa valeur, avec tests.
- **IMP-003** : redéfinir `Rejeter` dans les instructions et les scripts.
- **IMP-004** : à l'acceptation, amender l'ADR remplacée en partie.

## Références

- **REF-001** : [ADR-0155 - Accepter, Corriger, Rejeter](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) — remplace
- **REF-002** : [ADR-0158 - Cartes de question](0158-carte-de-question-sur-multica.md) — complète

## Historique des amendements

- **2026-12-30** : écriture des clés Vault et intention de déploiement Kestra : la proposition par défaut est « oui », sans alternative ; `Rejeter` vaut « non ». L'absence de réponse vaut toujours « non », et « Accepter sauf … » ne les accepte pas. Remplace en partie [ADR-0057](0057-ecriture-cles-vault-nouvelle-stack.md), [ADR-0092](0092-ecriture-des-cles-vault-dans-un-stage-distinct.md) et [ADR-0111](0111-version-image-placeholder-et-ecriture-cle-version.md).
- **2026-12-30** : [ADR-0154](0154-rejeter-propose-une-alternative.md) (`core`) faisait proposer une alternative après `Rejeter`. Dans `homelab`, la présente décision s'en écarte.
