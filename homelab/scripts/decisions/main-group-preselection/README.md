# D8 : pré-sélection du groupe Authentik principal (`main_group`)

Règles communes : [`README.md`](../README.md). Moteur : skill `laya`. Stage : [`laya-preselection`](../../../common/stages/initialisation/laya-preselection.md) (Initialisation). Repris au Cadrage par [`required-parameters-collection`](../../../common/stages/cadrage/required-parameters-collection.md). Sortie : `main_group_preselectionne_laya`. Cadre : [ADR-0070](../../../../decisions/0070-preselection-laya-groupe-authentik-et-groupe-secondaire.md).

## Contrat v1

`main-group-preselection.questions.json` : questions et règle `plus_fort_score` (bloc `regle`, marge 0,05, `secondaires` : `groupe_additionnel`). Trois questions `noul` sur la fonction du service, du groupe le plus restreint au plus large.

Questions, usages et groupes : stage [`laya-preselection`](../../../common/stages/initialisation/laya-preselection.md), section « Référentiel » (source unique, lue par les agents). Le contrat en porte la correspondance (`regle.valeurs`), vérifiée par les tests ; le sensor de contrôle des groupes la lit aussi.
 Sans « oui » : `humain` / `review`, motif `aucun_groupe_determine`.

- Le « oui » de plus fort score donne le groupe. Moindre privilège : le groupe le plus restreint dont le score est à moins de 0,05 du meilleur l'emporte (les scores de Laya sont presque tous proches de 1).
- Une question en doute (abstention, confiance basse) est écartée tant qu'un « oui » existe. Sans « oui » : `humain` / `review` (échec fermé), jamais de groupe par défaut.
- Le groupe est une proposition : l'humain l'ajuste au gate (Keep / Modify / Redo). Un groupe trop large élargit l'accès à l'application : la proposition n'est jamais validée implicitement.
- **Garde de preuve** : chaque question porte un champ `preuve`. Terme absent de l'extrait : réponse « non », quel que soit le score. Le champ n'est pas envoyé au serveur ; `preuve_trouvee` est consigné par question.
- Pages à fournir : présentation du service, comme pour D7.
- **Groupe additionnel** (`oauth_additionnal_mapping`, mode choix) : mêmes trois questions. Les autres groupes en « oui » sont proposés (`groupe_additionnel`, score décroissant, vide si le groupe principal est renvoyé à l'humain). Laya ne choisit jamais : l'humain retient un groupe proposé ou aucun.

Tests : [`test_contracts.py`](../test_contracts.py). `laya.schema.json` décrit l'artefact.
