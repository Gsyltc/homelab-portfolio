---
id: initial-proposal
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire initial-proposal"
default_severity: advisory
severity_overrides:
  - scopes: [new-stack, infra-terraform]
    severity: blocking
description: "Vérifie que preselection.json (stages de pré-sélection d'Initialisation) est complet avant la proposition initiale."
category: governance
fire_on: gate
matches: "**/.a-valider/*/*/preselection.json"
origine: HOM-313
---

# Sensor `initial-proposal` — pré-sélections complètes avant la proposition initiale

Check déterministe exécuté **avant de poster la proposition initiale** ([`intent-scope-approval`](../../common/stages/ideation/intent-scope-approval.md)) et au gate `phase0-phase1`, sur `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json`. Chaque stage de pré-sélection écrit sa section. **Bloquant** sur `new-stack` / `infra-terraform`, advisory ailleurs.

## Format du fichier

```json
{
  "cibles": {
    "docker": {"image": "syncin/server"},
    "proxmox": {"script": "https://raw.githubusercontent.com/community-scripts/ProxmoxVE/main/ct/sync-in.sh",
                "source": "https://github.com/Sync-in/server"},
    "variantes_testees": ["sync-in", "syncin"]
  },
  "auth": {"recommande": "oidc", "alternatives": ["forwardauth"], "justification": "SSO OIDC supporté", "source": "<lien doc>"},
  "database": {"recommande": "mariadb", "deduit": true, "justification": "moteur exigé par la doc", "source": "<lien doc>"},
  "reseau": {"recommande": "traefik_frontend", "deduit": true, "justification": "application commune", "source": "environnement-homelab"},
  "kuma": {"recommande": "WARN", "alternatives": ["ERROR"], "justification": "service d'administration", "source": "<lien doc>"},
  "main_group": {"recommande": "Gestion Gaston", "alternatives": ["Développeurs"], "justification": "application technique", "source": "<lien doc>"},
  "groupe_additionnel": {"propositions": ["Canada", "Développeurs"], "justification": "groupes dont la réponse Laya est « oui »", "source": "<lien doc>"},
  "valkey": {"recommande": "true", "alternatives": ["false"], "justification": "Redis requis pour les sessions", "source": "<lien doc>"}
}
```

## Contrat de vérification (`checks`)

**Forme commune** (`auth`, `database`, `reseau`, `kuma`, `main_group`, `valkey`) : `recommande` (une valeur) **ou** `options` (≥ 2 valeurs), avec `justification` et `source` ; ou `{sans_objet: raison}`. Avec `recommande` : `alternatives` ou `deduit: true` (voir « Contrôles transverses »).

| Section | Écrite par | Valeurs et règle |
| --- | --- | --- |
| `cibles` | [`deployment-target-preselection`](../../common/stages/initialisation/deployment-target-preselection.md) | Stack existante : `{actuelle: docker-swarm\|proxmox}`. Sinon : `docker` (`{image}` ou `null`), `proxmox` (`{script, source}` ou `null` ; `script` = URL `ct/<slug>.sh` du dépôt `community-scripts/ProxmoxVE`, `source` = ligne `# Source:` du script), `variantes_testees` non vide. Au moins une cible disponible. |
| `auth` | [`laya-preselection`](../../common/stages/initialisation/laya-preselection.md) | Forme commune. Valeurs : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) Step 1. |
| `database` | [`laya-preselection`](../../common/stages/initialisation/laya-preselection.md) | Forme commune. Valeurs : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) Step 1. |
| `reseau` | [`network-preselection`](../../common/stages/initialisation/network-preselection.md) | Forme commune. Valeurs : [`environnement-homelab`](../../common/protocols/environnement-homelab.md) (liste illisible → écart). `sans_objet` : cible non Docker Swarm. |
| `kuma` | [`laya-preselection`](../../common/stages/initialisation/laya-preselection.md) | Forme commune. Valeurs : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) Step 1. Docker Swarm et Proxmox : jamais `sans_objet` selon la cible. |
| `main_group` | [`laya-preselection`](../../common/stages/initialisation/laya-preselection.md) | Forme commune. Valeurs : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) Step 1. `sans_objet` : ni `forwardauth` ni `oidc`, ou cible non Docker Swarm. |
| `valkey` | [`laya-preselection`](../../common/stages/initialisation/laya-preselection.md) | Forme commune. Valeurs : `true`, `false`. Docker Swarm et Proxmox. |
| `groupe_additionnel` | [`laya-preselection`](../../common/stages/initialisation/laya-preselection.md) | `propositions` (0 à n groupes distincts du stage, sans le `main_group` recommandé), avec `justification` et `source` : Laya propose (mode choix), l'humain retient un groupe ou aucun. `sans_objet` : `oidc` absent. |

Contrôles transverses :
- **Ligne sans alternative** (`auth`, `database`, `reseau`, `kuma`, `main_group`, `valkey` avec `recommande`) : `alternatives` (liste non vide, valeurs distinctes de `recommande`, parmi les valeurs de la section) **ou** `deduit: true` (valeur imposée, présentée en « Paramètres déduits » : [`output-format`](../../common/protocols/output-format.md) §2). Ni l'un ni l'autre → **avertissement** (information, jamais un écart : une décision peut n'avoir aucune alternative) ; les deux, ou une valeur invalide → écart. Avec `options`, ces deux clés sont sans objet.
- Clé inconnue → écart.
- Valeur non résolue (« non vérifié », « non recherché », « à vérifier », « inconnu », `<…>`, `TODO`, `TBD`) → écart : le stage doit être exécuté, pas contourné.

## Sortie (piste d'audit)

```
Sensor initial-proposal — <fichier>   (source : homelab/sensors/sensors/initial-proposal.md @ <commit>)
- verdict : ✅ pré-sélections complètes (+ `avertissement : <section> : ligne sans alternative`) | ⚠️ <section> : <règle non respectée> | ⛔ indisponible : <motif>
```

## Garde-fou

Le sensor contrôle la complétude et la forme, pas la pertinence des recommandations. Il ne remplace pas le gate léger ni la validation humaine (SG-3). Parsing statique uniquement (SG-4).
