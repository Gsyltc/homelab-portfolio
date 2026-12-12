---
slug: intent-capture
phase: ideation
execution: ALWAYS
condition: "Always executes (branches n8n / home-assistant court-circuitées vers leur flux dédié)"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: optional
reviewer: null
review_class: none
human_gate: none
produces: [intention_capturee]
consumes: [{artifact: demande_brute_consignee, required: true}, {artifact: detection_stack_existante_vs_nouvelle, required: false}]
requires_stage: [auth-preselection-laya, database-preselection-laya, network-preselection, kuma-level-preselection-laya, main-group-preselection-laya]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Entrée brute consignée par labels-audit-init"
outputs: "Intention reformulée + clarté évaluée"
---

# Capture d'intention

## Objectif

Consigner l'intention déclarée et sa clarté avant toute conception.

## Steps

### Step 1 — Reformuler l'intention

Reformuler l'intention à partir de l'entrée brute déjà consignée ([`labels-audit-init`](../initialisation/labels-audit-init.md)), sans la recopier. Cette reformulation est présentée dans [`intent-scope-approval`](intent-scope-approval.md).

### Step 2 — Évaluer la clarté

Aucune supposition : une intention ambiguë est **clarifiée avec l'humain** avant d'avancer.

### Step 3 — Collecter les valeurs Vault inconnues

Avant le gate léger, établir la liste des valeurs Vault nécessaires à la stack : noms et catégories, et pour chacune la proposition déduite de la documentation officielle ou des conventions du Homelab (avec sa source) ou, à défaut, la mention « à définir » sans valeur inventée.

Cette liste rejoint le message unique du gate léger ([`intent-scope-approval`](intent-scope-approval.md) Step 1), première sollicitation de l'humain.

## Sensors

Outputs: intention capturée consignée. Aucun gate humain à ce stage (le gate léger est porté par `intent-scope-approval`).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : ouvrir le journal des candidats-règles d'Idéation ; remontée en fin de workflow ([`closure`](../validation/closure.md)), jamais dans le run courant.
