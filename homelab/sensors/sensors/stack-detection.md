---
id: stack-detection
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire stack-detection"
default_severity: advisory
description: "Constate l'existence du service visé sous ${WORK_DIRECTORY} (terraform/swarm, terraform/services, docker/stacks/*) et la preuve de l'absence."
category: governance
fire_on: gate
input: environment
origine: HOM-388
---

# Sensor `stack-detection` : stack existante ou nouvelle

Constat d'existence, jamais un choix. Entrées d'environnement :

- `WORK_DIRECTORY` : répertoire de travail du projet (contrôlé par [`workspace-resolved`](workspace-resolved.md)).
- `STACK_SERVICE` : nom du service cité dans la demande. Forme imposée : minuscules, chiffres et tirets. Un autre nom n'atteint jamais le système de fichiers.

## Contrat

| Cas | Verdict |
| --- | --- |
| Artefact trouvé | ✅ constat : stack existante, type par localisation |
| Aucun artefact | ✅ constat : stack nouvelle, emplacements balayés en preuve |
| `WORK_DIRECTORY` non résolue, `STACK_SERVICE` absent ou invalide | ⛔ indisponible |

Emplacements, avec leur type :

- `terraform/swarm/<service>` : `docker-swarm`.
- `terraform/services/<service>` : `proxmox`.
- `docker/stacks/*/<service>.yml` (ou `.yaml`) : `compose`. Le domaine n'est pas connu : tous les sous-répertoires sont balayés.

Le répertoire de relecture `.a-valider/` et le checkout du workflow ne sont jamais balayés. Aucune écriture, aucune question, aucun halt.

## Sortie (piste d'audit)

```
Sensor stack-detection — <service>   (source : homelab/sensors/sensors/stack-detection.md @ <commit>)
- verdict : ✅ constat : stack existante, type <type> | ✅ constat : stack nouvelle | ⛔ indisponible : <motif>
  - trouvé : <chemin relatif> (type : <type>)
  - balayé : <emplacement>
```

## Garde-fou

Ne remplace ni la validation humaine ni le contrôle sécurité (SG-3). Lecture seule du système de fichiers (SG-4).
