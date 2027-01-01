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

Check déterministe exécuté par le Tech Lead **au stage** [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) (Step 8), après l'écriture de `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/parametres.json` et avant le message de confirmation, puis **au gate `phase2-sortie`** (sortie du Cadrage). **Bloquant** sur `new-stack` / `infra-terraform`, advisory ailleurs.

## Format du fichier

```json
{
  "stack_name": "sync-in",
  "cible": "swarm",
  "auth_type": "oidc",
  "fqdn": "sync.example.test",
  "oidc": {
    "idp": "authentik",
    "client_name": "sync-in",
    "redirect_uri": "https://sync.example.test/<callback de la doc officielle>",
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
    "cloudflare_dns_nb": 1,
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
      {"nom": "<nom attendu par l'application>", "besoin": "hôte de la base (database_service = mariadb)", "categorie": "variable", "etat": "a_renseigner"},
      {"nom": "VERSION", "besoin": "version de l'image", "categorie": "variable", "etat": "renseigne", "valeur": "1.4.2"}
    ]
  }
}
```

## Contrat de vérification (`checks`)

| Clé | Statut | Règle |
| --- | --- | --- |
| `stack_name` | Requis | Minuscules, chiffres, tirets. |
| `cible` | Requis | `swarm` ou `proxmox` (cible validée au gate léger `intent-scope-approval` ou au message du Cadrage). |
| `auth_type` | Optionnel | `none`, `local`, `forwardauth`, `oidc`. |
| `fqdn` | Requis | Nom de domaine complet, sous le domaine de [`environnement-homelab`](../../common/protocols/environnement-homelab.md) (`HOMELAB_DOMAIN` absente : `⛔`). |
| `auth_source` | Requis | Si `auth_type` = `local`, absent sinon : documentation ou route en place qui atteste l'authentification locale. |
| `oidc` | Requis | Si `auth_type` = `oidc`, absent sinon. `idp` = `authentik` ; `client_name` non vide ; `redirect_uri` commence par `https://<fqdn>/` ; `scopes` contient `openid`. |
| `storage` | Requis | Si `cible` = `swarm`. `server` = serveur NFS de [`environnement-homelab`](../../common/protocols/environnement-homelab.md) ; chaque chemin = `nfs_path` du même fichier. |
| `traefik_network` | Requis | Si `cible` = `swarm`. Réseau listé dans [`environnement-homelab`](../../common/protocols/environnement-homelab.md). |
| `valkey_enabled` | Requis | Booléen, `swarm` et `proxmox`. |
| `database_service` | Optionnel | `postgres`, `mysql`, `mariadb`, `mongodb`, `none`. |
| `terraform` | Requis | Clés communes à Docker Swarm et Proxmox : `cloudflare_dns_nb`, `kuma_level`, `kuma_enabled`, `authentik_mandatory` (règles : « Supervision et exposition » ci-dessous). Docker Swarm seulement : `icons` (minuscules, chiffres, `.`, `_`, `-`), `main_group` (groupe de [`preselection`](../../common/stages/cadrage/preselection.md) ; requis si `auth_type` = `forwardauth` ou `oidc`, absent sinon), `oauth_additionnal_mapping` (facultatif, `oidc` seulement : groupe de la même liste, différent de `main_group`), `publisher` (liste d'une entrée non vide ; requis si `auth_type` = `oidc`, absent sinon). Les tableaux `kuma_*` n'en font pas partie. Collecte : [`required-parameters-collection`](../../common/stages/cadrage/required-parameters-collection.md) « Step 5 ». |
| `vault` | Requis | `secrets` et `variables`, listes (éventuellement vides) d'objets `{nom, besoin, categorie?, etat}`. **Aucun champ de valeur**, sauf la clé de version. Règles de champs : voir « Champs de `vault` » ci-dessous. |

### Supervision et exposition

| Clé de `terraform` | Règle |
| --- | --- |
| `kuma_enabled` | Booléen, absente = `true`. `true` : `kuma_level` requis (`FATAL`, `ERROR`, `WARN`, `INFO`). `false` : `kuma_level` interdit. |
| `cloudflare_dns_nb` | Requis : entier positif ou nul, `0` = non exposé. |
| `authentik_mandatory` | Booléen, absente = `true`. `false` requis si `auth_type` = `local`, refusé si `forwardauth` ou `oidc`. |

| Service sans Authentik (`auth_type` absent, `none` ou `local`) | Verdict |
| --- | --- |
| `auth_type` absent ou `none`, `cloudflare_dns_nb` = `0` | Conforme |
| `auth_type` = `local` et `authentik_mandatory` = `false`, exposé ou non | Conforme |
| Exposé, `auth_type` absent ou `none` | Écart |
| `auth_type` = `local` sans `authentik_mandatory` = `false` | Écart |

Avec un `preselection.json` dans le même répertoire, un `cloudflare_dns_nb` > 0 doit être la valeur `recommande` ou une `alternatives` de sa section `exposition` ; sinon écart.

Avec un `preselection.json` dans le même répertoire, `kuma_enabled` = `false` exige sa section `kuma` en `sans_objet` ; sinon écart.

Contrôles transverses :
- **Clé de version** : `cible` = `swarm` exige `VERSION` ou `VERSION_<SERVICE>` dans `vault.variables`, sauf `--scope infra-terraform`.
- **Secret OIDC** : `auth_type` = `oidc` exige au moins une entrée dans `vault.secrets`.
- **Identifiant en clair** dans une chaîne (URL avec identifiants, clé privée, jeton reconnaissable, affectation de mot de passe) → écart, valeur jamais affichée.
- Clé inconnue → écart (faute de frappe, paramètre hors contrat).
- Valeur non résolue (`<…>`, `${…}` autre que `${ENVIRONMENT}`, `TODO`, `TBD`, `xxx`) → écart.
- Champ porteur d'une valeur (`valeur`, `value`, `contenu`) → écart : `parametres.json` ne porte que nom, catégorie et état. Seule exception : `valeur` sur la clé de version (voir « Champs de `vault` »).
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

L'artefact ne porte que noms, catégories et états.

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
  - L'état déclaré ne prouve pas la valeur : le contrôle des valeurs réelles vit dans le blocage de déploiement.
- Aucun champ de valeur : ni `valeur`, ni contenu de clé dans `parametres.json`. La valeur vit dans Vault, jamais dans l'artefact.
- Exception, la **clé de version** : `VERSION` ou `VERSION_<NOM_DU_SERVICE>` (majuscules), dans `variables`, catégorie `variable`.
  - Elle porte `valeur`, la version de l'image (non secrète) : lettres, chiffres, `.`, `_`, `+`, `-`, 64 caractères au plus.
  - Toute autre clé avec `valeur` reste un écart.
  - Le contrôle de `preselection.json` n'admet aucune valeur.
