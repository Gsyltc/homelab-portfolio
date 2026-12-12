# Décisions Laya

Pré-sélections du workflow Homelab décidées par Laya : le modèle extrait des *faits* de la documentation officielle, puis la règle déterministe est appliquée en Python. Le modèle ne choisit jamais la valeur.

Service et moteur de mesure (démarrage, appel, extrait, garde de preuve, règles `premier_oui`, `plus_fort_score` et `etapes`, échec fermé, artefact, journal des passages, scoring, données privées, arrêt) : skill `laya` du plugin `general-purpose-assistant`. Ici ne vivent que les décisions : contrat (questions, seuil, preuves, bloc `regle`), schéma de l'artefact, tests de contrat. Aucune décision n'a de script propre : le stage unique [`laya-preselection`](../../common/stages/initialisation/laya-preselection.md) les exécute en une fois avec [`laya_preselection.py`](../laya_preselection.py) (pages lues une fois, un contrat par décision, sections de `preselection.json`, mode dégradé tracé). D10 n'est pas une pré-sélection : le stage d'Initialisation [`version-impact-analysis`](../../common/stages/initialisation/version-impact-analysis.md) appelle directement la skill `laya` (mesure, journal, arrêt du service). Arrêt du service : à l'acceptation du gate léger ([`intent-scope-approval`](../../common/stages/ideation/intent-scope-approval.md) Step 4).

## Décisions

Un répertoire par décision, évolutif sans effet sur les autres.

| Décision | Répertoire | Artefact | Section de `preselection.json` |
| --- | --- | --- | --- |
| D5 : authentification | [`auth-preselection/`](auth-preselection/) | `auth_type_preselectionne_laya` | `auth` |
| D6 : base de données | [`database-preselection/`](database-preselection/) | `database_type_preselectionne_laya` | `database` |
| D7 : criticité Uptime Kuma | [`kuma-level-preselection/`](kuma-level-preselection/) | `kuma_level_preselectionne_laya` | `kuma` |
| D8 : groupe Authentik principal | [`main-group-preselection/`](main-group-preselection/) | `main_group_preselectionne_laya` | `main_group`, `groupe_additionnel` |
| D9 : activation de Valkey | [`valkey-need-preselection/`](valkey-need-preselection/) | `valkey_enabled_preselectionne_laya` | `valkey` |
| D10 : impact de la version cible | [`version-impact/`](version-impact/) | `version_impact_laya` | aucune (pas une pré-sélection : stage [`version-impact-analysis`](../../common/stages/initialisation/version-impact-analysis.md)) |

Tests des contrats : [`test_contracts.py`](test_contracts.py) (D6, D7, D8, D9, D10) et [`test_contract_auth.py`](test_contract_auth.py) (D5). Tests du stage : [`test_laya_preselection.py`](../tests/test_laya_preselection.py). Outil de calibration, hors du workflow : [`scripts/laya-evaluation/`](../../../scripts/laya-evaluation/).

Cadre : [ADR-0060](../../../decisions/0060-preselection-laya-authentification-obligatoire.md) (règle d'authentification : [ADR-0065](../../../decisions/0065-regle-authentification-laya-v6.md)) [ADR-0061](../../../decisions/0061-preselection-laya-base-de-donnees-obligatoire.md) et [ADR-0069](../../../decisions/0069-preselection-laya-criticite-uptime-kuma.md) et [ADR-0070](../../../decisions/0070-preselection-laya-groupe-authentik-et-groupe-secondaire.md), [ADR-0073](../../../decisions/0073-laya-activation-valkey.md), [ADR-0076](../../../decisions/0076-laya-impact-de-version.md). Moteur de mesure générique : [ADR-0071](../../../decisions/0071-moteur-de-mesure-laya-generique-dans-la-skill.md). Stage unique : [ADR-0072](../../../decisions/0072-stage-unique-de-preselection-laya.md). Le stage est enregistré dans le [`conductor`](../../common/conductor.md).

Laya est refusé pour le routage d'intention, la forme du healthcheck et le type de volume NFS ([ADR-0077](../../../decisions/0077-laya-routage-d-intention.md), [ADR-0075](../../../decisions/0075-laya-mode-healthcheck.md), [ADR-0074](../../../decisions/0074-laya-type-volume-nfs.md)) : aucun contrat. Les recherches (cible Proxmox, réseau) restent des scripts déterministes.

## Requête HTTP et échec fermé

Décrits par la skill `laya` (`SKILL.md`). Service arrêté, lent ou réponse invalide : la décision est `humain` / `review` avec `erreur`. Aucune valeur par défaut implicite, sauf `defaut` explicite du contrat D5.

## Journal, scoring et données privées

Portés par la skill `laya` : journal des passages, rapport de scoring (seuils et gardes proposés) et emplacement privé des données. Ici, rien à installer : les stages appellent la skill avec le nom de la décision et son contrat. Toute modification de seuil, de garde ou de libellé change le contrat : ADR, confirmation humaine, contrôle sécurité ([ADR-0063](../../../decisions/0063-garde-de-preuve-et-boucle-de-scoring-laya.md)). Modèle de corpus d'évaluation : [`scripts/laya-evaluation/corpus.example.json`](../../../scripts/laya-evaluation/corpus.example.json).

## Extrait de documentation

Construit par la skill `laya` (`laya_extract.py`), identique pour D5, D6, D7, D8 et l'outil d'évaluation : une fenêtre par groupe de termes de preuve du contrat (`preuve`, `extrait_contexte`). Plafond et mémoire : voir la skill.
