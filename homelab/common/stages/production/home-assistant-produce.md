---
slug: home-assistant-produce
phase: production
execution: CONDITIONAL
condition: "Scope `home-assistant-ecriture` ou `home-assistant-lecture`"
lead_agent: Expert Home Assistant
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [proposition_home_assistant]
consumes: [{artifact: documentation_home_assistant, required: true}, {artifact: cadrage_home_assistant, required: false, required_on: [home-assistant-ecriture]}, {artifact: scope_propose, required: false, required_on: [home-assistant-lecture]}]
requires_stage: [home-assistant-documentation]
requires_stage_any_of: {home-assistant-ecriture: [home-assistant-proposal], home-assistant-lecture: [scope-detection]}
sensors: []
scopes: [home-assistant-ecriture, home-assistant-lecture]
inputs: "Documentation de l'élément ; sous écriture, cadrage validé ; sous lecture, scope proposé"
outputs: "Écriture : modifications, diagramme et appels prévus avec leur annulation. Lecture : rapport d'analyse"
---

# Production Home Assistant

## Objectif

Produire la proposition Home Assistant, **sans lecture MCP de l'élément** ni appel en écriture : la documentation de l'élément est la seule source. Seule lecture admise : le guide du serveur d'outils, pour le contrôle du YAML. Le Tech Lead confirme le résumé du stage, ce qui remplace sa vérification.

## Steps

### Step 1 — Entrées et voie

- `documentation_home_assistant` : source unique. Ne jamais relire l'élément.
- Scope `home-assistant-ecriture` : ajouter `cadrage_home_assistant`. Aller au Step 2.
- Scope `home-assistant-lecture` : aller au Step 3.

### Step 2 — Écriture : proposition en quatre parties

Produire `proposition_home_assistant`, sans secret (ni jeton, ni URL interne) :

1. **Modifications** : une puce par changement apporté à l'élément, d'après `cadrage_home_assistant`.
2. **Diagramme** : diagramme Archify de type `workflow` du **nouvel élément** (déclencheurs, conditions, actions), joint en fichier, conforme à la charte [`diagramme-charte`](../../protocols/diagramme-charte.md).
3. **Appels prévus** : liste ordonnée des appels MCP d'écriture. Une ligne par appel : opération, élément cible, contenu du changement, **appel d'annulation**. Un appel sans annulation fiable est signalé.
   - Automatisation existante modifiée : la pose de l'étiquette `IA Optimized` y figure, avec son annulation.
   - Activation d'une automatisation créée ou modifiée : appel distinct, retirable de la liste à la Validation.
   - Chaque appel indique s'il exige l'attestation du serveur d'outils ([`plateforme`](../../protocols/plateforme.md) § Serveur d'outils Home Assistant). La valeur de la clé n'est jamais consignée.
4. **Contrôle du YAML** : le YAML proposé est contrôlé contre le guide du serveur avant présentation (lecture sans effet). Écarts classés par gravité, présentés avec la proposition. Le YAML validé n'est jamais modifié sans accord.

Aucun appel n'est exécuté ici. La liste est celle que la Validation présente et que le Déploiement exécute.

### Step 3 — Lecture : rapport d'analyse

Produire `proposition_home_assistant` sous forme de rapport d'analyse d'après `documentation_home_assistant` seule : fonctionnement, chaîne de déclenchement, points de défaillance, optimisations. Signaler tout changement utile. Liste d'appels vide.

### Step 4 — Rendre compte

Joindre la proposition, et sous écriture le diagramme, puis appliquer le geste de fin de mission : [`producer-report`](../../protocols/producer-report.md). Le Tech Lead confirme le résumé.

## Sensors

Outputs: `proposition_home_assistant` dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<élément>/` ; diagramme joint sous écriture. Gate humain : aucun. Aucune lecture de l'élément ni appel en écriture.
Imports: none.
Upstream targets: `documentation_home_assistant` (`home-assistant-documentation`), `cadrage_home_assistant` (`home-assistant-proposal`), `scope_propose` (`scope-detection`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : patterns d'automatisations récurrents, appels d'annulation fiables par opération. Aucun secret n'est capté.
