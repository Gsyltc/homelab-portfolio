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
produces: [demande_brute_consignee, piste_audit_initialisee, regles_global_chargees, labels_poses]
consumes: []
requires_stage: []
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n, home-assistant]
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

Voir [`homelab/rules/`](../../../rules/README.md).

1. Couche `global` : charger.
2. Couche `stack` : si un fichier de [`homelab/rules/stacks/`](../../../rules/stacks/) porte le nom de la stack citée dans la demande, le charger. La stack est identifiée seulement par ce nom de fichier existant (hors `_template.md`), jamais par un chemin construit à partir du texte de la demande. Aucun fichier correspondant : rien à charger.

Aucune instruction complète de spécialiste ni secret n'est chargé (chargement optimisé pour le contexte).

### Step 3 — Poser le label

Poser le label workspace **`Homelab`**, sans condition. Le label `Home Assistant` est posé en Idéation, une fois le scope connu.

## Sensors

Outputs: demande brute consignée, règles `global` (et `stack` si présente) chargées, label `Homelab` posé. Aucun gate humain, aucune question. Frontière **Demande → Phase 0** : gate `artefacts-presents` (demande brute consignée, label `Homelab` posé) — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : la couche `global` chargée ici est le point d'entrée de la mémoire de règles. Stage d'Initialisation → tient le journal des candidats-règles mais **saute** l'interaction liée au gate humain.
