---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Gates : noms alignés sur `produces`, `source_stage` par artefact

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `gates.md` exige des artefacts que aucun stage ne produit sous ce nom. Le rapport de gate signale alors un écart sans indiquer où le corriger.
- **Technique** : `livrable_tfvars_present`, `livrable_compose_present` et `qa_passe` n'existent pas dans les `produces` (`livrable_tfvars`, `livrable_compose`, `rapport_qa`). `verrou_stack_pose`, `decision_quoi_tracee`, `cible_retenue` et `auth_type_fige_ou_reporte` n'ont aucun producteur déclaré.
- **Technique** : seul `controle_securite_posture` porte `source_stage`, dans `conditional_on_scope`. Les autres artefacts n'ont pas de stage source.
- **Technique** : `phase5-cloture` n'exige que `depot_fichiers_confirme` et `deploiement_kestra_si_demande`. Les produits des voies version, `n8n` et `home-assistant` en sont absents, et `depot_fichiers_confirme` est exigé sans condition alors qu'il est impossible sur ces trois voies. Les artefacts de Production (`livrable_compose`, `rapport_qa`) sont aussi exigés sur des scopes où le stage producteur ne s'exécute pas.
- **Technique** : `stage_lint.py` compte un artefact de `artefacts_requis` comme consommé (`artefact-orphelin`). Un nom sans producteur n'est jamais rapproché d'un `produces`. Le bloc `prerequis_40` est déjà retiré (ADR-0089).
- **Métier** : le gate est advisory, sauf exceptions bloquantes par scope, qui doivent rester exactes.
- **Tension** : exigences exactes par scope ⇄ format de `gates.md` lisible par des parseurs ligne à ligne.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque artefact exigé porte le nom d'un `produces` | must (3) |
| CRI-002 | Aucune exigence impossible sur un scope | must (3) |
| CRI-003 | Le stage à rejoindre en cas d'écart est identifiable | should (2) |
| CRI-004 | Format lisible par les parseurs existants | should (2) |
| CRI-005 | Coût de migration faible | nice-to-have (1) |

## Décision

`gates.md` n'exige que des artefacts nommés comme un `produces`, chacun rattaché à son stage producteur, et conditionnés aux scopes où ce stage s'exécute.

1. **Noms** : `livrable_tfvars_present` devient `livrable_tfvars`, `livrable_compose_present` devient `livrable_compose`, `qa_passe` devient `rapport_qa`. Le suffixe `_present` disparaît.
2. **Artefacts de synthèse** : `verrou_stack_pose`, `decision_quoi_tracee`, `cible_retenue` et `auth_type_fige_ou_reporte` sont ajoutés au `produces` du stage qui les consigne (`concurrency-lock-read`, `intent-scope-approval`, `intent-scope-approval`, `required-parameters-collection`).
3. **`source_stage`** : chaque frontière déclare un bloc `source_stages` (artefact : slug du stage producteur) couvrant tous ses `artefacts_requis`. La clé `source_stage` de `conditional_on_scope` est supprimée : source unique.

   ```yaml
   source_stages:
     livrable_tfvars: terraform-configuration
     livrable_compose: docker-compose-creation
     rapport_qa: quality-assurance
   ```

4. **Conditionnalité** : un artefact dont le stage producteur ne couvre pas tous les scopes est en `conditional_on_scope`, sur les scopes du producteur. `blocking_on_scope` est inchangé.
5. **Frontières d'action** :
   - `phase4-phase5` : `autorisation_depot` et `autorisation_ecriture_vault` sur les cinq scopes standard, `autorisation_ecriture_version` sur `service-version-update`, `validation_humaine_explicite` sur les scopes de `human-granular-validation`.
   - `phase5-cloture` : `depot_fichiers_confirme` et `cles_vault_ecrites` (scopes standard), `version_ecrite_vault` (`service-version-update`), `deploiement_kestra_si_demande` (scopes de `kestra-deployment`), `flux_n8n_propose_ou_applique` (`n8n`), `modification_home_assistant_proposee_ou_appliquee` (`home-assistant`).
