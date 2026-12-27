---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: ""
superseded_by: ""
---

# Overrides Depth / vérification calculés : relever seulement

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : les axes Depth et vérification d'un scope sont overridables à l'invocation, à la confirmation de scope et à un gate, « relever seulement » ([ADR-0003](0003-scopes-et-axes-depth-verification.md), points d'override et garde-fou sécurité). La règle n'existe qu'en prose (`scopes-and-axes.md`, « Points d'override ») : aucun outil ne trace un override ni ne refuse une valeur plus basse. Un abaissement peut être présenté comme un override.
- **Problème** : les stages qui dépendent de la Depth (`requirements-analysis`, `openspec-proposal`) la lisent dans le fichier de scope, « sauf Depth relevée à la confirmation du scope », sans source pour la valeur relevée.
- **Technique** : la partie statique est déjà contrôlée par `stage_lint.py`, règle `schema-scopes` : énumérations ordonnées, mapping `verification` → `review_cap` et exception nommée `express`, planchers et absence de `review_cap` sur `security-patch` / `enterprise` (`scope_schema.guarded`) ([ADR-0010](0010-scopes-fichiers-par-scope-et-axes-review-cap.md)).
- **Technique** : le scope proposé et le scope retenu sont déjà dans `.a-valider/<issue>/verdict_scope.json`, écrit par `core/scripts/scope_detection.py` ; un re-scoping descendant y est marqué `sous_plancher` avec la référence du commentaire de l'humain ([ADR-0140](0140-scope-propose-par-classification-laya-avec-plancher.md)).
- **Tension** : la valeur d'un axe après override est un état propre à chaque issue, à l'exécution ; le lint ne lit que les fichiers du workflow.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un override qui abaisse un axe est refusé mécaniquement | must |
| CRI-002 | Un relèvement ne tombe jamais, même après un re-scoping descendant | must |
| CRI-003 | Planchers, plafonds et mapping lus dans `scope_schema` et les fichiers de scope, jamais recopiés | must |
| CRI-004 | Une seule source des axes en vigueur, lue par les stages qui en dépendent | must |
| CRI-005 | Aucun stage, gate, agent, artefact déclaré ni donnée de `stage-lint.json` ajouté | should |

## Décision

Les axes en vigueur d'un travail sont **calculés** par `core/scripts/scope_detection.py`, dans le même fichier d'état que le scope. Un override ne fait que relever ; abaisser le contrôle passe uniquement par un re-scoping tracé.

