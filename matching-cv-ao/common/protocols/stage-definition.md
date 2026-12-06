# Protocole — définition d'un stage

Contrat d'une fiche de stage (`stages/<phase>/<stage>.md`). Deux lecteurs qui ne se recouvrent jamais : le **parseur** (front-matter YAML : agents, mode, arêtes `consumes` / `produces`) et l'**agent exécutant** (corps : `## Steps` / `## Sensors` / `## Learn`). Aucun tooling exécutable n'est requis.

## Front-matter

```yaml
slug: <identifiant-du-stage>          # kebab-case, unique dans la phase, = nom de fichier
phase: <initialisation|analyse|matching|validation|cloture>
execution: <ALWAYS|CONDITIONAL>
condition: "<phrase décrivant la condition>"
lead_agent: <fonction|null>            # fonction responsable, null = coordinateur
support_agents: [<fonction>, ...]
mode: <inline|subagent>                # topologie de communication
for_each: <artefact>                   # (optionnel) une exécution par instance
summary_confirmation: <required|optional|none>
reviewer: <fonction|null>
review_class: <adversarial|advisory|none>
review_artifact: <nom-du-livrable-md>
human_gate: <none|light|granular|explicit>
produces: [<artefact>, ...]
consumes: [{artifact: <nom>, required: <true|false>}, ...]
requires_stage: [<slug>, ...]
sensors: [<nom-de-sensor>, ...]
scopes: [<scope>, ...]
inputs: "<description des entrées>"
outputs: "<description des sorties>"
```

| Champ | Rôle |
| --- | --- |
| `slug`, `phase`, `execution`, `condition` | identité et condition d'exécution |
| `mode`, `for_each`, `summary_confirmation` | topologie, itération, confirmation de résumé |
| `produces`, `consumes`, `requires_stage` | flux d'artefacts et dépendances |
| `sensors`, `scopes`, `inputs`, `outputs` | sensors, scopes, entrées / sorties |
| `lead_agent`, `support_agents`, `reviewer` | fonctions : Coordinateur Matching, Analyste RFP, Gestionnaire CV, Matcher Profils |
| `review_class`, `review_artifact` | nature de la revue et livrable portant sa section `## Review` |
| `human_gate` | `none` (Initialisation), `light` (Analyse), `granular` (Validation), `explicit` (Clôture) |

- `mode: inline` — exécuté dans le contexte du coordinateur.
- `mode: subagent` — lead délégué à un contexte frais ; les supports sont dépêchés en rayon.
- `for_each` — nomme l'artefact dont les instances pilotent l'exécution. Omettre ⇒ exécution unique.
- `review_class: adversarial` (indépendante et non substituable) · `advisory` (consultative) · `none`.

## Règles de cohérence

- `execution: CONDITIONAL` ⇒ `condition` non vide et testable.
- `human_gate` cohérent avec la phase.
- `requires_stage` ne référence que des slugs existants.
- `mode: subagent` ⇒ `support_agents` non vide.
- `reviewer != null` ⇒ `review_class != none` **et** `review_artifact` renseigné.
- `reviewer: null` ⇒ `review_class: none` et `review_artifact: ""`. La préparation d'une gate humaine passe par les **sensors**, pas par `review_class`.
- `sensors:` ne référence que des manifestes existants ; chaque sensor listé est **lancé** selon la procédure unique ([sensors/README](../../sensors/README.md#lancer-un-sensor--procédure-unique)).

## Corps — trois compartiments (ordre fixe)

```md
# <Titre du stage>

## Objectif
<une phrase>

## Steps
### Step 1 — <Action> · <Acteur>
<instructions impératives>
### Step 2 — <Action> · <Acteur>
...

## Sensors
Outputs: <sorties + type de gate humaine>.
Imports: <miroir de `sensors:` — `none` si vide>.

## Learn
<contrat de boucle d'apprentissage>
```

**Règle d'acteur (obligatoire)** : chaque Step nomme son acteur dans son titre (`· Coordinateur Matching`, `· Analyste RFP`, etc.). Un Step sans acteur explicite est **invalide**. Une gate humaine peut nommer `· Coordinateur Matching + Humain` : le corps précise alors qui présente et qui décide. Le corps est **agnostique de la plateforme** : les mécanismes concrets (mentions, pièces jointes, statuts) renvoient à [plateforme](plateforme.md).

**Règles mandatory d'exécution** : le corps d'une fiche ne peut pas contredire ni affaiblir les règles transverses — **lazy loading**, **communication** (A2A = YAML joint + mention active ; humain = Markdown focalisé sur la décision), **validation humaine**, **piste d'audit**. Elles sont définies une seule fois dans [governance-security](governance-security.md) (§ Checklist mandatory) et s'appliquent à chaque Step.
