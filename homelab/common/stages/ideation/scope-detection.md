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
produces: [scope_propose, axes_proposes]
consumes: [{artifact: intention_capturee, required: true}, {artifact: domaine_detecte, required: true}, {artifact: detection_stack_existante_vs_nouvelle, required: false}, {artifact: type_service_detecte, required: false}, {artifact: routage_domaine_decide, required: false}, {artifact: domaine_a_arbitrer, required: false}]
requires_stage: [intent-capture, stack-detection, n8n-absolute-rule, domain-triage]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, home-assistant]
inputs: "Intention capturée, domaine et stack détectés, routage de domaine"
outputs: "Scope auto-détecté + axes Depth / vérification proposés (confirmés au gate léger)"
---

# Auto-détection du scope et des axes

## Objectif

Router la demande vers un scope nommé et proposer ses axes d'exécution.

## Steps

### Step 1 — Court-circuit des branches autonomes et cas ambigu

Avant toute détection par mots-clés, reprendre le routage de domaine ([`n8n-absolute-rule`](n8n-absolute-rule.md), [`domain-triage`](domain-triage.md)) :

- **n8n** : déjà délégué ([`n8n-absolute-rule`](n8n-absolute-rule.md)) ; aucun scope à détecter.
- **Home Assistant** (explicite, ou tranché par le triage) : poser sur l'issue le label `Home Assistant` ; le scope `home-assistant` est le domaine routé, aucune détection par mots-clés ; le flux continue vers [`home-assistant-branch`](../production/home-assistant-branch.md).
- **Domaine à arbitrer** (`domaine_a_arbitrer`, demande ambiguë hors stack) : ne pas trancher par mots-clés, ne pas forcer un scope stack. La ligne de domaine est portée par le gate léger ([`intent-scope-approval`](intent-scope-approval.md)).

Sinon : poursuivre au Step 2.

### Step 2 — Auto-détecter le scope

Auto-détecter le scope par mots-clés (FR / EN, champ `keywords:` des fichiers [`homelab/scopes/`](../../../scopes/README.md)), en s'appuyant sur `detection_stack_existante_vs_nouvelle` et `type_service_detecte`. En cas de correspondances multiples, **le niveau le plus élevé l'emporte** (voir [`../../protocols/scopes-and-axes.md`](../../protocols/scopes-and-axes.md)). **Le doute ne bascule jamais vers `config-change`.**

### Step 3 — Proposer les axes

Proposer les axes **Depth** et **vérification** par défaut du scope (projection lisible ; le fichier `homelab/scopes/<name>.md` fait foi). Le scope n'est **confirmé** qu'au gate léger (`intent-scope-approval`) — jamais de démarrage silencieux.

## Sensors

Outputs: scope + axes proposés consignés, label `Home Assistant` posé si le domaine l'est. Confirmation au gate léger.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (motifs de routage de scope) tracés, remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)).
