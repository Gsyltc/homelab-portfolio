---
slug: n8n-branch
phase: production
execution: CONDITIONAL
condition: "Demande n8n — branche autonome (déclenchée par n8n-absolute-rule ou par le triage de domaine)"
lead_agent: Expert n8n
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: explicit
produces: [flux_n8n_propose_ou_applique]
consumes: [{artifact: routage_n8n_decide, required: false}, {artifact: routage_domaine_decide, required: false}]
requires_stage: [n8n-absolute-rule, domain-triage]
sensors: []
scopes: [n8n]
inputs: "Demande n8n"
outputs: "Flux n8n proposé puis appliqué après validation humaine explicite"
---

# Branche n8n (Expert n8n)

## Objectif

Traiter entièrement toute demande n8n via l'Expert n8n, sous double validation.

## Steps

### Step 1 — Traitement exclusif par l'Expert n8n

La demande est **entièrement** traitée par l'Expert n8n (aucune tâche n8n exécutée par le Tech Lead — règle absolue n8n, [`../ideation/n8n-absolute-rule.md`](../ideation/n8n-absolute-rule.md)). L'Expert n8n détermine le mode (flux existant → analyse limitée à ce flux ; sinon → création) via le serveur MCP n8n.

### Step 2 — Proposition → feu vert Tech Lead → validation humaine

Séquence de l'Expert n8n :

1. **Proposer** la conception ou les changements.
2. Les faire **valider par le Tech Lead** (mention valide) : rien n'est appliqué via le MCP avant ce feu vert.
3. Appliquer **après validation humaine explicite**.
4. Vérifier l'état du flux.
5. Appliquer le **geste de fin de mission** [`producer-report.md`](../../protocols/producer-report.md) : joindre l'export de flux **s'il existe sous forme de fichier** (sinon aucun fichier), avec une ligne de statut `proposé` / `appliqué` / `bloqué`.

Publication d'un flux : confirmation humaine explicite obligatoire.

## Sensors

Outputs: proposition / flux appliqué. Gate humain **explicite** avant toute application réelle (action à impact).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (patterns de flux n8n récurrents) tracés, remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)) ; la règle absolue n8n est un **invariant**.
