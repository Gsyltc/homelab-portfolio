# Protocole — définition d'un stage (schéma de front-matter)

Ce protocole fixe le **contrat** d'une fiche de stage (`stages/<phase>/<stage>.md`) du workflow Homelab.

- Chaque fiche a **deux lecteurs qui ne se recouvrent jamais** :
  - le **parseur** lit uniquement le **front-matter YAML** (nœud de graphe : agents, mode, arêtes `consumes` / `produces`) ;
  - l'**agent exécutant** lit uniquement le **corps** (compartiments `## Steps` / `## Sensors` / `## Learn`).
- Les agents y sont désignés par leur **fonction** (rôles génériques du workflow).
- Aucun tooling exécutable requis : conventions Markdown uniquement, pas de compilation `stage-graph.json` (sans objet ici). Le graphe reste conceptuel via `consumes` / `produces` / `requires_stage`.

## Schéma du front-matter

```yaml
slug: <identifiant-du-stage>          # kebab-case, unique dans la phase, = nom de fichier
phase: <initialisation|ideation|cadrage|production|validation|deploiement>
execution: <ALWAYS|CONDITIONAL>        # le stage s'exécute toujours, ou sous condition
condition: "<phrase décrivant la condition>"   # ex. "Demande n8n détectée" ; "Always executes"
lead_agent: <fonction|null>            # fonction responsable ou null (Tech Lead / coordinateur)
support_agents: [<fonction>, ...]      # fonctions en appui (champ obligatoire, `[]` si vide)
mode: <inline|subagent|pipeline|mob>   # topologie de communication (voir ci-dessous)
for_each: <artefact>                   # (optionnel) itération une-fois-par-instance ; omis ⇒ exécution unique
summary_confirmation: <required|optional|none>   # résumé du stage confirmé par le Tech Lead avant d'avancer (voir ci-dessous)
reviewer: <fonction|null>              # fonction de revue (Analyste QA pour la technique/sécurité, Architecte de sécurité Homelab pour le jugement sécurité)
review_class: <adversarial|advisory|none>        # nature de la revue indépendante (voir ci-dessous)
review_artifact: <nom-du-livrable>     # (si reviewer != null) livrable portant la section ## Review ajoutée
human_gate: <none|light|granular|explicit>       # sollicitation humaine émise par le stage (force du gate)
produces: [<artefact>, ...]            # artefacts produits en sortie (arêtes avant)
consumes: [{artifact: <nom>, required: <true|false>, required_on: [<voie>, ...]}, ...]   # artefacts consommés en entrée (arêtes arrière) ; `required_on` optionnel
requires_stage: [<slug>, ...]          # stages pré-requis communs à toutes les voies (peut être vide)
requires_stage_any_of: {<voie>: [<slug>, ...], ...}   # (optionnel) voies exclusives : une seule est suivie
sensors: [<id-de-sensor>, ...]         # sensors importés par id nu (voir homelab/sensors/) ; champ obligatoire, `[]` si vide
scopes: [<scope>, ...]                 # scopes où le stage est actif (voir scopes-and-axes.md)
inputs: "<description libre des entrées>"
outputs: "<description libre des sorties>"
```

## Champs

| Champ | Rôle |
| --- | --- |
| `slug`, `phase`, `execution`, `condition` | identité et condition d'exécution du stage |
| `mode`, `for_each`, `summary_confirmation` | topologie de communication, itération éventuelle, confirmation du résumé par le Tech Lead |
| `produces`, `consumes`, `requires_stage` | flux d'artefacts et dépendances (le graphe émerge de ces déclarations) |
| `requires_stage_any_of`, `required_on` | voies exclusives selon le scope : une voie nomme les stages requis si elle est suivie ; `required_on` rend un artefact obligatoire sur les voies listées seulement |
| `sensors`, `scopes`, `inputs`, `outputs` | sensors importés, scopes actifs, entrées / sorties |
| `lead_agent`, `support_agents`, `reviewer` | **fonctions** de l'équipe, validées contre les `display_name` des fiches de [`homelab/agents/`](../../agents/) et [`common/agents/`](../../../common/agents/) |
| `review_class`, `review_artifact` | nature de la revue et livrable qui porte sa section `## Review` |
| `human_gate` | sollicitation que le stage émet lui-même vers l'humain, et elle seule : `none` (Initialisation), `light` (Idéation), `granular` (Cadrage / Production), `explicit` (Validation), `none` (Déploiement, sauf `kestra-deployment` et `post-deployment-check` : `explicit`, et `rules-capitalization` : `granular`). Plafond de phase : un stage peut valoir moins, jamais plus. Une action déjà autorisée en amont vaut `none`, avec l'artefact d'autorisation en `consumes` requis |

### `mode` — topologie de communication (qui parle à qui pendant le corps)

