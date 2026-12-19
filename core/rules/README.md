# Règles persistantes — mémoire du workflow

> Explication pour les humains. Ce README est **hors workflow** : aucun agent ne s'y réfère. Le contrat de la boucle d'apprentissage et la structure de la mémoire de règles (couches, précédence, cycle de vie, format) sont dans le protocole [`learning-loop`](../common/protocols/learning-loop.md). Les invariants non contournables et les clauses SEC-1..5 sont dans [`governance-security`](../common/protocols/governance-security.md).

Mémoire de règles **multi-couches**, alimentée par la **boucle d'apprentissage**.

- Elle capitalise les **corrections humaines validées**, pour qu'un agent ne répète pas la même erreur d'un projet à l'autre.
- Les règles sont des **fichiers Markdown versionnés**, lus au démarrage de chaque workflow.

## Plan du répertoire

| Chemin | Rôle |
| --- | --- |
| [`workspace.md`](workspace.md) | Couche `workspace` : invariants et conventions valables partout |
| `projects/<projet>.md` | Couche `project` ([`_template.md`](projects/_template.md)) |
| `phases/<phase>.md` | Couche `phase` : `ideation`, `inception`, `construction`, `operation` |
| `scopes/<scope>.md` | Couche `scope` ([`_template.md`](scopes/_template.md)) |

Précédence : `workspace` > `project` > `phase` > `scope`.

## Alignement sur le contrat amont (« Rules and the Learning Loop »)

Alignée sur le contrat amont (*Harness Engineer Guide*), avec des **divergences assumées** ([`decisions/0011`](../../decisions/0011-alignement-memoire-de-regles-sur-ai-dlc.md), [`decisions/0004`](../../decisions/0004-boucle-apprentissage-et-regles-persistantes.md)) :

- **Couches** : 4 (`workspace > project > phase > scope`) au lieu de 5 (`org → team → project → phase → stage`).
  - `org` + `team` fusionnés dans `workspace` (le workspace de la plateforme est l'organisation et l'équipe).
  - `stage` : réservée par l'amont pour plus tard ; non créée ici. La granularité fine reste couverte par la couche `scope` et les fiches de stage.
  - `scope` : couche maison, pont avec les scopes ([`decisions/0003`](../../decisions/0003-scopes-et-axes-depth-verification.md)).
- **Emplacement** : `core/rules/` (et non `core/memory/`), cohérent avec `core/sensors/` et `core/common/`. La portée reste dérivable du chemin.
- **Phases** : 4 fichiers (`ideation`, `inception`, `construction`, `operation`) ; `initialization` n'a pas de règles.
- **Précédence** : explicite, là où l'amont est strict-additif. Les deux convergent : **le conflit se règle à l'écriture, jamais silencieusement au runtime**.
- **Journal** : celui des candidats-règles vit sur l'issue, non dans un fichier `memory.md` comme chez l'amont.
