---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-28"
supersedes: "0068"
superseded_by: ""
---

# homelab : arrêt sur écart grave, rappel du coordinateur et corrections dans les tâches existantes

## Status

Accepted

## Date de création

2026-12-28

## Contexte

- **Problème** : un écart grave relevé en revue ne bloque rien avant la synthèse, et les re-revues créent de nouvelles tâches.
- **Technique** : les rapports n'ont que `critical`, `warning` et `info` ; les producteurs ferment leur tâche sans rappeler le coordinateur.
- **Métier** : être alerté sur un écart grave et suivre un livrable dans une seule tâche.
- **Tension** : un réveil unique du coordinateur ⇄ aucun retour perdu.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Alerte à l'humain sur tout écart critique ou majeur | must |
| CRI-002 | Aucun flux arrêté faute de réveil | must |
| CRI-003 | Une tâche par rôle et par livrable | must |

## Décision

Les revues des livrables, les retours et les correctifs suivent ces règles.

- **Gravités** : `critical`, `major`, `warning`, `info`.
- **Sans écart critique ni majeur** : le reviewer clôt sa tâche, ce qui réveille le coordinateur quand toutes les tâches du même tour sont closes.
- **Écart critique ou majeur** : le reviewer passe sa tâche en bloqué et rappelle le coordinateur ; celui-ci bloque l'issue parente, interroge l'humain et le notifie. La tâche de revue est close quand l'écart est levé.
- **Revue voisine bloquée** : un reviewer qui clôt sa tâche rappelle aussi le coordinateur.
- **Producteurs** : ils rappellent **toujours** le coordinateur en fin de tâche. Le coordinateur n'agit qu'une fois tous les retours présents.
- **Corrections** : correctifs et re-revues se font dans les tâches existantes, rouvertes. Aucune nouvelle tâche.

Une seule passe de revue sur le lot complet, deux reviewers et une synthèse unique restent inchangés. Les revues d'ADR de service ne bloquent pas : leurs constats sont présentés à la validation de l'ADR.

## Conséquences

### Positives

- **POS-001** : L'humain est alerté dès un écart grave.
- **POS-002** : L'historique d'un livrable reste dans une tâche.

### Négatives

- **NEG-001** : Davantage de réveils du coordinateur.
  - Mitigation : Aucun commentaire sur un retour partiel.
- **NEG-002** : Une tâche de revue bloquée reste ouverte et ne réveille personne à elle seule.
  - Mitigation : Le reviewer bloqué et son voisin rappellent le coordinateur.

## Alternatives étudiées

### ALT-001 - Clore la revue et bloquer seulement l'issue parente

**Raison du rejet** : La tâche de revue n'indiquerait pas l'écart ouvert.

### ALT-002 - Traiter `warning` comme majeur

**Raison du rejet** : Trop d'arrêts pour des points mineurs.

### ALT-003 - Laisser chaque reviewer solliciter l'humain

**Raison du rejet** : Deux interlocuteurs pour une même livraison.

## Notes d'implémentation

- **IMP-001** : ajouter `major` au format des rapports et à son schéma.
- **IMP-002** : aligner les fins de tâche des producteurs et des reviewers, et la réouverture des tâches.

## Historique des amendements

- `2026-12-29` — Remplacée en partie par [ADR-0162](0162-homelab-revues-livrees-en-revue-et-reveil-a-la-livraison.md) : statut de fin de revue et rappels des reviewers (revue voisine bloquée comprise).

## Références

- **REF-001** : [ADR-0068 - Revue unique QA et sécurité](0068-revue-unique-qa-securite-en-fin-de-production.md) — remplace
- **REF-002** : [ADR-0097 - Parallèles déclarés](0097-paralleles-declares-autorises-dans-une-etape.md) — dépend de
- **REF-003** : [ADR-0155 - Accepter, Corriger, Rejeter](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) — dépend de
