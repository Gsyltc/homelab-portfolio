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
produces: [parametres_requis_complets, mode_execution_choisi, scope_confirme]
consumes: [{artifact: domaine_detecte, required: true}, {artifact: scope_propose, required: true}, {artifact: axes_proposes, required: true}, {artifact: preselections, required: true}, {artifact: scope_confirme, required: false}, {artifact: arbitrage_swarm_proxmox, required: false}, {artifact: elements_deduits_ideation, required: false}, {artifact: label_cible_pose, required: false}]
requires_stage: [stack-detection, scope-detection, intent-scope-approval, preselection]
sensors: [required-parameters]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Domaine détecté (stack), scope et axes proposés ou confirmés, éléments déduits de l'Idéation, `preselection.json` (stage `preselection`)"
outputs: "parametres.json (paramètres requis complets et valides, sensor rendu avant le message) + `auth_type` figé ou arbitré par l'humain (clé de `parametres.json`) + mode d'exécution choisi + scope confirmé"
---

# Collecte des paramètres requis

## Objectif

Réunir tous les paramètres requis avant de générer quoi que ce soit : déduire, écrire `parametres.json`, le faire contrôler par le sensor, puis présenter un seul message et capter les réponses. **Rien n'est généré tant qu'un paramètre requis manque.**

## Steps

### Step 1 — Entrées et paramètres

**Entrées** :

- `preselection.json` : valeurs de COMMENT du stage [`preselection`](preselection.md), présentées et validées ligne à ligne ici.
- Scope, axes et cible : `scope_confirme` et `arbitrage_swarm_proxmox` si le gate léger d'Idéation a été posté ; sinon `scope_propose`, `axes_proposes` et `elements_deduits_ideation` (intention, scope, axes, cible, avec leur source). Aucun n'est validé à ce stade.

**Origine** :

- **Pré-sélection** : valeur de `preselection.json`.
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
| Icône `icons` | Swarm | Cadrage | Nom de la stack par défaut. Voir Step 5. |
| Éditeur `publisher` | `oidc` | Cadrage | Documentation officielle de l'application. Voir Step 5. |

### Step 2 — Type d'authentification

`${auth_type}` est **optionnel** (non bloquant). Source unique de la règle de sélection : le contrat Laya [`auth-preselection`](../../../scripts/decisions/auth-preselection/). Le Tech Lead reprend la valeur de `preselection.json` et ne la recalcule pas.

> **SAML / LDAP non supportés.** Ces deux types ne sont implémentés ni côté middlewares Traefik ni côté template Terraform, et ne sont jamais recommandés, même si la règle Laya les renvoie. Si une stack requiert SAML ou LDAP : **demander à l'humain**.

### Step 3 — Paramètres OIDC (si `${auth_type}` = `oidc`)

Le Tech Lead **déduit** les paramètres OIDC au lieu de les demander :

| Paramètre | Valeur déduite par défaut |
| --- | --- |
| IdP | **Authentik**, seul IdP OIDC du Homelab. Ne pas demander l'IdP ni son URL d'émetteur : le client est créé par le Terraform (`oauth[]`). |
| Nom du client | `${stack_name}` |
| Redirect URI | Chemin de callback issu de la **documentation officielle** de l'application (ex. `/oauth2/callback`, `/authorization-code/callback`), préfixé par `https://${fqdn}` |
| Scopes | Ceux requis par la documentation officielle ; à défaut `openid profile email` |

Règles :

- Chemin de callback ou scopes indéterminables par la documentation officielle : **demander à l'humain** pour cette valeur uniquement ; jamais d'invention.
- **Aucun secret** ([`governance-security.md`](../../protocols/governance-security.md) § « Aucun secret ») ; il relève de Vault (Step 4).
- La règle d'auto-sélection (Step 2) est un invariant (SEC-1) : ce Step ne fait que renseigner les paramètres une fois `oidc` retenu.
- Mapping vers le Terraform : `oauth[]` et `allowed_redirect_uris[][]` (skill `configuration-applications`).

