---
slug: openspec-proposal
phase: inception
execution: CONDITIONAL
condition: "OpenSpec actif (verdict de méthodologie de project-bootstrap ; actif par défaut)"
lead_agent: OpenSpec Expert
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: granular
produces: [proposition_openspec]
consumes: [{artifact: besoins_traces, required: true}, {artifact: verdict_methodologie, required: true}, {artifact: capacites_touchees, required: false}]
requires_stage: [requirements-analysis, project-bootstrap, openspec-context]
sensors: [openspec-valide]
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
inputs: "Besoins tracés (BA-…, MoSCoW), capacités touchées, verdict de méthodologie"
outputs: "Change OpenSpec (proposal, design, tasks rangées par groupes de tâches liées, deltas EARS) rattaché aux BA-… / EX-…, conforme au sensor openspec-valide, validé ligne par ligne par l'humain avant l'ADR"
---

# Proposition OpenSpec

## Objectif

Produire la spécification du changement et la faire valider **avant** l'ADR et avant toute production. Les tâches de la spécification sont les travaux nécessaires.

## Steps

### Step 1 — Préparer le change

- Vérifier `openspec/` ; absent ⇒ l'initialiser (skill `openspec-workflow`).
- Partir de `capacites_touchees` ; nommer le change en kebab-case (verbe + objet).
- Le coordinateur délègue à l'OpenSpec Expert ; aucun autre agent ne rédige la spécification.

### Step 2 — Rédiger la spécification

Skill `openspec-proposal-creation`.

- `proposal.md` : pourquoi, périmètre, impact.
- `design.md` : approche et choix de conception de la spécification.
- Deltas `specs/<capacité>/spec.md` : requirements EARS (`ADDED` / `MODIFIED` / `REMOVED`), chacun avec sa priorité MoSCoW et son `BA-nnn` / `EX-nnn` du registre ; chaque scénario renvoie à son besoin. La spécification ne porte pas de matrice de traçabilité : le registre `03` est la seule matrice.
- Sous `express` et `poc` : minimal (Depth `minimal`).

### Step 3 — Ranger `tasks.md`

`tasks.md` ne liste que les **travaux nécessaires**. Pas de tâche de rédaction, de validation ni d'archivage : ce sont des temps du workflow.

- Regrouper les tâches liées d'un même spécialiste en sections : même nature de travail, même capacité ou même document, tâches qui s'enchaînent. Une section = un groupe = une unité de travail de [`detailed-deliverables`](../construction/detailed-deliverables.md).
- Nommer chaque section par la nature du spécialiste ; numéroter chaque tâche.
- Chaque tâche renvoie à ses requirements.

### Step 4 — Lancer le sensor

Lancer `openspec-valide` sur le change, corriger les écarts, joindre le verdict au retour (convention : [`stage-protocol.md`](../../protocols/stage-protocol.md), temps 4).

### Step 5 — Gate granulaire : la spécification

Le coordinateur présente le gate (format : [`output-format.md`](../../protocols/output-format.md)), **une ligne par élément**, Keep / Modify / Redo par ligne :

- **en premier**, chaque ajout, modification ou retrait du registre établi par [`requirements-analysis`](requirements-analysis.md) (Step 1c), une ligne par entrée ;
- le pourquoi et le périmètre (`proposal.md`) ;
- chaque choix de `design.md` (choix, justification, alternative) ;
- chaque groupe de tâches et ses tâches ;
- chaque requirement et chaque delta, avec son `BA-…`.

Règles :

- Priorité MoSCoW non claire : la demander ici, jamais l'inventer.
- Modify ou Redo : l'OpenSpec Expert ajuste ; la ligne revient au même gate.
- Rien n'est créé en aval tant qu'une ligne n'est pas Keep : l'ADR ([`deliverables-breakdown`](deliverables-breakdown.md), Step 3) et les livrables suivent.
- **Sous `express` et `poc`** : pas de gate d'Inception. Les lignes du registre, puis la spécification, sont les premières lignes du gate unique de [`consolidation-handoff`](../construction/consolidation-handoff.md).
- **Ordre invariant** : OpenSpec, puis ADR. La spécification ne remplace jamais l'ADR.

## Sensors

Outputs: change OpenSpec validé ; verdict de `openspec-valide` joint à la présentation du gate.
Imports: `openspec-valide`.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : tracer sur l'issue les candidats-règles (motifs de regroupement des tâches, corrections récurrentes de spécification) ; les remonter au **gate humain granulaire** d'Inception ; persistance des apprentissages **confirmés** dans `core/rules/` via le cycle capture → confirmation humaine → contrôle de conflit.
