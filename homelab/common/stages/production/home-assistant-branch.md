---
slug: home-assistant-branch
phase: production
execution: CONDITIONAL
condition: "Demande Home Assistant — branche autonome"
lead_agent: Expert Home Assistant
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: explicit
produces: [modification_home_assistant_proposee_ou_appliquee]
consumes: [{artifact: domaine_detecte, required: true}, {artifact: intention_perimetre_approuves, required: true}, {artifact: routage_domaine_decide, required: false}]
requires_stage: [stack-detection, intent-scope-approval, domain-triage]
sensors: []
scopes: [home-assistant]
inputs: "Demande Home Assistant"
outputs: "Modification Home Assistant proposée puis appliquée après validation humaine explicite"
---

# Branche Home Assistant (Expert Home Assistant)

## Objectif

Traiter toute demande Home Assistant via MCP officiel, sous séquence de validation stricte.

## Steps

### Step 1 — Séquence obligatoire (jamais dans un autre ordre)

**Propositions** (mode modification limité à l'élément visé, ou mode création) → **vérification par le Tech Lead** (mention valide) → **validation humaine explicite** → seulement ensuite **modification réelle** via le MCP officiel.

### Step 2 — Confirmer l'effet réel et rendre compte

Relire l'état des entités pour confirmer l'effet réel, puis appliquer le **geste de fin de mission** [`../../protocols/producer-report.md`](../../protocols/producer-report.md) : souvent aucun fichier (livrable appliqué via MCP) — joindre un fichier **seulement s'il existe** ; corps minimal (mention valide du Tech Lead + une ligne de statut `proposé` / `appliqué` / `bloqué`), zéro prose.

Si une automatisation Home Assistant est modifiée (optimisée) : ajouter l'étiquette Home Assistant **`IA Optimized`** sur l'automatisation concernée (étiquette existante dans HA) et le tracer dans le compte-rendu.

## Sensors

Outputs: proposition / modification appliquée. Gate humain **explicite** avant toute modification réelle (action à impact).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (patterns d'entités / scènes / automatisations récurrents) tracés, remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)).
