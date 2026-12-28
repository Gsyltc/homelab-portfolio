---
id: lint-compose
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire lint-compose"
default_severity: blocking
description: "Valide le passage de la production compose : formateur et lint exécutés sur la version rendue, formatage conforme."
category: quality
fire_on: gate
matches: "{**/*.yml,**/*.yaml}"
origine: HOM-760
---

# Sensor `lint-compose` — passage de la production docker-compose (Prettier, `yamllint -c .yamllint`)

Lancé par le producteur, avant de rendre son livrable. **Bloquant sur tous les scopes** : un écart ou un `⛔` interdit de rendre le livrable.

## Contrat de vérification

| Contrôle | Règle |
| --- | --- |
| Formateur exécuté | `outillage-compose.json` porte le `sha256` courant du livrable à l'étape `format`. |
| Lint exécuté | Il porte le même `sha256` à l'étape `lint`. |
| Formatage | `prettier --check` et `yamllint -c .yamllint` ; les avertissements de `yamllint` ne bloquent pas. |

## Sortie (piste d'audit)

```
Sensor lint-compose — <fichier>   (source : homelab/sensors/sensors/lint-compose.md @ <commit>)
- verdict : ✅ outils exécutés et formatage conforme | ⚠️ production non conforme : <points> | ⛔ indisponible : <motif>
```

## Garde-fou

Lecture seule : aucun fichier n'est écrit. Les outils sont lancés sans shell. Il ne remplace ni la QA, ni la revue sécurité, ni la validation humaine (SG-3).