1. **Sous-commande `ajuster`** : `ajuster --projet P --issue I (--depth D | --verification V) --point invocation|confirmation|gate --motif <motif> [--reference <commentaire de l'humain>]`. Un seul axe par appel. Ordre des valeurs : `scope_schema.enums` (plus faible d'abord).
   - Valeur strictement plus haute que la valeur en vigueur : retenue dans `axes_releves`, entrée `ajuster` dans l'historique (point, axe, avant, après, motif, référence), relèvement signalé à l'humain.
   - Valeur égale ou plus basse : **refus**, code 2, rien d'écrit ; le message renvoie au re-scoping (`retenir --reference`).
   - `verdict_scope.json` absent, refusé ou modifié : code 2, rien d'écrit.
2. **Axes en vigueur** : pour chaque axe, le maximum entre la valeur du scope en vigueur (`scope_retenu`, sinon `scope_propose`, lue dans `core/scopes/<name>.md`) et la valeur de `axes_releves`. Un re-scoping, même descendant, ne fait jamais tomber un relèvement.
3. **`review_cap` en vigueur** : celui du scope en vigueur tant que la vérification n'est pas relevée ; vérification relevée ⇒ `scope_schema.review_cap_by_verification[V]` (`null` pour `standard` / `renforcé`). Un relèvement de Depth ne change pas le plafond. Un `review_cap` abaisse la `review_class` d'un stage sans jamais la relever (inchangé).
4. **Planchers des scopes gardés** : à chaque écriture (`evaluer`, `retenir`, `ajuster`), des axes en vigueur sous `guarded.min_depth` / `min_verification`, ou un `review_cap` non nul, sur un scope de `guarded.scopes` ⇒ code 2, rien d'écrit. Contrôle défensif : impossible quand `schema-scopes` passe.
5. **Re-scoping** : inchangé ([ADR-0140](0140-scope-propose-par-classification-laya-avec-plancher.md), décision 5) ; `retenir --reference` s'emploie à la confirmation comme à un gate ultérieur, toujours sur le commentaire réel de l'humain.
6. **Lecture** : `lire` ajoute `axes_en_vigueur` (`depth`, `verification`, `review_cap`) et `axes_releves`. Les stages qui dépendent d'un axe lisent `axes_en_vigueur`, jamais le fichier de scope seul. Fichier absent, refusé ou modifié : code 1 (inchangé).
7. **Intégrité** : `axes_releves` entre dans l'empreinte ; les entrées `ajuster` de l'historique, comme `retenir`, ne sont jamais évincées.
8. **Lint** : aucune règle nouvelle. `schema-scopes` reste le contrôle des données statiques ; la monotonie est portée par le script et ses tests.

| Demande | Résultat |
| --- | --- |
| override plus haut que la valeur en vigueur | retenu, tracé, signalé |
| override égal ou plus bas | refusé, code 2 |
| re-scoping descendant après relèvement | scope changé (`sous_plancher`), relèvement conservé |
| vérification relevée sous `poc` ou `express` | `review_cap` recalculé par le mapping |
| scope gardé sous plancher (fichier modifié hors lint) | code 2, rien d'écrit |

Hors périmètre : la composante « revue pair » et le barème de la checklist (T5.5, T5.6). Invariants inchangés : confirmation explicite du scope, garde-fous R1 à R8, plancher OWASP / STRIDE, matrice stage × scope.

## Conséquences

### Positives

- **POS-001** : un abaissement déguisé en override est refusé par code.
- **POS-002** : une seule source des axes en vigueur par issue, avec son historique.
- **POS-003** : aucune donnée nouvelle : ordre, planchers et mapping viennent de `scope_schema`, déjà contrôlé.

### Négatives

- **NEG-001** : le contrôle est runtime ; le lint ne voit pas l'état d'un projet.
  - Mitigation : le script est la seule voie d'écriture ; ses tests couvrent la règle ; l'empreinte détecte une écriture hors script.
- **NEG-002** : un relèvement ne peut pas être annulé dans le même travail.
  - Mitigation : voulu (« relever seulement ») ; seul un nouveau travail repart des valeurs par défaut.
- **NEG-003** : `--reference` n'est vérifiée que sur sa forme.
  - Mitigation : un override ne fait que relever et n'ouvre aucun abaissement ; sur un re-scoping, le coordinateur vérifie l'auteur (ADR-0140).

## Alternatives étudiées

### ALT-001 - Statu quo : override en prose

Référence de la comparaison.

**Raison du rejet** : aucun refus ni trace d'un abaissement ; Depth relevée sans source.

### ALT-002 - Script et fichier d'état séparés (`axes.json`)

**Raison du rejet** : deux fichiers d'état par issue à lire et à garder cohérents avec le scope retenu.

### ALT-003 - Règle de lint sur les invocations

Les fiches qui appellent `retenir` ou `ajuster` doivent porter `--reference` / `--motif`.

**Raison du rejet** : contrôle de forme sur la prose, sans effet sur l'état d'exécution ; écarté par l'humain.

### ALT-004 - Relèvements réinitialisés au re-scoping

**Raison du rejet** : un re-scoping descendant ferait tomber un relèvement en même temps, ce qui ouvre une seconde voie d'abaissement.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +1 | +3 | +3 |
| CRI-002 | 3 | 0 | +3 | 0 | −2 | +3 |
| CRI-003 | 3 | 0 | +3 | +1 | +3 | +3 |
| CRI-004 | 3 | 0 | +1 | 0 | +3 | +3 |
| CRI-005 | 1 | 0 | +1 | 0 | +1 | +1 |
| **Total** | | **0** | **+31** | **+6** | **+22** | **+37** |

## Notes d'implémentation

- **IMP-001** : `scope_detection.py` : sous-commande `ajuster` (décision 1), calcul des axes en vigueur et du `review_cap` (décisions 2 et 3), contrôle des planchers à chaque écriture (décision 4), `lire` enrichi (décision 6), `axes_releves` dans l'empreinte et `ajuster` parmi les actions humaines jamais évincées (décision 7).
- **IMP-002** : tests `core/scripts/tests/test_scope_detection.py` : relèvement par axe et par point, refus égal / plus bas, fichier absent, monotonie après `retenir` descendant et après `evaluer`, `review_cap` recalculé sous `poc` et `express`, Depth sans effet sur le plafond, plancher défensif sur scope gardé, empreinte, historique.
- **IMP-003** : `scope-definition` Step 2 : axe demandé dans l'intention ⇒ `ajuster --point invocation`. `intent-scope-approval` Steps 1 et 2 : axes en vigueur présentés ; Modify d'un axe vers le haut ⇒ `ajuster --point confirmation --reference` ; vers le bas ⇒ expliqué à l'humain, seul un re-scoping l'abaisse.
- **IMP-004** : `requirements-analysis` et `openspec-proposal` : Depth lue dans `axes_en_vigueur` de `lire`.
- **IMP-005** : `scopes-and-axes.md` (« Points d'override »), `governance-security.md` (garde-fous des scopes), `core/scopes/README.md` : renvoi au script, règle non recopiée.
- **IMP-006** : `adr_index.py add 0141`, `check` ; entrées `CHANGELOG` et `CONTRIBUTING`.
- **IMP-007** : contrôles avant livraison : `workflow_check.py core`, `stage_lint`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, deux revues indépendantes (cohérence, sécurité).

## Historique des amendements

- **2026-12-27** — Précisions issues de la revue de sécurité de l'implémentation, avant livraison ; décision inchangée :
  - décision 7 : chaque écriture (`evaluer`, `retenir`, `ajuster`) se fait sous verrou exclusif voisin du fichier d'état, et seulement si l'empreinte du fichier est celle lue au départ ; sinon code 2, rien d'écrit. Une écriture concurrente (par exemple `ajuster` pendant l'appel Laya d'`evaluer`) ne perd ni un relèvement ni une retenue ;
  - décision 1 : `--motif` tient sur une ligne, sans caractère de contrôle ni séparateur Unicode, 200 caractères au plus ;
  - NEG-002 : aucun chemin n'abaisse un relèvement dans le même travail, même avec une validation humaine ; choix assumé (« relever seulement ») ;
  - NEG-004 : l'empreinte est un hachage non clé ; elle détecte une écriture hors script, pas une falsification délibérée qui la recalcule (même limite que l'ADR-0140). Mitigation : l'historique et les relèvements sont présentés à chaque gate.

## Références

- **REF-001** : [ADR-0003 - Scopes et axes Depth / vérification des livrables](0003-scopes-et-axes-depth-verification.md) — complète
- **REF-002** : [ADR-0140 - Scope proposé par classification Laya, avec plancher](0140-scope-propose-par-classification-laya-avec-plancher.md) — complète
- **REF-003** : [ADR-0010 - Scopes : un fichier par scope + axe « vérification » mappé sur `review_cap`](0010-scopes-fichiers-par-scope-et-axes-review-cap.md) — dépend de
