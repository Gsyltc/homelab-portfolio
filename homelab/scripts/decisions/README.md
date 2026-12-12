# Décisions Laya

Pré-sélections du workflow Homelab décidées par Laya : le modèle extrait des *faits* de la documentation officielle, puis la règle déterministe est appliquée en Python. Le modèle ne choisit jamais la valeur.

Service et moteur de mesure (démarrage, appel, extrait, garde de preuve, règles `premier_oui`, `plus_fort_score` et `etapes`, échec fermé, artefact, arrêt) : skill `laya` du plugin `general-purpose-assistant`. Ici ne vivent que les décisions : contrat (questions, seuil, preuves, bloc `regle`), schéma de l'artefact, tests de contrat. Aucune décision n'a de script. Arrêt du service : à l'acceptation du gate léger ([`intent-scope-approval`](../../common/stages/ideation/intent-scope-approval.md) Step 4).

## Décisions

Un répertoire par décision, évolutif sans effet sur les autres.

| Décision | Répertoire | Artefact | Stage |
| --- | --- | --- | --- |
| D5 : authentification | [`auth-preselection/`](auth-preselection/) | `auth_type_preselectionne_laya` | [`auth-preselection-laya`](../../common/stages/initialisation/auth-preselection-laya.md) |
| D6 : base de données | [`database-preselection/`](database-preselection/) | `database_type_preselectionne_laya` | [`database-preselection-laya`](../../common/stages/initialisation/database-preselection-laya.md) |
| D7 : criticité Uptime Kuma | [`kuma-level-preselection/`](kuma-level-preselection/) | `kuma_level_preselectionne_laya` | [`kuma-level-preselection-laya`](../../common/stages/initialisation/kuma-level-preselection-laya.md) |
| D8 : groupe Authentik principal | [`main-group-preselection/`](main-group-preselection/) | `main_group_preselectionne_laya` | [`main-group-preselection-laya`](../../common/stages/initialisation/main-group-preselection-laya.md) |

Tests des contrats : [`test_contracts.py`](test_contracts.py) (D6, D7, D8) et [`test_contract_auth.py`](test_contract_auth.py) (D5). Outil de calibration, hors du workflow : [`scripts/laya-evaluation/`](../../../scripts/laya-evaluation/).

Cadre : [ADR-0060](../../../decisions/0060-preselection-laya-authentification-obligatoire.md) (règle d'authentification : [ADR-0065](../../../decisions/0065-regle-authentification-laya-v6.md)) [ADR-0061](../../../decisions/0061-preselection-laya-base-de-donnees-obligatoire.md) et [ADR-0069](../../../decisions/0069-preselection-laya-criticite-uptime-kuma.md) et [ADR-0070](../../../decisions/0070-preselection-laya-groupe-authentik-et-groupe-secondaire.md). Moteur de mesure générique : [ADR-0071](../../../decisions/0071-moteur-de-mesure-laya-generique-dans-la-skill.md). Les stages sont enregistrés dans le [`conductor`](../../common/conductor.md).

## Requête HTTP et échec fermé

Décrits par la skill `laya` (`SKILL.md`). Service arrêté, lent ou réponse invalide : la décision est `humain` / `review` avec `erreur`. Aucune valeur par défaut implicite, sauf `defaut` explicite du contrat D5.

## Boucle d'amélioration du scoring

À chaque passage par Laya, [`laya_journal.py`](laya_journal.py) consigne le passage puis le verdict humain dans `journal.jsonl` du répertoire privé de données (JSONL en ajout seul ; empreinte de l'extrait, scores, décision, verdict ; ni extrait ni secret).

```bash
python3 laya_journal.py record  --task <id> --stack <stack> --decision <auth|database|kuma|groupe> --artefact <artefact.json>
python3 laya_journal.py verdict --task <id> --stack <stack> --decision <auth|database|kuma|groupe> --verdict <keep|modify|redo> [--valeur <v>]
python3 laya_journal.py report  [--min-verdicts 20] [--json]
```

- `report` ne compare que les passages du contrat le plus récent (empreinte du contrat et modèle ; `--all-contracts` pour tout inclure) et propose : un seuil par question (le plus bas sans correction humaine au-dessus, échantillon de 20 décisions au moins), les gardes de preuve trop strictes (valeur retenue par l'humain sans le terme de preuve). Il ne modifie ni contrat, ni seuil, ni règle.
- Toute modification (seuil, garde, libellé) change le contrat : ADR, confirmation humaine, contrôle sécurité. Un seuil ne vaut que pour un checkpoint et un libellé donnés : recalibrer à chaque changement.
- Tests : `python3 -m unittest -v homelab/scripts/decisions/test_laya_journal.py`.

Pièges de Laya et règles d'usage (checkpoint, troncature, `answer_confidence`, ordre des options) : [`pieges.md`](../../../plugins/general-purpose-assistant/skills/laya/references/pieges.md).

## Données privées

Journal, corpus d'évaluation (stacks, URL), étiquettes et rapports décrivent l'inventaire : **jamais dans git**. Ils vivent dans `$LAYA_DATA_DIR` (défaut `~/.local/share/laya`, mode 0700, hors dépôt). [`laya_private.py`](laya_private.py) refuse tout chemin situé dans un arbre de travail git ; `.gitignore` et le hook de pré-commit bloquent ces noms de fichiers en dernier recours. Modèle de corpus : [`scripts/laya-evaluation/corpus.example.json`](../../../scripts/laya-evaluation/corpus.example.json).

## Extrait de documentation

Construit par la skill `laya` (`laya_extract.py`), identique pour D5, D6, D7, D8 et l'outil d'évaluation : une fenêtre par groupe de termes de preuve du contrat (`preuve`, `extrait_contexte`). Plafond et mémoire : voir la skill.
