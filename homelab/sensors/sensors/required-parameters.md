---
id: required-parameters
kind: deterministic
command: "python3 homelab/scripts/sensor.py fire required-parameters"
default_severity: advisory
severity_overrides:
  - scopes: [new-stack, infra-terraform]
    severity: blocking
description: "Vérifie que parametres.json (stage required-parameters-collection) contient tous les paramètres requis, avec des noms, catégories et états valides."
category: governance
fire_on: gate
matches: "**/.a-valider/*/*/parametres.json"
origine: HOM-313
---

# Sensor `required-parameters` — paramètres requis complets et valides

Check déterministe exécuté **au gate `phase2-phase3`** (Cadrage → Production) et, si le gate d'ouverture est fusionné ([`intent-scope-approval`](../../common/stages/ideation/intent-scope-approval.md)), avant de le poster sur le fichier `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/parametres.json`, écrit par le Tech Lead au stage [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md). **Bloquant** sur `new-stack` / `infra-terraform`, advisory ailleurs.

## Format du fichier

```json
{
  "stack_name": "sync-in",
  "cible": "swarm",
  "auth_type": "oidc",
  "fqdn": "sync.jeedom-gaston.ovh",
  "oidc": {
    "idp": "authentik",
    "client_name": "sync-in",
    "redirect_uri": "https://sync.jeedom-gaston.ovh/<callback de la doc officielle>",
    "scopes": ["openid", "profile", "email"]
  },
  "storage": {
    "server": "truenas",
    "paths": ["/mnt/datas/${ENVIRONMENT}/services/sync-in"]
  },
  "traefik_network": "traefik_frontend",
  "valkey_enabled": false,
  "database_service": "mariadb",
  "terraform": {
    "kuma_level": "WARN",
    "main_group": "<groupe Authentik validé>",
    "oauth_additionnal_mapping": "<groupe additionnel, facultatif>",
    "icons": "<nom dans dashboard-icons>",
    "publisher": ["<éditeur de l'application>"]
  },
  "vault": {
    "secrets": [
      {"nom": "<nom attendu par l'application>", "besoin": "clé de chiffrement exigée par la doc (section …)", "categorie": "generable", "etat": "a_renseigner"},
      {"nom": "<nom attendu par l'application>", "besoin": "client secret OIDC (auth_type = oidc)", "categorie": "humain", "etat": "a_renseigner"}
    ],
    "variables": [
      {"nom": "<nom attendu par l'application>", "besoin": "URL publique (fqdn) exigée par la doc", "categorie": "variable", "etat": "renseigne"},
      {"nom": "<nom attendu par l'application>", "besoin": "hôte de la base (database_service = mariadb)", "categorie": "variable", "etat": "a_renseigner"}
    ]
  },
  "mode_execution": "gated"
}
```

## Contrat de vérification (`checks`)

| Clé | Règle |
| --- | --- |
| `stack_name` | Requis. Minuscules, chiffres, tirets. |
| `cible` | Requis : `swarm` ou `proxmox` (cible choisie au gate léger `intent-scope-approval`). |
| `auth_type` | Optionnel : `none`, `local`, `forwardauth`, `oidc`. |
| `fqdn` | Requis. Nom de domaine complet, sous le domaine de [`domaine-homelab.md`](../../../plugins/homelab-assistant/skills/configuration-applications/references/domaine-homelab.md). |
| `oidc` | Requis si `auth_type` = `oidc`, absent sinon. `idp` = `authentik` ; `client_name` non vide ; `redirect_uri` commence par `https://<fqdn>/` ; `scopes` contient `openid`. |
| `storage` | Requis si `cible` = `swarm`. `server` = serveur NFS de [`template.yml`](../../../plugins/homelab-assistant/skills/docker-composer/references/template.yml) ; chaque chemin = `/mnt/datas/${ENVIRONMENT}/<services\|databases>/<stack_name>`. |
| `traefik_network` | Requis si `cible` = `swarm`. Réseau listé dans [`network.md`](../../../plugins/homelab-assistant/skills/docker-composer/references/network.md). |
| `valkey_enabled` | Booléen, requis si `cible` = `swarm`. |
| `database_service` | Optionnel : `postgres`, `mysql`, `mariadb`, `mongodb`, `none`. |
| `terraform` | Requis. Clés : `kuma_level` (`FATAL`, `ERROR`, `WARN`, `INFO` ; Docker Swarm **et** Proxmox), puis, Docker Swarm seulement : `icons` (minuscules, chiffres, `.`, `_`, `-`), `main_group` (groupe de [`main-group-preselection-laya`](../../common/stages/initialisation/main-group-preselection-laya.md) ; requis si `auth_type` = `forwardauth` ou `oidc`, absent sinon), `oauth_additionnal_mapping` (facultatif, `oidc` seulement : groupe de la même liste, différent de `main_group`), `publisher` (liste d'une entrée non vide ; requis si `auth_type` = `oidc`, absent sinon). Les tableaux `kuma_*` n'en font pas partie. Collecte : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) « Détail : Terraform ». |
| `vault` | Requis : `secrets` et `variables`, listes (éventuellement vides) d'objets `{nom, besoin, categorie?, etat}`. **Aucun champ de valeur.** Règles de champs : voir « Champs de `vault` » ci-dessous. |
| `mode_execution` | Requis : `gated` (défaut) ou `autonome` (voir [`autonomy-mode`](../../common/stages/production/autonomy-mode.md)). |

