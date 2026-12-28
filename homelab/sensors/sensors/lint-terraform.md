---
id: lint-terraform
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire lint-terraform"
default_severity: blocking
description: "Valide le passage de la production terraform : formateur et lint exécutés sur la version rendue, formatage conforme."
category: quality
fire_on: gate
matches: "{**/*.tf,**/*.tfvars}"
origine: HOM-760
---

# Sensor `lint-terraform` — passage de la production Terraform (`terraform fmt`)

Lancé par le producteur, avant de rendre son livrable. **Bloquant sur tous les scopes** : un écart ou un `⛔` interdit de rendre le livrable.

## Contrat de vérification

| Contrôle | Règle |
| --- | --- |
| Formateur exécuté | `outillage-terraform.json` porte le `sha256` courant du livrable à l'étape `format`. |
| Lint exécuté | Il porte le même `sha256` à l'étape `lint`. |
| Formatage | `terraform fmt -check`. |

## Sortie (piste d'audit)

```
Sensor lint-terraform — <fichier>   (source : homelab/sensors/sensors/lint-terraform.md @ <commit>)
- verdict : ✅ outils exécutés et formatage conforme | ⚠️ production non conforme : <points> | ⛔ indisponible : <motif>
```

## Garde-fou

Lecture seule : aucun fichier n'est écrit. Les outils sont lancés sans shell. Il ne remplace ni la QA, ni la revue sécurité, ni la validation humaine (SG-3).
