---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Spécialiste Déploiement Kestra
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Voies complètes de `closure` et `kestra-deployment`, parcours `service-version-update`

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `closure` et `kestra-deployment` déclarent leurs voies ([ADR-0098](0098-voies-exclusives-requires-stage-any-of.md)), mais la voie `version` (scope `service-version-update`) reste incomplète. Aucun contrôle ne la voit.
- **Technique** : `closure` exclut `service-version-update` de ses `scopes`. Elle garde `human-granular-validation` en prérequis commun et `validation_humaine_explicite` en `required: true`. Or ce stage est inactif sous ce scope : l'artefact n'y est jamais produit.
- **Technique** : `kestra-deployment` garde `human-granular-validation` en prérequis commun alors qu'il est inactif sous ce scope. Sur la voie version, l'autorisation vient de `version-update-approval`.
- **Technique** : `closure` n'a de `required_on` que pour `depot_fichiers_confirme`. Les artefacts des voies `version`, `n8n` et `home-assistant` sont facultatifs : leur absence est tolérée.
- **Technique** : le contrôle des valeurs (`vault-placeholder-absent`) lit `parametres.json`. Aucun stage actif sous `service-version-update` ne le produit. Au lancement et à la clôture, le contrôle renvoie `⛔ aucun fichier dans le périmètre`.
- **Technique** : `stage_lint.py` exige un `consumes` obligatoire pour tout stage de Déploiement (`deploiement-autorisation`). Il ne lit pas `required_on`.
- **Métier** : aucune clôture ni lancement sans autorisation humaine de la voie suivie, ni contrôle des valeurs.
- **Tension** : un seul stage de clôture et de lancement ⇄ autorisation et clés attendues propres à chaque voie.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque voie atteint `Done` : tous les artefacts obligatoires ont un producteur actif sous ses scopes | must (3) |
| CRI-002 | Le contrôle des valeurs dispose d'un ensemble de clés attendues non vide sur chaque voie | must (3) |
| CRI-003 | Un stage par rôle, sans duplication de fiche | should (2) |
| CRI-004 | Coût de migration faible | nice-to-have (1) |

## Décision

`closure` et `kestra-deployment` portent des voies exclusives complètes : prérequis, autorisation et artefacts attendus de chaque voie sont déclarés dans le front-matter. `closure` couvre `service-version-update`.

1. **`closure`** : `scopes` inclut `service-version-update`. `requires_stage` est vide ; `human-granular-validation` entre dans les voies `standard`, `n8n` et `home-assistant`, `version-update-approval` et `version-update-application` dans la voie `version`.
2. **Autorisation par voie** : `validation_humaine_explicite` en `required_on: [standard, n8n, home-assistant]`, `autorisation_ecriture_version` en `required_on: [version]`. Les artefacts de livrable portent aussi `required_on` : `depot_fichiers_confirme` (`standard`), `version_ecrite_vault` (`version`), `flux_n8n_propose_ou_applique` (`n8n`), `modification_home_assistant_proposee_ou_appliquee` (`home-assistant`).
3. **`kestra-deployment`** : `human-granular-validation` dans la voie `standard`, `version-update-approval` dans la voie `version`. `version_ecrite_vault` en `required_on: [version]`.
4. **Clés attendues de la voie version** : `version-update-application` écrit `.a-valider/<id>/<stack>/cles-version.json` (`{"stack_name", "cles"}`), soit les noms des clés écrites (`VERSION` ou `VERSION_<NOM_DU_SERVICE>`), sans valeur. `vault-placeholder-absent` lit ce fichier sur le montage `env_variables`, sans compose. `closure` le supprime avec le répertoire.
5. **Lint** : le contrôle `deploiement-autorisation` accepte une entrée `required_on` comme autorisation obligatoire sur une voie. Sans cela, une autorisation propre à chaque voie ne peut pas s'exprimer.
6. **Gates** : `phase4-phase5` et `phase5-cloture` couvrent déjà la voie version (`autorisation_ecriture_version`, `version_ecrite_vault`) ; aucun changement.

Justification : les voies de l'[ADR-0098](0098-voies-exclusives-requires-stage-any-of.md) rendent le graphe exact sans dupliquer de stage. `cles-version.json` reprend la logique de l'[ADR-0100](0100-cycle-de-vie-repertoire-de-relecture-parametres-conserve.md) : une seule source des clés attendues, sans valeur de secret.

## Conséquences

### Positives

- **POS-001** : chaque voie (`standard`, `version`, `n8n`, `home-assistant`) atteint `Done` sur le papier.
- **POS-002** : le contrôle des valeurs de la voie version lit un ensemble de clés non vide, au lancement et à la clôture.
- **POS-003** : l'absence d'un artefact de voie arrête `closure` au lieu d'être tolérée.
- **POS-004** : aucun stage dupliqué.

### Négatives

- **NEG-001** : un fichier de travail de plus (`cles-version.json`) à écrire, lire et supprimer. *Mitigation* : sans valeur de secret, supprimé par `closure`.
- **NEG-002** : le sensor gère deux formes de fichier d'entrée. *Mitigation* : même contrôle de valeurs, tests par voie.
- **NEG-003** : `closure` ne porte plus d'artefact `required: true`. L'obligation vient de `required_on` et le lint la lit désormais. *Mitigation* : test de `deploiement-autorisation` avec `required_on`.

## Alternatives étudiées

### ALT-001 - Stage de clôture propre au parcours version

Une fiche `closure-version` qui consomme `autorisation_ecriture_version`.

**Raison du rejet** : duplique le récapitulatif, le contrôle final et la suppression du répertoire ; deux fiches à maintenir pour un même rôle.

### ALT-002 - Produire `validation_humaine_explicite` depuis `version-update-approval`

Le gate léger produit aussi l'artefact commun, `closure` garde un `required: true` unique.

**Raison du rejet** : un artefact, deux sens (validation granulaire, gate léger) ; `gates.md` et la matrice des autorisations à réaligner.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | 0 | 0 |
| CRI-003 | 2 | 0 | −2 | 0 |
| CRI-004 | 1 | 0 | −1 | −1 |
| **Total** | | **0** | **−3** | **−1** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `closure` et `kestra-deployment` (front-matter, Step 0 bis, Steps 1.1 à 1.3 et 2) ; `version-update-application` Step 3 ; `homelab/common/protocols/scopes-and-axes.md` (ligne `closure`) ; `review-directory.md`.
- **IMP-002** : `homelab/scripts/sensors/vault_placeholder_absent.py`, `homelab/sensors/sensors/vault-placeholder-absent.md` (`matches`, contrat) et `homelab/scripts/tests/test_sensors.py`.
- **IMP-003** : `scripts/stage_lint.py` (`deploiement-autorisation`), `stage-definition.md` et `scripts/tests/test_stage_lint.py`.
- **IMP-004** : consigner au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Références

- **REF-001** : [ADR-0096](0096-cloture-sans-gate-et-dependance-par-voie-exclusive.md) - Clôture sans gate et dépendance par voie exclusive
- **REF-002** : [ADR-0098](0098-voies-exclusives-requires-stage-any-of.md) - Voies exclusives : `requires_stage_any_of`
- **REF-003** : [ADR-0100](0100-cycle-de-vie-repertoire-de-relecture-parametres-conserve.md) - Cycle de vie du répertoire de relecture
- **REF-004** : [ADR-0093](0093-parcours-version-approbation-et-application-scindees.md) - Parcours version : approbation et application scindées
