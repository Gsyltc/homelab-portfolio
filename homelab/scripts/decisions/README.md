# Décisions Laya

Pré-sélections du workflow Homelab décidées par Laya : le modèle extrait des *faits* de la documentation officielle, puis la règle déterministe du contrat est appliquée en Python. Le modèle ne choisit jamais la valeur.

Service (démarrage, appel générique, arrêt de `laya-serve`) : skill `laya` du plugin `architecture-assistant`. Ici ne vivent que les décisions : contrat, règle, schéma, tests. Arrêt du service : à l'acceptation du gate léger ([`intent-scope-approval`](../../common/stages/ideation/intent-scope-approval.md) Step 4).

## Décisions

Un répertoire par décision, évolutif sans effet sur les autres.

| Décision | Répertoire | Artefact du script | Stage |
| --- | --- | --- | --- |
| D5 : authentification | [`auth-preselection/`](auth-preselection/) | `auth_type_preselectionne_laya` | [`auth-preselection-laya`](../../common/stages/initialisation/auth-preselection-laya.md) |
| D6 : base de données | [`database-preselection/`](database-preselection/) | `database_type_preselectionne_laya` | [`database-preselection-laya`](../../common/stages/initialisation/database-preselection-laya.md) |

Cadre : [ADR-0060](../../../decisions/0060-preselection-laya-authentification-obligatoire.md) et [ADR-0061](../../../decisions/0061-preselection-laya-base-de-donnees-obligatoire.md). Les stages sont enregistrés dans le [`conductor`](../../common/conductor.md).

## Requête HTTP des scripts

- Cible : `POST {LAYA_BASE_URL}/v1/systemone` (défaut `http://127.0.0.1:8000`, boucle locale). Aucun service externe.
- Corps : `state.documentation` (extrait officiel, 50 000 caractères max), `questions` (contrat `noul`), `min_confidence`, `max_len`.
- En-tête `authorization: Bearer <clé>` seulement si le serveur l'exige (`LAYA_API_KEY_FILE` prioritaire, sinon `LAYA_API_KEY`). Aucune clé en dur.
- Réponse : `answers.<question>.noul`, abstention, `usage`, `routing`, consignés comme preuve dans l'artefact.

Service arrêté, lent ou réponse invalide : le script échoue fermé (`humain`, `route: review`, `erreur`). Aucune valeur par défaut implicite, sauf règle explicite du contrat D5.
