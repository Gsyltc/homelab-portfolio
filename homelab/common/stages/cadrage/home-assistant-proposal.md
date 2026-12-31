---
slug: home-assistant-proposal
phase: cadrage
execution: CONDITIONAL
condition: "Scope `home-assistant-ecriture`"
lead_agent: Expert Home Assistant
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: granular
produces: [cadrage_home_assistant]
consumes: [{artifact: documentation_home_assistant, required: true}, {artifact: scope_propose, required: true}, {artifact: intention_perimetre_approuves, required: false}, {artifact: scope_confirme, required: false}, {artifact: elements_deduits_ideation, required: false}]
requires_stage: [scope-detection, intent-scope-approval, home-assistant-documentation]
sensors: []
scopes: [home-assistant-ecriture]
inputs: "Documentation de l'élément, scope proposé ou confirmé, éléments déduits de l'Idéation"
outputs: "Demande ciblée : élément, éléments à modifier ou corriger, ruptures et enjeux, pour et contre, pistes d'amélioration, décisions validées une à une"
---

# Cadrage Home Assistant

## Objectif

Cibler la demande d'écriture et en montrer les impacts avant toute production : une proposition de cadrage, une décision Accepter / Corriger / Rejeter par élément. **Aucune lecture MCP** : la documentation de l'élément est la seule source.

## Steps

### Step 1 — Entrées

- `documentation_home_assistant` : source unique de l'élément existant. Ne jamais relire l'élément.
- `intention_perimetre_approuves` : intention et périmètre approuvés, base de la demande. Produit seulement si le gate léger a été posté.
- Éléments déduits de l'Idéation (`elements_deduits_ideation`), si le gate léger n'a pas été posté. Scope : `scope_confirme`, sinon `scope_propose`.

### Step 2 — Cibler la demande

Établir : élément concerné (existant ou à créer) et périmètre (ce qui change, ce qui reste).

### Step 3 — Élément existant : éléments, ruptures et enjeux

Face à la documentation :

- **Éléments à modifier ou corriger** : une ligne par élément (déclencheur, condition, action, paramètre, entité, appareil), avec le changement visé.
- **Ruptures et enjeux** :
  - automatisations, scènes et scripts dépendants ;
  - entités partagées ;
  - appareils physiques actionnés (effet que l'annulation ne défait pas toujours) ;
  - déclenchements en cours.

### Step 4 — Création ou modification : pour et contre, pistes

- Pour et contre de l'approche retenue.
- Pistes d'amélioration, chacune proposée, jamais imposée.

### Step 5 — Écrire la proposition de cadrage

Écrire `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<élément>/cadrage-home-assistant.md` : cible, éléments à modifier ou corriger, ruptures et enjeux, pour et contre, pistes. **Aucun secret** : ni jeton, ni URL interne.

### Step 6 — Présenter le message

Le Tech Lead relaie sans analyser le contenu. Un seul message : gate `parametres`, type `granular`, format [`output-format`](../../protocols/output-format.md) §2 et §4. Ordre :

1. Éléments déduits de l'Idéation (première ligne), chacun validé séparément. Gate léger posté : rien à reprendre.
2. Cible (élément et périmètre).
3. Une décision par élément à modifier ou corriger.
4. Une décision par piste d'amélioration.

Chaque décision porte la signature `home-assistant-cible`, `home-assistant-element-<n>` ou `home-assistant-piste-<n>` et `stage: home-assistant-proposal`. Ruptures, enjeux, pour et contre figurent dans le contexte des décisions concernées.

### Step 7 — Lire les réponses

1. Lire la réponse par `gate.py parse`, consigner les `candidats` sur l'issue ([`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles »).
2. `Corriger` : l'Expert Home Assistant révise `cadrage-home-assistant.md`, le Tech Lead re-présente les lignes `a_representer` dans le même gate. `Rejeter` : l'Expert Home Assistant retire l'élément, sans autre proposition.
3. Toutes les lignes tranchées : produire `cadrage_home_assistant` (cible, éléments à modifier ou corriger, suggestions retenues).

Fin de mission : [`producer-report`](../../protocols/producer-report.md).

## Sensors

Outputs: `cadrage-home-assistant.md` dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<élément>/` (artefact `cadrage_home_assistant`). Gate humain **granulaire**. Aucun appel MCP.
Imports: none.
Upstream targets: `documentation_home_assistant` (`home-assistant-documentation`), `scope_propose` (`scope-detection`), `intention_perimetre_approuves`, `scope_confirme` et `elements_deduits_ideation` (`intent-scope-approval`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : pistes d'amélioration récurrentes, ruptures fréquentes par type d'élément. Aucun secret n'est capté.