6. **Contrôle** : un test vérifie que chaque artefact de `gates.md` a un `source_stage` existant dont le `produces` le contient, et que ses scopes conditionnels sont inclus dans ceux du producteur.

Justification : le nom et le stage source rendent chaque écart actionnable. La conditionnalité retire les exigences impossibles.

## Conséquences

### Positives

- **POS-001** : chaque écart du rapport de gate nomme le stage où revenir corriger.
- **POS-002** : `phase5-cloture` n'exige plus un dépôt de fichiers sur les voies version, `n8n` et `home-assistant`.
- **POS-003** : `stage_lint.py` rapproche les artefacts de gate des `produces` (`artefact-orphelin` exact).
- **POS-004** : un renommage de `produces` casse le test, pas le gate en production.

### Négatives

- **NEG-001** : quatre `produces` s'ajoutent à des stages dont le contenu ne change pas. *Mitigation* : chacun est consommé par une frontière, donc sans `artefact-orphelin`.
- **NEG-002** : `phase5-cloture` nomme les artefacts de `n8n-branch` et `home-assistant-branch`, encore en Production. *Mitigation* : leurs noms actuels sont repris ; un renommage lors du déplacement des branches modifie `gates.md` et le test le signale.
- **NEG-003** : le bloc `source_stages` double la liste d'artefacts. *Mitigation* : le test détecte tout artefact sans source.
- **NEG-004** : `sensor.py` (`artefact_status`) et ses tests gardent les anciens noms jusqu'à la migration. *Mitigation* : migration dans la même livraison.

## Alternatives étudiées

### ALT-001 - Garder le mapping implicite

`gates.md` reste inchangé ; la correspondance entre artefact et stage vit dans la tête du Tech Lead.

**Raison du rejet** : les noms restent sans producteur, les exigences impossibles subsistent, et un écart n'indique aucun stage.

### ALT-002 - `source_stage` en ligne par artefact

Chaque entrée de `artefacts_requis` devient un objet (`- artifact: x` / `source_stage: y`).

**Raison du rejet** : casse la lecture ligne à ligne de `sensor.py` et de `stage_lint.py`, qui lisent `- <nom>`. Le gain de lisibilité ne justifie pas la réécriture des deux parseurs.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | −3 | 0 |
| CRI-003 | 2 | 0 | −2 | 0 |
| CRI-004 | 2 | 0 | 0 | −2 |
| CRI-005 | 1 | 0 | +1 | −1 |
| **Total** | | **0** | **−7** | **−3** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `homelab/sensors/gates.md` : renommages, `source_stages` par frontière, conditionnalité, artefacts de `phase4-phase5` et `phase5-cloture`, textes des sections « Exceptions bloquantes » et « En cas d'écart ». Retirer `source_stage` de `conditional_on_scope`.
- **IMP-002** : `produces` de `concurrency-lock-read`, `intent-scope-approval` et `required-parameters-collection` ; alignement de leur ligne `outputs` si nécessaire.
- **IMP-003** : `homelab/scripts/sensor.py` : sondes `livrable_tfvars` et `livrable_compose`, lecture de `source_stages`, affichage du stage source sur les écarts. `homelab/common/protocols/stage-protocol.md` § 5 : nom `livrable_tfvars`.
- **IMP-004** : `homelab/scripts/tests/test_sensors.py` : noms migrés, cas `source_stages`, cohérence des scopes conditionnels, test de la décision 6.
- **IMP-005** : consigner au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests (`core/scripts/tests`, `scripts/tests`, `homelab/scripts/tests`) sans écart.

## Références

- **REF-001** : ADR-0091 - Phase Déploiement distincte de la Validation
- **REF-002** : ADR-0089 - Suppression du stage deployment-prereqs-check
- **REF-003** : ADR-0098 - Voies exclusives : `requires_stage_any_of`
