---
slug: n8n-proposal
phase: cadrage
execution: CONDITIONAL
condition: "Scope `n8n-ecriture`"
lead_agent: Expert n8n
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: granular
produces: [cadrage_n8n]
consumes: [{artifact: documentation_flux_n8n, required: true}, {artifact: scope_propose, required: true}, {artifact: intention_perimetre_approuves, required: false}, {artifact: scope_confirme, required: false}, {artifact: elements_deduits_ideation, required: false}]
requires_stage: [scope-detection, intent-scope-approval, n8n-documentation]
sensors: []
scopes: [n8n-ecriture]
inputs: "Documentation du flux, scope proposé ou confirmé, éléments déduits de l'Idéation"
outputs: "Demande ciblée : flux, éléments à modifier ou corriger, ruptures et enjeux, pour et contre, pistes d'amélioration, décisions validées une à une"
---

# Cadrage n8n

## Objectif

Cibler la demande d'écriture et en montrer les impacts avant toute production : une proposition de cadrage, une décision Accepter / Corriger / Rejeter par élément. **Aucune lecture MCP** : la documentation du flux est la seule source.

## Steps

### Step 1 — Entrées

- `documentation_flux_n8n` : source unique du flux existant. Ne jamais relire le flux.
- `intention_perimetre_approuves` : intention et périmètre approuvés, base de la demande. Produit seulement si le gate léger a été posté.
- Éléments déduits de l'Idéation (`elements_deduits_ideation`), si le gate léger n'a pas été posté. Scope : `scope_confirme`, sinon `scope_propose`.

### Step 2 — Cibler la demande

Établir : flux concerné (existant ou à créer) et périmètre (ce qui change, ce qui reste).

### Step 3 — Flux existant : éléments, ruptures et enjeux

Face à la documentation :

- **Éléments à modifier ou corriger** : une ligne par élément (nœud, paramètre, connexion, déclencheur), avec le changement visé.
- **Ruptures et enjeux** : flux dépendants, déclencheurs, identifiants (par nom), exécutions en cours.

### Step 4 — Création ou modification : pour et contre, pistes

- Pour et contre de l'approche retenue.
- Pistes d'amélioration, chacune proposée, jamais imposée.

### Step 5 — Écrire la proposition de cadrage

Écrire `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<flux>/cadrage-n8n.md` : cible, éléments à modifier ou corriger, ruptures et enjeux, pour et contre, pistes. **Aucun secret** : un identifiant n'est cité que par son nom.

### Step 6 — Présenter le message

Le Tech Lead relaie sans analyser le contenu. Un seul message : gate `parametres`, type `granular`, format [`output-format`](../../protocols/output-format.md) §2 et §4. Ordre :

1. Éléments déduits de l'Idéation (première ligne), chacun validé séparément. Gate léger posté : rien à reprendre.
2. Cible (flux et périmètre).
3. Une décision par élément à modifier ou corriger.
4. Une décision par piste d'amélioration.

Chaque décision porte la signature `n8n-cible`, `n8n-element-<n>` ou `n8n-piste-<n>` et `stage: n8n-proposal`. Ruptures, enjeux, pour et contre figurent dans le contexte des décisions concernées.

### Step 7 — Lire les réponses

1. Lire la réponse par `gate.py parse`, consigner les `candidats` sur l'issue ([`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles »).
2. `Corriger` : l'Expert n8n révise `cadrage-n8n.md`, le Tech Lead re-présente les lignes `a_representer` dans le même gate. `Rejeter` : l'Expert n8n retire l'élément, sans autre proposition.
3. Toutes les lignes tranchées : produire `cadrage_n8n` (cible, éléments à modifier ou corriger, suggestions retenues).

Fin de mission : [`producer-report`](../../protocols/producer-report.md).

## Sensors

Outputs: `cadrage-n8n.md` dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<flux>/` (artefact `cadrage_n8n`). Gate humain **granulaire**. Aucun appel MCP.
Imports: none.
Upstream targets: `documentation_flux_n8n` (`n8n-documentation`), `scope_propose` (`scope-detection`), `intention_perimetre_approuves`, `scope_confirme` et `elements_deduits_ideation` (`intent-scope-approval`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : pistes d'amélioration récurrentes, ruptures fréquentes par type de flux. Aucun secret n'est capté.
