---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-28"
supersedes: ""
superseded_by: ""
---

# homelab : confirmation de chaque action humaine avant le lancement du déploiement

## Status

Accepted

## Date de création

2026-12-28

## Contexte

- **Problème** : les actions à la charge de l'humain (base de données, répertoire, client d'authentification) sont annoncées sans que leur réalisation soit vérifiée.
- **Technique** : seul le contrôle des valeurs du coffre bloque aujourd'hui le lancement.
- **Métier** : aucun déploiement ne doit partir avec un prérequis manquant.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun lancement avec une action non confirmée | must |
| CRI-002 | Une confirmation par action | must |

## Décision

**Avant le lancement** d'un déploiement, l'humain confirme chaque action requise, **une question par action**.

- Le lancement est **bloqué** tant que toutes les actions ne sont pas confirmées.
- Une absence de réponse vaut « pas réalisée ».
- La confirmation s'ajoute au contrôle des valeurs et à l'accord de lancement, sans les remplacer.
- Sans action requise, aucune question. Sans lancement demandé (déploiement manuel), aucune question.

## Conséquences

### Positives

- **POS-001** : Aucun lancement avec un prérequis oublié.
- **POS-002** : La confirmation de chaque action est tracée.

### Négatives

- **NEG-001** : Une sollicitation de plus avant le lancement.
  - Mitigation : Grouper les questions dans un même message.
- **NEG-002** : La confirmation est déclarative.
  - Mitigation : Le contrôle des valeurs reste bloquant.

## Alternatives étudiées

### ALT-001 - Confirmer avant tout dépôt de fichiers

**Raison du rejet** : Les valeurs provisoires du coffre ne sont écrites qu'ensuite.

### ALT-002 - Une confirmation globale

**Raison du rejet** : Une action oubliée passerait inaperçue.

## Notes d'implémentation

- **IMP-001** : dresser la liste des actions requises au cadrage et la faire confirmer après le contrôle des valeurs.
- **IMP-002** : rappeler à la clôture les actions confirmées.

## Références

- **REF-001** : [ADR-0095 - Blocage du déploiement sur valeurs provisoires](0095-blocage-deploiement-valeurs-provisoires-accord-unique.md) — complète
- **REF-002** : [ADR-0155 - Accepter, Corriger, Rejeter](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) — dépend de

## Historique des amendements

- 2026-12-28 — IMP-001 : le registre des décisions est conservé avec la liste des actions jusqu'à la clôture, pour garder une numérotation unique des décisions et les confirmations à rappeler.
