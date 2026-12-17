---
slug: export-cv
phase: cloture
execution: CONDITIONAL
condition: "Export de CV (PDF ou DOCX) demandé par l'humain"
lead_agent: Gestionnaire CV
support_agents: []
mode: subagent
summary_confirmation: none
reviewer: null
review_class: none
review_artifact: ""
human_gate: none
produces: []
consumes: []
requires_stage: []
sensors: []
scopes: [export-cv]
inputs: "Demande d'export (format, gabarit éventuel) + dernier YAML d'analyse du collaborateur"
outputs: "CV livrable PDF ou DOCX (réutilisé ou régénéré) + verdict ATS"
---

# Export du CV livrable

## Objectif
Remettre un CV livrable PDF ou DOCX du collaborateur, depuis son dernier YAML d'analyse, sans lire de CV source ni modifier les données. Détail opératoire : compétence `cv-generation`.

## Prérequis
- Dernier YAML à la racine de `${ROOT_DIRECTORY}/collaborateurs/<nom-prenom>/cv/`. Absent ⇒ halt-and-ask : demander une acquisition (`format-cv`), ne rien inventer.
- Le YAML et la fiche d'analyse ne sont jamais écrits par ce stage.

## Steps
### Step 1 — Déléguer au Gestionnaire CV · Coordinateur Matching
Appliquer la délégation de [stage-protocol](../../protocols/stage-protocol.md) (temps 2) : YAML de mission + mention active du Gestionnaire CV. Mission :
- format : PDF ou DOCX demandé (Markdown sur demande explicite) ;
- gabarit : celui demandé, sinon `cv-entretien` ; gabarit absent ⇒ halt-and-ask, sans repli ;
- appliquer `cv-generation` : réutilisation, ou régénération puis suppression du livrable remplacé, contrôle ATS, rédaction.

### Step 2 — Produire et contrôler · Gestionnaire CV (dernière action)
Appliquer `cv-generation` :
1. réutiliser le livrable du même format et gabarit s'il a au plus 7 jours et si le YAML n'a pas été modifié depuis ;
2. sinon régénérer avec dates et durées recalculées au jour, vérifier le fichier, puis supprimer l'ancien livrable du même format et gabarit ;
3. lancer `scripts/ats_check.py` sur le fichier remis : bloquant pour `cv-entretien`, avertissement pour les autres gabarits.

Puis appliquer le retour de [stage-protocol](../../protocols/stage-protocol.md) (temps 3) : YAML `retour` (réutilisé ou régénéré, format, gabarit, fichier supprimé, verdict ATS) + commentaire minimal clos par la **mention active du Coordinateur Matching**.

### Step 3 — Remettre le livrable · Coordinateur Matching
Joindre le livrable à l'issue et notifier l'humain par une **mention active**, sans demande de décision (aucune gate). Le YAML de retour reste la source ; ne pas le recopier.

## Sensors
Outputs: livrable remis, `human_gate: none`.
Imports: none.

## Learn
Documenter les non-conformités ATS signalées et les arbitrages de gabarit.
