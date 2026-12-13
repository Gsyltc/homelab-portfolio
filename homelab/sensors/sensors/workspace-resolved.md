---
id: workspace-resolved
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire workspace-resolved"
default_severity: blocking
description: "Vérifie que ${WORK_DIRECTORY} est définie, non vide et désigne un répertoire existant."
category: governance
fire_on: gate
input: environment
origine: HOM-387
---

# Sensor `workspace-resolved` : répertoire de travail résolu

Check déterministe d'environnement : aucun fichier cible (`input: environment`). Il contrôle la variable `WORK_DIRECTORY`, source des stacks, `.tfvars` et composes du projet. Le checkout du workflow (`$CORE_HOME`) ne les contient jamais : il ne remplace pas `${WORK_DIRECTORY}`.

## Contrat

| Cas | Verdict |
| --- | --- |
| Variable non définie | ⚠️ écart |
| Variable vide ou espaces seuls | ⚠️ écart |
| Chemin introuvable | ⚠️ écart |
| Chemin qui n'est pas un répertoire | ⚠️ écart |
| Répertoire existant | ✅ |

- Écart (**bloquant**) : l'issue est bloquée (statut bloqué), le motif est consigné sur l'issue. Aucune question à l'humain, aucun repli sur `$CORE_HOME`, le répertoire courant ou le dépôt distant.
- Sortie : nom de la variable et chemin. Aucune autre valeur d'environnement.

## Sortie (piste d'audit)

```
Sensor workspace-resolved — WORK_DIRECTORY   (source : homelab/sensors/sensors/workspace-resolved.md @ <commit>)
- verdict : ✅ répertoire de travail défini et existant | ⚠️ <motif> | ⛔ indisponible : <motif>
```

## Garde-fou

Ne remplace ni la validation humaine ni le contrôle sécurité (SG-3). Lecture seule de l'environnement et du système de fichiers (SG-4).
