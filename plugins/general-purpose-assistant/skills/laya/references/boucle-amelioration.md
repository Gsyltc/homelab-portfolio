# Journal des passages et boucle d'amélioration du scoring

`scripts/laya_journal.py` consigne chaque passage de `laya_measure`, puis le verdict humain, et propose des réglages. Il ne modifie jamais un contrat, un seuil ou une règle.

## Commandes

```bash
python3 scripts/laya_journal.py record  --task <id> --stack <nom> --decision <nom> --contract <contrat.json> --artefact <artefact.json>
python3 scripts/laya_journal.py verdict --task <id> --stack <nom> --decision <nom> --verdict <accepter|corriger|rejeter> [--valeur <v>]
python3 scripts/laya_journal.py report  [--min-verdicts 20] [--json] [--all-contracts]
```

- `--decision` : nom libre fourni par l'appelant. Il regroupe les passages d'une même décision.
- `record` lit dans le contrat la clé de valeur, le nom d'artefact attendu (un autre artefact est refusé) et les questions qui portent chaque valeur. Elles sont consignées avec le passage (`valeurs`).
- `verdict` exige un passage consigné pour (`--task`, `--stack`, `--decision`). `corriger` exige `--valeur`, qui doit être une valeur du contrat de ce passage. Un nouveau verdict remplace le précédent. Les verdicts `keep`, `modify`, `redo` déjà consignés sont lus comme `accepter`, `corriger`, `rejeter`.
- `--journal <fichier>` remplace le journal par défaut (refusé dans un dépôt git).

## Contenu du journal

`journal.jsonl` du répertoire privé (voir `SKILL.md`, « Données privées ») : JSONL en ajout seul. Un passage porte la tâche, la pile, la décision, l'identité et l'empreinte du contrat, le modèle, le seuil, l'empreinte de l'extrait (`source.sha256`), les scores par question, la décision. Ni extrait de documentation, ni secret.

## Rapport

- Un bloc par décision, dans l'ordre d'apparition au journal.
- Ne compare que les passages du contrat le plus récent (empreinte du contrat et modèle). `--all-contracts` inclut les autres : un seuil ne vaut que pour un checkpoint et un libellé donnés.
- **Seuil par question** : le plus bas au-dessus duquel aucune décision `auto` n'a été corrigée par l'humain. Il faut `--min-verdicts` décisions au moins (20 par défaut), sinon « échantillon insuffisant ».
- **Gardes de preuve à revoir** : valeur retenue par l'humain alors que le terme de preuve de ses questions manquait dans l'extrait.
- Les propositions de seuil, de garde ou de libellé changent le contrat : elles passent par la revue de l'appelant.
