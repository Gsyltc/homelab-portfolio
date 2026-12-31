---
slug: extraction-cv
phase: analyse
execution: ALWAYS
condition: "Always executes"
lead_agent: Gestionnaire CV
support_agents: []
mode: subagent
summary_confirmation: optional
reviewer: null
review_class: none
review_artifact: ""
human_gate: light
produces: [cv-profils, cv-eligibilite, clients-contextes]
consumes: [{artifact: cv-available, required: true}, {artifact: ao-profils-recherches, required: false, required_on: [ao]}]
requires_stage: []
requires_stage_any_of: {ao: [chargement-cv, parse-ao], cv: [chargement-cv]}
sensors: [disponibilite-complete, equivalence-mifi, localisation-complete]
scopes: [standard, complex, express, format-cv]
inputs: "Inventaire des CV disponibles"
outputs: "Profils CV YAML + fiches Markdown du jour + verdict d'éligibilité (sans transmission des CV) + référentiel clients mis à jour"
---

# Extraction des CV

## Objectif
Extraire les CV fournis en **pièces jointes de l'issue**, produire les livrables versionnés dans `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/`, puis **supprimer la copie de travail** (originaux non conservés). La date reportée est **toujours celle du jour**.

> **Extraction conditionnée à la fourniture d'un CV.** Seuls les collaborateurs avec une pièce jointe PDF/DOCX sont ré-extraits. Sans pièce jointe, le matching réutilise la **dernière version extraite** (cache) ; son âge est contrôlé contre `SEUIL_PEREMPTION_ANALYSE` (12 mois par défaut) — au-delà ⇒ `a_verifier` (axe `fraicheur_cv`) + signalement au Coordinateur (gate), jamais de scoring silencieux.

> **Champs OBLIGATOIRES pour chaque profil** : `nom`, `type_collaborateur`, `remuneration`, `disponibilite` (`date_disponibilite` + `taux_utilisation`), `localisation.ville`, `etudes[]`, `certifications[]`, `mifi`. Donnée non déterminable ⇒ `null`/`[]` + signalement au Coordinateur (gate) ; **jamais** omettre ni inventer. Ces champs sont contrôlés au Step 3 et par les sensors.

## Steps
### Step 1 — Déléguer au Gestionnaire CV · Coordinateur Matching
Appliquer la délégation de [stage-protocol](../../protocols/stage-protocol.md) (temps 2) : YAML de mission + mention active du Gestionnaire CV. La mission, dans le YAML :

- **Récupérer et extraire** chaque CV depuis les pièces jointes ; supprimer la copie de travail après vérification.
- **Compétences** : `mois_experience` + `derniere_utilisation` par compétence.
- **Expériences** : `date_debut`/`date_fin` (`AAAA-MM`, `present` si en cours), `duree_mois`, `methodologies`, `technologies`, et **une seule liste** `responsabilites_realisations_livrables` au niveau de l'expérience (jamais par projet) ; `projets[]` = `{nom, date_debut, date_fin}` (dates propres, indépendantes de l'expérience ; `[]` si aucun projet).
- **Agrégats** `technologies` / `methodologies` : `mois_experience` en **union calendaire sans double comptage**, `derniere_utilisation` la plus récente.
- **Contextes clients** : uniquement si le CV contient un contexte client, créer/compléter `${ROOT_DIRECTORY}/clients/<nom-client>.yaml` — **jamais d'écrasement**, mandats fusionnés ; sinon ne rien écrire. Détail : compétence `contexte-client`.
- **`type_collaborateur`** ∈ `alithya | recrutement | offre_conditionnelle | pigiste | non_disponible` (qualifie la disponibilité). Transitions **strictes**, seul l'état courant est porté : `recrutement → offre_conditionnelle | pigiste | alithya`, `offre_conditionnelle → alithya`, tout état `→ non_disponible` ; aucune autre (pas de retour arrière, pas de `pigiste → alithya`). Transition hors graphe ⇒ signaler, ne pas appliquer. `pigiste` ⇒ `taux_utilisation = 0` (100 % disponible).
- **Rémunération** (`remuneration` : `taux_horaire_cad` pour un pigiste, `salaire_annuel_cad` pour alithya/offre conditionnelle), **disponibilité** (`date_disponibilite`, `taux_utilisation`), **localisation** (`ville` requise, `region`/`pays` si dispo).
- **Études** `etudes[]` et **certifications** `certifications[]` **distinctes** (`nom`, `organisme`, `annee_obtention`, `date_expiration`, `reference`).
- **MIFI** (`equivalence_requise` ∈ `non_requise | oui | non | a_verifier`, `niveau_equivalent_qc`, `reference_mifi`, `etude_concernee`). Études étrangères sans MIFI ⇒ `a_verifier` + signalement au Coordinateur (gate).
- **Ne rien inventer** : donnée manquante ⇒ `null` / `[]` + signalement au Coordinateur (gate) (type, ville, MIFI, rémunération, projet non tranchés).
- **Versionner** : archiver les versions antérieures Markdown **et** YAML dans `cv/archives/`, écrire le couple du jour `<YYYY-mm-dd>-<nom>.{md,yaml}` à la racine, renseigner `analyse_yaml` et `source_cv` (`provenance: issue-attachment`, `conserve: false`). Journaliser les pièces jointes traitées **avant** suppression. Schéma complet : compétence `cv-analyse`.

