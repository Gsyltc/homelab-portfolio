# Décisions Laya

Pré-sélections du workflow Homelab décidées par Laya : le modèle extrait des *faits* de la documentation officielle, puis la règle déterministe du contrat est appliquée en Python. Le modèle ne choisit jamais la valeur.

Service (démarrage, appel générique, arrêt de `laya-serve`) : skill `laya` du plugin `architecture-assistant`. Ici ne vivent que les décisions : contrat, règle, schéma, tests. Arrêt du service : à l'acceptation du gate léger ([`intent-scope-approval`](../../common/stages/ideation/intent-scope-approval.md) Step 4).

## Décisions

Un répertoire par décision, évolutif sans effet sur les autres.

| Décision | Répertoire | Artefact du script | Stage |
| --- | --- | --- | --- |
| D5 : authentification | [`auth-preselection/`](auth-preselection/) | `auth_type_preselectionne_laya` | [`auth-preselection-laya`](../../common/stages/initialisation/auth-preselection-laya.md) |
| D6 : base de données | [`database-preselection/`](database-preselection/) | `database_type_preselectionne_laya` | [`database-preselection-laya`](../../common/stages/initialisation/database-preselection-laya.md) |
| D7 : criticité Uptime Kuma | [`kuma-level-preselection/`](kuma-level-preselection/) | `kuma_level_preselectionne_laya` | [`kuma-level-preselection-laya`](../../common/stages/initialisation/kuma-level-preselection-laya.md) |

Outil de calibration, hors du workflow : [`scripts/laya-evaluation/`](../../../scripts/laya-evaluation/).

Cadre : [ADR-0060](../../../decisions/0060-preselection-laya-authentification-obligatoire.md) (règle d'authentification : [ADR-0065](../../../decisions/0065-regle-authentification-laya-v6.md)) [ADR-0061](../../../decisions/0061-preselection-laya-base-de-donnees-obligatoire.md) et [ADR-0069](../../../decisions/0069-preselection-laya-criticite-uptime-kuma.md). Les stages sont enregistrés dans le [`conductor`](../../common/conductor.md).

## Requête HTTP des scripts

- Cible : `POST {LAYA_BASE_URL}/v1/systemone` (défaut `http://127.0.0.1:8000`, boucle locale). Aucun service externe.
- Corps : `state.documentation` (extrait officiel, 50 000 caractères max), `questions` (contrat `noul`), `min_confidence`, `max_len`. `model` = `multilingual` (questions en français ; sans lui, le serveur route selon la langue du document, anglaise, vers un checkpoint inadapté).
- En-tête `authorization: Bearer <clé>` seulement si le serveur l'exige (`LAYA_API_KEY_FILE` prioritaire, sinon `LAYA_API_KEY`). Aucune clé en dur.
- Réponse : `answers.<question>.noul`, abstention, `usage`, `routing`, consignés comme preuve dans l'artefact.

Service arrêté, lent ou réponse invalide : le script échoue fermé (`humain`, `route: review`, `erreur`). Aucune valeur par défaut implicite, sauf règle explicite du contrat D5.

## Boucle d'amélioration du scoring

À chaque passage par Laya, [`laya_journal.py`](laya_journal.py) consigne le passage puis le verdict humain dans `journal.jsonl` du répertoire privé de données (JSONL en ajout seul ; empreinte de l'extrait, scores, décision, verdict ; ni extrait ni secret).

```bash
python3 laya_journal.py record  --task <id> --stack <stack> --decision <auth|database|kuma> --artefact <artefact.json>
python3 laya_journal.py verdict --task <id> --stack <stack> --decision <auth|database|kuma> --verdict <keep|modify|redo> [--valeur <v>]
python3 laya_journal.py report  [--min-verdicts 20] [--json]
```

- `report` ne compare que les passages du contrat le plus récent (empreinte du contrat et modèle ; `--all-contracts` pour tout inclure) et propose : un seuil par question (le plus bas sans correction humaine au-dessus, échantillon de 20 décisions au moins), les gardes de preuve trop strictes (valeur retenue par l'humain sans le terme de preuve). Il ne modifie ni contrat, ni seuil, ni règle.
- Toute modification (seuil, garde, libellé) change le contrat : ADR, confirmation humaine, contrôle sécurité. Un seuil ne vaut que pour un checkpoint et un libellé donnés : recalibrer à chaque changement.
- Tests : `python3 -m unittest -v homelab/scripts/decisions/test_laya_journal.py`.

Pièges de Laya et règles d'usage (checkpoint, troncature, `answer_confidence`, ordre des options) : [`pieges.md`](../../../plugins/architecture-assistant/skills/laya/references/pieges.md).

## Données privées

Journal, corpus d'évaluation (stacks, URL), étiquettes et rapports décrivent l'inventaire : **jamais dans git**. Ils vivent dans `$LAYA_DATA_DIR` (défaut `~/.local/share/laya`, mode 0700, hors dépôt). [`laya_private.py`](laya_private.py) refuse tout chemin situé dans un arbre de travail git ; `.gitignore` et le hook de pré-commit bloquent ces noms de fichiers en dernier recours. Modèle de corpus : [`scripts/laya-evaluation/corpus.example.json`](../../../scripts/laya-evaluation/corpus.example.json).

## Extrait de documentation

[`laya_extract.py`](laya_extract.py) construit l'extrait, identique pour D5, D6 et le harnais : une fenêtre par groupe de termes de preuve du contrat (`preuve`, `extrait_contexte`), prises à tour de rôle. Option `--page` des scripts de décision. Plafond : `$LAYA_EXCERPT_MAX` (défaut 6 000, borné à 10 000 caractères), réduit à 3 000 si la mémoire disponible tombe sous 2 000 Mo (hôte de 8 Go : pointe mémoire de `laya-serve` de 2,3 Go à 3 000 caractères, 2,6 Go à 6 000, 3,4 Go à 20 000).
