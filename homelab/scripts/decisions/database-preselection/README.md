# D6 : pré-sélection du type de base de données

Règles communes et requête HTTP : [`README.md`](../README.md). Stage : [`database-preselection-laya`](../../../common/stages/initialisation/database-preselection-laya.md). Sortie : `database_type_preselectionne_laya`, traduit en `database_service_preselectionne` par le stage. Cadre : [ADR-0061](../../../../decisions/0061-preselection-laya-base-de-donnees-obligatoire.md).

## Contrat v1

`database-preselection.questions.json` (JSON, bibliothèque standard). Cinq questions `noul` sur des faits, dans cet ordre :

| Ordre | Question (fait observé) | Impact si « oui » |
|---|---|---|
| 1 | La documentation annonce-t-elle un support PostgreSQL ? | `postgres` |
| 2 | ... un support MySQL ? (si 1 non) | `mysql` |
| 3 | ... un support MariaDB ? (si 1, 2 non) | `mariadb` |
| 4 | ... un support MongoDB ? (si 1 à 3 non) | `mongodb` |
| 5 | ... un stockage local ou intégré (SQLite, fichiers dans un volume) ? | `none` |
| - | Rien de déterminé | `humain` / `review`, motif `aucun_mode_determine` |

- Un « oui » plus prioritaire rend les questions suivantes superflues : leur abstention ne bloque pas.
- Abstention sur la question décisive, contrat dérivé, réponse invalide ou serveur indisponible : `humain` / `review` (échec fermé).
- Aucun défaut implicite : ne pas savoir si un moteur existe ne donne jamais `none`.
- **Garde de preuve** : chaque question porte un champ `preuve` (nom du moteur, ou `sqlite|embedded|embarqu|…` pour le stockage embarqué). Terme absent de l'extrait lu par Laya : réponse « non », quel que soit le score ni l'abstention. Le champ n'est pas envoyé au serveur ; `preuve_trouvee` est consigné par question.

## Utilisation

```bash
python3 homelab/scripts/decisions/database-preselection/preselection_database.py \
  --doc /chemin/extrait-doc-officielle.txt \
  --out database_preselection_laya.json
```

`--doc -` lit sur stdin. Variables : `LAYA_BASE_URL`, `LAYA_API_KEY_FILE` ou `LAYA_API_KEY`. `laya.schema.json` décrit l'artefact.

## Tests

```bash
python3 -m unittest -v homelab/scripts/decisions/database-preselection/test_preselection_database.py
```

Réponses factices : aucun réseau.
