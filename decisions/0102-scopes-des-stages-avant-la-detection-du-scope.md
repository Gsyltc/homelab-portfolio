---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Scopes des stages exécutés avant la détection du scope

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : le champ `scopes` d'un stage dit sous quels scopes il est actif. Avant `scope-detection`, aucun scope n'est connu : la liste n'a pas de sens.
- **Technique** : `intent-capture` exclut `service-version-update` et `home-assistant`, alors que `scope-detection` le requiert (`intention_capturee`, `required: true`).
- **Technique** : `deployment-target-preselection` exclut `service-version-update` alors que sa condition (`domaine_detecte` = stack) est vraie sous ce scope : `cibles_disponibles` n'y est jamais produit.
- **Technique** : `concurrency-lock-read`, `official-documentation` et `domain-triage` portent des listes partielles, sans lien avec le moment où ils s'exécutent. Leur condition de domaine filtre déjà.
- **Métier** : aucun artefact requis ne doit manquer ni être exigé à tort sous un scope.
- **Tension** : liste de scopes exacte par stage ⇄ scope inconnu à l'exécution.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Tout artefact requis en aval a un producteur actif sous chaque scope de l'aval | must (3) |
| CRI-002 | Aucune dépendance circulaire avec la détection du scope | must (3) |
| CRI-003 | Un seul endroit porte le filtre d'un stage | should (2) |
| CRI-004 | Coût de migration faible | nice-to-have (1) |

## Décision

Un stage exécuté avant `scope-detection` liste les 8 scopes dans `scopes`. Sa `condition` porte seule le filtre (domaine). Le scope n'intervient qu'à partir de `scope-detection`.

1. **Fiches concernées** : `concurrency-lock-read`, `official-documentation`, `deployment-target-preselection`, `domain-triage`, `intent-capture`. `labels-audit-init`, `stack-detection` et `n8n-absolute-rule` listent déjà les 8 scopes.
2. **Stages après la détection** : `preselection`, `required-parameters-collection` et `central-quality-control` sont inactifs sous `service-version-update`. Leur condition l'écrit (domaine stack et scope autre que `service-version-update`) ; la matrice des scopes passe à ❌.
3. **Gate `phase1-sortie`** : `intention_capturee` suit les scopes de `intent-capture`, hors `n8n` (délégation avant ce stage).

Justification : le filtre de domaine existe déjà dans la condition de chaque fiche. Y ajouter un scope fictif ferait dépendre ces stages de leur propre aval.

## Conséquences

### Positives

- **POS-001** : `scope-detection` trouve `intention_capturee` sous chaque scope.
- **POS-002** : `cibles_disponibles` est produit pour toute demande de stack, `service-version-update` compris.
- **POS-003** : la condition de domaine est l'unique filtre de ces stages.

### Négatives

- **NEG-001** : `scopes` ne filtre plus ces stages ; une condition fausse les exécuterait à tort. *Mitigation* : `condition` testable exigée pour `CONDITIONAL`, conditions de domaine dans `gates.md` ([ADR-0103](0103-conditions-de-domaine-d-autorisation-et-de-cible-des-gates.md)).
- **NEG-002** : `deployment-target-preselection` s'exécute sous `service-version-update`. *Mitigation* : une stack existante n'engage aucune recherche (Step 1).
- **NEG-003** : la matrice ne distingue plus ces stages par scope. *Mitigation* : note de lecture sous la matrice.

## Alternatives étudiées

### ALT-001 - Scope provisoire évalué par stage

Chaque stage lit `scope_propose` pour savoir s'il est actif.

**Raison du rejet** : `scope_propose` vient de `scope-detection`, qui requiert `intent-capture` : dépendance circulaire.

### ALT-002 - Statu quo

Listes de scopes propres à chaque fiche.

**Raison du rejet** : `intention_capturee` et `cibles_disponibles` manquent sous des scopes où l'aval les exige.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | −3 |
| CRI-002 | 3 | 0 | −3 | 0 |
| CRI-003 | 2 | 0 | −2 | 0 |
| CRI-004 | 1 | 0 | −1 | +1 |
| **Total** | | **0** | **−6** | **−2** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : front-matter des 5 fiches ; conditions de `preselection`, `required-parameters-collection`, `central-quality-control`.
- **IMP-002** : `stage-definition.md` (règle de cohérence), `scopes-and-axes.md` (matrice et note), `gates.md` (`phase1-sortie`).
- **IMP-003** : consigner au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Historique des amendements

- 2026-12-13 : par l'[ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md), `n8n-absolute-rule` est supprimée et le scope `n8n` scindé en `n8n-ecriture` et `n8n-lecture`, qui s'ajoutent aux scopes listés avant `scope-detection` (neuf au total). Gate `phase1-sortie` : `intention_capturee` suit les scopes de `intent-capture`, n8n compris (plus de délégation avant ce stage).
- 2026-12-13 : par l'[ADR-0109](0109-home-assistant-flux-standard-cadrage-production-validation-application.md), le scope `home-assistant` est scindé en `home-assistant-ecriture` et `home-assistant-lecture`, qui s'ajoutent aux scopes listés avant `scope-detection` (dix au total). Gate `phase1-sortie` : `intention_capturee` suit les scopes de `intent-capture`, Home Assistant compris (plus de délégation avant ce stage).
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `superseded_by` vidé, le remplacement étant partiel et l'ADR restant `Accepted` (valeur retirée : ADR-0108, ADR-0109).

## Références

- **REF-001** : [ADR-0079](0079-domaine-detecte-en-initialisation-route-en-ideation.md) - Domaine détecté en Initialisation, routé en Idéation
- **REF-002** : [ADR-0098](0098-voies-exclusives-requires-stage-any-of.md) - Voies exclusives : `requires_stage_any_of`
- **REF-003** : [ADR-0099](0099-gates-noms-alignes-sur-produces-et-source-stage.md) - Gates : noms alignés sur `produces`
