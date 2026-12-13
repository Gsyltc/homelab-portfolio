---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Spécialiste Déploiement Kestra
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Parcours de mise à jour de version : approbation et application scindées

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `version-update-application` présentait le gate, écrivait la clé de version et enchaînait le déploiement. Elle produisait aussi `depot_fichiers_confirme`, alors que le parcours ne dépose aucun fichier.
- **Technique** : l'[ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md) (point 7) place l'acceptation légère en Validation (`version-update-approval`) et l'écriture de `VERSION` en Déploiement (`version-update-application`, `human_gate: none`). La scission existe ; le contenu de la fiche d'application n'a pas été revu.
- **Technique** : `kestra-deployment` consomme `depot_fichiers_confirme` en `required: true`. Ce consommateur masque l'absence de dépôt sur le parcours version.
- **Technique** : les voies standard et version sont exclusives par scope. Le lint ne sait pas l'exprimer avant une décision distincte sur les voies exclusives.
- **Métier** : l'acceptation légère autorise l'écriture de la clé et l'intention de déployer. Le lancement Kestra reste soumis à son propre contrôle et à son propre accord.
- **Tension** : un artefact produit = un fait réel ⇄ obligation de consommation vérifiable par le lint sur la chaîne de lancement.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un stage porte une seule action à impact, avec une seule autorisation | must (3) |
| CRI-002 | Un artefact produit correspond à un fait réellement accompli | must (3) |
| CRI-003 | Gate léger unique et garde-fous d'écriture inchangés | must (3) |
| CRI-004 | Consommation de `depot_fichiers_confirme` imposée par le lint sur la chaîne de lancement | should (2) |

## Décision

Confirmer la scission des deux stages et limiter `version-update-application` à l'écriture de la clé de version. Chaque artefact produit correspond alors à une action réelle.

1. **`version-update-approval`** (Validation, `light`) : inchangé. Produit `autorisation_ecriture_version` et `intention_deploiement`.
2. **`version-update-application`** (Déploiement, `none`) : écriture seule des clés de version. `produces` : `version_ecrite_vault`. Elle ne produit plus `depot_fichiers_confirme`.
3. **Chaînage** : le Step « Poursuivre vers le déploiement Kestra » est retiré. L'enchaînement relève de `requires_stage` de `kestra-deployment`, qui reste soumis à ses propres contrôles et accord.
4. **`kestra-deployment`** : `depot_fichiers_confirme` passe en `required: false`. `version_ecrite_vault` reste facultatif. L'exclusivité des voies reste portée par le Step 0 bis, jusqu'à la décision sur les voies exclusives.
5. **Inchangé** : gate léger unique, garde-fous d'écriture (clés de version seules, read-modify-write, aucune valeur dans les traces, token révoqué), ADR-0044 sur le fond.

Hors périmètre, traité par des décisions distinctes : accord de lancement de `kestra-deployment`, voies exclusives (`requires_stage_any_of`), noms et `source_stage` de `gates.md`.

## Conséquences

### Positives

- **POS-001** : `version-update-application` ne fait qu'écrire. Son artefact `version_ecrite_vault` reflète l'écriture.
- **POS-002** : `depot_fichiers_confirme` n'est plus produit que par `file-deposit`. Il ne contredit plus l'absence de dépôt.
- **POS-003** : le lancement Kestra du parcours version dépend de son propre stage, pas d'un Step de chaînage dans l'écriture.

### Négatives

- **NEG-001** : `kestra-deployment` ne peut plus imposer `depot_fichiers_confirme` sur la voie standard. *Mitigation* : `file-deposit` reste requis dans `requires_stage` et le Step 0 bis ; rétabli par l'obligation par voie de la décision sur les voies exclusives.
- **NEG-002** : renvois à mettre à jour : scope `service-version-update`, `scopes-and-axes`, conducteur, ADR-0044, ADR-0084 et ADR-0085 (chemins et nom de stage). *Mitigation* : amendement par ajout à l'historique, recherche d'occurrences en fin de mise en œuvre (IMP-005).

## Alternatives étudiées

### ALT-001 - Garder un stage unique

Un seul stage porte le gate léger, l'écriture et le chaînage.

**Raison du rejet** : une acceptation, une écriture et un lancement dans une fiche. Le stage mélange une action de validation et une action réelle, contraire à la séparation des phases de l'ADR-0091.

### ALT-002 - Scinder en gardant `depot_fichiers_confirme` produit par l'application

Statu quo : deux stages, l'application produit `depot_fichiers_confirme` pour satisfaire `kestra-deployment`.

**Raison du rejet** : l'artefact atteste un dépôt qui n'a pas eu lieu. Un artefact fictif contredit CRI-002.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | −3 | −3 |
| CRI-003 | 3 | 0 | 0 | 0 |
| CRI-004 | 2 | 0 | +2 | +2 |
| **Total** | | **0** | **−4** | **−1** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `version-update-application` : `produces: [version_ecrite_vault]`, retirer le Step 3 et la mention de `depot_fichiers_confirme`, `outputs` et `condition` alignés.
- **IMP-002** : `kestra-deployment` : `depot_fichiers_confirme` en `required: false`, Step 0 bis (voie version) sans `depot_fichiers_confirme`.
- **IMP-003** : scope `service-version-update` (étapes, diagramme), note de `scopes-and-axes`, tableau du conducteur si concerné.
- **IMP-004** : amender les ADR-0044, 0084 et 0085 par ajout à leur historique : le gate léger est porté par `version-update-approval` (Validation), l'écriture par `version-update-application` (Déploiement). Consigner la livraison au `CHANGELOG.md`.
- **IMP-005** : `stage_lint.py --workflow homelab --strict` et tests sans écart ; rechercher les renvois à l'ancien rôle de `version-update-application`.

## Références

- **REF-001** : [ADR-0044 - Parcours `service-version-update`, gate léger unique, écriture de `VERSION`](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md)
- **REF-002** : [ADR-0084 - Gate léger unique et conditionnel](0084-gate-leger-unique-et-conditionnel.md)
- **REF-003** : [ADR-0085 - Analyse d'impact de version en Idéation](0085-analyse-d-impact-de-version-en-ideation.md)
- **REF-004** : [ADR-0091 - Phase Déploiement distincte de la Validation](0091-phase-deploiement-distincte-de-la-validation.md)
- **REF-005** : [ADR-0092 - Écriture des clés Vault dans un stage distinct](0092-ecriture-des-cles-vault-dans-un-stage-distinct.md)
