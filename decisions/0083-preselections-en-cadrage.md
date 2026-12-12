---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Pré-sélections en Cadrage

## Status

Accepted

## Date de création

2026-12-12

## Contexte

- **Problème** : Laya (authentification, base de données, criticité Uptime Kuma, groupes Authentik, Valkey) et le réseau choisissent des valeurs en Initialisation. Le gate de l'Idéation les présente ensuite, avec du COMMENT dans un gate de QUOI.
- **Technique** : [ADR-0062](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md) fusionne l'Idéation et le Cadrage en un message pour limiter les tours. La fusion exécute le travail du Cadrage en Idéation.
- **Organisation / humain** : décision Q12 du Responsable de la plateforme, après [ADR-0078](0078-roles-de-phase-observer-quoi-comment.md) : Initialisation sans choix, Cadrage = COMMENT.
- **Tension** : pré-sélection plus tardive ⇄ moins de tours avant la Production.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Règles de Laya inchangées : contrats, seuils, gardes de preuve, échec fermé, `RULE-GL-011` | must |
| CRI-002 | Aucun choix en Initialisation, aucun COMMENT en Idéation ([ADR-0078](0078-roles-de-phase-observer-quoi-comment.md)) | must |
| CRI-003 | Chaque ligne reste présentée et validée séparément ; aucun silence ne vaut Keep | must |
| CRI-004 | Un seul message de COMMENT, sans gate de fusion | should |

## Décision

1. **Un stage de pré-sélection en tête du Cadrage** : Laya (authentification, base de données, Kuma, groupe principal, groupe additionnel, Valkey), réseau, FQDN, stockage, liste des valeurs Vault (noms, jamais les valeurs).
2. **Le gate d'ouverture fusionné est retiré.** Le Cadrage porte un seul message de COMMENT, validé au gate du Cadrage (`granular`). Les règles « ligne sans alternative » et « Keep sauf … » de [ADR-0062](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md) restent en vigueur.
3. **Laya démarre et s'arrête dans ce stage.** Le démarrage anticipé et l'arrêt à l'acceptation du gate d'Idéation disparaissent. Le verdict humain se consigne au journal à la lecture des réponses, sans le service.
4. **Initialisation** : seule l'observation reste (`deployment-target-preselection` : image, script, cibles disponibles). Aucune valeur n'y est choisie.
5. **Inchangé** : script, contrats, seuils, abstention, mode dégradé (l'humain tranche au gate du Cadrage), applicabilité, `RULE-GL-011`, [ADR-0063](0063-garde-de-preuve-et-boucle-de-scoring-laya.md).

## Conséquences

### Positives

- **POS-001** : le gate de l'Idéation ne porte plus que du QUOI.
- **POS-002** : un seul producteur des paramètres de COMMENT, dans une seule phase.
- **POS-003** : plus de condition de fusion à évaluer ni de gate `ouverture`.

### Négatives

- **NEG-001** : le délai de démarrage du service (jusqu'à 180 s) est vu par l'humain au Cadrage, en tête de phase. Le démarrage anticipé précédait déjà le gate d'Idéation : ce n'est pas une régression. Le démarrage de Laya n'engage aucun artefact de COMMENT.
- **NEG-002** : quand une décision de QUOI reste à confirmer, l'humain reçoit deux messages avant la Production (gate léger, puis Cadrage) là où la fusion en donnait un. Sans décision de QUOI, il n'en reçoit qu'un ([ADR-0084](0084-gate-leger-unique-et-conditionnel.md)).
- **NEG-003** : la pré-sélection Laya porte l'invariant d'authentification (`RULE-GL-011`) dans une autre phase. Le script et le contrat ne changent pas ; l'échec fermé doit être revérifié après le déplacement.

## Alternatives étudiées

### ALT-001 - Conserver Laya en Initialisation

**Raison du rejet** : l'Initialisation choisirait des valeurs et le gate de QUOI présenterait du COMMENT.

### ALT-002 - Conserver le gate d'ouverture fusionné

**Raison du rejet** : il exécute le Cadrage en Idéation et dépend d'une condition de fusion à quatre critères.

### ALT-003 - Démarrer Laya à la publication du gate d'Idéation

**Raison du rejet** : masque le délai, mais ajoute une dépendance entre phases et un arrêt à une étape sans lien avec Laya.

## Notes d'implémentation

- **IMP-001** : remplace, dans [ADR-0062](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md), la décision 3 (gate d'ouverture fusionné), IMP-001 pour le sensor `initial-proposal` rattaché à l'Idéation (le sensor suit les pré-sélections au Cadrage) et la phrase « Le sensor `required-parameters` s'exécute avant le gate fusionné » (le sensor reste bloquant avant le gate du Cadrage, y compris après le renommage de l'IMP-005), et IMP-003 (gate `ouverture`). Les décisions 1 et 2 sont inchangées.
- **IMP-002** : remplace, dans [ADR-0072](0072-stage-unique-de-preselection-laya.md), le titre « en Phase 0 », « Un stage unique `laya-preselection` en Phase 0 », « l'humain tranche au gate léger » (mode dégradé), « verdict humain (`intent-scope-approval`) ; arrêt du service à l'acceptation du gate » (Inchangé) et le chemin du stage en IMP-001. La chaîne de stages (dépendance à `deployment-target-preselection`) est inchangée.
- **IMP-003** : [ADR-0073](0073-laya-activation-valkey.md) à [ADR-0075](0075-laya-mode-healthcheck.md) : les renvois à `intent-scope-approval` et à la validation « au gate léger » se lisent « au gate du Cadrage ». Aucun contrat ni règle ne change.
- **IMP-004** : aucun ADR existant n'est modifié.
- **IMP-005** : la mise en œuvre renomme le sensor `initial-proposal` (`preselection-complete`) et met à jour les renvois ; le stage et le message sont décrits par les tâches de mise en œuvre.

## Références

- **REF-001** : [ADR-0062 - Gate d'ouverture fusionné](0062-gate-ouverture-fusionne-et-reponse-keep-sauf.md)
- **REF-002** : [ADR-0072 - Stage unique de pré-sélection Laya](0072-stage-unique-de-preselection-laya.md)
- **REF-003** : [ADR-0078 - Rôles de phase](0078-roles-de-phase-observer-quoi-comment.md)
- **REF-004** : [ADR-0084 - Gate léger unique et conditionnel](0084-gate-leger-unique-et-conditionnel.md)