### Step 4 — Stockage et Vault

- `storage` : repris de `preselection.json` ([`preselection`](preselection.md) Step 5). Ne jamais demander le serveur ni le chemin.
- `vault` : liste de `preselection.json` ([`preselection`](preselection.md) Step 6), complétée des clés induites par ce stage (client secret si `oidc`). **Noms, catégories et états uniquement, jamais une valeur.**
- **Valeurs Vault inconnues** : pour chaque clé `a_renseigner`, la proposition déduite de la documentation officielle ou des conventions du Homelab, avec sa source ; à défaut, `à définir`. Jamais une valeur inventée ni devinée.
- **Sources et intégrations retenues** : un bloc par source, avec tous les champs requis et le risque connu du jeton ou de l'accès réseau : [`sources-integrations`](../../protocols/sources-integrations.md) (source unique). Aucune question à part.

### Step 5 — Terraform

Variables de `config.tfvars` (format : skill `configuration-applications`). Les demander ici évite un gate en Production. Les tableaux `kuma_*` découlent de `kuma_level` : ne pas les demander.

Une décision par paramètre d'origine **Cadrage** : la valeur est une proposition, jamais une validation implicite, présentée avec sa source.

- `icons` : `python3 "$CORE_HOME/homelab/scripts/terraform_defaults.py" --work-dir "${WORK_DIRECTORY}" --stack <stack>`. Il renvoie `valeur` et `source`, reprises telles quelles. Nom présent dans [dashboard-icons](https://github.com/homarr-labs/dashboard-icons), sinon alternative proposée.
- `publisher` : éditeur donné par la documentation officielle. Introuvable : `À fournir : éditeur de l'application`.
- Script en échec (code 2) ou `valeur` nulle : `aucune — <source>`, jamais une valeur inventée. Une valeur `À fournir` est une dépendance (Step 7).
- Paramètre non requis par `auth_type` : absent de `parametres.json`.

### Step 6 — Mode d'exécution

Source unique du mode d'exécution de la Production : `mode_execution_choisi`. Options proposées dans le message unique :

- **gated** *(défaut)* : validation granulaire à chaque étape de production.
- **autonome jusqu'au prochain point de synchronisation** : validation granulaire regroupée en un point de synchronisation, l'humain validant en bloc, **toujours choix par choix**.

Règles :

1. Réponse consignée sur l'issue, **jamais présumée** : pas de réponse ⇒ `gated`.
2. Un nouveau lot **re-pose** la question.
3. Stages concernés : `terraform-configuration`, `docker-compose-creation`, `quality-assurance`, `central-quality-control`.
4. Non concernés, identiques dans les deux modes : halt-and-ask ([`stage-protocol`](../../protocols/stage-protocol.md) § Halt-and-ask), arrêt sécurité de `security-delegation`, validation humaine granulaire finale (`human-granular-validation`).

### Step 7 — Dépendances entre paramètres

Identifier les paramètres qui **dépendent d'une valeur que seul l'humain détient** (nom d'un groupe ou d'un mapping Authentik, rôle admin, valeur de `main_group`…).

- Chacun est présenté **dans la même décision** que la valeur dont il dépend, avec la valeur demandée en toutes lettres (« à fournir : nom exact du mapping »).
- Il **n'est pas validé sans elle** (règle : [`conductor.md`](../../conductor.md), « Élément dépendant d'une valeur manquante »).
- Valeur non fournie : l'élément et ses dérivés (scope, variable Vault, action humaine) sont retirés ensemble plutôt que livrés incomplets.

L'écriture des clés Vault est proposée au gate final, sur un « oui » explicite.

### Step 8 — Écrire `parametres.json`

