---
slug: remplissage-grille
phase: validation
execution: CONDITIONAL
condition: "Grille d'évaluation fournie par l'humain"
lead_agent: Coordinateur Matching
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
review_artifact: ""
human_gate: granular
produces: [grille-remplie]
consumes: [{artifact: resultats-valides, required: true}]
requires_stage: [presentation-resultats]
sensors: []
scopes: [standard, complex, express]
inputs: "Profils validés + grille d'évaluation"
outputs: "Grille remplie avec les profils"
---

# Remplissage de la grille d'évaluation

## Objectif

Remplir la grille fournie par l'humain avec les profils validés.

## Steps

### Step 1 — Vérifier la grille · Coordinateur Matching

Grille fournie ⇒ continuer. Grille absente ⇒ **halt-and-ask** (mention humaine valide). **Ne jamais inventer de grille.**

### Step 2 — Remplir la grille · Coordinateur Matching

Pour chaque critère, renseigner le(s) profil(s) correspondant(s) avec les données de `resultats-valides`. Joindre l'artefact `grille-remplie`.

### Step 3 — Valider la grille · Coordinateur Matching + Humain

Présenter la grille **en clair et en détail** (chaque critère + le(s) profil(s) qui y répond(ent), avec les données), puis demander la validation de la grille remplie (mention humaine) : `Accepter` / `Corriger : <alternative>` / `Rejeter`. L'artefact reste la source ; la présentation en reprend le contenu.

## Sensors

Outputs: `grille-remplie` → Phase Validation (gate: granular).
Imports: none.

## Learn

Documenter les choix de remplissage et les validations et corrections humaines.
