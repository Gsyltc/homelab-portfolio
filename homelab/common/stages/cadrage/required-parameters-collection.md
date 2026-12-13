---
slug: required-parameters-collection
phase: cadrage
execution: ALWAYS
condition: "Always executes pour une stack — via le workflow Homelab (triptyque homelab/common/)"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: granular
produces: [parametres_requis_complets, auth_type_fige, mode_execution_choisi]
consumes: [{artifact: domaine_detecte, required: true}, {artifact: scope_confirme, required: true}, {artifact: arbitrage_swarm_proxmox, required: false}, {artifact: elements_deduits_ideation, required: false}, {artifact: label_cible_pose, required: false}, {artifact: preselections, required: true}]
requires_stage: [stack-detection, intent-scope-approval, preselection]
sensors: [required-parameters]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Domaine détecté (stack) + `preselection.json` (stage `preselection`)"
outputs: "parametres.json (paramètres requis complets et valides) + ${auth_type} figé (ou arbitré par l'humain)"
---

# Collecte des paramètres requis

## Objectif

Réunir tous les paramètres requis avant de générer quoi que ce soit.

## Steps

### Step 1 — Vérifier les paramètres requis

Le Tech Lead vérifie que tous les paramètres sont renseignés ; **il ne génère rien tant qu'un paramètre requis est manquant** :

**Origine** :

- **Pré-sélection** : valeur écrite dans `preselection.json` par [`preselection`](preselection.md), présentée et validée ligne à ligne ici.
- **Laya** : la règle vit dans le contrat Laya, jamais dans le modèle. Doute ou échec du service : l'humain tranche ici, jamais de choix implicite.
- **Cadrage** : proposée ici, avec sa valeur par défaut et sa source.

| Paramètre | Requis | Origine | Valeurs et règle |
| --- | --- | --- | --- |
| Nom de la stack `${stack_name}` | Oui | Demande | Texte alphanumérique. |
| Type d'authentification `${auth_type}` | Optionnel | Pré-sélection (Laya) | `none`, `local`, `forwardauth`, `oidc`. Voir Step 2. |
| FQDN d'exposition `${fqdn}` | Déductible | Pré-sélection | Nom de domaine complet : [`preselection`](preselection.md) Step 4. |
| Service base de données `${database_service}` | Optionnel | Pré-sélection (Laya) | `postgres`, `mysql`, `mariadb`, `mongodb`, `none`. |
| Réseau Traefik `${traefik_network}` | Déductible | Pré-sélection | [`preselection`](preselection.md) Step 3. |
| Criticité Uptime Kuma `kuma_level` | Swarm, Proxmox | Pré-sélection (Laya) | `FATAL`, `ERROR`, `WARN`, `INFO`. |
| Groupe Authentik principal `main_group` | `forwardauth`, `oidc` | Pré-sélection (Laya) | Un groupe défini par le stage. |
| Groupe additionnel `oauth_additionnal_mapping` | `oidc`, facultatif | Pré-sélection (Laya, mode choix) | Un groupe proposé par Laya parmi les groupes du stage autres que `main_group`, ou aucun. Sans choix : clé absente de `parametres.json`. |
| Paramètres OIDC `${oidc_params}` | Déductible (`oidc`) | Cadrage | IdP, nom du client, redirect URI, scopes. Voir Step 3. |
| Stockage `${storage}` | Déductible | Pré-sélection | [`preselection`](preselection.md) Step 5. |
| Activer Valkey `${valkey_enabled}` | Swarm, Proxmox | Pré-sélection (Laya) | `true`, `false`. Application qui utilise Redis ou Valkey : dans les deux cas, le Homelab possède **déjà** un Valkey mutualisé : ne pas le recréer, s'y connecter (règle de la skill `docker-composer`). |
| Secrets et variables Vault `${vault}` | Déductible | Pré-sélection | **Noms, catégorie et état uniquement, jamais de valeur** : [`preselection`](preselection.md) Step 6. |
| Icône `icons` | Swarm | Cadrage | Nom de la stack par défaut. Voir « Détail : Terraform ». |
| Éditeur `publisher` | `oidc` | Cadrage | Documentation officielle de l'application. Voir « Détail : Terraform ». |

**Un seul message de confirmation**, au format [`output-format`](../../protocols/output-format.md) §4 : le Tech Lead propose en bloc les paramètres d'origine **Cadrage** (`${oidc_params}` si `oidc`, `icons`, `publisher`) avec les lignes de `preselection.json`, ainsi que le **mode d'exécution** de la Production (`gated` par défaut, ou `autonome`), et attend la confirmation ou correction de l'humain.

**Sources et intégrations retenues** : le même message porte un bloc par source, avec tous les champs requis et le risque connu du jeton ou de l'accès réseau : [`sources-integrations`](../../protocols/sources-integrations.md) (source unique). Aucune question à part.

**Gate d'ouverture fusionné** : si ces valeurs ont été validées avec la proposition initiale (gate d'ouverture fusionné), les reprendre sans redemander et passer au Step 4. Aucun message de confirmation du Cadrage.

### Détail : Terraform

Variables de `config.tfvars` (format : skill `configuration-applications`). Les demander ici évite un gate en Production. Les tableaux `kuma_*` découlent de `kuma_level` : ne pas les demander.

