---
id: lint-ansible
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire lint-ansible"
default_severity: blocking
description: "Valide le passage de la production ansible : formateur et lint exécutés sur la version rendue, formatage conforme."
category: quality
fire_on: gate
matches: "{**/ansible/**/*.yml,**/ansible/**/*.yaml}"
origine: HOM-760
---

# Sensor `lint-ansible` — passage de la production Ansible (`ansible-lint`, profil production)

Lancé par le producteur, avant de rendre son livrable. **Bloquant sur tous les scopes** : un écart ou un `⛔` interdit de rendre le livrable.

Aucun producteur ne le déclare encore : il sera importé par le stage du producteur Ansible.

## Contrat de vérification

| Contrôle | Règle |
| --- | --- |
| Formateur exécuté | `outillage-ansible.json` porte le `sha256` courant du livrable à l'étape `format`. |
| Lint exécuté | Il porte le même `sha256` à l'étape `lint`. |
| Formatage | `ansible-lint --profile production --strict --offline`. |

## Sortie (piste d'audit)

```
Sensor lint-ansible — <fichier>   (source : homelab/sensors/sensors/lint-ansible.md @ <commit>)
- verdict : ✅ outils exécutés et formatage conforme | ⚠️ production non conforme : <points> | ⛔ indisponible : <motif>
```

## Garde-fou

Lecture seule : aucun fichier n'est écrit. Les outils sont lancés sans shell. Il ne remplace ni la QA, ni la revue sécurité, ni la validation humaine (SG-3).
