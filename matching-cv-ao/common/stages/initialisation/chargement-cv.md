---
slug: chargement-cv
phase: initialisation
execution: ALWAYS
condition: "Always executes"
lead_agent: Coordinateur Matching
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
review_artifact: ""
human_gate: none
produces: [cv-available]
consumes: [{artifact: ao-pdf-received, required: true}]
requires_stage: [reception-ao]
sensors: []
scopes: [standard, complex, express, format-cv]
inputs: "Confirmation de réception AO"
outputs: "Inventaire des CV disponibles (pièces jointes + analyses existantes)"
---

# Chargement des CV

## Objectif
Recenser les CV **sources à traiter** (pièces jointes de l'issue) et les **analyses déjà produites** par collaborateur. Les originaux ne sont pas conservés.

## Steps
### Step 0 — Résoudre `${ROOT_DIRECTORY}` · Coordinateur Matching
Appliquer la procédure d'enracinement de [conductor.md](../../conductor.md) (§ Enracinement `${ROOT_DIRECTORY}`). Racine invalide ⇒ halt-and-ask. Journaliser le chemin absolu retenu.

### Step 1 — Recenser sources et analyses · Coordinateur Matching
- **Sources** : lister les pièces jointes CV (PDF, DOCX) de l'issue.
- **Analyses** : scanner `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/` — couple courant `<YYYY-mm-dd>-<nom>.{yaml,md}` à la racine, versions antérieures dans `archives/`. Seul le YAML courant sert au matching.

### Step 2 — Déterminer l'état par collaborateur · Coordinateur Matching
Selon la règle de sélection de la source CV (`gestionnaire-cv`, compétence `cv-analyse`) :
- **à extraire** : une pièce jointe existe → elle prime ; récupérée, analysée, puis sa copie de travail supprimée.
- **dernière version extraite** : aucune pièce jointe mais un YAML existe → réutiliser la dernière version. **Contrôler sa fraîcheur** : âge > `SEUIL_PEREMPTION_ANALYSE` (12 mois par défaut) ⇒ `a_verifier` (axe `fraicheur_cv`) + mention humaine, jamais de scoring silencieux.
- **manquant** : ni pièce jointe ni analyse → signaler (pas de matching possible).

### Step 3 — Tracer l'inventaire · Coordinateur Matching
Joindre l'artefact `cv-available` : nombre de collaborateurs, état de chacun, pièces jointes à extraire (trace avant suppression), collaborateurs manquants. Commentaire minimal le référençant.

## Sensors
Outputs: `cv-available` → Phase Initialisation (gate: none).
Imports: none.

## Learn
Journaliser l'inventaire ; signaler les CV manquants.
