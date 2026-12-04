---
slug: parse-ao
phase: analyse
execution: ALWAYS
condition: "Always executes"
lead_agent: Analyste RFP
support_agents: []
mode: subagent
summary_confirmation: optional
reviewer: null
review_class: none
review_artifact: ""
human_gate: light
produces: [ao-exigences, ao-profils-recherches, ao-expertise-firme]
consumes: [{artifact: ao-pdf-received, required: true}, {artifact: clients-contextes, required: false}]
requires_stage: [chargement-cv]
sensors: [expertise-firme]
scopes: [standard, complex, express]
inputs: "PDF d'AO + répertoire de travail + référentiel des contextes clients (`${ROOT_DIRECTORY}/clients/*.yaml`, si disponible)"
outputs: "Résumé AO YAML + exigences + profils recherchés + évaluation d'expertise de firme (non bloquante)"
---

# Analyse de l'AO

## Objectif
Parser l'AO, extraire exigences et profils recherchés, et — si l'AO exige une **expertise de firme** — l'évaluer à partir du référentiel `clients/*.yaml`, de façon **non bloquante**.

> `clients-contextes` est un **état persistant** produit par [`extraction-cv`](extraction-cv.md), qui s'exécute après `parse-ao`. `parse-ao` ne lit donc que l'état laissé par des runs antérieurs. Référentiel vide ou absent = normal et non bloquant ⇒ `non_couvert` / `indeterminable`, jamais une expertise supposée.

## Steps
### Step 1 — Déléguer à l'Analyste RFP · Coordinateur Matching
Appliquer la délégation de [stage-protocol](../../protocols/stage-protocol.md) (temps 2) : YAML de mission + mention active de l'Analyste RFP. La mission, dans le YAML :
- **Parser** l'AO et sauvegarder le résumé dans `${ROOT_DIRECTORY}/ao/<client>/<titre-ao>`.
- **Extraire** exigences fonctionnelles et techniques + `profils_recherches` (dont `etudes_requises`).
- **Détecter le client gouvernemental** (`client_gouvernemental`) et la **politique d'équivalence des diplômes** (`equivalence_diplomes` : mécanisme, compensation en années d'XP, `reference_ao`).
- **Détecter le mode de travail** (`localisation_travail.mode` ∈ `teletravail|sur_site|hybride|non_precise`) et, pour `sur_site`/`hybride`, la ville/adresse du site + `rayon_km` (défaut 70).
- **Détecter les certifications requises** (`certifications_requises[]` : `nom`, `organisme`, `criticite` ∈ `obligatoire|souhaitee|nice-to-have`, `reference_ao`). `obligatoire` = critère éliminatoire en aval.
- **Évaluer l'expertise de firme** (`expertise_firme`) : `exigee`, `criteres_attendus`, `couverture` appuyée sur `clients/*.yaml`, `verdict` ∈ `conforme|minimums_non_atteints|indeterminable`, `gate_humaine` ∈ `aucune|legere`. Non bloquant ; `verdict ≠ conforme` ⇒ `gate_humaine: legere` + `detail_gate`.
- **Ne rien inventer** : donnée absente ⇒ `null` / `non_precise` / `[]` ; caractère exigé ambigu d'une certification ⇒ `souhaitee` + signalement au Coordinateur (gate).
- Schéma détaillé : compétence `rfp-analyse`.

### Step 2 — Contrôler le livrable · Analyste RFP
Avant le retour, vérifier que le YAML contient : `ao` (dont `client_gouvernemental`, `equivalence_diplomes`, `localisation_travail` avec `ville_site` non nul si `sur_site`/`hybride`), `exigences`, `profils_recherches` (dont `etudes_requises` et `certifications_requises`), `expertise_firme` (verdict + gate). Signaler les écarts.

### Step 3 — Retour A2A · Analyste RFP (dernière action)
Appliquer le retour de [stage-protocol](../../protocols/stage-protocol.md) (temps 3) : joindre le YAML `retour` + `resume-ao.yaml`, commentaire minimal clos par la **mention active du Coordinateur Matching**. **Aucune gate humaine** : le spécialiste ne la présente pas.

### Step 4 — Gate humaine légère · Coordinateur Matching (après réception)
Une fois le retour reçu, contrôler le livrable puis présenter à l'humain un **récap Markdown détaillé** (le YAML reste la source/audit) :
- politique d'équivalence (`equivalence_diplomes`) ou son absence ;
- mode de travail + ville/adresse + rayon (70 km par défaut) ;
- certifications requises, en distinguant `obligatoire` (éliminatoire) de `souhaitee`/`nice-to-have` ;
- `expertise_firme` (verdict + couverture).

Si `verdict ≠ conforme`, **signaler + demander une confirmation légère** (poursuivre ou compléter `clients/`), sans arrêt automatique. Demander la validation (Keep / Modify / Redo).

## Sensors
Outputs: `ao-exigences`, `ao-profils-recherches`, `ao-expertise-firme` → Phase Analyse (gate: light). `ao-expertise-firme` déclenche une gate légère si les minimums ne sont pas atteints.
Imports: `expertise-firme` (advisory) — contrôle `expertise_firme` au regard de `clients/*.yaml`, signale sans bloquer un verdict ≠ `conforme`.

## Learn
Documenter les choix d'extraction et les validations/rejets humains.
