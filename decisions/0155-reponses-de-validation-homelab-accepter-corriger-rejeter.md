---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: "0062, 0081, 0135, 0137"
superseded_by: ""
---

# homelab : réponses de validation Accepter, Corriger, Rejeter

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : `homelab` se répond `Keep`, `Modify`, `Redo`, alors que les validations de `core` se répondent `Accepter`, `Corriger`, `Rejeter`.
- **Technique** : le script qui lit les réponses comprend aujourd'hui `rejeter` comme un synonyme de `Redo`, et le refus d'une ADR de service a sa propre réponse.
- **Métier** : le demandeur veut les mêmes mots partout, pour limiter la prose et la redondance.
- **Tension** : un vocabulaire unique ⇄ un refus d'ADR sans ambiguïté.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Mêmes trois réponses et même sens que dans `core` | must |
| CRI-002 | Aucune action déclenchée par un rejet sans accord | must |
| CRI-003 | Refus d'une ADR limité à des lignes connues d'avance | must |

## Décision

Toute validation de `homelab` se répond `Accepter`, `Corriger` ou `Rejeter`.

- **`Accepter`** remplace `Keep`, y compris dans « Accepter sauf … ».
- **`Corriger`** remplace `Modify`.
- **`Rejeter`** remplace `Redo` : une autre proposition est présentée pour le même élément, qui reste à valider.
- **Livraison Git** : après `Rejeter`, `Commit seul` est proposé et attend `Accepter`.
- **Question en oui / non** : `Rejeter` vaut « non ».
- **ADR de service** : `Rejeter` refuse l'ADR sur le service et son domaine, sur la décision et sa justification, et sur les notes de sécurité. La réponse propre au refus disparaît.
- **Autres lignes de l'ADR de service** (candidat de remplacement, lien vers une ADR, passage à `Superseded`, notes de cohérence) : une alternative est proposée.
- **Anciens mots** : ils ne sont plus reconnus, une précision est demandée.

Les autres règles des décisions remplacées en partie restent en vigueur.

## Conséquences

### Positives

- **POS-001** : un seul vocabulaire avec `core`.
- **POS-002** : un rejet à la livraison Git n'écrit rien sans accord.

### Négatives

- **NEG-001** : `Commit seul` demande une réponse de plus.
  - Mitigation : `Corriger : commit seul` l'obtient directement.
- **NEG-002** : un rejet sur une seule ligne peut refuser toute l'ADR de service.
  - Mitigation : la conséquence est annoncée avec les lignes concernées.
- **NEG-003** : une réponse avec un ancien mot n'est plus prise en compte.
  - Mitigation : la demande de précision rappelle les trois réponses.

## Alternatives étudiées

### ALT-001 - Garder `Keep`, `Modify`, `Redo`

**Raison du rejet** : deux vocabulaires subsisteraient.

### ALT-002 - Reconnaître les anciens mots en plus des nouveaux

**Raison du rejet** : la redondance que le demandeur veut supprimer resterait.

### ALT-003 - Refuser l'ADR de service sur toute ligne

**Raison du rejet** : un lien ou une note de cohérence contestés ne remettent pas en cause le service.

## Notes d'implémentation

- **IMP-001** : remplacer les mots dans les instructions et les scripts de `homelab`, tests compris.
- **IMP-002** : le journal des mesures Laya écrit les nouveaux mots et lit les anciens comme leurs équivalents.
- **IMP-003** : amender les quatre ADR remplacées en partie, à l'acceptation.
- **IMP-004** : réussite si aucune réponse ancienne n'est demandée par `homelab` et si ses tests passent.

## Références

- **REF-001** : [ADR-0154 - Rejeter propose une alternative](0154-rejeter-propose-une-alternative.md) — complète
- **REF-002** : [ADR-0062 - Réponse « Keep sauf »](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md) — remplace
- **REF-003** : [ADR-0081 - Capture des candidats-règles](0081-capture-des-candidats-regles-a-l-arbitrage.md) — remplace
- **REF-004** : [ADR-0135 - ADR de suivi des services](0135-adr-de-suivi-des-services-et-stacks-homelab.md) — remplace
- **REF-005** : [ADR-0137 - Mise à disposition par PR ou MR](0137-creation-de-mr-fusion-humaine-et-alignement-local.md) — remplace

## Historique des amendements

- **2026-12-30** : remplacement partiel par [ADR-0166](0166-homelab-options-de-validation-nommees.md). Sont remplacés : le sens de `Rejeter` (« une autre proposition est présentée »), `Commit seul` proposé après `Rejeter`, l'alternative proposée sur les autres lignes de l'ADR de service et le sens de `Corriger` sur une alternative nommée. Le reste de la décision est en vigueur.
