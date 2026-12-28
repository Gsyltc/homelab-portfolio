---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab (revue obligatoire)
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Domaine détecté en Initialisation, routé en Idéation

## Status

Accepted

## Date de création

2026-12-12

## Contexte

- **Problème** : la règle absolue n8n et le triage de domaine sont en Cadrage et exigent l'approbation de l'intention. Une demande n8n explicite traverse donc l'Initialisation, la pré-sélection et le gate humain avant d'être déléguée, alors que la règle dit « avant toute tâche ». `intake-framing` identifie un domaine déjà connu et ne produit rien d'utile.
- **Technique** : la détection est une recherche de mots-clés et d'existence (MCP), donc observable. Le routage est une décision de QUOI.
- **Organisation / humain** : décision Q14 du Responsable de la plateforme.
- **Tension** : délégation n8n la plus tôt possible ⇄ rôle d'observation de l'Initialisation (aucun choix).

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Règle absolue n8n inchangée : déclencheur explicite, délégation immédiate, aucune exception (SEC-1) | must |
| CRI-002 | Aucun choix ni question en Initialisation ([ADR-0078](0078-roles-de-phase-observer-quoi-comment.md)) | must |
| CRI-003 | Aucun stage sans sortie utile | should |

## Décision

1. **Initialisation** : consigne un fait de détection du domaine (`n8n` explicite, `home-assistant` explicite, stack, ambigu), par mots-clés. Aucune décision. Sur une demande n8n explicite, elle n'analyse ni ne lit aucun contenu n8n : elle consigne le fait seulement.
2. **Idéation** : la règle absolue n8n et le triage de domaine deviennent des stages d'Idéation, avant `scope-detection` et avant le gate léger.
   - n8n explicite : délégation immédiate à l'Expert n8n, sans attendre le gate, avant tout verrou de stack ([ADR-0080](0080-verrou-de-stack-pose-des-l-initialisation.md)). Aucune exception, pas même l'analyse.
   - Ambiguïté hors stack : recherche d'existence (MCP n8n et Home Assistant), sans analyse.
   - « Trouvé des deux côtés » et « inexistant sur une demande de vérification ou de modification » : arrêt et question à l'humain, portés par le gate léger. C'est une décision de QUOI.
3. **`intake-framing` est supprimé.** `home-assistant-branch` et `required-parameters-collection` consomment le routage de domaine.

Inchangé : les quatre cas d'aiguillage, la recherche sans analyse, l'invariant n8n.

## Conséquences

### Positives

- **POS-001** : une demande n8n explicite est déléguée avant toute pré-sélection ou gate.
- **POS-002** : un stage de moins, un artefact de moins.

### Négatives

- **NEG-001** : la détection est un fait consigné, pas une décision ; une détection erronée en Initialisation est corrigée par le routage en Idéation. Le routage ne s'appuie jamais seul sur le fait consigné.
- **NEG-002** : le gate léger porte une ligne de plus dans le cas d'ambiguïté persistante.

## Alternatives étudiées

### ALT-001 - Tout garder en Cadrage

**Raison du rejet** : le Cadrage décide le COMMENT ; le routage de domaine précède le périmètre.

### ALT-002 - Router en Initialisation

**Raison du rejet** : l'Initialisation ne choisit pas ; le routage délègue et arrête le flux.

## Notes d'implémentation

- **IMP-001** : remplace, dans [ADR-0077](0077-laya-routage-d-intention.md), « `n8n-absolute-rule` et `domain-triage` restent inchangés » pour ce qui touche à leur phase : les règles restent inchangées, leur place passe en Idéation.
- **IMP-002** : remplace la liste des stages du Cadrage (`n8n-absolute-rule`, `intake-framing`) dans [ADR-0018](0018-adaptation-modele-conductor-stages-protocols-homelab.md), et la mention de `n8n-absolute-rule` parmi les stages transverses dans [ADR-0021](0021-alignement-scopes-homelab-sur-ai-dlc.md). Le reste de ces ADR est inchangé.
- **IMP-003** : revue de l'Architecte de sécurité Homelab sur l'invariant n8n (ordre des stages d'Idéation).
- **IMP-004** : la recherche d'existence du triage est classée par le sensor `domain-existence` (quatre cas, aucun appel MCP, indisponible jamais lu comme inexistant). Un cas non tranché produit `domaine_a_arbitrer`, ligne du gate léger.

## Historique des amendements

- 2026-12-12 : revue de l'Architecte de sécurité Homelab. Premier avis `NEEDS_CHANGES` (réserve) : l'Initialisation ne lit aucun contenu n8n, la délégation n8n précède tout verrou de stack. Précisions inscrites ; second avis `OK`. Règle absolue n8n inchangée.
- 2026-12-13 : la délégation n8n avant tout gate est remplacée par le flux standard par l'[ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md). `n8n-absolute-rule` est supprimée ; `domain-triage` route seul le domaine, sous tous les scopes. L'Initialisation ne lit toujours aucun contenu n8n.
- 2026-12-13 : la délégation Home Assistant à l'Expert avant l'Idéation est remplacée par le flux standard par l'[ADR-0109](0109-home-assistant-flux-standard-cadrage-production-validation-application.md). `domain-triage` route seul le domaine, la demande poursuit l'Idéation. `home-assistant-branch` est remplacé par quatre stages. L'Initialisation ne lit toujours aucun contenu Home Assistant.
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `superseded_by` vidé, le remplacement étant partiel et l'ADR restant `Accepted` (valeur retirée : ADR-0108, ADR-0109).

## Références

- **REF-001** : [ADR-0077 - Routage d'intention : Laya non retenu](0077-laya-routage-d-intention.md)
- **REF-002** : [ADR-0018 - Adaptation du conducteur](0018-adaptation-modele-conductor-stages-protocols-homelab.md)
- **REF-003** : [ADR-0021 - Alignement des scopes](0021-alignement-scopes-homelab-sur-ai-dlc.md)
- **REF-004** : [ADR-0078 - Rôles de phase](0078-roles-de-phase-observer-quoi-comment.md)
