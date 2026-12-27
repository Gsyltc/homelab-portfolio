# Protocole — scopes & axes d'exécution

Table partagée référencée par le [`conductor.md`](../conductor.md) et les fiches de stage. Le routage repose sur un **scope** nommé (parcours d'étapes déterministe et auditable) et deux **axes indépendants** — **Depth** (détail des artefacts) et **niveau de vérification** (rigueur du contrôle).

> **Source d'identité vs vue lisible.** L'**identité** de chaque scope (nom, `depth`, `keywords`, niveau de vérification → `review_cap`, `skeleton`) est portée en données, **un fichier par scope**, sous [`../../scopes/`](../../scopes/) (contrat amont « Scopes »). Ce document reste la **vue lisible** consolidée — table des scopes, axes, ordre de désambiguïsation, matrice stage × scope. **En cas d'écart sur l'identité d'un scope, le fichier `core/scopes/<name>.md` fait foi.** L'appartenance (quels stages tournent sous un scope) reste transposée sur le champ `scopes:` des fiches de stage.

## Table des scopes

| Scope | Intention type | Traitement |
| --- | --- | --- |
| [`standard`](../../scopes/standard.md) *(défaut)* | Conception / évolution d'architecture « normale » | Parcours standard complet |
| [`feature`](../../scopes/feature.md) | Ajout / évolution fonctionnelle | Inception ciblée + Construction, sécurité systématique |
| [`infra`](../../scopes/infra.md) | Infra / plateforme (AWS, Azure, réseau, Windows, migration) | Accent Architecte AWS / Architecte Azure / Infrastructure Windows, rollback obligatoire |
| [`security-patch`](../../scopes/security-patch.md) | Correction / durcissement de sécurité | **Architecte Cybersécurité pilote**, périmètre resserré, traçabilité renforcée |
| [`mvp`](../../scopes/mvp.md) | Produit minimum viable | Cœur de valeur, Depth standard, dette technique tracée |
| [`poc`](../../scopes/poc.md) | Preuve de concept jetable | Allégé, Depth minimale, non promouvable tel quel |
| [`express`](../../scopes/express.md) | Petit changement clair, faible risque | Chemin court ; lourd ignoré (sauf action à impact) |
| [`enterprise`](../../scopes/enterprise.md) | Chantier structurant, fort impact / conformité | Complet + Depth comprehensive + normes conditionnelles |

Défaut : `standard`. **Invariants non négociables quel que soit le scope** (aucun scope ne les désactive) : validation humaine granulaire, décision structurante tracée, piste d'audit, contrôle sécurité minimal (OWASP / STRIDE).

## Auto-détection & désambiguïsation

Scope proposé **calculé** par `core/scripts/scope_detection.py` à [`scope-definition`](../stages/ideation/scope-definition.md), puis **confirmé explicitement** avant démarrage (jamais de démarrage silencieux) au gate léger ([`intent-scope-approval`](../stages/ideation/intent-scope-approval.md)), qui trace le scope retenu. Le script combine un contrat Laya (une question par scope hors défaut) et les mots-clés déclarés en données dans le champ `keywords:` de chaque fichier [`../../scopes/<name>.md`](../../scopes/) : un mot-clé seul n'est qu'un doute. Plancher : un doute ne fait que monter le contrôle ; `poc` et `express` ne sont proposés que sur un résultat sûr. Règle complète : source unique dans le script. Ordre de priorité en cas de correspondances multiples :

`security-patch` > `enterprise` > `infra` > `feature` > `mvp` > `poc` > `express` > `standard`

Vue contrôlée par `stage_lint.py` (règle `schema-scopes`) : l'ordre ci-dessus, le défaut et le tableau des axes découlent du schéma `scope_schema` de [`../stage-lint.json`](../stage-lint.json) et des fichiers de scope. En cas d'écart, le lint bloque.

## Axes

- **Axe 1 — Depth** : `minimal` / `standard` / `comprehensive` (détail des artefacts).
- **Axe 2 — Vérification** : `advisory` / `standard` / `renforcé` (rigueur du contrôle ; remplace l'axe « test strategy » pour la documentation, mais **inclut une stratégie de tests dès qu'il y a du code / IaC**).

Les valeurs par défaut ci-dessous sont la **projection lisible** des champs `depth` / `verification` (→ `review_cap`) des fichiers de scope. **Le fichier `core/scopes/<name>.md` fait foi.**

| Scope | Depth défaut | Vérification défaut | `review_cap` (contrat amont) |
| --- | --- | --- | --- |
| `standard` | standard | standard | *(absent)* |
| `feature` | standard | standard | *(absent)* |
| `infra` | standard | renforcé | *(absent)* |
| `security-patch` | standard | renforcé | *(absent — jamais abaissé)* |
| `mvp` | standard | standard | *(absent)* |
| `poc` | minimal | advisory | `advisory` |
| `express` | minimal | standard | `advisory` |
| `enterprise` | comprehensive | renforcé | *(absent — jamais abaissé)* |

**Mapping vérification → `review_cap`** : `advisory` → `advisory` ; `standard` / `renforcé` → *(absent, pas d'abaissement)*. Exception nommée : `express` (vérification `standard`) porte `review_cap: advisory`, plafond du chemin court sans impact runtime ; aucun allègement sur action à impact ([`governance-security.md`](governance-security.md), garde-fous des scopes). Toute exception est déclarée avec son motif dans `scope_schema` ; aucune n'est admise sur `security-patch` ni `enterprise`. Un `review_cap` abaisse la `review_class` d'un stage mais ne la relève jamais.

**Points d'override** : à l'invocation, à la confirmation de scope, ou à un gate (relever seulement). Les axes en vigueur sont **calculés** par `core/scripts/scope_detection.py` : `ajuster` retient une valeur plus haute et refuse une valeur égale ou plus basse ; `lire` rend `axes_en_vigueur`, que lisent les stages qui dépendent d'un axe. Calcul des axes en vigueur : source unique dans le script ; planchers, plafonds et mapping : `scope_schema`. **Garde-fou sécurité** : un niveau lié à la sécurité ne peut jamais être abaissé ; sur `security-patch` / `enterprise`, Depth ≥ `standard` et vérification ≥ `renforcé` (contrôlé par le lint sur les fichiers de scope, et par le script à chaque écriture) ; tout re-scoping abaissant le contrôle exige une validation humaine tracée (`retenir --reference`, marqué `sous_plancher`), et ne fait jamais tomber un axe relevé (voir [`governance-security.md`](governance-security.md)).

## Matrice stage × scope

Légende : ✅ activé · ➖ allégé / optionnel · ❌ ignoré · 🔒 renforcé · *cond.* conditionnel. Stages nommés par leur slug (voir [`../stages/`](../stages/)).

Les symboles d'une ligne de stage se déduisent du front-matter de sa fiche ([`stage-definition.md`](stage-definition.md)) : ❌ hors `scopes`, ➖ dans `scopes_alleges`, ✅ sinon. **En cas d'écart, la fiche fait foi.**

| Stage | `standard` | `feature` | `infra` | `security-patch` | `mvp` | `poc` | `express` | `enterprise` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| `project-bootstrap` (Initialization, 0.x ; verdict CDAE-IA sous tous les scopes) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `intent-capture` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `mockups` (UI uniquement) | ✅ | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ | ✅ |
| `feasibility-constraints` (chargement de l'architecture d'entreprise) | ✅ | ✅ | ✅ | ✅ | ✅ | ➖ | ➖ | ✅ |
| `openspec-context` (OpenSpec actif et specs présentes, sinon sauté ; `inline` ; index seul sous `poc` et `express`) | ✅ | ✅ | ✅ | ✅ | ✅ | ➖ | ➖ | ✅ |
| `scope-definition` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `intent-scope-approval` (gate léger d'Ideation) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `intake-framing` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `existing-context-loading` | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `requirements-analysis` | ✅ | ✅ | ✅ | ✅ 🔒 | ✅ | ➖ | ➖ | ✅ 🔒 |
| `openspec-proposal` (OpenSpec actif ; minimale et `inline` sous `poc` et `express`, sans gate propre sous ces deux scopes : [Gates d'Inception](#gates-dinception-sous-poc-et-express)) | ✅ | ✅ | ✅ | ✅ | ✅ | ➖ | ➖ | ✅ |
| `deliverables-breakdown` (actif sous tous les scopes ; une seule unité de travail sous `poc` et `express`) | ✅ | ✅ | ✅ | ✅ | ✅ | ➖ | ➖ | ✅ |
| `design-and-decisions` (Step 1 « couverture de la solution » sous tous les scopes ; sous `poc` et `express`, ce step seul et les choix non couverts ; gate seulement avec ADR) | ✅ | ✅ | ✅ | ✅ 🔒 | ✅ | ➖ | ➖ | ✅ 🔒 |
| Revues de l'ADR (cohérence puis sécurité, sans gate) | ✅ | ✅ | ✅ | 🔒 sécurité complète | ✅ | ➖ [^poc-sec] | ➖ | ✅ 🔒 sécurité complète |
| `walking-skeleton` | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `detailed-deliverables` (sous `poc` et `express`, le contrôle final porte sur les fichiers modifiés) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ✅ |
| `security-consistency-check` (contrôle final ; exécuté sous tous les scopes) | ✅ | ✅ | ✅ | 🔒 | ✅ | ➖ [^ctrl-final] | ➖ [^ctrl-final] | ✅ 🔒 |
| `consolidation-handoff` (Step 1 : matrice minimale sous `poc` et `express`) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `delivery-handoff` | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| `deployment-under-validation` (Operation, 4.x) | *cond.* | *cond.* | ✅ | *cond.* | *cond.* | ❌ | *cond.* | ✅ |
| `completion-notification` (Operation, 4.x) | *cond.* | *cond.* | ✅ | *cond.* | *cond.* | ❌ | *cond.* | ✅ |
| Validation humaine granulaire | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

[^poc-sec]: `poc` — `➖` ne signifie **jamais** un contrôle sécurité nul : le **plancher OWASP / STRIDE reste actif** (invariant non désactivable par aucun scope). Seules la **profondeur** de l'analyse et la **rigueur de vérification** sont allégées, cohérent avec le caractère jetable du PoC. Un PoC est **non promouvable tel quel** : toute reprise en `feature` / `mvp` / `enterprise` **re-déclenche le contrôle sécurité complet** du scope cible (voir [`governance-security.md`](governance-security.md), garde-fous des scopes).

[^ctrl-final]: `poc`, `express` — le stage est exécuté et produit toujours `controle_securite_coherence`. Les revues ne sont lancées que **s'il y a déploiement ou action à impact** ; sinon le stage consigne « sans objet : plancher OWASP / STRIDE actif » (Step 0) et ne lance aucune revue ; le plancher OWASP / STRIDE reste actif. Sa voie est `allege` (voir ci-dessous).

Affectation des agents par scope, renforcements sécurité (`security-patch` analyse d'impact, `enterprise` normes tracées, `express` pas d'allègement sur impact, `poc` non promouvable) : voir [`governance-security.md`](governance-security.md).

## Voies du contrôle final

[`security-consistency-check`](../stages/construction/security-consistency-check.md) déclare deux voies exclusives (`requires_stage_any_of`). Source unique du tableau ; `route_scopes` de `stage-lint.json` le reprend.

| Voie | Scopes | Stages requis | Artefact obligatoire |
| --- | --- | --- | --- |
| `complet` | `standard`, `feature`, `infra`, `security-patch`, `mvp`, `enterprise` | `detailed-deliverables`, `design-and-decisions` | `livrables_detailles` |
| `allege` | `poc`, `express` | `design-and-decisions` | `couverture_solution` |

Sous `allege`, le lot est produit par l'unique unité de travail de [`deliverables-breakdown`](../stages/inception/deliverables-breakdown.md) (Architecte de solution, ou le spécialiste désigné selon la nature du travail) et consigné sur l'issue par la liste des fichiers modifiés **avant** l'ouverture du contrôle final, puis présenté au gate unique de [`consolidation-handoff`](../stages/construction/consolidation-handoff.md).

## Gates d'Inception sous `poc` et `express`

Aucun gate humain n'est ajouté. Le champ `gate_par_scope` des fiches ([`stage-definition.md`](stage-definition.md)) le déclare.

| Stage | Gate sous `poc` et `express` | Où vont ses lignes |
| --- | --- | --- |
| `openspec-proposal` | Aucun (`none`) | Avec ADR : gate de l'ADR, en tête (la spécification reste validée avant l'ADR). Sans ADR : gate unique de [`consolidation-handoff`](../stages/construction/consolidation-handoff.md). |
| `design-and-decisions` | Seulement avec ADR (`conditional`) : gate de l'ADR | Sans ADR : choix non couverts et couverture vont au gate unique de `consolidation-handoff`. |

Conservés : gate léger d'Ideation, gate unique de Construction, gate explicite de déploiement. Nombre d'interventions humaines par scope : [Interventions humaines par scope](#interventions-humaines-par-scope).

## Interventions humaines par scope

Nombre de gates humains d'un travail, du minimum au maximum. Vue contrôlée par `stage_lint.py` (règle `interventions-humaines`) : elle découle de `human_gate`, `gate_par_scope`, `scopes` et `execution` des fiches. En cas d'écart, la fiche fait foi. « Toujours » : stage `ALWAYS` dont le gate n'est pas `conditional` sous ce scope. « Selon le cas » : stage `CONDITIONAL`, ou gate `conditional`, avec sa condition.

| Scopes | Interventions | Toujours | Selon le cas |
| --- | --- | --- | --- |
| `poc` | 2 à 3 | `intent-scope-approval`, `consolidation-handoff` | `design-and-decisions` (avec ADR) |
| `express` | 2 à 4 | `intent-scope-approval`, `consolidation-handoff` | `design-and-decisions` (avec ADR), `deployment-under-validation` (avec déploiement ou administration) |
| `standard`, `feature`, `infra`, `security-patch`, `mvp`, `enterprise` | 3 à 5 | `intent-scope-approval`, `design-and-decisions`, `consolidation-handoff` | `openspec-proposal` (méthodologie du projet = OpenSpec), `deployment-under-validation` (avec déploiement ou administration) |
