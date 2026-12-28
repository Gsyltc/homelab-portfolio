---
slug: croisement-profils
phase: matching
execution: ALWAYS
condition: "Always executes"
lead_agent: Matcher Profils
support_agents: []
mode: subagent
summary_confirmation: optional
reviewer: null
review_class: none
review_artifact: ""
human_gate: none
produces: [matching-resultats]
consumes: [{artifact: ao-profils-recherches, required: true}, {artifact: cv-profils, required: true}, {artifact: cv-eligibilite, required: true}]
requires_stage: [parse-ao, extraction-cv]
sensors: []
scopes: [standard, complex, express]
inputs: "Exigences AO + `cv-eligibilite` (retenus) + profils CV des seuls retenus"
outputs: "Scores et classement des profils (YAML)"
---

# Croisement profils ↔ exigences

## Objectif

Croiser les exigences de l'AO avec les profils et calculer un **score pondéré** par profil. Le Matcher ne score que les **retenus** (`eligibilite.collaborateurs_possibles`) ; les `exclu` et `a_verifier` sont propagés tels quels, avec leurs raisons. Il lit lui-même la **dernière version YAML** de chaque retenu (`analyse_yaml`) — les CV ne lui sont pas transmis.

> **Deux mécanismes distincts** (voir [governance-security](../../protocols/governance-security.md) § Catégories décisionnelles) : non-retenus d'éligibilité amont (Gestionnaire CV) ≠ exclus « conformité études » aval (Matcher). Ne pas les confondre.

## Steps

### Step 1 — Déléguer au Matcher Profils · Coordinateur Matching

Appliquer la délégation de [stage-protocol](../../protocols/stage-protocol.md) (temps 2) : YAML de mission + mention active du `Matcher Profils`. La mission, dans le YAML :

- croiser la dernière version YAML des **seuls retenus** avec les exigences AO ;
- calculer le score pondéré selon la **pondération immuable** (`matching-scoring`, source unique) et classer par score décroissant ;
- critère **Compétences** = compétences + technologies + méthodologies (couverture des exigences à partir des `competences` et des agrégats) ;
- certifications (`souhaitee`) et langues alimentent leurs critères dédiés ;
- **exclure du calcul toute compétence/techno/méthodo non utilisée depuis plus de 10 ans** (`derniere_utilisation`) : une exigence couverte uniquement par un élément périmé est **non couverte** ;
- **AO gouvernemental** (`client_gouvernemental = true`) : double check du niveau d'études + MIFI + compensation (bloc `conformite_etudes`). `conforme = non` ⇒ `recommandation = exclu` + `motif_exclusion` ; `a_verifier` ⇒ signalé sans exclusion ;
- **ne pas scorer** les `exclu`/`a_verifier` du filtre amont.

### Step 2 — Contrôler le livrable · Matcher Profils

Vérifier que `resultats` contient : `collaborateur`, `type_collaborateur` (repris tel quel), `remuneration` (reprise), `score_total`, détail par critère (dont `score_competences` : couvertes/manquantes par type, mois d'XP, `competences_ignorees_peremption`), `conformite_etudes` (si AO gouvernemental), `recommandation`, `justification`. Vérifier que seuls les `possible` sont scorés et que les non-retenus sont propagés avec leurs raisons.

### Step 3 — Retour A2A · Matcher Profils (dernière action)

Appliquer le retour de [stage-protocol](../../protocols/stage-protocol.md) (temps 3) : joindre le YAML `retour` + `matching-resultats.yaml`, commentaire minimal clos par la **mention active du Coordinateur Matching**.

## Sensors

Outputs: `matching-resultats` → [`classement-profils`](classement-profils.md), sans gate humaine (sensor de traçabilité advisory).
Imports: none.

## Learn

Documenter les ajustements de scoring et les validations et corrections humaines.
