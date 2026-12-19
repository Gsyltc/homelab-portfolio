---
slug: scope-definition
phase: ideation
execution: ALWAYS
condition: "Always executes — scope auto-détecté puis confirmé"
lead_agent: Architecture Solution & Intégration
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [scope_propose, axes_proposes, verdict_impact_structurant]
consumes: [{artifact: intention_capturee, required: true}, {artifact: faisabilite_contraintes_evaluees, required: false}, {artifact: capacites_touchees, required: false}]
requires_stage: [intent-capture, feasibility-constraints, openspec-context]
sensors: []
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
inputs: "Intention capturée + contraintes + capacités OpenSpec touchées"
outputs: "Scope auto-détecté proposé + axes (Depth / vérification) par défaut + verdict d'impact structurant (ADR nécessaire : Oui / Non)"
---

# Définition de périmètre (scope)

## Objectif

Auto-détecter le scope et proposer ses axes par défaut, sans démarrage silencieux.

## Steps

### Step 1 — Auto-détecter le scope

Détecter le scope depuis l'intention (mots-clés FR / EN, règle de désambiguïsation) — voir [`../../protocols/scopes-and-axes.md`](../../protocols/scopes-and-axes.md). Jamais de démarrage silencieux sur un scope déduit.

### Step 2 — Proposer scope + axes

Proposer le scope et ses **axes par défaut** (Depth / niveau de vérification) à la confirmation humaine (au stage `intent-scope-approval`).

### Step 3 — Statuer sur l'impact structurant (ADR nécessaire : Oui / Non)

La demande modifie-t-elle une décision d'architecture (choix technologique, frontière de système, modèle de données, intégration, sécurité, infrastructure, pattern transverse) ou en introduit-elle une nouvelle ? Une capacité nouvelle ou modifiée (`capacites_touchees`) éclaire la réponse.

- Le verdict est un **booléen, Oui ou Non**, sans détail ni justification : le détail relève du cadrage ([`intake-framing`](../inception/intake-framing.md), Step 4).
- **Doute ⇒ Oui** (plancher, jamais plafond).
- Le tracer sur l'issue ; il est présenté au gate léger.

## Sensors

Outputs: scope + axes proposés ; verdict d'impact structurant (Oui / Non). Le garde-fou sécurité s'applique : auto-détection = plancher, jamais plafond.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : tracer sur l'issue les candidats-règles (motifs d'auto-détection, corrections de scope) ; les remonter au **gate humain** léger d'Ideation ; persistance des apprentissages **confirmés** dans `core/rules/` (couche `scope` incluse) via le cycle capture → confirmation humaine → contrôle de conflit.
