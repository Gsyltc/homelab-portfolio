---
slug: deployment-target-preselection
phase: initialisation
execution: CONDITIONAL
condition: "`domaine_detecte` = stack"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [cibles_disponibles]
consumes: [{artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: lien_documentation_officielle, required: true}]
requires_stage: [labels-audit-init, stack-detection, official-documentation]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Stack détectée + documentation officielle (stage `official-documentation`)"
outputs: "Cibles de déploiement disponibles : Docker (image) et/ou Proxmox (script Helper-Scripts)"
---

# Pré-sélection de la cible de déploiement (Docker / Proxmox)

## Objectif

Constater les cibles disponibles (Docker, Proxmox) et les consigner. Aucun choix : la pré-sélection est faite au Cadrage.

## Steps

### Step 1 — Stack existante

Si `stack-detection` a trouvé la stack, consigner sa cible actuelle (`terraform/swarm` → Docker, `terraform/services` → Proxmox). Aucune recherche. Fin du stage.

### Step 2 — Docker

Depuis la documentation officielle : image publiée (registry + nom). Consigner l'image, ou « aucune image Docker ».

### Step 3 — Proxmox

Lancer le script (variantes de nom, liste de `ct/` du dépôt `community-scripts/ProxmoxVE`, confirmation du script et de sa ligne `# Source:`) :

```bash
python3 "$CORE_HOME/homelab/scripts/proxmox_script_lookup.py" --stack <stack> [--upstream <propriétaire/dépôt>] [--variante <nom>]...
```

- `--upstream` : dépôt de la documentation officielle, s'il est connu.
- `trouve` : consigner `script` et `source`.
- `absent` : consigner « aucun script trouvé » et `variantes_testees`.
- `indisponible` (code 3) : consigner l'indisponibilité. Ne jamais conclure « aucun script trouvé ».
- Un script `testing` ou une page du site ne se déduit pas du script : une recherche web complémentaire est consignée telle quelle, sans valoir confirmation.

## Sensors

Outputs: `cibles_disponibles` consigné sur l'issue ; le fichier de pré-sélection est créé par le stage de pré-sélection du Cadrage, qui reprend ce fait. Aucun gate humain, aucune question.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (préférences Docker / Proxmox par type de stack) tracés, remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)).
