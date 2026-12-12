---
slug: concurrency-lock-read
phase: initialisation
execution: CONDITIONAL
condition: "`domaine_detecte` n'est ni n8n ni home-assistant"
lead_agent: null
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: []
consumes: [{artifact: domaine_detecte, required: true}, {artifact: detection_stack_existante_vs_nouvelle, required: false}]
requires_stage: [stack-detection]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update]
inputs: "Domaine détecté, nom de la stack visée"
outputs: "Verrou de stack posé, ou demande mise en file, ou verrou non posé (stack non identifiée)"
---

# Verrou de stack

## Objectif

Fermer l'intervalle où deux traitements entrent en parallèle sur la même stack : lire le verrou, puis le poser avant tout travail d'Idéation. Règle, cycle de vie et cas : [`governance-security.md`](../../protocols/governance-security.md).

## Steps

### Step 1 — Fixer le nom de la stack

Retenir le nom de service passé au sensor [`stack-detection`](../../../sensors/sensors/stack-detection.md), seulement si son verdict est `✅`. Ce nom est validé ; jamais un texte libre de la demande.

Service non nommé ou verdict `⛔` : consigner « verrou non posé : stack non identifiée » et terminer le stage. Le verrou est posé à la délégation.

### Step 2 — Lire le verrou

Chercher, sur les autres issues ouvertes, un verrou portant ce nom de stack.

### Step 3 — Poser ou mettre en file

1. Aucun verrou d'une autre issue : poser le verrou de stack, puis relire.
   - Un autre verrou est apparu entre la lecture et la pose : l'issue créée en premier le garde. L'autre retire le sien et passe au cas 2.
2. Verrou d'une autre issue : consigner « en attente : traitement `<issue>` en cours sur `<stack>` », ne rien engager d'autre, reprendre à la libération. Aucune sollicitation de l'humain.
3. Consigner le résultat (posé, en file ou non posé).

## Sensors

Outputs: état du verrou consigné. Aucun gate humain (bootstrap déterministe).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : tenir le journal des candidats-règles sur l'issue. Stage d'Initialisation → **saute** l'interaction liée au gate humain.
