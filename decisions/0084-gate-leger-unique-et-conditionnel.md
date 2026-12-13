---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Un seul gate léger par parcours, activé seulement si nécessaire

## Status

Accepted

## Date de création

2026-12-12

## Contexte

- **Problème** : le gate léger d'Idéation est toujours posté, même quand rien n'est à décider. Il porte aujourd'hui du COMMENT (pré-sélections, FQDN, valeurs Vault).
- **Technique** : [ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md) fixe un gate léger unique pour `service-version-update`, porté par la Validation. [ADR-0083](0083-preselections-en-cadrage.md) retire le COMMENT du gate d'Idéation.
- **Organisation / humain** : décision Q13 du Responsable de la plateforme : « 1 seul gate léger (activé si nécessaire uniquement) ».
- **Tension** : moins de messages ⇄ aucun scope engagé sans validation humaine.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune action à impact sans validation humaine explicite ; aucun silence ne vaut Keep | must |
| CRI-002 | Le gate léger ne porte que du QUOI | must |
| CRI-003 | Un message vide n'est pas envoyé | should |
| CRI-004 | Un seul gate léger par parcours | should |

## Décision

1. **Un seul gate léger par parcours**, en Idéation, **activé seulement s'il reste une décision de QUOI** :
   - scope ou axes à confirmer ;
   - cible Docker ou Proxmox à arbitrer ;
   - domaine ou intention ambigus.
2. **Défaut fermé** : une détection manquante, en échec ou en doute (intention, scope, cible, domaine) compte comme décision de QUOI et pose le gate.
3. **Sans décision de QUOI, aucun message.** Les éléments déduits (intention, scope, axes, cible, domaine) sont consignés et repris en tête du message du Cadrage, première sollicitation de l'humain. Ce sont des lignes validées une à une par le gate du Cadrage (`granular`), sans Keep implicite. Le scope n'est jamais engagé en silence : aucun artefact de COMMENT n'est produit avant ce message.
4. **Parcours `service-version-update`** : l'enjeu de version n'active aucun gate en Idéation. L'analyse d'impact n'a pas de gate propre ([ADR-0085](0085-analyse-d-impact-de-version-en-ideation.md)) ; seuls le halt de cet ADR et le gate léger de `version-update-application` (Validation, [ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md)) portent l'enjeu.
5. **Le gate léger ne contient aucune ligne de COMMENT** : ni pré-sélection, ni FQDN, ni stockage, ni valeur Vault ([ADR-0083](0083-preselections-en-cadrage.md)).
6. **Inchangé** : forme des réponses (Keep / Modify / Redo, « Keep sauf … »), validation de chaque ligne, silence jamais valant Keep, gate final de la Validation, contrôle du scope (plancher des axes).

## Conséquences

### Positives

- **POS-001** : aucun message vide : un parcours sans décision de QUOI n'a qu'un message avant la Production.
- **POS-002** : un gate de QUOI, un gate de COMMENT : chaque message a un rôle unique.
- **POS-003** : le critère d'activation est une liste fermée, vérifiable.

### Négatives

- **NEG-001** : l'humain découvre le scope déduit dans le message du Cadrage ; une erreur de scope coûte un Redo à ce moment-là. Atténuation : rien de COMMENT n'est produit avant ce message.
- **NEG-002** : la condition d'activation dépend de la détection (intention, scope, cible). Une détection fausse mais confiante supprime le gate. Atténuation : le défaut fermé couvre l'absence, l'échec et le doute ; le message du Cadrage ouvre sur les éléments déduits, validés ligne à ligne.
- **NEG-003** : quatre conditions à maintenir. Une condition oubliée à l'ajout d'un nouveau cas de QUOI supprime un gate qui aurait dû exister.

## Alternatives étudiées

### ALT-001 - Gate léger toujours posté

**Raison du rejet** : message vide quand rien n'est à décider ; viole « un message vide n'est pas envoyé ».

### ALT-002 - Aucun gate léger, tout au Cadrage

**Raison du rejet** : une décision de QUOI (cible, domaine ambigu, scope) engagerait le Cadrage sur une base non confirmée.

### ALT-003 - Gate d'ouverture fusionné

**Raison du rejet** : retiré par [ADR-0083](0083-preselections-en-cadrage.md).

## Notes d'implémentation

- **IMP-001** : remplace, dans [ADR-0017](0017-passage-5-phases-et-mode-autonomie-homelab.md), « (1.3) **gate humain léger** approuvant intention + périmètre » (Idéation) : le gate est conditionnel. Les autres éléments de la phase restent.
- **IMP-002** : remplace, dans [ADR-0062](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md), la décision 3 (déjà visée par [ADR-0083](0083-preselections-en-cadrage.md)). Le gate léger se pose sur son seul critère d'activation ; les quatre conditions de fusion disparaissent.
- **IMP-003** : [ADR-0079](0079-domaine-detecte-en-initialisation-route-en-ideation.md) : « Trouvé des deux côtés » et « inexistant » sont déjà portés par le gate léger ; ils comptent comme domaine ambigu.
- **IMP-004** : la mise en œuvre décrit les ordres d'exécution, le message d'Idéation et la reprise de ses éléments en tête du message du Cadrage ; les consignes de notification n'existent que pour un gate posté.
- **IMP-005** : aucun ADR existant n'est modifié.

## Historique des amendements

- 2026-12-13 : le gate léger du parcours `service-version-update` est porté par `version-update-approval` ; `version-update-application` n'est plus un stage de gate ([ADR-0093](0093-parcours-version-approbation-et-application-scindees.md)).

## Références

- **REF-001** : [ADR-0044 - Parcours `service-version-update`](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md)
- **REF-002** : [ADR-0062 - Gate d'ouverture fusionné](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md)
- **REF-003** : [ADR-0083 - Pré-sélections en Cadrage](0083-preselections-en-cadrage.md)
- **REF-004** : [ADR-0085 - Analyse d'impact de version en Idéation](0085-analyse-d-impact-de-version-en-ideation.md)
