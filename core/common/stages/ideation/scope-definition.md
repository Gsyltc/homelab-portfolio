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

### Step 3 — Calculer le verdict d'impact structurant (ADR nécessaire : Oui / Non)

Le verdict est **calculé par un script**, jamais jugé par l'agent. Déposer l'intention capturée dans `<projet>/.a-valider/<issue>/intention.md` et, si elles existent, les capacités touchées dans `.a-valider/<issue>/capacites-touchees.md`, puis lancer `python3 "$CORE_HOME/core/scripts/structural_impact.py" evaluer --projet <répertoire du projet> --issue <id de l'issue> --demande .a-valider/<issue>/intention.md [--capacites .a-valider/<issue>/capacites-touchees.md] --laya-dir <scripts/ de la skill laya>` (chemins relatifs au projet). Arrêter ensuite le service : `python3 <scripts/ de la skill laya>/laya_ensure.py stop`.

- Contrat : `core/scripts/structurant/impact-structurant.questions.json`, une question par catégorie de décision (architecture, architecture logicielle, Well-Architected, effort et coûts, risques, cloud, lois et réglementations, besoins d'affaires, architecture d'entreprise). Catégories et règle : source unique, non recopiées ici.
- Sortie : `.a-valider/<issue>/verdict_impact_structurant.json` (`verdict_impact_structurant`) : verdict `Oui` / `Non`, motif, catégories retenues, doutes, `a_confirmer`.
- Plancher porté par le script : un doute, un service indisponible, un échec ou une source absente donnent `Oui` à confirmer, jamais `Non`.
- Le verdict est un **booléen** au gate léger ; son détail relève du cadrage ([`intake-framing`](../inception/intake-framing.md), Step 4).
- Tracer sur l'issue le verdict, le motif et les catégories ; ils sont présentés au gate léger.

## Sensors

Outputs: scope + axes proposés ; verdict d'impact structurant (`verdict_impact_structurant.json`, Oui / Non). Le garde-fou sécurité s'applique : auto-détection = plancher, jamais plafond.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : tracer sur l'issue les candidats-règles (motifs d'auto-détection, corrections de scope) ; les remonter au **gate humain** léger d'Ideation ; persistance des apprentissages **confirmés** dans `core/rules/` (couche `scope` incluse) via le cycle capture → confirmation humaine → contrôle de conflit.
