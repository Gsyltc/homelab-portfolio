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
sensors: [domain-existence]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
inputs: "Domaine détecté (fait consigné en Initialisation), libellé de la demande, verrou de stack"
outputs: "Domaine décidé (stack, n8n, home-assistant) ; pour une demande ambiguë, aiguillage par recherche d'une automatisation Home Assistant ou ligne de domaine à arbitrer au gate léger"
---

# Triage de domaine

## Objectif

Décider le domaine de la demande (`stack`, `n8n` ou `home-assistant`) avant tout autre stage d'Idéation. Une demande n8n suit ensuite les mêmes stages qu'une stack. Aucune question hors gate : un cas non tranché devient une ligne du gate léger.

## Garde-fous

Invariants, sous tous les domaines :

- Le Tech Lead n'exécute aucune tâche n8n, n'appelle pas le MCP n8n et ne lit ni n'analyse aucun contenu n8n. Aucune recherche d'existence d'un workflow à ce stage.
- L'Expert n8n recherche et documente le flux dès [`n8n-documentation`](n8n-documentation.md), en lecture seule.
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
| `home-assistant` | `routage_domaine_decide` = `home-assistant` : [`home-assistant-branch`](../production/home-assistant-branch.md) |
| `ambigu` | Step 3 |

Le mot « automatisation » (ou tout nommage visant aussi bien un flux n8n qu'une automatisation Home Assistant) est ambigu. Une demande de stack (Docker/Swarm, Proxmox), même avec ce mot, suit son routage habituel.

### Step 3 — Rechercher une automatisation Home Assistant (demande ambiguë, AUCUNE analyse)

Rechercher **uniquement l'existence** d'une **automatisation** (parmi les automatisations seulement) portant ce nom, via le MCP Home Assistant : sans lire sa logique interne, sans diagnostiquer, sans modifier. Aucune recherche côté n8n.

Un MCP en échec ne conclut jamais à l'inexistence : ne pas renseigner `HA_MATCH`.

Lancer le sensor [`domain-existence`](../../../sensors/sensors/domain-existence.md) avec `HA_MATCH` (`oui` ou `non`). Retenir `cas_triage`. Verdict `⛔` : consigner le motif, ne rien décider et inscrire la ligne de domaine (cas non tranché).

### Step 4 — Aiguiller

| `cas_triage` | Action |
| --- | --- |
| `home-assistant` | `routage_domaine_decide` = `home-assistant`. |
| `hors-home-assistant`, l'issue demande de **créer** un flux ou une automatisation | Domaine du **type demandé** (`n8n` pour un flux, `home-assistant` pour une automatisation). Type non déterminable : cas non tranché. |
| `hors-home-assistant`, autre demande (vérifier, contrôler, modifier, analyser) | `routage_domaine_decide` = `n8n` : le flux est recherché par [`n8n-documentation`](n8n-documentation.md) ; un flux introuvable devient une ligne de flux au gate léger. |

Domaine `home-assistant` (Step 2 ou Step 4) : poser l'étiquette de domaine Home Assistant ([`plateforme`](../../protocols/plateforme.md) § Étiquettes), puis délégation à l'Expert Home Assistant, mission claire, mécanisme dans [`plateforme`](../../protocols/plateforme.md), rôle résolu via [`homelab/agents/`](../../../agents/README.md).

**Cas non tranché** : ne rien décider, ne rien demander à l'humain ici. Produire `domaine_a_arbitrer` (cas, correspondance Home Assistant trouvée ou absence). La ligne est portée par le gate léger ([`intent-scope-approval`](intent-scope-approval.md)).

Consigner le domaine, la recherche et le cas sur l'issue (piste d'audit).

## Sensors

Outputs: domaine décidé et, pour une demande ambiguë, cas de triage consignés. Aucun gate propre au triage ; la décision humaine des cas non tranchés est une ligne du gate léger, jamais une décision prise à la place de l'humain.
Imports: `domain-existence`.
Upstream targets: `domaine_detecte` (`stack-detection`), `verrou_stack_pose` (`concurrency-lock-read`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : motifs de désambiguïsation n8n vs Home Assistant, nommages récurrents. Les garde-fous n8n sont des **invariants** : aucune règle apprise ne peut les lever.
