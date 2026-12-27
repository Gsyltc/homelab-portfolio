---
slug: domain-triage
phase: ideation
execution: ALWAYS
condition: "Always executes — premier stage d'Idéation, sous tous les scopes"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [routage_domaine_decide, domaine_a_arbitrer]
consumes: [{artifact: domaine_detecte, required: true}, {artifact: verrou_stack_pose, required: false}]
requires_stage: [stack-detection, concurrency-lock-read]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
inputs: "Domaine détecté (fait consigné en Initialisation), libellé de la demande, verrou de stack"
outputs: "Domaine décidé (stack, n8n, home-assistant) ; pour une demande ambiguë, domaine nommé avec l'objet ou ligne de domaine à arbitrer au gate léger"
---

# Triage de domaine

## Objectif

Décider le domaine de la demande (`stack`, `n8n` ou `home-assistant`) avant tout autre stage d'Idéation. Le triage ne délègue rien ; sous n8n ou Home Assistant, l'Expert intervient en lecture seule à son stage de documentation. Aucune question hors gate : un cas non tranché devient une ligne du gate léger.

## Garde-fous

Invariants, sous tous les domaines :

- Le Tech Lead n'exécute aucune tâche n8n ou Home Assistant, n'appelle aucun MCP n8n ou Home Assistant et ne lit ni n'analyse aucun contenu n8n ou Home Assistant. Aucune recherche d'existence d'un flux ou d'une automatisation à ce stage.
- L'Expert n8n ([`n8n-documentation`](n8n-documentation.md)) et l'Expert Home Assistant ([`home-assistant-documentation`](home-assistant-documentation.md)) recherchent et documentent l'élément, en lecture seule, dès l'Idéation.
- Aucune règle apprise ne lève ces garde-fous.

## Steps

### Step 1 — Lire le verrou de stack

`verrou_stack_pose` est absent si le domaine est `n8n` ou `home-assistant`.

- « en attente » : aucune suite du flux stack, reprise à la libération ([`concurrency-lock-read`](../initialisation/concurrency-lock-read.md) Step 3). Ne retarde jamais une demande n8n ou Home Assistant.
- Sinon : Step 2.

### Step 2 — Décider le domaine

Lire le libellé et `domaine_detecte`. Le fait consigné ne suffit jamais à écarter n8n : le mot « n8n », un titre d'issue ou une référence de flux n8n dans la demande, que le constat aurait manqué, vaut domaine `n8n`.

| `domaine_detecte` | Décision |
| --- | --- |
| `stack` | `routage_domaine_decide` = `stack` |
| `n8n` | `routage_domaine_decide` = `n8n` |
| `home-assistant` | `routage_domaine_decide` = `home-assistant` |
| `ambigu` | Step 3 |

Le mot « automatisation » (ou tout nommage visant aussi bien un flux n8n qu'une automatisation Home Assistant) est ambigu. Une demande de stack (Docker/Swarm, Proxmox), même avec ce mot, suit son routage habituel.

### Step 3 — Décider le domaine d'une demande ambiguë (AUCUNE recherche)

Le domaine suit la plateforme nommée avec l'objet, d'après le libellé seul.

| Libellé | Décision |
| --- | --- |
| Créer, ajouter, modifier ou analyser une automatisation n8n | `routage_domaine_decide` = `n8n` |
| Créer, ajouter, modifier ou analyser une automatisation Home Assistant | `routage_domaine_decide` = `home-assistant` |
| Aucune plateforme nommée | Cas non tranché |

**Cas non tranché** : ne rien décider, ne rien demander à l'humain ici. Produire `domaine_a_arbitrer` (libellé et plateformes possibles). La ligne de domaine est portée seule par la première présentation du gate léger ([`intent-scope-approval`](intent-scope-approval.md) Step 2) : le scope et la documentation du flux ou de l'élément suivent la réponse.

### Step 4 — Poser l'étiquette et consigner

Domaine `home-assistant` : poser l'étiquette de domaine Home Assistant ([`plateforme`](../../protocols/plateforme.md) § Étiquettes). La demande poursuit l'Idéation : aucune délégation à l'Expert à ce stage, il intervient à son stage de documentation. Domaine tranché par l'humain : étiquette posée dès sa réponse à la ligne de domaine.

Consigner le domaine et, pour un cas non tranché, la ligne de domaine sur l'issue (piste d'audit).

## Sensors

Outputs: domaine décidé consigné. Aucun gate propre au triage ; la décision humaine des cas non tranchés est une ligne du gate léger, jamais une décision prise à la place de l'humain.
Imports: none.
Upstream targets: `domaine_detecte` (`stack-detection`), `verrou_stack_pose` (`concurrency-lock-read`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : motifs de désambiguïsation n8n vs Home Assistant, nommages récurrents. Les garde-fous n8n et Home Assistant sont des **invariants** : aucune règle apprise ne peut les lever.
