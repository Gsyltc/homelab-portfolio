---
slug: classement-profils
phase: matching
execution: ALWAYS
condition: "Always executes"
lead_agent: Coordinateur Matching
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
review_artifact: ""
human_gate: none
produces: [classement-final]
consumes: [{artifact: matching-resultats, required: true}, {artifact: cv-eligibilite, required: true}]
requires_stage: [croisement-profils, extraction-cv]
sensors: []
scopes: [standard, complex, express]
inputs: "Résultats de matching (scores)"
outputs: "Classement final avec recommandations"
---

# Classement des profils

## Objectif
Produire le classement final et préparer la présentation pour la validation granulaire.

## Steps
### Step 1 — Agréger et trier · Coordinateur Matching
Agréger les résultats, trier par score décroissant, grouper par recommandation (recommandé / possible / déconseillé). Produire **deux sections d'écartement distinctes** ([governance-security](../../protocols/governance-security.md) § Catégories décisionnelles) :
- **« Exclus — non-conformité études »** : `exclu` pour niveau d'études non conforme (AO gouvernemental), avec `motif_exclusion`.
- **« Non retenus — éligibilité »** : `exclu` / `a_verifier` du filtre amont (**jamais scorés**), avec leurs `raisons[] {axe, detail}`.

### Step 2 — Structurer l'artefact · Coordinateur Matching
Pour chaque profil, renseigner dans le YAML `classement-final` : nom, `type_collaborateur` (pour la colonne « Type »), `remuneration`, score total, détail par critère, recommandation, justification, et — pour un AO gouvernemental — `conformite_etudes.conforme` + `motif_exclusion` si `non`. **Pas de Markdown ici** : la restitution humaine focalisée sur la décision se fait à [`presentation-resultats`](../validation/presentation-resultats.md).

### Step 3 — Tracer le classement · Coordinateur Matching
Joindre `classement-final` et poster un commentaire minimal le référençant. Stage `inline`, sans délégation ni gate.

## Sensors
Outputs: `classement-final` → Phase 3 ([`presentation-resultats`](../validation/presentation-resultats.md)), sans gate humaine à cette frontière.
Imports: none.

## Learn
Journaliser le classement sur l'issue.
