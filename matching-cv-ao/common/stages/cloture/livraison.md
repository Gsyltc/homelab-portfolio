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
consumes: [{artifact: resultats-valides, required: true}, {artifact: cv-eligibilite, required: true}]
requires_stage: [presentation-resultats]
sensors: []
scopes: [standard, complex, express]
inputs: "Profils validés"
outputs: "Livrable final YAML + présentation finale Markdown détaillée"
---

# Livraison

## Objectif

Produire et livrer le résumé final du matching. Le livrable structuré est un **YAML joint** (source/audit) ; la **présentation finale à l'humain reste très détaillée** en Markdown — jamais du JSON brut ni un simple pointeur.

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

Présenter à l'humain une **restitution Markdown détaillée** reprenant l'intégralité du livrable : résumé des profils recherchés, profil par profil (nom, score, détail par critère, recommandation, justification), non-retenus et raisons, exclus études, grille et recommandations. Le YAML reste la source ; la présentation en reprend le contenu en clair. Terminer par la **demande de validation explicite** (mention humaine + « valider la livraison »). Sur approbation, marquer la livraison terminée.

### Step 3 — Notifier (optionnel) · Coordinateur Matching

Si demandé, envoyer une notification à l'humain (compétence `ntfy-notifications`).

## Sensors

Outputs: `livraison-finale` → Phase Clôture (gate: explicit).
Imports: none.

## Learn

Documenter la livraison finale et les validations.