Une décision par paramètre d'origine **Cadrage** : la valeur est une proposition, jamais une validation implicite, présentée avec sa source.

- `icons` : `python3 "$CORE_HOME/homelab/scripts/terraform_defaults.py" --work-dir "${WORK_DIRECTORY}" --stack <stack>`. Il renvoie `valeur` et `source`, reprises telles quelles. Nom présent dans [dashboard-icons](https://github.com/homarr-labs/dashboard-icons), sinon alternative proposée.
- `publisher` : éditeur donné par la documentation officielle. Introuvable : `À fournir : éditeur de l'application`.
- Script en échec (code 2) ou `valeur` nulle : `aucune — <source>`, jamais une valeur inventée. Une valeur `À fournir` est une dépendance (section suivante).
- Paramètre non requis par `auth_type` : absent de `parametres.json`.

### Dépendances entre paramètres

Avant de poser le message, le Tech Lead identifie les paramètres qui **dépendent d'une valeur que seul l'humain détient** (nom d'un groupe ou d'un mapping Authentik, rôle admin, valeur de `main_group`…).

- Chacun est présenté **dans la même décision** que la valeur dont il dépend, avec la valeur demandée en toutes lettres (« à fournir : nom exact du mapping »).
- Il **n'est pas validé sans elle** (règle : [`conductor.md`](../../conductor.md), « Élément dépendant d'une valeur manquante »).
- Valeur non fournie : l'élément et ses dérivés (scope, variable Vault, action humaine) sont retirés ensemble plutôt que livrés incomplets.

Une valeur déjà définie ou validée à l'Idéation est reprise sans redemander. L'écriture des clés Vault est proposée au gate final, sur un « oui » explicite.

### Step 2 — Type d'authentification

`${auth_type}` est **optionnel** (non bloquant). Source unique de la règle de sélection : le contrat Laya [`auth-preselection`](../../../scripts/decisions/auth-preselection/). Le Tech Lead reprend la valeur de `preselection.json` et ne la recalcule pas.

> **SAML / LDAP non supportés.** Ces deux types ne sont implémentés ni côté middlewares Traefik ni côté template Terraform, et ne sont jamais recommandés, même si la règle Laya les renvoie. Si une stack requiert SAML ou LDAP : **demander à l'humain**.

### Step 3 — Paramètres OIDC (si `${auth_type}` = `oidc`)

Le Tech Lead **déduit** les paramètres OIDC au lieu de les demander, puis les présente pour **une validation globale unique** (Keep / Modify / Redo) :

| Paramètre | Valeur déduite par défaut |
| --- | --- |
| IdP | **Authentik**, seul IdP OIDC du Homelab. Ne pas demander l'IdP ni son URL d'émetteur : le client est créé par le Terraform (`oauth[]`). |
| Nom du client | `${stack_name}` |
| Redirect URI | Chemin de callback issu de la **documentation officielle** de l'application (ex. `/oauth2/callback`, `/authorization-code/callback`), préfixé par `https://${fqdn}` — dépend donc de `${fqdn}` (déduit au Step 1) |
| Scopes | Ceux requis par la documentation officielle ; à défaut `openid profile email` |

Règles :

- Si la documentation officielle ne permet pas de déterminer le chemin de callback ou les scopes → **demander à l'humain** pour cette valeur uniquement ; jamais d'invention.
- **Aucun secret** ([`governance-security.md`](../../protocols/governance-security.md) § « Aucun secret ») ; il relève de Vault (proposé dans `${vault}`, voir Step 1).
- La règle d'auto-sélection (Step 2) est un invariant (SEC-1) : ce Step ne fait que renseigner les paramètres une fois `oidc` retenu.
- Mapping vers le Terraform : `oauth[]` et `allowed_redirect_uris[][]` (voir la skill `configuration-applications`).

### Step 3 bis — Capter les candidats

Lire la réponse par `gate.py parse` et consigner chaque ligne `candidats` sur l'issue. Signature de chaque ligne `decision` : nom du paramètre en minuscules et tirets (`fqdn`, `storage`, `icons`, `mode-execution`…) ; `stage: required-parameters-collection`, ou `stage: preselection` pour une ligne de `preselection.json` (verdict Laya : [`preselection`](preselection.md) Step 8). Les lignes qui portent une clé Vault sont `secret: true`. Règle : [`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles ».

### Step 4 — Écrire `parametres.json`

Après la confirmation de l'humain (gate fusionné : fichier déjà écrit avant le gate, à mettre à jour après chaque `Modify`), écrire les paramètres retenus — noms, catégories et états des clés Vault, jamais une valeur — dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/parametres.json`. Format et règles : sensor [`required-parameters`](../../../sensors/sensors/required-parameters.md).

## Sensors

Outputs: `parametres.json` dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/` (artefact `parametres_requis_complets`) + `${auth_type}` figé. Frontière **Cadrage → Production** : voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: `required-parameters` (gate — **bloquant sur `new-stack` / `infra-terraform`**).

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (paramètres par défaut par stack, réseau Traefik conventionnel) captés à l'arbitrage (Step 3 bis), remontés **en fin de workflow**, dans un message séparé. La règle d'auto-sélection d'authentification est un **invariant** (non abaissable — SEC-1).