- `inline` — le stage s'exécute dans le contexte du Tech Lead ; les `support_agents` éventuels sont des voix adoptées. Stages courts (bootstrap, cadrage, aiguillage).
- `subagent` — le `lead_agent` est délégué à un contexte frais (hub-and-spoke) via une mention A2A ; chaque support est dépêché en rayon aveugle aux autres.
- `pipeline` — les supports sont chaînés dans l'ordre déclaré, chacun voyant tout le travail amont (ex. Spécialiste Docker → Analyste QA → Spécialiste Terraform). **Exige `support_agents` non vide.**
- `mob` — tous les supports travaillent **en parallèle** contre le brouillon du lead, en **une ronde d'objection bornée**. **Exige `support_agents` non vide.**

`support_agents` = **QUI** participe ; `mode` = **COMMENT**.

### `for_each` — itération

Nomme l'artefact dont les instances pilotent une exécution **une-fois-par-instance** (ex. `for_each: livrable-stack` : une exécution par livrable). **Omettre le champ** ⇒ exécution unique.

### `summary_confirmation` — confirmation du résumé

Le **Tech Lead** confirme le résumé du stage avant d'avancer, jamais l'humain : la sollicitation humaine relève de `human_gate`. Le résumé liste les artefacts produits, les verdicts de sensors et les écarts ; il est consigné sur l'issue. En `inline`, le Tech Lead contrôle son propre résumé ; en délégation, il confirme celui du retour du délégataire.

- `required` : confirmation obligatoire avant le stage suivant.
- `optional` : confirmation laissée à l'appréciation du Tech Lead.
- `none` : stage sans résumé.

### `review_class` — nature de la revue indépendante

- `adversarial` — revue **indépendante et non substituable** cherchant activement les failles : la **revue de sécurité Homelab** (Analyste QA pour la sécurité technique compose / Traefik ; Architecte de sécurité Homelab pour le jugement de posture — hardening, secrets, exposition, permissions). Plancher SG-3. Ne peut être ni portée, ni remplacée, ni conditionnée par un gate/sensor advisory.
- `advisory` — revue **consultative** préparant le gate humain : le contrôle qualité central du Tech Lead (aiguillage GO / RENVOI, cohérence livrable ↔ demande / paramètres). Ne remplace jamais la validation humaine.
- `none` — aucune revue indépendante déclarée.

## Rôle de chaque phase

Un stage appartient à la phase dont il remplit le rôle.

| Phase | Rôle | Interdit |
| --- | --- | --- |
| Initialisation | Observer, verrouiller, journaliser | Choisir ; modifier (hors journal, label `Homelab`, verrou) ; interroger l'humain ; remonter une règle liée à un gate |
| Idéation | Décider le QUOI : intention, faisabilité, périmètre. Lecture seule via MCP autorisée (`n8n-documentation`, `home-assistant-documentation`) ; sur refus pendant un halt d'impact de version, déléguer le retour n8n `refusée` | Tout ce qui engage le COMMENT, hors l'exécution de ce retour par l'Expert n8n |
| Cadrage | Décider le COMMENT : arbitrages, paramètres requis, exigences. Produit le contrat consommé par la Production | Consommer un artefact produit plus tard |
| Production | Créer les artefacts, y compris les propositions (lecture seule sur les systèmes) | Toute action réelle sur l'environnement |
| Validation | Valider la conformité et produire une autorisation par action prévue ; sur refus d'une mise à jour de version, déléguer le retour n8n `refusée` | Toute action réelle sur l'environnement, hors l'exécution de ce retour par l'Expert n8n |
| Déploiement | Exécuter les actions réelles autorisées : dépôt, écriture Vault, lancement Kestra, appels MCP | Exécuter une action sans autorisation consommée ; exécuter une liste différente de la liste autorisée |

## Règles de cohérence (bloquantes)

- `execution: CONDITIONAL` ⇒ `condition` non vide et testable.
- `human_gate` cohérent avec la phase (voir table ci-dessus) ; un stage ne peut pas relever un gate au-dessus de sa phase sans décision structurante validée.
- Phase `deploiement` ⇒ chaque stage consomme au moins une autorisation (`required: true`, ou `required_on` sur une voie) ; `human_gate: none` par défaut, `explicit` seulement si l'accord dépend d'un état produit dans la phase (contrôle `deploiement-autorisation` de `stage_lint.py`). Exception : `rules-capitalization` consomme la clôture (`cloture_effectuee`) et vaut `granular`, un choix par règle proposée.
- Phase `deploiement` ⇒ chaque stage, hors `rules-capitalization`, exige (`required: true` ou `required_on`) au moins un artefact produit en Validation (contrôle `autorisation-validation`).
- `human_gate: none` sur un stage qui exécute une action à impact ⇒ l'artefact d'autorisation est dans `consumes` avec `required: true`.
- `requires_stage` ne référence que des slugs existants (pas de dépendance orpheline — recoupe le contrôle `absence-orphelin` des gates).
- Stage ignoré (`condition` fausse) : effet sur les prérequis dans [`stage-protocol`](stage-protocol.md) § Entrée.
- Voies exclusives (`requires_stage_any_of`, contrôle `voie-invalide`) :
  - au moins deux voies, aucune vide ni identique à une autre ;
  - un slug figure dans `requires_stage` ou dans une voie, pas dans les deux ;
  - un artefact obligatoire a son producteur dans `requires_stage` ou dans chaque voie ; un artefact facultatif, dans au moins une voie ;
  - `required_on` nomme des voies déclarées, exige `required: false` et un producteur dans chaque voie listée.
  - une voie peut suivre un jeu de scopes : en Production et pour `file-deposit`, `compose-terraform`, `compose` et `terraform` ([`scopes-and-axes.md`](scopes-and-axes.md)), sans autre champ.
