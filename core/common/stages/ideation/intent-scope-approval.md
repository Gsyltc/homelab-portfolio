---
slug: intent-scope-approval
phase: ideation
execution: ALWAYS
condition: "Always executes — gate humain léger"
lead_agent: Architecture Solution & Intégration
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: light
produces: [intention_perimetre_approuves]
consumes: [{artifact: intention_capturee, required: true}, {artifact: scope_propose, required: true}, {artifact: axes_proposes, required: true}, {artifact: verdict_impact_structurant, required: true}, {artifact: capacites_touchees, required: false}, {artifact: verdict_cdae_ai, required: true}]
requires_stage: [project-bootstrap, intent-capture, scope-definition, openspec-context]
sensors: []
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
inputs: "Intention reformulée, scope + axes proposés, capacités OpenSpec touchées, verdict d'impact structurant, verdict CDAE-IA"
outputs: "Intention + périmètre approuvés par l'humain (gate léger)"
---

# Approbation de l'intention et du périmètre (gate humain léger)

## Objectif

Valider *qu'on part dans la bonne direction*, avant d'engager la conception détaillée.

## Steps

### Step 1 — Présenter à l'humain

Présenter, une ligne chacun :

1. l'**intention** reformulée ;
2. le **scope** proposé et ses **axes** (Depth / vérification) ;
3. les **capacités touchées**, `modifiée` ou `nouvelle` (si OpenSpec est actif) ;
4. le **verdict d'impact structurant** : ADR nécessaire, Oui ou Non ;
5. l'**écriture de `CDAE-AI: Oui|Non`** dans la description du projet, ligne distincte, jamais fusionnée avec les autres : verdict, motif et questions en cause (`verdict_cdae_ai`). Présentée seulement si le verdict est évalué et si la description ne porte pas déjà `CDAE-AI:`. Un doute est présenté comme `non` à confirmer. Un verdict non évalué est signalé sans proposition d'écriture. Jamais d'écrasement d'une valeur existante.

### Step 2 — Gate léger (Keep / Modify / Redo)

L'humain approuve ou ajuste, ligne par ligne ; l'écriture de `CDAE-AI` n'est faite qu'après un Keep (ou la valeur modifiée par l'humain). C'est un gate **léger** : il ne valide pas encore les décisions d'architecture (celles-ci sont validées granulairement en Inception). Rien n'engage l'Inception tant que l'intention et le périmètre ne sont pas approuvés.

## Sensors

Outputs: intention + périmètre approuvés. Frontière **Ideation → Inception** : verification gate `artefacts-presents` (intention, scope) + approbation périmètre tracée.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : ce stage **porte le gate humain léger** d'Ideation — c'est le point où le coordinateur remonte les candidats-règles capturés depuis `intent-capture`, formulés en règles courtes (couche + portée proposées). L'humain garde ✅ / rejette ❌ / reformule 💬 chaque candidat séparément ; persistance des apprentissages **confirmés** dans `core/rules/` (jamais dans le run courant — application au prochain workflow).
