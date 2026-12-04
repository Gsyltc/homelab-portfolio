---
slug: reception-ao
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
produces: [ao-pdf-received]
consumes: []
requires_stage: []
sensors: []
scopes: [standard, complex, express]
inputs: "PDF d'AO fourni par l'humain"
outputs: "Confirmation de réception + chemin du PDF"
---

# Réception de l'AO

## Objectif
Vérifier la présence de l'AO et l'enregistrer à l'emplacement de travail.

## Steps
### Step 1 — Vérifier l'AO · Coordinateur Matching
Contrôler que l'AO est disponible (PDF, DOCX ou contenu de l'issue). Absent ⇒ demander à l'humain de le fournir et s'arrêter.

### Step 2 — Créer la structure · Coordinateur Matching
Créer `${ROOT_DIRECTORY}/ao/<client>/<titre-ao>/` et y copier l'AO.

### Step 3 — Tracer la réception · Coordinateur Matching
Joindre l'artefact `ao-pdf-received` (nom du fichier, chemin, date) et poster un commentaire minimal qui le référence. Stage `inline` sans gate : pas de récap Markdown.

## Sensors
Outputs: `ao-pdf-received` → Phase Initialisation (gate: none).
Imports: none.

## Learn
Bootstrap déterministe : journaliser la réception sur l'issue.
