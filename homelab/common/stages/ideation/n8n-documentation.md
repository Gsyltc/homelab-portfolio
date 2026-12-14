---
slug: n8n-documentation
phase: ideation
execution: CONDITIONAL
condition: "`routage_domaine_decide` = `n8n`, ou domaine tranché `n8n` au gate léger (cas non tranché du triage)"
lead_agent: Expert n8n
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [documentation_flux_n8n, flux_a_arbitrer]
consumes: [{artifact: routage_domaine_decide, required: true}, {artifact: intention_capturee, required: true}, {artifact: scope_propose, required: true}]
requires_stage: [domain-triage, intent-capture, scope-detection]
sensors: []
scopes: [n8n-ecriture, n8n-lecture]
inputs: "Domaine décidé, intention capturée, scope proposé, nom ou référence du flux dans le libellé"
outputs: "Existence du flux et, s'il existe, sa documentation ; ligne de flux à arbitrer si le flux est introuvable, multiple ou incohérent avec le scope"
---

# Documentation du flux n8n

## Objectif

Détecter si le flux visé existe et le documenter, par une **lecture MCP seule**, unique. Le Cadrage et la Production s'appuient sur cette documentation sans relire le flux. Aucune modification, aucun diagnostic hors documentation.

## Steps

### Step 1 — Confirmer le déclenchement

Exécuter ce stage seulement si la condition est vraie. Autre domaine : aucune lecture MCP, passer. La recherche d'existence de [`domain-triage`](domain-triage.md) reste la seule lecture MCP des autres cas.

Domaine tranché `n8n` au gate léger : le stage s'exécute après ce gate, sans ligne de flux.

### Step 2 — Détecter l'existence

Chercher le flux d'après le nom ou la référence du libellé, via le MCP n8n. Retenir : `existant`, `introuvable` ou `plusieurs correspondances`.

### Step 3 — Documenter le flux existant

Documenter, sans aucun secret (un identifiant n'est cité que par son nom) :

- objet du flux ;
- nœuds et paramètres ;
- connexions ;
- déclencheurs ;
- chaîne de données ;
- dépendances (flux, services) ;
- identifiants référencés, par nom ;
- points de défaillance.

### Step 4 — Contrôler la cohérence avec le scope

Produire `flux_a_arbitrer` (cas et correspondances) pour chaque cas ci-dessous : la ligne de flux est alors une décision du gate léger ([`intent-scope-approval`](intent-scope-approval.md)).

- Flux introuvable ou plusieurs correspondances, hors création.
- Création demandée d'un flux existant.
- Modification ou analyse d'un flux introuvable.

Flux introuvable sous une demande de création : cohérent, aucune ligne.

### Step 5 — Produire la documentation

Produire `documentation_flux_n8n` : existence, correspondances, documentation du flux existant, incohérences relevées. Aucun export contenant un secret n'est joint.

## Sensors

Outputs: `documentation_flux_n8n` consigné sur l'issue. Gate humain : aucun, la décision de flux éventuelle est une ligne du gate léger. Lecture seule : aucun appel MCP en écriture.
Imports: none.
Upstream targets: `routage_domaine_decide` (`domain-triage`), `intention_capturee` (`intent-capture`), `scope_propose` (`scope-detection`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : nommages de flux récurrents, points de défaillance fréquents. Aucun secret n'est capté.
