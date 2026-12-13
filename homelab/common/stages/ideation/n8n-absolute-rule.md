---
slug: n8n-absolute-rule
phase: ideation
execution: ALWAYS
condition: "Always executes en premier en Idéation — délègue immédiatement si un déclencheur n8n EXPLICITE est présent"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [routage_n8n_decide]
consumes: [{artifact: domaine_detecte, required: true}, {artifact: verrou_stack_pose, required: false}]
requires_stage: [stack-detection, concurrency-lock-read]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n, home-assistant]
inputs: "Domaine détecté (fait consigné en Initialisation), demande, titre d'issue, références de flux"
outputs: "Décision de routage : délégation immédiate à l'Expert n8n (n8n explicite), passage au triage de domaine (domaine ambigu), ou poursuite du flux"
---

# Règle absolue n8n (TOUJOURS EN PREMIER)

## Objectif

Router immédiatement toute demande **explicitement n8n** vers l'Expert n8n, sans aucune exception, avant tout autre stage d'Idéation et avant tout gate. Laisser les demandes **ambiguës hors stack** au triage de domaine.

## Steps

Verrou de stack (`verrou_stack_pose`, absent si le domaine est `n8n` ou `home-assistant`) : « en attente » ⇒ aucune suite du flux stack (triage, stages suivants), reprise à la libération ([`concurrency-lock-read`](../initialisation/concurrency-lock-read.md) Step 3). Il ne retarde jamais la délégation n8n explicite du Step 2.

### Step 1 — Constater le déclencheur n8n explicite

Le déclencheur est **explicite** si l'un des deux est vrai :

- `domaine_detecte` = `n8n` ;
- le mot « n8n », un titre d'issue ou une référence de flux n8n figure dans la demande, que le constat aurait manqué.

Le fait consigné ne suffit jamais à écarter le déclencheur : la lecture de la demande peut seulement l'ajouter ([ADR-0079](../../../../decisions/0079-domaine-detecte-en-initialisation-route-en-ideation.md)).

Le mot « automatisation » (ou tout nommage visant aussi bien un **flux n8n** qu'une **automatisation Home Assistant**) n'est **pas** un déclencheur explicite : il est **ambigu**.

### Step 2 — Déléguer immédiatement et arrêter le flux (n8n explicite)

Déclencheur explicite présent :

1. Déléguer à l'Expert n8n ([`../production/n8n-branch.md`](../production/n8n-branch.md)), avec une mission claire (mécanisme : [`plateforme`](../../protocols/plateforme.md)).
2. Arrêter ce flux : aucun autre stage d'Idéation, aucun gate, aucune lecture ni analyse de contenu n8n.

**Aucune exception, pas même l'analyse.** Invariant non contournable ([`governance-security`](../../protocols/governance-security.md)).

### Step 3 — Aiguiller une demande ambiguë vers le triage de domaine

Si `domaine_detecte` = `ambigu` et qu'aucun déclencheur explicite n'est présent :

- **Ne pas** appliquer la règle absolue n8n.
- Passer au triage de domaine ([`domain-triage.md`](domain-triage.md)).

Une demande de stack (Docker/Swarm, Proxmox), même avec le mot « automatisation », suit son routage habituel.

## Sensors

Outputs: décision de routage consignée. Aucun gate humain (règle déterministe).
Imports: none.
Upstream targets: `domaine_detecte` (`stack-detection`), `verrou_stack_pose` (`concurrency-lock-read`).
Le triage de domaine ne peut jamais lever la règle absolue n8n lorsque n8n est explicite.

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). La règle absolue n8n (déclencheur **explicite**) est un **invariant** : aucune règle apprise ne peut la lever (SEC-1). Candidats de désambiguïsation : [`domain-triage`](domain-triage.md).
