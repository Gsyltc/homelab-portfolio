# Protocole — définition d'un stage (schéma de front-matter)

Ce protocole fixe le **contrat** d'une fiche de stage (`stages/<phase>/<stage>.md`). Chaque fiche a **deux lecteurs qui ne se recouvrent jamais** : le **parseur** ne lit que le **front-matter YAML** (nœud de graphe : agents, mode, arêtes `consumes` / `produces`), l'**agent exécutant** ne lit que le **corps** (les trois compartiments `## Steps` / `## Sensors` / `## Learn`). Les agents y sont désignés par leur **fonction** (labels du workspace) ; aucun tooling exécutable n'est requis (conventions Markdown uniquement — pas de compilation `stage-graph.json`, non applicable à la plateforme d'exécution ; le graphe reste conceptuel via `consumes` / `produces` / `requires_stage`).

## Schéma du front-matter

```yaml
slug: <identifiant-du-stage>          # kebab-case, unique dans la phase, = nom de fichier
phase: <initialization|ideation|inception|construction|operation>
execution: <ALWAYS|CONDITIONAL>        # le stage s'exécute toujours, ou sous condition
condition: "<phrase décrivant la condition>"   # ex. "Brownfield détecté" ; "Always executes"
lead_agent: <fonction|null>            # fonction responsable ou null (coordinateur)
support_agents: [<fonction>, ...]      # fonctions en appui (peut être vide)
mode: <inline|subagent|pipeline|mob>   # topologie de communication (voir ci-dessous)
for_each: <artefact>                   # (optionnel) itération une-fois-par-instance ; omis ⇒ exécution unique
summary_confirmation: <required|optional|none>   # résumé confirmé avant d'avancer
reviewer: <fonction|null>              # fonction de revue (Reviewer de sécurité pour la sécurité, Reviewer de cohérence pour la cohérence)
review_class: <adversarial|advisory|none>        # nature de la revue indépendante (voir ci-dessous)
review_artifact: <nom-du-livrable-md>  # (si reviewer != null) livrable Markdown portant la section ## Review ajoutée
human_gate: <none|light|granular|explicit>       # gate humain applicable au stage (extension maison — force du gate)
gate_par_scope: {<scope>: <none|conditional>}    # (optionnel, forme en ligne) gate absent ou conditionnel sous certains scopes
produces: [<artefact>, ...]            # artefacts produits en sortie (arêtes avant)
consumes: [{artifact: <nom>, required: <true|false>, required_on: [<voie>, ...]}, ...]   # artefacts consommés en entrée (arêtes arrière) ; `required_on` optionnel
requires_stage: [<slug>, ...]          # stages pré-requis communs à toutes les voies (peut être vide)
requires_stage_any_of: {<voie>: [<slug>, ...], ...}   # (optionnel, forme en ligne) voies exclusives : une seule est suivie
sensors: [<nom-de-sensor>, ...]        # sensors importés (required-sections-architecture, upstream-coverage, diagram-validity)
scopes: [<scope>, ...]                 # scopes où le stage est actif (voir scopes-and-axes.md)
scopes_alleges: [<scope>, ...]         # (optionnel) scopes où la fiche décrit un traitement réduit (➖ de la matrice)
inputs: "<description libre des entrées>"
outputs: "<description libre des sorties>"
```

## Champs

