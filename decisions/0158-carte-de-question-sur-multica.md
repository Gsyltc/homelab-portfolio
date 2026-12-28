---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-28"
supersedes: ""
superseded_by: ""
---

# homelab : questions et décisions posées en carte de question sur Multica

## Status

Accepted

## Date de création

2026-12-28

## Contexte

- **Problème** : les décisions présentées en tableau reçoivent des réponses libres que la lecture automatique ne comprend pas toujours.
- **Technique** : Multica fournit des cartes de question à choix, limitées à 10 questions et 6 options ; les autres plateformes n'en fournissent pas forcément.
- **Métier** : le demandeur veut répondre par des choix.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Une réponse par décision | must |
| CRI-002 | Instructions neutres hors du protocole de plateforme | must |

## Décision

Sur **Multica seulement**, toute question ou décision adressée à l'humain est posée en carte de question.

- Une question par décision, avec `Accepter`, `Corriger` ou `Rejeter`, ou les choix proposés ; la proposition par défaut est marquée recommandée.
- Le texte au-dessus de la carte porte le résumé, les contrôles, les points bloquants et l'impact.
- Au-delà de 10 questions : cartes successives.
- Une question sans réponse n'est pas un accord.

Les autres plateformes gardent le message avec son tableau de décisions.

## Conséquences

### Positives

- **POS-001** : Réponses sans ambiguïté.
- **POS-002** : Une décision par choix.

### Négatives

- **NEG-001** : Plusieurs cartes quand les décisions dépassent 10.
  - Mitigation : Les valeurs sans alternative réelle restent hors des questions.
- **NEG-002** : La lecture des réponses doit comprendre un second format.
  - Mitigation : Couvrir le format de carte par des tests.

## Alternatives étudiées

### ALT-001 - Garder le tableau sur toutes les plateformes

**Raison du rejet** : Les réponses inexploitables continueraient.

### ALT-002 - Imposer la carte à toutes les plateformes

**Raison du rejet** : Toutes ne la fournissent pas.

## Notes d'implémentation

- **IMP-001** : décrire le mécanisme dans le protocole de plateforme et la règle en termes neutres ailleurs.
- **IMP-002** : faire lire les réponses de carte par le script de lecture, avec tests.

## Références

- **REF-001** : [ADR-0107 - Neutralité de plateforme](0107-neutralite-de-plateforme-hors-plateforme-md.md) — dépend de
- **REF-002** : [ADR-0155 - Accepter, Corriger, Rejeter](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) — complète
