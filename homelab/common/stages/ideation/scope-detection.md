---
slug: scope-detection
phase: ideation
execution: ALWAYS
condition: "Always executes — auto-détection puis confirmation explicite du scope"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [scope_propose, axes_proposes, scope_a_arbitrer]
consumes: [{artifact: intention_capturee, required: true}, {artifact: domaine_detecte, required: true}, {artifact: detection_stack_existante_vs_nouvelle, required: false}, {artifact: type_service_detecte, required: false}, {artifact: routage_domaine_decide, required: false}, {artifact: domaine_a_arbitrer, required: false}]
requires_stage: [intent-capture, stack-detection, domain-triage]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
inputs: "Intention capturée, domaine et stack détectés, routage de domaine"
outputs: "Scope auto-détecté + axes Depth / vérification proposés ; ligne de scope à arbitrer si la détection est en doute"
---

# Auto-détection du scope et des axes

## Objectif

Router la demande vers un scope nommé et proposer ses axes d'exécution.

## Steps

### Step 1 — Domaine routé et cas ambigu

Lire `routage_domaine_decide` ([`domain-triage`](domain-triage.md)), sans le redécider, avant toute détection par mots-clés :

- **n8n** : détection du scope n8n au Step 2, sans mots-clés de stack.
- **Home Assistant** : détection du scope Home Assistant au Step 2, sans mots-clés de stack.
- **Domaine à arbitrer** (`domaine_a_arbitrer`, demande ambiguë hors stack) : ne pas trancher par mots-clés, ne pas forcer un scope stack. Ne produire ni scope ni axes à ce stade : la ligne de domaine est portée par le gate léger ([`intent-scope-approval`](intent-scope-approval.md) Step 2). Après la réponse de l'humain (`n8n` ou `home-assistant`), reprendre au Step 2 sous le domaine tranché, avant la documentation du flux ou de l'élément.

Sinon : poursuivre au Step 2.

### Step 2 — Auto-détecter le scope

**Domaine `n8n`** : le scope n8n est détecté par le mot `flux` ou `workflow` associé à un verbe (champ `keywords:` de [`n8n-ecriture`](../../../scopes/n8n-ecriture.md) et [`n8n-lecture`](../../../scopes/n8n-lecture.md)). Les scopes de stack ne sont pas candidats.

| Verbe | Scope |
| --- | --- |
| Ajout, création, modification, suppression, publication | `n8n-ecriture` |
| Analyse, diagnostic, optimisation sans changement demandé | `n8n-lecture` |

Doute (mot `flux` / `workflow` absent, verbes contradictoires ou absents) : proposer `n8n-lecture`, jamais `n8n-ecriture`, et produire `scope_a_arbitrer`.

**Domaine `home-assistant`** : le scope Home Assistant est détecté par un objet (`automatisation`, `scène`, `script`, `entité`, `appareil`) associé à un verbe (champ `keywords:` de [`home-assistant-ecriture`](../../../scopes/home-assistant-ecriture.md) et [`home-assistant-lecture`](../../../scopes/home-assistant-lecture.md)). Les scopes de stack ne sont pas candidats.

| Verbe | Scope |
| --- | --- |
| Ajout, création, modification, suppression, activation, désactivation, commande d'un appareil | `home-assistant-ecriture` |
| Analyse, diagnostic, état, historique, optimisation sans changement demandé | `home-assistant-lecture` |

Doute (objet absent, verbes contradictoires ou absents) : proposer `home-assistant-lecture`, jamais `home-assistant-ecriture`, et produire `scope_a_arbitrer`.

**Autres domaines** : auto-détecter le scope par mots-clés (FR / EN, champ `keywords:` des fichiers [`homelab/scopes/`](../../../scopes/README.md)), en s'appuyant sur `detection_stack_existante_vs_nouvelle` et `type_service_detecte`. En cas de correspondances multiples, **le niveau le plus élevé l'emporte** (voir [`../../protocols/scopes-and-axes.md`](../../protocols/scopes-and-axes.md)). **Le doute ne bascule jamais vers `config-change`.**

Produire `scope_a_arbitrer` (stack : aucune correspondance, détection en échec ou correspondances multiples ; n8n et Home Assistant : doute ci-dessus) : la ligne de scope est alors une décision du gate léger ([`intent-scope-approval`](intent-scope-approval.md) Step 1). Détection nette : ne pas le produire.

### Step 3 — Proposer les axes

Proposer les axes **Depth** et **vérification** par défaut du scope (projection lisible ; le fichier `homelab/scopes/<name>.md` fait foi). Le scope est **confirmé** au gate léger s'il est posté, sinon au premier message du Cadrage ([`intent-scope-approval`](intent-scope-approval.md) Step 4) — jamais de démarrage silencieux. Sous `n8n-lecture` et `home-assistant-lecture`, aucun Cadrage : scope et axes sont consignés sur l'issue, sans effet d'écriture.

## Sensors

Outputs: scope + axes proposés consignés, `scope_a_arbitrer` si doute ; domaine à arbitrer : rien produit avant la réponse de l'humain. Confirmation : gate léger ou premier message du Cadrage.
Imports: none.

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : motifs de routage de scope.
