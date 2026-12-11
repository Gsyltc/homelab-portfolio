# D7 : pré-sélection de la criticité Uptime Kuma

Règles communes et requête HTTP : [`README.md`](../README.md). Stage : [`kuma-level-preselection-laya`](../../../common/stages/initialisation/kuma-level-preselection-laya.md) (Initialisation). Repris au Cadrage par [`required-parameters-collection`](../../../common/stages/cadrage/required-parameters-collection.md). Sortie : `kuma_level_preselectionne_laya`. Cadre : [ADR-0069](../../../../decisions/0069-preselection-laya-criticite-uptime-kuma.md).

## Contrat v2

`kuma-level-preselection.questions.json` (JSON, bibliothèque standard). Huit questions `noul` sur la fonction du service, de la criticité la plus haute à la plus basse. Le « oui » de plus fort score donne le niveau ; à égalité, la criticité la plus haute.

Questions, types de service et niveaux : stage [`kuma-level-preselection-laya`](../../../common/stages/initialisation/kuma-level-preselection-laya.md) (source unique). Le script en porte la correspondance (`LEVELS`), vérifiée par les tests. Sans « oui » : `humain` / `review`, motif `aucun_niveau_determine`.

- Le niveau est une proposition : l'humain l'ajuste au gate (Keep / Modify / Redo). Les valeurs `kuma_*` en découlent.
- Une question en doute (abstention, confiance basse) est écartée tant qu'un « oui » existe.
- Sans « oui » (doute ou non), contrat dérivé, réponse invalide ou serveur indisponible : `humain` / `review` (échec fermé). Aucun niveau par défaut.
- **Garde de preuve** : chaque question porte un champ `preuve` (termes décrivant la fonction du service, pas son déploiement). Terme absent de l'extrait : réponse « non », quel que soit le score. Le champ n'est pas envoyé au serveur ; `preuve_trouvee` est consigné par question.
- Pages à fournir : présentation du service (README, page d'accueil de la documentation). Une page d'authentification ou de base de données parle d'un thème, pas de la fonction du service.

## Calibration (2026-12-10)

Mesure `evaluate_laya.py kuma` sur 49 stacks, contre 37 niveaux attendus validés par l'humain. Sans la garde, Laya répond « oui » à presque toutes les questions (43 à 48 stacks sur 49 à 0,50) : la garde de preuve porte la décision.

| Contrat | Accord | Niveau différent | Renvoi humain | Témoin « neutre » |
|---|---|---|---|---|
| v1 | 8 | 23 | 6 | `INFO` |
| v2 | 11 | 16 | 10 | `humain` |

Règle du « oui » de plus fort score (retenue, étiquettes validées par l'humain) : 16 accords, 12 niveaux différents, 9 renvois à l'humain, contre 11 / 16 / 10 pour le premier « oui ». Un seuil plus haut ne corrige pas les erreurs. Précision insuffisante pour une décision sans relecture : le niveau reste une proposition. Outil et résultats privés : [`scripts/laya-evaluation/`](../../../../scripts/laya-evaluation/README.md), sous-commande `kuma`.

## Utilisation

```bash
python3 homelab/scripts/decisions/kuma-level-preselection/preselection_kuma_level.py \
  --page <page.txt> [--page <autre-page.txt>] \
  --out kuma_level_preselection_laya.json
```

`--doc <fichier>` ou `--doc -` (stdin) remplace `--page` quand l'extrait est déjà prêt. Variables : `LAYA_BASE_URL`, `LAYA_API_KEY_FILE` ou `LAYA_API_KEY`. `laya.schema.json` décrit l'artefact.

## Tests

```bash
python3 -m unittest -v homelab/scripts/decisions/kuma-level-preselection/test_preselection_kuma_level.py
```

Réponses factices : aucun réseau.
