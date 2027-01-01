---
id: preselection-complete
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire preselection-complete"
default_severity: advisory
severity_overrides:
  - scopes: [new-stack, infra-terraform]
    severity: blocking
description: "Vérifie que preselection.json (stage de pré-sélection du Cadrage) est complet."
category: governance
fire_on: gate
matches: "**/.a-valider/*/*/preselection.json"
origine: HOM-313, HOM-399
---

# Sensor `preselection-complete` — pré-sélections complètes

Check déterministe exécuté au gate ([`gates.md`](../gates.md)) sur `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json`, écrit par le stage [`preselection`](../../common/stages/cadrage/preselection.md). **Bloquant** sur `new-stack` / `infra-terraform`, advisory ailleurs.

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
  "valkey": {"recommande": "true", "alternatives": ["false"], "justification": "Redis requis pour les sessions", "source": "<lien doc>"},
  "exposition": {"recommande": "1", "alternatives": ["0"], "justification": "application courante", "source": "<lien doc>"},
  "fqdn": {"recommande": "sync-in.example.test", "deduit": true, "justification": "<stack_name>.<domaine du homelab>", "source": "environnement-homelab"},
  "storage": {"server": "truenas", "paths": ["/mnt/datas/${ENVIRONMENT}/services/sync-in"]},
  "vault": {"secrets": [{"nom": "<nom attendu par l'application>", "besoin": "clé exigée par la doc", "categorie": "generable", "etat": "a_renseigner"}],
            "variables": [{"nom": "<nom attendu par l'application>", "besoin": "URL publique (fqdn)", "categorie": "variable", "etat": "renseigne"}]}
}
```

## Contrat de vérification (`checks`)

**Forme commune** (`auth`, `database`, `reseau`, `kuma`, `main_group`, `valkey`) : `recommande` (une valeur) **ou** `options` (≥ 2 valeurs), avec `justification` et `source` ; ou `{sans_objet: raison}`. Avec `recommande` : `alternatives` ou `deduit: true` (voir « Contrôles transverses »).

| Section | Écrite par | Valeurs et règle |
| --- | --- | --- |
| `cibles` | [`deployment-target-preselection`](../../common/stages/ideation/deployment-target-preselection.md), recopié par [`preselection`](../../common/stages/cadrage/preselection.md) | Stack existante : `{actuelle: docker-swarm\|proxmox}`. Sinon : `docker` (`{image}` ou `null`), `proxmox` (`{script, source}` ou `null` ; `script` = URL `ct/<slug>.sh` du dépôt `community-scripts/ProxmoxVE`, `source` = ligne `# Source:` du script), `variantes_testees` non vide. Au moins une cible disponible. |
| `auth` | [`preselection`](../../common/stages/cadrage/preselection.md) | Forme commune. Valeurs : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) Step 1. |
| `database` | [`preselection`](../../common/stages/cadrage/preselection.md) | Forme commune. Valeurs : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) Step 1. |
| `reseau` | [`preselection`](../../common/stages/cadrage/preselection.md) | Forme commune. Valeurs : [`environnement-homelab`](../../common/protocols/environnement-homelab.md) (liste illisible → écart). `sans_objet` : cible non Docker Swarm. |
| `kuma` | [`preselection`](../../common/stages/cadrage/preselection.md) | Forme commune. Valeurs : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) Step 1. Docker Swarm et Proxmox : jamais `sans_objet` selon la cible. `sans_objet` : `kuma_enabled = false : <demande de l'humain ou configuration en place>` seulement. |
| `main_group` | [`preselection`](../../common/stages/cadrage/preselection.md) | Forme commune. Valeurs : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) Step 1. `sans_objet` : ni `forwardauth` ni `oidc`, ou cible non Docker Swarm. |
| `valkey` | [`preselection`](../../common/stages/cadrage/preselection.md) | Forme commune. Valeurs : `true`, `false`. Docker Swarm et Proxmox. |
| `fqdn` | [`preselection`](../../common/stages/cadrage/preselection.md) | Forme commune sans `options` ni `sans_objet` : `recommande` = nom de domaine complet sous le domaine de [`environnement-homelab`](../../common/protocols/environnement-homelab.md) (`HOMELAB_DOMAIN` absente : `⛔`), `alternatives` (noms distincts, même domaine) ou `deduit: true`, `justification`, `source`. |
| `exposition` | [`preselection`](../../common/stages/cadrage/preselection.md) | `cloudflare_dns_nb` proposé : `recommande` (nombre d'hôtes publics en chaîne, `0` = non exposé), `alternatives` (nombres distincts) ou `deduit: true` (stack existante seulement), `justification` (classement du service), `source`. Ni `options` ni `sans_objet`. |
| `storage` | [`preselection`](../../common/stages/cadrage/preselection.md) | Même forme et mêmes règles que `storage` de [`required-parameters`](required-parameters.md) (serveur et chemins NFS de `environnement-homelab`, stack = répertoire du fichier). `sans_objet` : cible non Docker Swarm. |
| `vault` | [`preselection`](../../common/stages/cadrage/preselection.md) | Même forme et mêmes règles que `vault` de [`required-parameters`](required-parameters.md) (§ « Champs de `vault` ») : noms, catégories et états, jamais une valeur. |
| `groupe_additionnel` | [`preselection`](../../common/stages/cadrage/preselection.md) | `propositions` (0 à n groupes distincts du stage, sans le `main_group` recommandé), avec `justification` et `source` : Laya propose (mode choix), l'humain retient un groupe ou aucun. `sans_objet` : `oidc` absent. |

Contrôles transverses :
- **Ligne sans alternative** (`auth`, `database`, `reseau`, `kuma`, `main_group`, `valkey`, `fqdn` avec `recommande`) : `alternatives` (liste non vide, valeurs distinctes de `recommande`, parmi les valeurs de la section) **ou** `deduit: true` (valeur imposée, présentée en « Paramètres déduits » : [`output-format`](../../common/protocols/output-format.md) §2). Ni l'un ni l'autre → **avertissement** (information, jamais un écart : une décision peut n'avoir aucune alternative) ; les deux, ou une valeur invalide → écart. Avec `options`, ces deux clés sont sans objet.
- Clé inconnue → écart.
- Identifiant en clair dans une chaîne (URL avec identifiants, clé privée, jeton reconnaissable, affectation de mot de passe) → écart, valeur jamais affichée.
- Valeur non résolue (« non vérifié », « non recherché », « à vérifier », « inconnu », `<…>`, `TODO`, `TBD`) → écart : le stage doit être exécuté, pas contourné.

## Sortie (piste d'audit)

```
Sensor preselection-complete — <fichier>   (source : homelab/sensors/sensors/preselection-complete.md @ <commit>)
- verdict : ✅ pré-sélections complètes (+ `avertissement : <section> : ligne sans alternative`) | ⚠️ <section> : <règle non respectée> | ⛔ indisponible : <motif>
```

## Garde-fou

Le sensor contrôle la complétude et la forme, pas la pertinence des recommandations. Il ne remplace pas la validation humaine du gate du Cadrage (SG-3). Parsing statique uniquement (SG-4).
