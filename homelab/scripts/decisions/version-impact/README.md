# D10 : impact de la version cible

Règles communes : [`README.md`](../README.md). Moteur : skill `laya`. Stage d'Initialisation : [`version-impact-analysis`](../../../common/stages/initialisation/version-impact-analysis.md) (scope `service-version-update`, appel direct de la skill, pas une pré-sélection). Sortie : `version_impact_laya`. Cadre : [ADR-0076](../../../../decisions/0076-laya-impact-de-version.md).

## Contrat v4

`version-impact.questions.json` : règle `premier_oui`, quatre questions `noul`, la rupture d'abord.

| Ordre | Question (fait observé) | Valeur si « oui » |
|---|---|---|
| 1 | Le `CHANGELOG` ou la `Release` de la version cible annonce-t-il un « breaking change » ? Preuve : `breaking change(s)` (mise en forme tolérée) | `rupture` |
| 2 | ... une pré-version (alpha, beta, release candidate, nightly) ? | `non_stable` |
| 3 | ... une migration manuelle ou de données ? | `migration` |
| 4 | ... l'ajout, le renommage ou la suppression d'une variable d'environnement ou d'une option ? | `variable_env` |
| - | Aucun signal | `humain` / `review`, motif `aucun_signal_lecture_humaine` |

- Sources : la section de la version cible du `CHANGELOG` et les notes de la `Release` de la même version, rien d'autre.
- **Halt** : `rupture`, `non_stable`, `migration`, `variable_env`, ou `humain` avec le motif `abstention_laya:rupture_declaree`. Issue `blocked`, humain alerté, déblocage par acceptation formelle dédiée de l'humain seulement.
- Laya ne conclut jamais « aucun impact » : sans signal, le Tech Lead lit les notes.
- Limite mesurée : « Breaking: » sans le mot « change » n'est pas retenu comme preuve ; il reste à la lecture du Tech Lead, qui lit toujours les deux sources.

Tests : [`test_contracts.py`](../test_contracts.py). `laya.schema.json` décrit l'artefact.