Écrire les paramètres déduits et proposés — noms, catégories et états des clés Vault, jamais une valeur — dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/parametres.json`. Format et règles : sensor [`required-parameters`](../../../sensors/sensors/required-parameters.md).

### Step 9 — Contrôler par le sensor

Avant tout message :

```bash
python3 "$CORE_HOME/homelab/scripts/sensor.py" --root "${WORK_DIRECTORY}" fire required-parameters --path "${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/parametres.json"
```

- Écart : corriger `parametres.json` (Steps 1 à 8), relancer. **Bloquant** sur `new-stack` / `infra-terraform` : aucun message tant que le verdict n'est pas conforme.
- `⛔ indisponible` : jamais lu comme conforme ; le dire dans le message.
- Le verdict devient la ligne `sensor` du message (`gate.py render`, [`output-format`](../../protocols/output-format.md) §2). La complétude est contrôlée par le sensor, jamais en prose.

### Step 10 — Présenter le message

**Un seul message de confirmation** : gate `parametres`, type `granular`, format [`output-format`](../../protocols/output-format.md) §4. Ordre :

1. **Éléments déduits de l'Idéation** (première ligne) : si le gate léger n'a pas été posté, reprendre `elements_deduits_ideation` (intention, scope, axes, cible) avec leur source. Chaque ligne est validée séparément, aucun Keep implicite. Gate léger posté : rien à reprendre.
2. Lignes de `preselection.json`, puis paramètres d'origine **Cadrage** (`${oidc_params}` si `oidc`, `icons`, `publisher`).
3. Mode d'exécution (Step 6).
4. Blocs « Sources et intégrations » (Step 4), puis « Paramètres déduits », « Valeurs Vault » et « Actions humaines à réaliser » ([`output-format`](../../protocols/output-format.md) §4).
5. Dépendances (Step 7) dans la décision de la valeur dont elles dépendent.

Les valeurs déjà validées au gate léger sont reprises sans redemander. Le message ne livre aucune valeur Vault et porte le verdict du sensor (Step 9).

### Step 11 — Lire les réponses et capter les candidats

Lire la réponse par `gate.py parse` et consigner chaque ligne `candidats` sur l'issue. Signature de chaque ligne `decision` : nom du paramètre en minuscules et tirets (`fqdn`, `storage`, `icons`, `mode-execution`…) ; `stage: required-parameters-collection`, ou `stage: preselection` pour une ligne de `preselection.json` (verdict Laya : [`preselection`](preselection.md) Step 8). Les lignes qui portent une clé Vault sont `secret: true`. Règle : [`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles ».

### Step 12 — Mettre à jour et passer le gate

1. Appliquer chaque `Modify` ou `Redo` à `parametres.json`, puis relancer le sensor (Step 9). Un `Modify` de `auth`, `database` ou `fqdn` recalcule les clés Vault induites ([`preselection`](preselection.md) Step 6). Un `Modify` de la cible ou du scope reprend [`preselection`](preselection.md) aux sections concernées avant la réécriture.
2. Re-présenter les lignes modifiées dans le même gate, avec leur identifiant.
3. Toutes les lignes validées : produire `mode_execution_choisi`, `parametres_requis_complets` (dont `auth_type`, figé ou arbitré par l'humain) et `scope_confirme`. Gate léger posté : `scope_confirme` est repris tel quel.
4. Sortie du Cadrage : gate `phase2-sortie`, [`homelab/sensors/gates.md`](../../../sensors/gates.md).

## Sensors

Outputs: `parametres.json` dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/` (artefact `parametres_requis_complets`, `auth_type` compris). Sortie du Cadrage : gate `phase2-sortie`, voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: `required-parameters` (rendu au Step 9, avant le message ; **bloquant sur `new-stack` / `infra-terraform`**).

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (paramètres par défaut par stack, réseau Traefik conventionnel) captés à l'arbitrage (Step 11), remontés **en fin de workflow**, dans un message séparé. La règle d'auto-sélection d'authentification est un **invariant** (non abaissable — SEC-1).
