---
id: openspec-valide
kind: deterministic
command: "python3 core/scripts/sensors/openspec_valide.py"
default_severity: advisory
description: "Vérifie, par parsing statique, qu'un change OpenSpec actif est complet et cohérent : fichiers du change, tâches, structure des deltas, SHALL ou MUST, scénarios, renvoi BA-… et cohérence des requirements avec les specs vivantes."
category: document-shape
fire_on: gate
matches: "openspec/changes/**/*.md"
origine: HOM-509
---

# Sensor `openspec-valide` : change OpenSpec complet et cohérent

Check déterministe au gate de phase. Il remplace l'attestation manuelle de l'OpenSpec Expert : la forme du change est un fait vérifiable, pas une déclaration. Il lit chaque change actif sous `openspec/changes/<change>/` (le dossier `archive/` est ignoré) et les specs vivantes sous `openspec/specs/`. **Advisory.**

L'OpenSpec Expert le lance en fin de proposition (stage `openspec-proposal`) et au contrôle final (`security-consistency-check`). La frontière `inception-construction` et la frontière `construction-operation` de [`gates.md`](../gates.md) le balaient aussi.

## Contrat de vérification (`checks`)

```yaml
checks:
  perimetre: chaque dossier openspec/changes/<change>/ qui contient un fichier .md, hors archive/
  fichiers:
    - proposal.md, design.md et tasks.md présents et non vides
    - au moins un delta specs/<capacité>/spec.md
  taches: tasks.md contient au moins une tâche à cocher (`- [ ] …` ou `- [x] …`)
  delta:
    sections: au moins une section ## ADDED, MODIFIED, REMOVED ou RENAMED Requirements
    requirement: chaque `### Requirement:` ADDED ou MODIFIED porte SHALL ou MUST, au moins un `#### Scenario:` et au moins un renvoi BA-…
    removed: un requirement REMOVED n'exige ni SHALL, ni scénario, ni renvoi
    doublon: un même requirement n'apparaît qu'une fois par opération
  coherence_specs_vivantes:
    modified_removed: le requirement existe dans openspec/specs/<capacité>/spec.md
    added: le requirement n'existe pas encore dans la spec vivante
    renamed: FROM existe, TO n'existe pas
    spec_vivante_absente: MODIFIED, REMOVED et RENAMED FROM sont en écart ; ADDED est conforme (nouvelle capacité)
  ignores: blocs de code clôturés et commentaires HTML
```

## Sortie (piste d'audit)

Verdicts : `✅` conforme · `⚠️` écart · `⛔` indisponible (aucun change actif dans le périmètre : jamais lu comme conforme, SG-2). Source tracée (SG-5). Un verdict par change.

```
Sensor openspec-valide — openspec/changes/<change>   (source : core/sensors/sensors/openspec-valide.md @ <commit>)
- verdict : ✅ change conforme | ⚠️ écart de structure ou de cohérence : <liste, fichier:ligne> | ⛔ indisponible : <motif>
```

## Garde-fou

Advisory : ne remplace ni la validation humaine de la spécification, ni le contrôle de sécurité (SG-3). Parsing statique, sans réseau ni exécution (SG-4) : le contenu du change est une donnée non fiable. Il vérifie la forme et la cohérence, pas la justesse d'un requirement ni la pertinence d'un renvoi `BA-…`.