### Step 2 — Filtrer l'éligibilité · Gestionnaire CV
Voie `ao` seulement (scopes `standard`, `complex`, `express`) : sous `format-cv`, aucun AO, pas de filtre. Appliquer le filtre **avant** le scoring, au regard de `ao-profils-recherches` :
- **Axes** : `etudes` (strict, éliminatoire), `mifi` (si nécessaire), `experiences`, `localisation` (strict si `sur_site`/`hybride`), `certifications` (strict si `obligatoire`), `disponibilite` (strict si `non_disponible`), + `coherence` / `fraicheur_cv`.
- **Localisation** : `mode ∈ {sur_site, hybride}` et distance > `rayon_km` (70 par défaut) ⇒ `exclu`. Ville manquante ⇒ `a_verifier` + signalement au Coordinateur (gate). `teletravail`/`non_precise` ⇒ critère non applicable.
- **Études** : niveau requis non atteint après équivalence MIFI tranchée et compensation prévue par l'AO ⇒ `exclu`. MIFI non tranché ⇒ `a_verifier`. Les certifications ne comptent pas pour le niveau d'études.
- **Certifications** : `obligatoire` non détenue ou expirée ⇒ `exclu` (correspondance `nom`/`organisme`, variantes tolérées). Détention non tranchée ⇒ `a_verifier`. `souhaitee`/`nice-to-have` n'exclut jamais.
- **Disponibilité** : `non_disponible` ⇒ `exclu`. Autres types n'excluent pas ; type non tranché ⇒ `a_verifier`.
- **Fraîcheur** : cache réutilisé dont l'âge dépasse le seuil ⇒ `a_verifier` (axe `fraicheur_cv`). Distinct de la péremption des compétences (> 10 ans), appliquée par le Matcher.
- **Trois états** : `possible` (retenu), `a_verifier` (donnée stricte non tranchée uniquement), `exclu` (critère strict tranché et non atteint). **Ne rien inventer** : jamais d'exclusion sur donnée inconnue.
- **Produire** `eligibilite` (`cv-eligibilite`) : `collaborateurs_possibles` (`nom` + `analyse_yaml`), `collaborateurs_a_verifier` et `collaborateurs_exclus` (`nom` + `raisons[] {axe, detail}`). Axes : `etudes | mifi | experiences | localisation | certifications | disponibilite | coherence | fraicheur_cv`.
- **Garde-fou** : ne transmettre au coordinateur que le verdict + la référence `analyse_yaml` des retenus. **Ni sources, ni fiches, ni YAML complet.**

### Step 3 — Contrôler le livrable · Gestionnaire CV
Avant le retour, vérifier :
- **emplacement absolu** sous `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/`, jamais dans le workdir du run — sinon déplacer et signaler ;
- **champs obligatoires** : `nom`, `date_derniere_modification` (= jour), `source_cv`, `analyse_markdown`, `analyse_yaml`, `competences`, `experience` (dont `responsabilites_realisations_livrables` et `projets`), agrégats `technologies`/`methodologies`, `etudes`, `certifications`, `mifi`, `localisation`, `type_collaborateur`, `disponibilite`, `remuneration` ;
- cohérence de `eligibilite` (3 états + raisons par axe).

### Step 4 — Retour A2A · Gestionnaire CV (dernière action)
Appliquer le retour de [stage-protocol](../../protocols/stage-protocol.md) (temps 3) : joindre le YAML `retour` + `cv-eligibilite.yaml`, commentaire minimal clos par la **mention active du Coordinateur Matching**. **Aucune gate humaine** : le spécialiste ne la présente pas.

### Step 5 — Gate humaine légère · Coordinateur Matching (après réception)
Une fois le retour reçu, contrôler le livrable puis présenter à l'humain une **gate focalisée sur la décision** (pas de recopie/reformulation intégrale du YAML ; le YAML joint reste la source/audit) :
- **Décision en tête** : valider l'éligibilité des CV (arbitrer les `a_verifier`, confirmer les exclusions).
- **Faits-clés bornés** : verdict par collaborateur (`possible` / `a_verifier` / `exclu`) avec les **raisons par axe** (localisation > rayon, études non atteintes, certification obligatoire absente, fraîcheur, etc.) ; `a_verifier` en attente mis en évidence (MIFI, ville, certification, fraîcheur — ne rien inventer).
- **Options** : `Accepter` / `Corriger : <alternative>` / `Rejeter`.
- **Renvoi** au `cv-eligibilite.yaml` joint pour le détail complet.

Clore par la **mention humaine active** (obligatoire) puis vérifier le déclenchement et les `trigger_outcomes` ; s'il n'a pas eu lieu ⇒ **halt-and-ask**.

## Sensors
Outputs: `cv-profils`, `cv-eligibilite`, `clients-contextes` → Phase Analyse (gate: light). `cv-eligibilite` alimente le matching (seuls les `possible` sont scorés) ; `clients-contextes` alimente l'expertise de firme.
Imports: `disponibilite-complete` (présence de `disponibilite`, `type_collaborateur`, `pigiste` ⇒ `taux_utilisation = 0`, signalement des `non_disponible`) ; `equivalence-mifi` (présence/cohérence de `mifi`, signalement des `a_verifier`) ; `localisation-complete` (présence de `localisation.ville`, signalement des villes manquantes).

## Learn
Documenter les choix d'extraction et les validations et corrections humaines.
