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
consumes: [{artifact: livraison-finale, required: false, required_on: [ao]}, {artifact: cv-profils, required: false, required_on: [cv]}]
requires_stage: []
requires_stage_any_of: {ao: [livraison], cv: [extraction-cv]}
sensors: []
scopes: [standard, complex, express, format-cv]
inputs: "Demande de mise à jour + livraison (standard) ou CV extraits (format-cv)"
outputs: "Données CV mises à jour (nouveau YAML daté + fiche Markdown, anciens archivés)"
---

# Mise à jour des CV

## Objectif
Mettre à jour les **données** d'un CV si l'humain le demande : nouveau YAML daté et fiche d'analyse du jour, versions antérieures archivées. Ce stage ne produit **aucun CV livrable** : l'export PDF ou DOCX relève du stage [`export-cv`](export-cv.md). Détail : compétence `cv-analyse`.

> **Fiche d'analyse ≠ CV livrable.** La fiche Markdown + le YAML sont la mémoire interne ; le livrable est produit par `export-cv` depuis le dernier YAML.

## Prérequis selon le scope
- **Voie `ao`** (`standard`, `complex`, `express`) : dépend de `livraison-finale` ([`livraison`](livraison.md)).
- **Voie `cv`** (`format-cv`) : `livraison` est hors périmètre ; la mise à jour s'appuie sur `cv-profils` (`extraction-cv`).

## Steps
### Step 1 — Déléguer au Gestionnaire CV · Coordinateur Matching
Appliquer la délégation de [stage-protocol](../../protocols/stage-protocol.md) (temps 2) : YAML de mission + mention active du Gestionnaire CV. La mission, dans le YAML :
- mettre à jour les données du CV avec les informations validées lors du matching ou fournies par l'humain ;
- appliquer la compétence `cv-analyse` : nouveau YAML `<YYYY-mm-dd>-<nom>.yaml` et fiche `<YYYY-mm-dd>-<nom>.md` du jour à la racine de `cv/`, versions antérieures dans `archives/`, durées et mois recalculés à la date du jour, `date_derniere_modification` = jour ;
- ne jamais écrire ni supprimer un CV livrable.

### Step 2 — Contrôler et retourner · Gestionnaire CV (dernière action)
Vérifier les fichiers et leur emplacement sous `${ROOT_DIRECTORY}`, puis appliquer le retour de [stage-protocol](../../protocols/stage-protocol.md) (temps 3) : YAML `retour` + commentaire minimal clos par la **mention active du Coordinateur Matching**.

### Step 3 — Valider le résultat · Coordinateur Matching + Humain
Présenter les mises à jour de données pour **validation explicite** avant finalisation, sous forme de gate **focalisée sur la décision** (décision en tête, faits-clés bornés, options `Accepter` / `Corriger : <alternative>` / `Rejeter`, renvoi au YAML joint — forme exacte : [governance-security](../../protocols/governance-security.md) § Communication), close par la **mention humaine active**. Le YAML reste la source ; la présentation résume les changements, sans recopie.

## Sensors
Outputs: `cv-mis-a-jour` → Phase Clôture (gate: explicit).
Imports: none.

## Learn
Documenter les mises à jour effectuées et les validations humaines.
