---
slug: existing-context-loading
phase: inception
execution: CONDITIONAL
condition: "Brownfield détecté en Initialization ET contexte insuffisant"
lead_agent: Architecture Solution & Intégration
support_agents: [Architecte de solution]
mode: inline
summary_confirmation: optional
reviewer: null
review_class: none
human_gate: none
produces: [synthese_contexte_existant]
consumes: [{artifact: contexte_brownfield_greenfield_consigne, required: true}, {artifact: cadrage_confirme, required: true}]
requires_stage: [project-bootstrap, intake-framing]
sensors: []
scopes: [standard, feature, infra, security-patch, mvp, enterprise]
inputs: "Contexte brownfield détecté"
outputs: "Synthèse de la documentation d'architecture, décisions structurantes et diagrammes existants (ou N/A si greenfield)"
---

# Chargement du contexte existant (conditionnel)

## Objectif

Charger et synthétiser l'existant pertinent en contexte brownfield.

## Steps

### Step 1 — Condition d'exécution

Exécuter **SI** brownfield détecté et contexte insuffisant. **Ignorer (N/A) SI** greenfield ou contexte déjà suffisant.

### Step 2 — Charger et synthétiser

Charger la documentation d'architecture, les décisions structurantes et diagrammes pertinents **en lazy loading** : lire d'abord les métadonnées (front-matter) de chaque document selon le protocole de ciblage de la skill du gabarit (voir conductor, « Chargement optimisé »), puis n'ouvrir que les fichiers et sections retenus ; en produire une synthèse sur l'issue. L'Architecte de solution est une **voix adoptée** en `inline`, pas une revue indépendante.

## Sensors

Outputs: synthèse du contexte existant (ou N/A consigné).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : tracer sur l'issue les candidats-règles (motifs de contexte existant récurrents) ; les remonter au **gate humain granulaire** d'Inception ; persistance des apprentissages **confirmés** dans `core/rules/` via le cycle capture → confirmation humaine → contrôle de conflit.
