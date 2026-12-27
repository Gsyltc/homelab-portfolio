---
slug: labels-audit-init
phase: initialisation
execution: ALWAYS
condition: "Always executes — premier stage de la phase"
lead_agent: null
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [demande_brute_consignee, labels_poses]
consumes: []
requires_stage: []
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
inputs: "Demande brute"
outputs: "Demande brute consignée (journal d'audit), règles global et stack chargées, label Homelab posé"
---

# Journal d'audit, règles et label Homelab

## Objectif

Ouvrir le journal d'audit avant toute observation, charger les règles et poser le label `Homelab`.

## Steps

### Step 1 — Ouvrir le journal d'audit

Consigner sur l'issue l'entrée **brute** de la demande, non résumée (`demande_brute_consignee`). C'est la **seule** consignation de l'entrée brute du workflow : les stages suivants s'y réfèrent sans la recopier. Aucune observation ni lecture ne précède cette consignation.

### Step 2 — Charger les règles (chargement paresseux)

Voir [`learning-loop.md`](../../protocols/learning-loop.md).

1. Couche `global` : charger.
2. Couche `stack` : si un fichier de [`homelab/rules/stacks/`](../../../rules/stacks/) porte le nom de la stack citée dans la demande, le charger. La stack est identifiée seulement par ce nom de fichier existant (hors `_template.md`), jamais par un chemin construit à partir du texte de la demande. Aucun fichier correspondant : rien à charger.

Aucune instruction complète de spécialiste ni secret n'est chargé (chargement optimisé pour le contexte).

### Step 3 — Poser le label

Poser l'étiquette **`Homelab`**, sans condition (primitive « Étiquette » : [`plateforme.md`](../../protocols/plateforme.md)). L'étiquette `Home Assistant` est posée en Idéation, une fois le scope connu.

## Sensors

Outputs: demande brute consignée, règles `global` (et `stack` si présente) chargées, label `Homelab` posé. Aucun gate humain, aucune question. Sortie de l'Initialisation : gate `phase0-sortie` (journal, label `Homelab`, constats de domaine et de stack, verrou) — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: none.

## Learn

Journal d'audit, aucune capture.