| Champ | Rôle |
| --- | --- |
| `slug`, `phase`, `execution`, `condition` | identité et condition d'exécution du stage |
| `mode`, `for_each`, `summary_confirmation` | topologie de communication, itération éventuelle, confirmation de résumé |
| `produces`, `consumes`, `requires_stage` | flux d'artefacts et dépendances (le graphe émerge de ces déclarations) |
| `requires_stage_any_of`, `required_on` | voies exclusives selon le scope : une voie nomme les stages requis si elle est suivie ; `required_on` rend un artefact obligatoire sur les voies listées seulement |
| `sensors`, `scopes`, `inputs`, `outputs` | sensors importés, scopes actifs, entrées / sorties |
| `lead_agent`, `support_agents`, `reviewer` | **fonctions** du workspace : Architecture Solution & Intégration (coordinateur), Architecte de solution, Architecte de données, Architecte AWS, Architecte Azure, Infrastructure Windows, Architecte Cybersécurité, Reviewer de cohérence, Reviewer de sécurité, OpenSpec Expert, Experte d'archivage, Agent de notifications — validées contre `core/agents/*.md` |
| `review_class`, `review_artifact` | nature de la revue et livrable qui porte sa section `## Review` |
| `scopes_alleges` | (optionnel) scopes, inclus dans `scopes`, sous lesquels le corps de la fiche décrit un traitement réduit (profondeur, étapes, voie). Chaque scope est cité dans le corps. Source du ➖ de la matrice stage × scope de [`scopes-and-axes.md`](scopes-and-axes.md) ; absent ⇒ ✅ sous tous les scopes actifs. N'allège ni gate, ni `review_cap`, ni plancher de sécurité |
| `gate_par_scope` | (optionnel) `{<scope>: none \| conditional}` : gate du stage absent (`none`) ou limité à un cas énoncé par la fiche (`conditional`) sous ces scopes seulement ; clés incluses dans `scopes`. Lu par la carte et le lint ; absent ⇒ `human_gate` s'applique sous tous les scopes |
| `human_gate` | matérialise les gates du workspace : `none` (Initialization), `light` (Ideation), `granular` (Inception ; en Construction, seul `consolidation-handoff`, le gate unique de la phase), `none` (autres stages de Construction), `explicit` (Operation) |

### `mode` — topologie de communication (qui parle à qui pendant le corps)

- `inline` — le stage s'exécute dans le contexte du coordinateur ; les `support_agents` éventuels sont des voix adoptées. Stages courts.
- `subagent` — le `lead_agent` est délégué à un contexte frais (hub-and-spoke) ; chaque support est dépêché en rayon aveugle aux autres.
- `pipeline` — les supports sont chaînés dans l'ordre déclaré, chacun voyant tout le travail amont. **Exige `support_agents` non vide.**
- `mob` — tous les supports travaillent **en parallèle** contre le brouillon du lead, en **une ronde d'objection bornée** (maillage). **Exige `support_agents` non vide.**

`support_agents` = **QUI** participe ; `mode` = **COMMENT**.

### `for_each` — itération

Nomme l'artefact dont les instances pilotent une exécution **une-fois-par-instance** (ex. `for_each: unit-of-work` : une exécution par livrable / unité de travail). **Omettre le champ** ⇒ exécution unique. L'agrégation se déduit du graphe, elle n'est pas déclarée.

### `review_class` — nature de la revue indépendante (vocabulaire amont)

Correspondance :

- `review_class: advisory` si revue de cohérence ;
- `review_class: adversarial` si revue de sécurité ;
- `none` sans revue indépendante.

- `adversarial` — revue **indépendante et non substituable** cherchant activement les failles : la **revue de sécurité** (Reviewer de sécurité, plancher SG-3 — OWASP / STRIDE). Ne peut être ni portée, ni remplacée, ni conditionnée par un autre contrôle.
- `advisory` — revue **consultative** préparant le gate humain : la **revue de cohérence** (Reviewer de cohérence — documentation ↔ décisions, conflits, complétude, conventions). Ne remplace jamais la validation humaine.
- `none` — aucune revue indépendante déclarée.

## Règles de cohérence (advisory)

- `execution: CONDITIONAL` ⇒ `condition` non vide et testable.
- `human_gate` cohérent avec la phase (voir table ci-dessus) ; un stage ne peut pas relever un gate au-dessus de sa phase sans décision structurante validée.
- `human_gate: none` sur un stage qui exécute une action à impact (commit, PR, archivage) ⇒ l'artefact d'autorisation est dans `consumes` avec `required: true`, produit en amont par le gate qui l'a recueillie. Un stage ne pose pas lui-même la question d'une action déjà autorisée.
- `requires_stage` ne référence que des slugs existants (pas de dépendance orpheline — recoupe le contrôle `absence-orphelin` des gates).
- Voies exclusives (`requires_stage_any_of`, contrôle `voie-invalide`) :
  - au moins deux voies, aucune vide ni identique à une autre ;
  - un slug figure dans `requires_stage` ou dans une voie, pas dans les deux ;
  - un artefact obligatoire a son producteur dans `requires_stage` ou dans chaque voie ; un artefact facultatif, dans au moins une voie ;
  - `required_on` nomme des voies déclarées, exige `required: false` et un producteur dans chaque voie listée ;
  - la correspondance voie → scopes est déclarée dans `route_scopes` de `core/common/stage-lint.json` ; le front-matter du mapping de voies s'écrit sur une seule ligne.
