---
slug: n8n-produce
phase: production
execution: CONDITIONAL
condition: "Scope `n8n-ecriture` ou `n8n-lecture`"
lead_agent: Expert n8n
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [proposition_n8n]
consumes: [{artifact: documentation_flux_n8n, required: true}, {artifact: cadrage_n8n, required: false, required_on: [n8n-ecriture]}, {artifact: scope_propose, required: false, required_on: [n8n-lecture]}]
requires_stage: [n8n-documentation]
requires_stage_any_of: {n8n-ecriture: [n8n-proposal], n8n-lecture: [scope-detection]}
sensors: []
scopes: [n8n-ecriture, n8n-lecture]
inputs: "Documentation du flux ; sous écriture, cadrage validé ; sous lecture, scope proposé"
outputs: "Écriture : modifications, diagramme et appels prévus avec leur annulation. Lecture : rapport d'analyse"
---

# Production n8n

## Objectif

Produire la proposition n8n, **sans lecture MCP** ni appel en écriture : la documentation du flux est la seule source. Le Tech Lead confirme le résumé du stage, ce qui remplace son feu vert.

## Steps

### Step 1 — Entrées et voie

- `documentation_flux_n8n` : source unique. Ne jamais relire le flux.
- Scope `n8n-ecriture` : ajouter `cadrage_n8n`. Aller au Step 2.
- Scope `n8n-lecture` : aller au Step 3.

### Step 2 — Écriture : proposition en trois parties

Produire `proposition_n8n`, sans secret (un identifiant n'est cité que par son nom) :

1. **Modifications** : une puce par changement apporté au flux, d'après `cadrage_n8n`.
2. **Diagramme** : diagramme Archify de type `workflow` du **nouveau flux**, joint en fichier, conforme à la charte graphique n8n du diagramme (fichier de référence à lier à sa création).
3. **Appels prévus** : liste ordonnée des appels MCP d'écriture. Une ligne par appel : opération, flux cible, contenu du changement, **appel d'annulation**. Un appel sans annulation fiable est signalé.

Aucun appel n'est exécuté ici. La liste est celle que la Validation présente et que le Déploiement exécute.

### Step 3 — Lecture : rapport d'analyse

Produire `proposition_n8n` sous forme de rapport d'analyse d'après `documentation_flux_n8n` seule : fonctionnement, chaîne de données, points de défaillance, optimisations. Signaler tout changement utile. Liste d'appels vide.

### Step 4 — Rendre compte

Joindre la proposition, et sous écriture le diagramme, puis appliquer le geste de fin de mission : [`producer-report`](../../protocols/producer-report.md). Le Tech Lead confirme le résumé.

## Sensors

Outputs: `proposition_n8n` dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<flux>/` ; diagramme joint sous écriture. Gate humain : aucun. Aucun appel MCP.
Imports: none.
Upstream targets: `documentation_flux_n8n` (`n8n-documentation`), `cadrage_n8n` (`n8n-proposal`), `scope_propose` (`scope-detection`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : patterns de flux récurrents, appels d'annulation fiables par opération. Aucun secret n'est capté.
