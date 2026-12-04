---
slug: presentation-resultats
phase: validation
execution: ALWAYS
condition: "Always executes"
lead_agent: Coordinateur Matching
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
review_artifact: ""
human_gate: granular
produces: [resultats-valides]
consumes: [{artifact: classement-final, required: true}]
requires_stage: [classement-profils]
sensors: []
scopes: [standard, complex, express]
inputs: "Classement final"
outputs: "Profils validés par l'humain"
---

# Présentation des résultats

## Objectif
Présenter chaque profil à l'humain pour une **validation granulaire** (Keep / Modify / Redo). La présentation est **détaillée, profil par profil** ; le YAML `classement-final` reste la source/audit. La réduction de prose vaut pour l'A2A, **jamais** pour cette présentation humaine.

## Steps
### Step 1 — Présenter le tableau de synthèse · Coordinateur Matching
Ouvrir par un tableau donnant : le **top des retenus** (score + recommandation) avec une colonne **« Type »** (pigiste / interne / offre conditionnelle, dérivée de `type_collaborateur` — présente même en mono-profil) ; les **exclus** (`recommandation = exclu`, avec motif) ; les **`a_verifier`** ; le rappel des **non-retenus d'éligibilité** (`exclu` / `a_verifier` avec raisons par axe).

### Step 2 — Détailler chaque profil · Coordinateur Matching
Pour chaque profil, dans l'ordre du classement, présenter en clair : nom, type, rémunération, score total, détail par critère (expérience, compétences, études, certifications, langues, disponibilité), recommandation, justification, et — AO gouvernemental — statut de conformité des études. Clore par la décision demandée : ✅ Keep / 💬 Modify / ❌ Redo.

### Step 3 — Détailler par profil recherché (si ≥ 2) · Coordinateur Matching
Si l'AO comporte plusieurs profils recherchés, ajouter pour **chaque** profil : rappel des exigences, tableau d'adéquation `Candidat | Adéquation | Couvert | Manquant` (verdict **pour ce profil**), et classement de ce profil.

### Step 4 — Tableau de rappel · Coordinateur Matching
Produire un tableau « Rappel — scores globaux » : `Rang | Candidat | Type | Score /100 | <critères> | PR-001 | PR-002 | …`, une **colonne par profil recherché** portant le verdict du candidat pour ce profil. Le **score global** reste unique (pondération immuable) ; pas de score chiffré par profil. La colonne « Type » est informative, hors score.

### Step 5 — Traiter Modify / Redo · Coordinateur Matching + Humain
Boucle **bornée** ([governance-security](../../protocols/governance-security.md) § Garde-fous, point 5) : `max_iterations = 3` par profil, condition de sortie annoncée en tête de boucle. Sur Modify : ajuster et re-présenter **cet élément uniquement**. Sur Redo : proposer une alternative et relancer **cet élément uniquement**. Au-delà du cap : **halt-and-ask** (garder / exclure / consigne précise). Ne jamais avancer sur un profil non validé.

### Step 6 — Consigner les validations · Coordinateur Matching
Joindre l'artefact `resultats-valides` (profils validés / rejetés / modifiés) et poster un commentaire minimal le référençant.

## Sensors
Outputs: `resultats-valides` → Phase Validation (gate: granular).
Imports: none.

## Learn
Documenter chaque validation/rejet par profil et consigner les candidats-règles.
