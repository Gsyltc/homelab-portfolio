---
slug: walking-skeleton
phase: construction
execution: ALWAYS
condition: "Always executes — premier jalon de bout en bout"
lead_agent: Architecte de solution
support_agents: [Architecte AWS, Architecte Azure, Infrastructure Windows, OpenSpec Expert]
mode: mob
summary_confirmation: required
reviewer: Reviewer de sécurité
review_class: adversarial
review_artifact: walking-skeleton.md
human_gate: none
produces: [walking_skeleton_valide]
consumes: [{artifact: conception_cible_validee, required: true}, {artifact: decision_conception, required: true}]
requires_stage: [design-and-decisions]
sensors: [required-sections-adr, required-sections-architecture, diagram-validity, claim-sources]
scopes: [standard, feature, infra, security-patch, mvp, enterprise]
inputs: "Conception cible et décisions structurantes validées"
outputs: "Première tranche de bout en bout produite, revue et soumise au gate unique de consolidation-handoff"
---

# Walking skeleton

## Objectif

Produire la plus petite tranche de bout en bout, qui prouve que l'ossature tient, avant la production des livrables détaillés.

## Steps

### Step 1 — Produire le walking skeleton (mob)

Plus petit livrable **de bout en bout** prouvant que l'ossature tient (dans notre contexte documentaire : première vue d'architecture + sa décision de conception, ou premier module IaC / spec OpenSpec) ; les `support_agents` travaillent en `mob` contre le brouillon du lead. Il passe **obligatoirement** par le **contrôle sécurité adversarial**. Aucune sollicitation humaine à ce stage : le walking skeleton est validé, choix par choix, au **gate unique** de [`consolidation-handoff`](consolidation-handoff.md). Le halt-and-ask reste actif (voir [`stage-protocol.md`](../../protocols/stage-protocol.md)).

## Sensors

Outputs: walking skeleton produit et revu ; validation humaine au gate unique de `consolidation-handoff`. Aucun gate humain à ce stage.
Imports: `required-sections-adr`, `required-sections-architecture`, `diagram-validity`, `claim-sources`.
Review artifact: `walking-skeleton.md` porte la section `## Review` ajoutée par le Reviewer de sécurité.

## Learn

Boucle d'apprentissage maison (voir [`core/rules/`](../../../rules/README.md)) : tracer sur l'issue les candidats-règles (motifs d'ossature, recommandations de sécurité) ; les remonter au **gate unique** de `consolidation-handoff` ; persistance des apprentissages **confirmés** dans `core/rules/` via le cycle capture → confirmation humaine → contrôle de conflit. Divergence tracée vs le journal `memory.md` d'AI-DLC (voir [ADR-0009](../../../../decisions/0009-alignement-fiches-de-stage-sur-ai-dlc.md)).
