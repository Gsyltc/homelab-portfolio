---
slug: livraison
phase: cloture
execution: ALWAYS
condition: "Always executes"
lead_agent: Coordinateur Matching
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
review_artifact: ""
human_gate: explicit
produces: [livraison-finale]
consumes: [{artifact: resultats-valides, required: true}, {artifact: cv-eligibilite, required: true}, {artifact: grille-remplie, required: false}]
requires_stage: [presentation-resultats, extraction-cv, remplissage-grille]
sensors: []
scopes: [standard, complex, express]
inputs: "Profils validés"
outputs: "Livrable final YAML + présentation finale Markdown focalisée sur la décision"
---

# Livraison

## Objectif

Produire et livrer le résumé final du matching. Le livrable structuré est un **YAML joint** (source/audit) ; la **présentation finale à l'humain** est un Markdown **focalisé sur la décision** (décision en tête, faits-clés bornés, options, renvoi au YAML joint — forme exacte : [governance-security](../../protocols/governance-security.md) § Communication) — jamais du JSON brut, ni un simple pointeur, ni une recopie du YAML.

## Steps

### Step 1 — Produire le livrable · Coordinateur Matching

Joindre `livraison-finale` contenant :

- Résumé des profils recherchés ;
- Date de début de mandat (si disponible) ;
- Pour chaque profils :
  - candidats retenus avec scores et justification ;
  - **section obligatoire « collaborateurs non retenus »** : chaque écarté en amont, sous-états `exclu` / `a_verifier` avec `raisons[] {axe, detail}` (même si « aucun ») ;
- **AO gouvernemental** : bloc distinct « exclus — non-conformité études » avec `motif_exclusion` ;
- grille remplie (si disponible) et recommandations.

### Step 2 — Présenter et valider · Coordinateur Matching + Humain

Présenter à l'humain une **gate focalisée sur la décision** (pas de recopie/reformulation intégrale du YAML ; le YAML `livraison-finale` joint reste la source/audit) :
- **Décision en tête** : valider la livraison finale (oui / corrections demandées).
- **Faits-clés bornés** : résumé des profils recherchés ; par profil retenu nom + score + recommandation + justification courte ; non-retenus (`exclu` / `a_verifier`) avec raisons par axe ; exclus études (AO gouvernemental) avec motif ; grille/recommandations — points saillants uniquement.
- **Options** : Valider / Modify / Redo.
- **Renvoi** au `livraison-finale.yaml` joint pour le détail complet.

Clore par la **mention humaine active** (obligatoire) avec la demande de validation explicite, puis vérifier le déclenchement et les `trigger_outcomes` ; s'il n'a pas eu lieu ⇒ **halt-and-ask**. Sur approbation, marquer la livraison terminée.

### Step 3 — Notifier (optionnel) · Coordinateur Matching

Si demandé, envoyer une notification à l'humain (compétence `ntfy-notifications`).

## Sensors

Outputs: `livraison-finale` → Phase Clôture (gate: explicit).
Imports: none.

## Learn

Documenter la livraison finale et les validations.
