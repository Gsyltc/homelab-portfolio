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
Présenter chaque profil à l'humain pour une **validation granulaire** (`Accepter` / `Corriger : <alternative>` / `Rejeter`). La gate est **focalisée sur la décision, profil par profil** : faits-clés nécessaires pour décider, renvoi au YAML `classement-final` pour le détail complet. **Interdit** de recopier ou reformuler intégralement le YAML. La réduction de prose vaut pour l'A2A, **jamais** pour cette présentation humaine (mais elle reste bornée à la décision).

## Steps
### Step 1 — Présenter le tableau de synthèse · Coordinateur Matching
Ouvrir par la **décision attendue** (« trancher chaque profil »), puis un tableau borné : **top des retenus** (score + recommandation) avec colonne **« Type »** (pigiste / interne / offre conditionnelle, dérivée de `type_collaborateur` — présente même en mono-profil) ; **exclus** (`recommandation = exclu`, motif) ; **`a_verifier`** ; rappel des **non-retenus d'éligibilité** (`exclu` / `a_verifier`, raisons par axe). Renvoi au `classement-final.yaml` pour le détail complet.

### Step 2 — Détailler chaque profil (faits-clés) · Coordinateur Matching
Pour chaque profil, dans l'ordre du classement, présenter les **faits-clés de décision** (sans dump YAML) : nom, type, rémunération, score total, détail par critère (expérience, compétences, études, certifications, langues, disponibilité), recommandation, justification, et — AO gouvernemental — statut de conformité des études. Clore chaque profil par la décision demandée : ✅ `Accepter` / 💬 `Corriger : <alternative>` / ❌ `Rejeter`.

### Step 3 — Détailler par profil recherché (si ≥ 2) · Coordinateur Matching
Si l'AO comporte plusieurs profils recherchés, ajouter pour **chaque** profil un résumé borné : rappel des exigences clés, tableau d'adéquation `Candidat | Adéquation | Couvert | Manquant` (verdict **pour ce profil**), et classement de ce profil. Pas de recopie du YAML.

### Step 4 — Tableau de rappel · Coordinateur Matching
Produire un tableau « Rappel — scores globaux » : `Rang | Candidat | Type | Score /100 | <critères> | PR-001 | PR-002 | …`, une **colonne par profil recherché** portant le verdict du candidat pour ce profil. Le **score global** reste unique (pondération immuable) ; pas de score chiffré par profil. La colonne « Type » est informative, hors score.

### Step 5 — Traiter les réponses · Coordinateur Matching + Humain
Boucle **bornée** ([governance-security](../../protocols/governance-security.md) § Garde-fous, point 5) : `max_iterations = 3` par profil, condition de sortie annoncée en tête de boucle. Réponses : [conductor](../../conductor.md) § Boucle aux gates. Sur `Rejeter` : acter l'exclusion du profil, sans le re-présenter ni proposer d'autre profil. Sur `Corriger : <alternative>` : la retenir. Sur un texte libre : ajuster et re-présenter **cet élément uniquement** (faits-clés + options). Au-delà du cap : **halt-and-ask** (garder / exclure / consigne précise). Ne jamais avancer sur un profil non tranché.

Clore la gate par la **mention humaine active** (obligatoire) puis vérifier le déclenchement et les `trigger_outcomes` ; s'il n'a pas eu lieu ⇒ **halt-and-ask**.

### Step 6 — Consigner les validations · Coordinateur Matching
Joindre l'artefact `resultats-valides` (profils validés / rejetés / modifiés) et le référencer dans la piste d'audit de l'issue.

## Sensors
Outputs: `resultats-valides` → Phase Validation (gate: granular).
Imports: none.

## Learn
Documenter chaque validation ou correction par profil et consigner les candidats-règles.