- `mode: pipeline | mob` ⇒ `support_agents` non vide.
- `reviewer != null` ⇒ `review_class != none` **et** `review_artifact` renseigné ; `reviewer: null` ⇒ `review_class: none` et pas de `review_artifact`.
- `reviewer: Reviewer de sécurité` (⇒ `review_class: adversarial`) obligatoire dès que le stage produit ou modifie une **surface de sécurité** (instructions exécutables, frontières de délégation, contrôle de sécurité) — plancher SG-3. Exception : un stage producteur de Construction (`walking-skeleton`, `detailed-deliverables`) vaut `reviewer: null` quand `security-consistency-check` porte la revue du lot. `security-consistency-check` déclare `reviewer: Reviewer de sécurité` et place le Reviewer de cohérence en `support_agents` (deux tâches de revue, [`plateforme.md`](plateforme.md)). Autres exceptions :
  - `design-and-decisions` déclare `reviewer: Reviewer de sécurité` (revue de l'ADR) et place le Reviewer de cohérence en `support_agents` : ni l'un ni l'autre n'entre dans la ronde de production (`mode: mob`), le message `delegation` liste les participants ;
  - `openspec-proposal` déclare `reviewer: null` : sa revue de sécurité ciblée est **conditionnelle** (déclenchée par le script d'impacts, [`reviewer.md`](reviewer.md), § 2) et décrite dans le stage ; elle s'ajoute aux revues de l'ADR et du contrôle final, sans les remplacer.
- `sensors:` ne référence que des manifestes existants sous `core/sensors/sensors/` (pull-authoring, aucun id orphelin).

## Corps de la fiche — trois compartiments (ordre fixe)

Après le front-matter, le corps a **trois compartiments, toujours dans cet ordre** : `## Steps`, `## Sensors`, `## Learn`.

```md
# <Titre du stage>

## Objectif
<une phrase>

## Steps
### Step 1 — <titre>
<instructions impératives que l'agent suit>
### Step 2 — ...

## Sensors
Outputs: <où atterrissent les sorties + type de gate humain>.
Imports: <miroir du front-matter `sensors:` — `none` si vide>.
Upstream targets: <miroir de `consumes:` — présent uniquement si `upstream-coverage` importé>.
<exceptions propres au stage : sensor volontairement omis, propriété d'une sortie structurée>

## Learn
<contrat de boucle d'apprentissage — voir ci-dessous>
```

- **`## Steps`** — prose impérative : le travail métier du stage. Compartiment le plus édité quand on change *ce que fait* le stage sans toucher au graphe.
- **`## Sensors`** — résumé local compact : où atterrissent les sorties, `Imports:` qui **reflète** le front-matter `sensors:`, et `Upstream targets:` qui **reflète** `consumes:` **quand** `upstream-coverage` est importé. Le comportement partagé des sensors vit dans [`stage-protocol.md`](stage-protocol.md) (temps 4) ; ne consigner ici que les exceptions propres au stage.
- **`## Learn`** — pointe vers le **contrat de boucle d'apprentissage** du workspace ([`learning-loop.md`](learning-loop.md)) : journal des candidats-règles sur l'issue pendant le travail, puis remontée et persistance des apprentissages **confirmés** au gate humain, dans `core/rules/` (cycle capture → confirmation humaine → contrôle de conflit → écriture). Les stages d'Initialization tiennent le journal mais **sautent** l'interaction liée au gate (bootstrap déterministe).

Le corps est un **artefact de framework, immuable en forme** : la structure `## Steps` / `## Sensors` / `## Learn` n'est jamais réécrite par un workflow. La seule édition sanctionnée en cours de workflow est l'ajout d'un id de sensor à la liste `sensors:` du front-matter par la boucle d'apprentissage.
