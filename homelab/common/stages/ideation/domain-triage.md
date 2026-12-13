---
slug: domain-triage
phase: ideation
execution: CONDITIONAL
condition: "`domaine_detecte` = ambigu (mot « automatisation » ou nommage pouvant viser aussi bien un flux n8n qu'une automatisation Home Assistant, sans mot de stack Docker/Swarm ou Proxmox) ET aucun déclencheur n8n explicite"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [routage_domaine_decide, domaine_a_arbitrer]
consumes: [{artifact: domaine_detecte, required: true}, {artifact: routage_n8n_decide, required: false}]
requires_stage: [stack-detection, n8n-absolute-rule]
sensors: [domain-existence]
scopes: [n8n, home-assistant]
inputs: "Domaine détecté (ambigu), demande"
outputs: "Aiguillage : délégation à l'Expert n8n ou à l'Expert Home Assistant, ou ligne de domaine à arbitrer au gate léger (deux côtés, inexistant sur vérification ou modification, type non déterminable)"
---

# Triage de domaine (n8n vs Home Assistant)

## Objectif

Pour une demande **ambiguë hors stack**, déterminer par **recherche d'existence** via les deux MCP à quel domaine (n8n ou Home Assistant) elle appartient, puis aiguiller, **sans aucune analyse**. Aucune question hors gate : un cas non tranché devient une ligne du gate léger.

## Steps

### Step 1 — Confirmer le déclenchement

Exécuter ce stage seulement si `domaine_detecte` = `ambigu` et qu'aucun déclencheur n8n explicite n'a été constaté par [`n8n-absolute-rule`](n8n-absolute-rule.md). Sinon, passer.

Ne passent **pas** par ce triage :

- « n8n » nommé explicitement : [`n8n-absolute-rule`](n8n-absolute-rule.md).
- « Home Assistant » nommé explicitement : [`home-assistant-branch`](../production/home-assistant-branch.md).
- Demandes de stack (Docker/Swarm, Proxmox) : routage habituel.

### Step 2 — Rechercher l'existence (AUCUNE analyse)

Rechercher **uniquement l'existence** d'une correspondance de nom, sans lire la logique interne, sans diagnostiquer, sans modifier :

- **MCP n8n** : un **workflow** portant ce nom existe-t-il ?
- **MCP Home Assistant** : une **automatisation** (parmi les automatisations seulement) portant ce nom existe-t-elle ?

Le diagnostic, la lecture de logique et la modification restent au spécialiste (Expert n8n / Expert Home Assistant), **jamais** au Tech Lead. Un MCP en échec ne conclut jamais à l'inexistence : ne pas renseigner la variable correspondante.

### Step 3 — Classer le cas

Lancer le sensor [`domain-existence`](../../../sensors/sensors/domain-existence.md) avec `N8N_MATCH` et `HA_MATCH` (`oui` ou `non`). Retenir `cas_triage`. Verdict `⛔` : consigner le motif, ne rien déléguer et inscrire la ligne de domaine du Step 4 (cas non tranché).

### Step 4 — Aiguiller

| `cas_triage` | Action |
| --- | --- |
| `n8n-seul` | Déléguer à l'Expert n8n ([`../production/n8n-branch.md`](../production/n8n-branch.md)) et arrêter le flux stack. Produire `routage_domaine_decide`. |
| `home-assistant-seul` | Déléguer à l'Expert Home Assistant ([`../production/home-assistant-branch.md`](../production/home-assistant-branch.md)). Produire `routage_domaine_decide`. |
| `nulle-part`, l'issue demande de **créer** un flux ou une automatisation | Mode création : déléguer au spécialiste du **type demandé** (Expert n8n pour un flux, Expert Home Assistant pour une automatisation). Type non déterminable : cas non tranché. Produire `routage_domaine_decide`. |
| `deux-cotes` | Cas non tranché. |
| `nulle-part`, l'issue demande de **vérifier, contrôler ou modifier** un élément **existant** | Cas non tranché. |

Délégation : mission claire, mécanisme dans [`plateforme`](../../protocols/plateforme.md), rôle résolu via [`homelab/agents/`](../../../agents/README.md).

**Cas non tranché** : ne rien déléguer, ne rien demander à l'humain ici. Produire `domaine_a_arbitrer` (cas, correspondances trouvées des deux côtés ou absence). La ligne est portée par le gate léger ([`intent-scope-approval`](intent-scope-approval.md)), qui délègue selon la réponse.

Consigner la recherche, le cas et l'aiguillage sur l'issue (piste d'audit).

## Sensors

Outputs: cas de triage et aiguillage consignés sur l'issue. Aucun gate propre au triage ; la décision humaine des cas non tranchés est une ligne du gate léger, jamais une décision prise à la place de l'humain.
Imports: `domain-existence`.
Upstream targets: `domaine_detecte` (`stack-detection`), `routage_n8n_decide` (`n8n-absolute-rule`).

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (motifs de désambiguïsation n8n vs Home Assistant, nommages récurrents) tracés, remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)). Le triage ne fait **aucune analyse** ni modification ; la règle absolue n8n reste un **invariant** non levé par ce stage.
