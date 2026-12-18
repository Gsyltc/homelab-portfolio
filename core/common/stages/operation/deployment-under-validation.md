---
slug: deployment-under-validation
phase: operation
execution: CONDITIONAL
condition: "Exécuté si le travail comporte un déploiement / une administration ; sinon N/A"
lead_agent: Infrastructure Windows
support_agents: [Architecte AWS, Architecte Azure, Architecture Solution & Intégration, OpenSpec Expert]
mode: subagent
summary_confirmation: required
reviewer: Reviewer de sécurité
review_class: adversarial
review_artifact: plan-deploiement.md
human_gate: explicit
produces: [plan_ou_configuration_valide, rollback_si_action_destructive, archivage_openspec_si_active]
consumes: [{artifact: livrables_valides_mis_a_disposition, required: true}]
requires_stage: [delivery-handoff]
sensors: []
scopes: [standard, feature, infra, security-patch, mvp, express, enterprise]
inputs: "Livrables validés"
outputs: "Plan / configuration validé explicitement par l'humain ; plan de rollback si action destructive ; archivage OpenSpec effectué après déploiement si le projet applique OpenSpec"
---

# Déploiement / administration sous validation humaine

## Objectif

Déployer ou administrer uniquement sous validation humaine explicite, avec rollback si destructif.

## Steps

### Step 1 — Soumettre le plan complet à l'humain pour **validation explicite**

### Step 2 — Contrôle sécurité adversarial

Le coordinateur sollicite le **Reviewer de sécurité** sur le plan de déploiement / administration (surface à impact) ; revue **adversariale, non substituable** (plancher SG-3), intégrée **avant** la validation humaine explicite.

### Step 3 — Plan de rollback (conditionnel)

Pour toute action destructive ou de migration (Infrastructure Windows), publier un **plan de rollback détaillé** et le faire **valider par l'humain avant exécution**.

> **Déploiement sur Azure.** Lorsque le projet est **déployé sur Azure**, c'est l'**Architecte Azure** qui produit les livrables d'infrastructure de déploiement Azure (configuration, IaC Bicep / ARM / Terraform, plan de déploiement et plan de rollback). Même principe que pour AWS (Architecte AWS), transposé à Azure. L'**Infrastructure Windows** n'intervient que sur le périmètre Windows (postes, VM, migration), **pas** sur le cloud Azure.

### Step 4 — Garde-fou

**Aucune action à impact (déploiement, migration, orchestration) sans validation humaine explicite.** Jamais autonome.

### Step 5 — Archivage OpenSpec post-déploiement (conditionnel)

> **Exécuté uniquement si OpenSpec est actif** (verdict de méthodologie tracé à l'Initialization) **et** après que le changement a été **réellement implémenté ET déployé** (déploiement validé par l'humain, Steps 1-4). C'est le découplage approbation ≠ archivage : la validation de la spec (gate d'Inception, [`../inception/openspec-proposal.md`](../inception/openspec-proposal.md)) **n'a rien archivé** ; avec déploiement, l'archivage n'a lieu qu'ici. Sans déploiement, il a lieu à la livraison ([`../construction/delivery-handoff.md`](../construction/delivery-handoff.md), Step 1b).

Une fois le déploiement effectif et validé, le coordinateur sollicite l'**OpenSpec Expert** (délégué en `subagent`). Celui-ci **vérifie les préconditions** (implémentation et déploiement effectifs), puis **archive le changement** : fusion des deltas dans les specs vivantes (`openspec/specs/<capability>/spec.md`) et déplacement du change vers `openspec/changes/archive/AAAA-MM-JJ-<nom>/` (procédure : « Archivage post-déploiement » de la fiche de l'OpenSpec Expert). Il remonte le résultat sur l'issue. Si le projet n'applique pas OpenSpec, ce step est N/A.

## Sensors

Outputs: plan / configuration validé (+ rollback conditionnel ; archivage OpenSpec post-déploiement si le projet applique OpenSpec). Frontière **Operation → Fin** : gate `artefacts-presents` (plan, rollback conditionnel).
Imports: none.
Review artifact: `plan-deploiement.md` porte la section `## Review` ajoutée par le Reviewer de sécurité.

## Learn

Boucle d'apprentissage maison (voir [`core/rules/`](../../../rules/README.md)) : tracer sur l'issue les candidats-règles (motifs de déploiement, patterns de rollback récurrents) ; les remonter au **gate humain explicite** d'Operation ; persistance des apprentissages **confirmés** dans `core/rules/` via le cycle capture → confirmation humaine → contrôle de conflit.
