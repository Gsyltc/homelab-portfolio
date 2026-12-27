# Décisions Laya

Pré-sélections du workflow Homelab décidées par Laya : le modèle extrait des *faits* de la documentation officielle, puis la règle déterministe est appliquée en Python. Le modèle ne choisit jamais la valeur.

Service et moteur de mesure (démarrage, appel, extrait, garde de preuve, règles `premier_oui`, `plus_fort_score` et `etapes`, échec fermé, artefact, journal des passages, scoring, données privées, arrêt) : skill `laya` du plugin `general-purpose-assistant`. Ici ne vivent que les décisions : contrat (questions, seuil, preuves, bloc `regle`), schéma de l'artefact, tests de contrat. Aucune décision n'a de script propre : le stage unique [`preselection`](../../common/stages/cadrage/preselection.md) les exécute en une fois avec [`laya_preselection.py`](../laya_preselection.py) (pages lues une fois, un contrat par décision, sections de `preselection.json`, mode dégradé tracé). D10 n'est pas une pré-sélection : le stage d'Idéation [`version-impact-analysis`](../../common/stages/ideation/version-impact-analysis.md) appelle directement la skill `laya` (mesure, journal, arrêt du service). Arrêt du service : par le stage appelant ([`preselection`](../../common/stages/cadrage/preselection.md) Step 2, `version-impact-analysis`).

## Décisions

Un répertoire par décision, évolutif sans effet sur les autres.

| Décision | Répertoire | Artefact | Section de `preselection.json` |
| --- | --- | --- | --- |
| D5 : authentification | [`auth-preselection/`](auth-preselection/) | `auth_type_preselectionne_laya` | `auth` |
| D6 : base de données | [`database-preselection/`](database-preselection/) | `database_type_preselectionne_laya` | `database` |
| D7 : criticité Uptime Kuma | [`kuma-level-preselection/`](kuma-level-preselection/) | `kuma_level_preselectionne_laya` | `kuma` |
| D8 : groupe Authentik principal | [`main-group-preselection/`](main-group-preselection/) | `main_group_preselectionne_laya` | `main_group`, `groupe_additionnel` |
| D9 : activation de Valkey | [`valkey-need-preselection/`](valkey-need-preselection/) | `valkey_enabled_preselectionne_laya` | `valkey` |
| D10 : impact de la version cible | [`version-impact/`](version-impact/) | `version_impact_laya` | aucune (pas une pré-sélection : stage [`version-impact-analysis`](../../common/stages/ideation/version-impact-analysis.md)) |

Tests des contrats : [`test_contracts.py`](test_contracts.py) (D6, D7, D8, D9, D10) et [`test_contract_auth.py`](test_contract_auth.py) (D5). Tests du stage : [`test_laya_preselection.py`](../tests/test_laya_preselection.py). Outil de calibration, hors du workflow : [`scripts/laya-evaluation/`](../../../scripts/laya-evaluation/).

Le stage est enregistré dans le [`conductor`](../../common/conductor.md).

Laya est refusé pour le routage d'intention, la forme du healthcheck et le type de volume NFS : aucun contrat. La recherche de la cible Proxmox reste un script déterministe ; le réseau Traefik d'une nouvelle stack est choisi par l'agent.

## Requête HTTP et échec fermé

Décrits par la skill `laya` (`SKILL.md`). Service arrêté, lent ou réponse invalide : la décision est `humain` / `review` avec `erreur`. Aucune valeur par défaut implicite, sauf `defaut` explicite du contrat D5.

## Journal, scoring et données privées

Portés par la skill `laya` : journal des passages, rapport de scoring (seuils et gardes proposés) et emplacement privé des données. Ici, rien à installer : les stages appellent la skill avec le nom de la décision et son contrat. Toute modification de seuil, de garde ou de libellé change le contrat : ADR, confirmation humaine, contrôle sécurité. Modèle de corpus d'évaluation : [`scripts/laya-evaluation/corpus.example.json`](../../../scripts/laya-evaluation/corpus.example.json).

## Extrait de documentation

Construit par la skill `laya` (`laya_extract.py`), identique pour D5, D6, D7, D8 et l'outil d'évaluation : une fenêtre par groupe de termes de preuve du contrat (`preuve`, `extrait_contexte`). Plafond et mémoire : voir la skill.
