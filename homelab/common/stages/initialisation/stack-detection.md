---
slug: stack-detection
phase: initialisation
execution: ALWAYS
condition: "Always executes — constat du domaine ; constat de la stack seulement si le domaine est stack"
lead_agent: null
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [domaine_detecte, detection_stack_existante_vs_nouvelle, type_service_detecte]
consumes: [{artifact: demande_brute_consignee, required: true}]
requires_stage: [labels-audit-init]
sensors: [domain-detection, stack-detection]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
inputs: "Demande brute consignée"
outputs: "Domaine détecté (stack, n8n, home-assistant, ambigu) ; si domaine stack : nature consignée (existante ou nouvelle), type par localisation (docker-swarm, proxmox, compose), emplacements balayés"
---

# Constat du domaine et de la stack

## Objectif

Constater le domaine de la demande et, pour une stack, son existence sur le système de fichiers. Aucun choix, aucune délégation, aucune question : le routage et le scope sont décidés en Idéation.

## Steps

### Step 1 — Constater le domaine

Lancer le sensor [`domain-detection`](../../../sensors/sensors/domain-detection.md) avec `REQUEST_TEXT` = entrée brute consignée par [`labels-audit-init`](labels-audit-init.md). Retenir `domaine_detecte` : `stack`, `n8n`, `home-assistant` ou `ambigu`.

- `n8n` explicite : consigner le fait seulement. Aucune lecture ni analyse de contenu n8n.
- Une demande `n8n` ou `home-assistant` n'engage ni [`official-documentation`](../ideation/official-documentation.md) ni la découverte des cibles (Idéation, après le triage).

### Step 2 — Constater la stack (domaine `stack` seulement)

1. Relever dans la demande le nom du service. Aucun nom cité : consigner « service non nommé » et passer au Step 3.
2. Lancer le sensor [`stack-detection`](../../../sensors/sensors/stack-detection.md) avec `STACK_SERVICE` = ce nom.
3. Retenir :
   - `detection_stack_existante_vs_nouvelle` : existante (au moins un artefact) ou nouvelle (aucun artefact, emplacements balayés en preuve).
   - `type_service_detecte` : type de chaque localisation trouvée.

Les verdicts du sensor sont repris tels quels : jamais « nouvelle » sur un verdict `⛔`, jamais de type supposé d'après les mots de la demande.

### Step 3 — Consigner

Consigner sur l'issue (piste d'audit) : domaine, motif, nature, chemins trouvés, type, emplacements balayés. Ce constat n'est pas un gate ; il oriente l'Idéation sans figer sa décision.

## Sensors

Outputs: constat consigné sur l'issue. Aucun gate humain, aucune question. Un verdict `⛔` du sensor est consigné, jamais interprété.
Imports: `domain-detection` (Step 1), `stack-detection` (Step 2).
Upstream targets: `demande_brute_consignee`.

## Learn

Journal d'audit, aucune capture.
