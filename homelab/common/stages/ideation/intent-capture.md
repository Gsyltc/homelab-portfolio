---
slug: intent-capture
phase: ideation
execution: ALWAYS
condition: "Always executes"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: optional
reviewer: null
review_class: none
human_gate: none
produces: [intention_capturee, intention_a_arbitrer, type_demande_service]
consumes: [{artifact: demande_brute_consignee, required: true}, {artifact: detection_stack_existante_vs_nouvelle, required: false}, {artifact: routage_domaine_decide, required: false}, {artifact: verrou_stack_pose, required: false}]
requires_stage: [labels-audit-init, stack-detection, concurrency-lock-read, domain-triage]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
inputs: "Entrée brute consignée par labels-audit-init"
outputs: "Intention reformulée ; type de demande de service (ajout, retrait, remplacement, modification ou aucun) ; ligne d'intention à arbitrer au gate léger si elle est ambiguë"
---

# Capture d'intention

## Objectif

Consigner l'intention déclarée et sa clarté avant toute conception. Aucune question hors gate.

## Steps

Verrou de stack « en attente » (`verrou_stack_pose`) : stage non engagé, voir [`domain-triage`](domain-triage.md) Step 1.

### Step 1 — Reformuler l'intention

Reformuler l'intention à partir de l'entrée brute déjà consignée ([`labels-audit-init`](../initialisation/labels-audit-init.md)), sans la recopier. Produire `intention_capturee`. Sous les domaines `n8n` et `home-assistant`, la reformulation s'appuie sur le libellé seul : aucune lecture de contenu n8n ni Home Assistant.

### Step 2 — Évaluer la clarté

Aucune supposition. Une intention ambiguë (plusieurs lectures possibles, objet ou résultat attendu non déterminable) :

1. Ne rien demander ici.
2. Produire `intention_a_arbitrer` : les lectures possibles, une ligne de décision du gate léger ([`intent-scope-approval`](intent-scope-approval.md)).

Intention claire : ne produire que `intention_capturee`.

### Step 3 — Qualifier le type de demande de service

D'après l'intention reformulée et le constat de stack existante ou nouvelle, produire `type_demande_service` :

- `ajout` : un service ou une stack à ajouter au Homelab ;
- `retrait` : un service ou une stack à supprimer, retirer ou décommissionner ;
- `remplacement` : un service en place à remplacer par un autre ;
- `modification` : la configuration d'un service ou d'une stack en place à changer (hors montée de version) ;
- `aucun` : toute autre demande (montée de version, n8n, Home Assistant).

Doute entre deux valeurs : retenir celle qui produit une ADR plutôt que `aucun`, et laisser [`service-adr`](../cadrage/service-adr.md) le confirmer. Aucune question ici.

## Sensors

Outputs: intention capturée consignée, type de demande de service, ligne d'arbitrage éventuelle. Aucun gate humain à ce stage (le gate léger est porté par `intent-scope-approval`).
Imports: none.
Upstream targets: `routage_domaine_decide` (`domain-triage`), `verrou_stack_pose` (`concurrency-lock-read`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Ouvre le journal des candidats-règles d'Idéation.