- Stage exécuté avant que le scope soit connu (Initialisation, `domain-triage`, `intent-capture`, `scope-detection`) : `scopes` liste tous les scopes, la `condition` porte le filtre de domaine.
- Condition de gate sur un artefact de ces stages : clé `conditional_on` de [`gates.md`](../../sensors/gates.md).
- `mode: pipeline | mob` ⇒ `support_agents` non vide.
- `reviewer != null` ⇒ `review_class != none` **et** `review_artifact` renseigné ; `reviewer: null` ⇒ `review_class: none` et pas de `review_artifact`.
- `reviewer: Analyste QA` (⇒ `review_class: adversarial`) obligatoire dès que le stage produit ou modifie une **surface de sécurité** (livrable compose / Terraform, hardening, exposition, Traefik), sauf quand un stage de revue dédié couvre ce livrable : les stages producteurs de la Production valent alors `reviewer: null`, et `quality-assurance` (Analyste QA) et `security-delegation` (Architecte de sécurité Homelab) portent la revue. Ces deux stages valent `ALWAYS` : leurs `scopes` seuls les rendent actifs.
- `sensors:` ne référence que des manifestes existants sous [`homelab/sensors/sensors/`](../../sensors/sensors/) (pull-authoring, aucun id orphelin).
- Tout `consumes` obligatoire est produit par un stage de la même phase placé plus tôt, ou d'une phase précédente. Un `consumes` produit plus tard dans la phase révèle une inversion.
- Tout artefact consommé a son stage producteur dans `requires_stage`.
- Tout stage de `requires_stage` qui produit des artefacts en fournit au moins un au `consumes` du stage ; sinon ajouter l'artefact ou retirer le stage.
- `consumes` sans doublon ni artefact produit par ce seul stage.
- Tout artefact produit est consommé, par un stage ou par une frontière (`artefacts_requis` de [`gates.md`](../../sensors/gates.md)) ; sinon l'ajouter au `consumes` d'un stage dépendant ou le retirer de `produces`.
- Une vérification déterministe va dans `## Sensors`, pas dans `## Steps`.
- Un garde-fou ou un prérequis précède l'action qu'il protège.
- Phase `initialisation` ⇒ `human_gate: none`, aucune question à l'humain, `## Learn` limité au journal.
- Scopes (contrôles `scope-prerequis`, `voie-scope`, `voie-artefact`) :
  1. un stage de `requires_stage` est actif sous chaque scope du stage ; sinon l'étendre, le placer dans une voie ou retirer le scope ;
  2. un artefact obligatoire a un producteur actif sous chaque scope du stage ;
  3. le scope d'une voie figure dans `scopes` ; ses stages sont actifs sous ce scope ;
  4. chaque voie compte un artefact obligatoire (`required: true` ou `required_on` de la voie) produit par ses stages.
- `human_gate` au plus égal au plafond de sa phase (contrôle `gate-plafond`) ; une exception se déclare dans `gate_exceptions`.
- `Imports:` de `## Sensors` liste exactement les ids de `sensors:` (contrôle `imports-miroir`).
- Configuration de `common/stage-lint.json` : `route_scopes` (voie → scopes), `gate_ceilings` (phase → gate), `gate_exceptions` (stage → gate), `validation_phase` et `autorisation_exempt` (contrôle `autorisation-validation`), `tolerated` (liste `{rule, stage, reason}` d'un écart connu non bloquant ; l'entrée sans écart est signalée par `tolerance`).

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
Upstream targets: <miroir de `consumes:` — présent uniquement si pertinent>.
<exceptions propres au stage>

## Learn
<contrat de boucle d'apprentissage — voir ci-dessous>
```

- **`## Steps`** — prose impérative : le travail métier du stage. Compartiment le plus édité quand on change *ce que fait* le stage sans toucher au graphe.
- **`## Sensors`** — résumé local compact : où atterrissent les sorties, `Imports:` qui **reflète** le front-matter `sensors:`, et `Upstream targets:` qui **reflète** `consumes:`. Le comportement partagé des sensors vit dans [`sensors-execution.md`](sensors-execution.md) ; ne consigner ici que les exceptions propres au stage.
- **`## Learn`** — renvoie au contrat commun ([`stage-protocol`](stage-protocol.md#learn)) ; ne consigner que l'exception ou l'invariant propre au stage. Initialisation : journal d'audit seul, aucune capture ni remontée.

Le corps est un **artefact de framework, immuable en forme** : la structure `## Steps` / `## Sensors` / `## Learn` n'est jamais réécrite par un workflow. La seule édition sanctionnée en cours de workflow est l'ajout d'un id de sensor à la liste `sensors:` du front-matter par la boucle d'apprentissage (déclencheur `SENSOR_PROPOSED`).