Contrôles transverses :
- Clé inconnue → écart (faute de frappe, paramètre hors contrat).
- Valeur non résolue (`<…>`, `${…}` autre que `${ENVIRONMENT}`, `TODO`, `TBD`, `xxx`) → écart.
- Champ porteur d'une valeur (`valeur`, `value`, `contenu`) → écart : `parametres.json` ne porte que nom, catégorie et état.
- Valeur réservée (`-`, vide ou espaces seuls, `to_change` sans distinction de casse) → écart, signalée par le nom de la clé. Ces sentinelles ne sont jamais une valeur valide.
- Clé ressemblant à un secret (`password`, `secret`, `token`, `api_key`, `private_key`) → écart, signalée par son nom seul. **La valeur n'est jamais lue ni affichée.**

Les valeurs de référence sont lues dans leurs sources uniques. Une source illisible donne `⛔`, jamais `✅` (SG-2).

## Sortie (piste d'audit)

```
Sensor required-parameters — <fichier>   (source : homelab/sensors/sensors/required-parameters.md @ <commit>)
- verdict : ✅ paramètres requis complets et valides | ⚠️ <clé> : <règle non respectée> | ⛔ indisponible : <motif>
```

## Garde-fou

Le sensor contrôle la forme et la complétude, pas la pertinence des choix. Il ne remplace pas la validation humaine granulaire ni le contrôle QA (SG-3). Parsing statique uniquement (SG-4).

## Champs de `vault`

Catégories, marqueur `to_change` et écriture : [ADR-0057](../../../decisions/0057-ecriture-cles-vault-nouvelle-stack.md). L'artefact ne porte que noms, catégories et états.

- `nom` : libre, celui attendu par l'application.
  - Lettre ou `_` en tête, puis lettres, chiffres, `_`, `.`, `-`.
  - 128 caractères maximum, unique dans sa liste.
- `besoin` : non vide.
- `categorie` (optionnelle, défaut `humain`) :
  - `generable` : valeur sensible ou secrète, dans `secrets` seulement ; générée puis marquée `to_change` ;
  - `variable` : non secrète, connue et validée, dans `variables` seulement ;
  - `humain` : non secrète, détenue par l'humain ou un tiers ; écrite seulement après validation d'une valeur déduite.
  - Catégorie absente → `humain` ; doute sur le caractère secret → `generable`.
- `etat` : requis, `a_renseigner` ou `renseigne`.
  - `a_renseigner` : valeur inconnue, absente, provisoire (`to_change`) ou non validée.
  - `renseigne` : valeur réelle disponible.
  - L'état déclaré ne prouve pas la valeur : le contrôle des valeurs réelles vit dans le blocage de déploiement ([ADR-0058](../../../decisions/0058-blocage-deploiement-valeurs-provisoires.md)).
- Aucun champ de valeur : ni `valeur`, ni contenu de clé dans `parametres.json`. La valeur vit dans Vault, jamais dans l'artefact.
