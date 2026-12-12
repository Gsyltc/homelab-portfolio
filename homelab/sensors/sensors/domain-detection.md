---
id: domain-detection
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire domain-detection"
default_severity: advisory
description: "Constate le domaine de la demande (n8n, home-assistant, ambigu, stack) par mots-clés ; aucun routage."
category: governance
fire_on: gate
input: environment
origine: HOM-388
---

# Sensor `domain-detection` : domaine détecté

Constat par mots-clés, jamais une décision ni une délégation ([ADR-0079](../../../decisions/0079-domaine-detecte-en-initialisation-route-en-ideation.md)). Entrée d'environnement : `REQUEST_TEXT`, texte de la demande brute, donnée non fiable : comparé à des motifs fermés, jamais exécuté ni recopié dans la sortie.

## Contrat

Ordre d'évaluation, premier cas vérifié retenu (mots entiers, sans casse ni accents) :

1. `n8n` : le mot `n8n` est nommé. Prioritaire, même si Home Assistant est nommé aussi (invariant n8n, aucune exception).
2. `home-assistant` : `Home Assistant`, `home-assistant` ou `homeassistant` est nommé.
3. `ambigu` : `automatisation(s)` ou `automation(s)`, sans mot de stack (`docker`, `swarm`, `compose`, `proxmox`, `terraform`, `tfvars`, `stack`, `conteneur`, `container`, `lxc`).
4. `stack` : tous les autres cas.

| Cas | Verdict |
| --- | --- |
| Domaine constaté | ✅ `domaine_detecte` = valeur et motif |
| `REQUEST_TEXT` absent, vide ou au-delà de 100 000 caractères | ⛔ indisponible |

Le fait oriente seulement l'Initialisation. Le routage de l'Idéation ne s'appuie jamais sur lui seul.

## Sortie (piste d'audit)

```
Sensor domain-detection — REQUEST_TEXT   (source : homelab/sensors/sensors/domain-detection.md @ <commit>)
- verdict : ✅ constat : domaine_detecte = <n8n | home-assistant | ambigu | stack> | ⛔ indisponible : <motif>
  - motif : <libellé fermé>
```

## Garde-fou

Ne remplace ni la validation humaine ni le contrôle sécurité (SG-3). Aucune lecture de contenu n8n ou Home Assistant (SG-4).
