---
slug: mise-a-jour-cv
phase: cloture
execution: CONDITIONAL
condition: "Mise à jour de CV demandée par l'humain"
lead_agent: Gestionnaire CV
support_agents: []
mode: subagent
summary_confirmation: optional
reviewer: null
review_class: none
review_artifact: ""
human_gate: explicit
produces: [cv-mis-a-jour]
consumes: [{artifact: livraison-finale, required: false}, {artifact: cv-profils, required: false}]
requires_stage: [livraison]
sensors: []
scopes: [standard, complex, express, format-cv]
inputs: "Demande de mise à jour + livraison (standard) ou CV extraits (format-cv)"
outputs: "CV mis à jour + CV livrable"
---

# Mise à jour des CV

## Objectif
Mettre à jour les CV si l'humain le demande et **produire le CV livrable au format DOCX (par défaut)** depuis un **gabarit fourni** (CV long / court / client), **Markdown sur demande explicite**.

> **Fiche d'analyse ≠ CV livrable.** La fiche Markdown + le YAML restent la mémoire interne ; le CV livrable est un DOCX rempli depuis un gabarit `${ROOT_DIRECTORY}/gabarits/cv/`, jamais inventé. Détail : compétence `cv-generation`.

## Prérequis selon le scope
- **`standard` / `complex` / `express`** : dépend de `livraison-finale`.
- **`format-cv`** : [`livraison`](livraison.md) est hors périmètre ; la mise à jour s'appuie sur `cv-profils`. `requires_stage: [livraison]` ne s'applique pas sous ce scope.

## Steps
### Step 1 — Déléguer au Gestionnaire CV · Coordinateur Matching
Appliquer la délégation de [stage-protocol](../../protocols/stage-protocol.md) (temps 2) : YAML de mission + mention active du Gestionnaire CV. La mission, dans le YAML :
- mettre à jour les CV avec les informations validées lors du matching ;
- produire le **CV livrable DOCX** depuis le gabarit fourni (gabarit absent ⇒ halt-and-ask, pas de repli Markdown automatique) ou **Markdown** sur demande explicite ;
- appliquer la compétence `cv-generation` et l'organisation stricte du répertoire `cv/` : sources supprimées après extraction, fiche Markdown et YAML du jour à la racine, versions antérieures dans `archives/`, CV livrable `<YYYY-mm-dd>-<nom>-<type-gabarit>.docx`, date de dernière modification = jour.

### Step 2 — Contrôler et retourner · Gestionnaire CV (dernière action)
Vérifier les livrables et leur emplacement sous `${ROOT_DIRECTORY}`, puis appliquer le retour de [stage-protocol](../../protocols/stage-protocol.md) (temps 3) : YAML `retour` + commentaire minimal clos par la **mention active du Coordinateur Matching**.

### Step 3 — Valider le résultat · Coordinateur Matching + Humain
Présenter les mises à jour et le CV livrable produit (format, type de gabarit, ou Markdown sur demande) pour **validation explicite** avant finalisation, sous forme de gate **focalisée sur la décision** (décision en tête, faits-clés bornés, options, renvoi au YAML joint — forme exacte : [governance-security](../../protocols/governance-security.md) § Communication), close par la **mention humaine active**. Le YAML reste la source ; la présentation résume les changements, sans recopie.

## Sensors
Outputs: `cv-mis-a-jour` → Phase Clôture (gate: explicit).
Imports: none.

## Learn
Documenter les mises à jour effectuées et les validations humaines.
