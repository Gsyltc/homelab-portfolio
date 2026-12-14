---
slug: intent-capture
phase: ideation
execution: ALWAYS
condition: "Always executes (n8n explicite : délégation avant ce stage, voir `n8n-absolute-rule`)"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: optional
reviewer: null
review_class: none
human_gate: none
produces: [intention_capturee, intention_a_arbitrer]
consumes: [{artifact: demande_brute_consignee, required: true}, {artifact: detection_stack_existante_vs_nouvelle, required: false}, {artifact: routage_n8n_decide, required: false}, {artifact: verrou_stack_pose, required: false}]
requires_stage: [labels-audit-init, stack-detection, concurrency-lock-read, n8n-absolute-rule]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant]
inputs: "Entrée brute consignée par labels-audit-init"
outputs: "Intention reformulée ; ligne d'intention à arbitrer au gate léger si elle est ambiguë"
---

# Capture d'intention

## Objectif

Consigner l'intention déclarée et sa clarté avant toute conception. Aucune question hors gate.

## Steps

Verrou de stack « en attente » (`verrou_stack_pose`) : stage non engagé, voir [`n8n-absolute-rule`](n8n-absolute-rule.md).

### Step 1 — Reformuler l'intention

Reformuler l'intention à partir de l'entrée brute déjà consignée ([`labels-audit-init`](../initialisation/labels-audit-init.md)), sans la recopier. Produire `intention_capturee`.

### Step 2 — Évaluer la clarté

Aucune supposition. Une intention ambiguë (plusieurs lectures possibles, objet ou résultat attendu non déterminable) :

1. Ne rien demander ici.
2. Produire `intention_a_arbitrer` : les lectures possibles, une ligne de décision du gate léger ([`intent-scope-approval`](intent-scope-approval.md)).

Intention claire : ne produire que `intention_capturee`.

## Sensors

Outputs: intention capturée consignée, ligne d'arbitrage éventuelle. Aucun gate humain à ce stage (le gate léger est porté par `intent-scope-approval`).
Imports: none.
Upstream targets: `routage_n8n_decide` (`n8n-absolute-rule`), `verrou_stack_pose` (`concurrency-lock-read`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Ouvre le journal des candidats-règles d'Idéation.
