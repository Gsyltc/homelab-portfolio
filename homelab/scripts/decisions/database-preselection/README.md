# D6 — canal ombre Laya, pré-sélection du type de base de données

Décision autonome du canal ombre. Vue d'ensemble et règles communes :
[`README.md`](../../README.md). Stage parallèle :
[`database-preselection-shadow.md`](../../../../common/stages/initialisation/database-preselection-shadow.md).

- **Canal A** (référence) : le Tech Lead applique le Step 2 du stage actif
  [`database-preselection.md`](../../../../common/stages/initialisation/database-preselection.md)
  et consigne `database_service_preselectionne`.
- **Canal B** (ombre) : Laya extrait des *faits* de la documentation, puis la
  règle déterministe `decide()` est appliquée en Python. Sortie :
  `database_type_preselectionne_shadow`.

Contrairement à D5, **aucune déviation** à la règle canonique : D6 mesure la
règle existante, il ne la remplace pas.

## Contrat v1

`database-preselection.questions.json` est du JSON (bibliothèque standard).
Cinq questions `noul` portant sur des faits, dans cet ordre :

| Ordre | Question (fait observé) | Impact si « oui » |
|---|---|---|
| 1 | La documentation annonce-t-elle un support PostgreSQL ? | `postgres` |
| 2 | ... un support MySQL ? (si 1 non) | `mysql` |
| 3 | ... un support MariaDB ? (si 1, 2 non) | `mariadb` |
| 4 | ... un support MongoDB ? (si 1-3 non) | `mongodb` |
| 5 | ... un stockage local ou intégré (SQLite, fichiers dans un volume) ? | `none` |
| — | Rien de déterminé | `humain` / `review`, motif `aucun_mode_determine` |

L'ordre de priorité reproduit le Step 2 du stage actif. Un « oui » plus
prioritaire rend les questions suivantes superflues : leur abstention ne bloque
pas. En revanche, une abstention sur la question décisive, un contrat dérivé
(contenu ou ordre), une réponse invalide ou un serveur indisponible donnent
`humain` / `review` (**fail closed**). Pas de défaut implicite : contrairement à
D5, ne pas savoir si un moteur existe ne doit pas se traduire par `none`.

## Utilisation

```bash
# 1. Canal B
python3 homelab/scripts/decisions/database-preselection/preselection_database.py \
  --doc /chemin/extrait-doc-officielle.txt \
  --out database_preselection_shadow.json

# 2. Canal A : le Tech Lead consigne database_service_preselectionne

# 3. Comparaison (labels Keep / Modify / Redo du gate léger)
python3 homelab/scripts/decisions/database-preselection/compare.py --reference database_service_preselectionne.json \
  --shadow database_preselection_shadow.json --label keep \
  --out shadow-comparison-database.json

# Si l'humain a corrigé (Modify / Redo) :
python3 homelab/scripts/decisions/database-preselection/compare.py --reference database_service_preselectionne.json \
  --shadow database_preselection_shadow.json --label modify \
  --correction valeur-retenue.json --out shadow-comparison-database.json
```

`--doc -` lit sur stdin. Variables : `LAYA_BASE_URL`,
`LAYA_API_KEY_FILE` / `LAYA_API_KEY`. `shadow.schema.json` décrit l'artefact.

## Tests

```bash
python3 -m unittest -v homelab/scripts/decisions/database-preselection/test_preselection_database.py
```

Réponses Laya factices : aucun réseau. Le test réel sur Actual Budget n'est pas
encore branché : il nécessite un extrait de la documentation de stockage, qui
n'était pas disponible dans ce jeux de tests.
