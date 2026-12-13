---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Capitalisation des règles : stage dédié `rules-capitalization`

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `closure` porte trois rôles : contrôle final, clôture, capitalisation des règles. Le Step 3 émet une sollicitation (message Keep / Modify / Redo par candidat, écriture dans `homelab/rules/`) alors que `human_gate: none` ([ADR-0096](0096-cloture-sans-gate-et-dependance-par-voie-exclusive.md) point 5). Revue HOM-435, F-21.
- **Technique** : [ADR-0087](0087-human-gate-sollicitation-emise.md) définit `human_gate` comme la sollicitation émise par le stage. La valeur `none` de `closure` contredit donc son Step 3.
- **Technique** : le Step 3 ne bloque pas la clôture : `Done` est posé au Step 2. Le rapport de scoring Laya, au `## Learn` de `closure`, alimente ce même Step 3.
- **Technique** : la phase Déploiement vaut `none`, sauf `kestra-deployment` (`explicit`) ([ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md)). Chaque stage de la phase consomme une autorisation (`deploiement-autorisation`).
- **Tension** : un gate déclaré fidèlement ⇄ un stage de plus dans la dernière phase.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | `human_gate` décrit la sollicitation réellement émise | must (3) |
| CRI-002 | La capitalisation ne bloque jamais la clôture | must (3) |
| CRI-003 | Un rôle par stage | should (2) |
| CRI-004 | Aucun changement du contrat de capitalisation (qualification, message séparé, contrôles) | must (3) |
| CRI-005 | Coût de migration faible | nice-to-have (1) |

## Décision

La capitalisation des règles quitte `closure` pour un stage dédié `rules-capitalization`.

1. **Stage** : `deploiement`, `ALWAYS`, `human_gate: granular`, `mode: inline`, après `closure`. Il reprend à l'identique le Step 3 de `closure` (qualification, message séparé, contrôles) et le rapport de scoring Laya du `## Learn` de `closure`.
2. **Dépendance** : `closure` produit `cloture_effectuee` ; `rules-capitalization` le consomme (`required: true`) et requiert `closure`. Le stage ne s'exécute qu'après `Done` et ne bloque pas la clôture.
3. **`closure`** : `human_gate: none` devient exact. Il garde le contrôle final et la clôture.
4. **Plafond de phase** : la phase Déploiement admet `granular` pour ce seul stage. Il consomme la clôture au lieu d'une autorisation : aucune action à impact n'y est exécutée, l'écriture dans `homelab/rules/` suit la réponse humaine par règle.
5. **Renvois** : `conductor`, `rules/README.md`, `output-format`, `stage-protocol`, `required-parameters-collection`, matrice des scopes.

Justification : `closure` n'émet plus aucune sollicitation ; la seule sollicitation de fin de workflow est portée par un stage qui la déclare.

## Conséquences

### Positives

- **POS-001** : `human_gate` de `closure` et de `rules-capitalization` décrit la sollicitation réelle.
- **POS-002** : `closure` n'a plus qu'un rôle de clôture ; la capitalisation se lit dans une seule fiche.
- **POS-003** : aucun changement de comportement pour l'humain : même message, mêmes contrôles, même moment.

### Négatives

- **NEG-001** : un stage de plus (28 fiches), une ligne de plus dans la matrice des scopes. *Mitigation* : contrôle `renvoi-invalide` sur les renvois.
- **NEG-002** : exception de plafond de phase en Déploiement, avec une règle de cohérence dédiée. *Mitigation* : exception nommée dans `stage-definition.md`, limitée à ce stage.

## Alternatives étudiées

### ALT-001 - Garder la capitalisation dans `closure`

Conserver [ADR-0096](0096-cloture-sans-gate-et-dependance-par-voie-exclusive.md) point 5 : le message relève de la boucle d'apprentissage, pas d'un gate.

**Raison du rejet** : le champ `human_gate` ne décrit plus la sollicitation émise ; `closure` garde trois rôles.

| Critère | Poids | Référence | ALT-001 |
| --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 |
| CRI-002 | 3 | 0 | 0 |
| CRI-003 | 2 | 0 | −2 |
| CRI-004 | 3 | 0 | 0 |
| CRI-005 | 1 | 0 | +1 |
| **Total** | | **0** | **−4** |

La référence est la décision retenue.

## Notes d'implémentation

- **IMP-001** : fiche `homelab/common/stages/deploiement/rules-capitalization.md` ; `closure.md` : Step 3 et Laya retirés, `produces: [cloture_effectuee]`.
- **IMP-002** : `stage-definition.md` (plafond de phase, règle de cohérence), `stage-protocol.md` § 6 et `## Learn`, `conductor.md`, `rules/README.md`, `output-format.md`, `scopes-and-axes.md`, `README.md` (nombre de fiches).
- **IMP-003** : consigner au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Historique des amendements

- Cette décision amende [ADR-0096](0096-cloture-sans-gate-et-dependance-par-voie-exclusive.md) point 5 et complète [ADR-0087](0087-human-gate-sollicitation-emise.md) (plafond de phase).

## Références

- **REF-001** : [ADR-0096](0096-cloture-sans-gate-et-dependance-par-voie-exclusive.md) - `closure` sans gate
- **REF-002** : [ADR-0087](0087-human-gate-sollicitation-emise.md) - `human_gate` décrit la sollicitation émise par le stage
- **REF-003** : [ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md) - Phase Déploiement distincte de la Validation
