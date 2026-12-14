---
slug: home-assistant-documentation
phase: ideation
execution: CONDITIONAL
condition: "`routage_domaine_decide` = `home-assistant`, décidé par le triage ou tranché par l'humain à la ligne de domaine du gate léger"
lead_agent: Expert Home Assistant
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [documentation_home_assistant, element_home_assistant_a_arbitrer]
consumes: [{artifact: routage_domaine_decide, required: true}, {artifact: intention_capturee, required: true}, {artifact: scope_propose, required: true}]
requires_stage: [domain-triage, intent-capture, scope-detection]
sensors: []
scopes: [home-assistant-ecriture, home-assistant-lecture]
inputs: "Domaine décidé, intention capturée, scope proposé, nom ou référence de l'élément dans le libellé"
outputs: "Existence de l'élément et, s'il existe, sa documentation ; ligne d'élément à arbitrer si l'élément est introuvable, multiple ou incohérent avec le scope"
---

# Documentation de l'élément Home Assistant

## Objectif

Détecter si l'élément visé existe et le documenter, par une **lecture MCP seule**, unique. Le Cadrage et la Production s'appuient sur cette documentation sans relire l'élément. Aucune modification, aucun diagnostic hors documentation. C'est la seule lecture MCP de l'élément du workflow.

## Steps

### Step 1 — Confirmer le déclenchement

Exécuter ce stage seulement si la condition est vraie. Autre domaine : aucune lecture MCP Home Assistant, passer.

Domaine tranché `home-assistant` par l'humain : le stage s'exécute après sa réponse et après [`scope-detection`](scope-detection.md) Step 2. La ligne d'élément éventuelle (Step 4) est présentée à la seconde présentation du gate léger ([`intent-scope-approval`](intent-scope-approval.md) Step 2).

### Step 2 — Détecter l'existence

Chercher l'élément (automatisation, scène, script, entité ou appareil) d'après le nom ou la référence du libellé, via le MCP Home Assistant. Retenir : `existant`, `introuvable` ou `plusieurs correspondances`. Un MCP en échec ne conclut jamais à l'inexistence : consigner l'échec et produire `element_home_assistant_a_arbitrer`.

### Step 3 — Documenter l'élément existant

Limiter la lecture à l'élément et à ses dépendances directes. Documenter, sans aucun secret (ni jeton, ni URL interne) :

- objet de l'élément ;
- entités et états ;
- attributs ;
- configuration ;
- déclencheurs, conditions et actions ;
- dépendances (automatisations, scènes, scripts, appareils) ;
- historique récent ;
- points de défaillance.

### Step 4 — Contrôler la cohérence avec le scope

Produire `element_home_assistant_a_arbitrer` (cas et correspondances) pour chaque cas ci-dessous : la ligne d'élément est alors une décision du gate léger ([`intent-scope-approval`](intent-scope-approval.md)).

- Élément introuvable ou plusieurs correspondances, hors création.
- Création demandée d'un élément existant.
- Modification ou analyse d'un élément introuvable.

Élément introuvable sous une demande de création : cohérent, aucune ligne.

### Step 5 — Produire la documentation

Produire `documentation_home_assistant` : existence, correspondances, documentation de l'élément existant, incohérences relevées. Aucun export contenant un secret n'est joint.

## Sensors

Outputs: `documentation_home_assistant` consigné sur l'issue. Gate humain : aucun, la décision d'élément éventuelle est une ligne du gate léger. Lecture seule : aucun appel MCP en écriture.
Imports: none.
Upstream targets: `routage_domaine_decide` (`domain-triage`), `intention_capturee` (`intent-capture`), `scope_propose` (`scope-detection`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : nommages d'éléments récurrents, points de défaillance fréquents. Aucun secret n'est capté.
