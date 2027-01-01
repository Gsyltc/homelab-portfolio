---
slug: required-parameters-collection
phase: cadrage
execution: ALWAYS
condition: "Always executes pour une stack (`domaine_detecte` = stack), hors scope `service-version-update`"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: granular
produces: [parametres_requis_complets, scope_confirme, auth_type_fige_ou_reporte]
consumes: [{artifact: domaine_detecte, required: true}, {artifact: scope_propose, required: true}, {artifact: axes_proposes, required: true}, {artifact: preselections, required: true}, {artifact: scope_confirme, required: false}, {artifact: arbitrage_swarm_proxmox, required: false}, {artifact: elements_deduits_ideation, required: false}, {artifact: label_cible_pose, required: false}]
requires_stage: [stack-detection, scope-detection, intent-scope-approval, preselection]
sensors: [required-parameters]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Domaine détecté (stack), scope et axes proposés ou confirmés, éléments déduits de l'Idéation, `preselection.json` (stage `preselection`)"
outputs: "parametres.json (paramètres requis complets et valides, sensor rendu avant le message) + `auth_type` figé ou arbitré par l'humain (clé de `parametres.json`) + scope confirmé"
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
| Exposition `cloudflare_dns_nb` | Swarm, Proxmox | Pré-sélection | Nombre d'hôtes publics, `0` = non exposé : [`preselection`](preselection.md) Step 4. |
| Supervision `kuma_enabled` | Facultatif | Défaut `true` | `false` seulement si l'humain le précise. Jamais une question. |
| Dispense d'Authentik `authentik_mandatory` | Authentification `local` | Cadrage | `false` si `auth_type` = `local`, absent sinon. |
| Service base de données `${database_service}` | Optionnel | Pré-sélection (Laya) | `postgres`, `mysql`, `mariadb`, `mongodb`, `none`. |
| Réseau Traefik `${traefik_network}` | Déductible | Pré-sélection | [`preselection`](preselection.md) Step 3. |
| Criticité Uptime Kuma `kuma_level` | Si `kuma_enabled` = `true` | Pré-sélection (Laya) | `FATAL`, `ERROR`, `WARN`, `INFO`. |
| Groupe Authentik principal `main_group` | `forwardauth`, `oidc` | Pré-sélection (Laya) | Un groupe défini par le stage. |
| Groupe additionnel `oauth_additionnal_mapping` | `oidc`, facultatif | Pré-sélection (Laya, mode choix) | Un groupe proposé par Laya parmi les groupes du stage autres que `main_group`, ou aucun. Sans choix : clé absente de `parametres.json`. |
| Paramètres OIDC `${oidc_params}` | Déductible (`oidc`) | Cadrage | IdP, nom du client, redirect URI, scopes. Voir Step 3. |
| Stockage `${storage}` | Déductible | Pré-sélection | [`preselection`](preselection.md) Step 5. |
| Activer Valkey `${valkey_enabled}` | Swarm, Proxmox | Pré-sélection (Laya) | `true`, `false`. Application qui utilise Redis ou Valkey : dans les deux cas, le Homelab possède **déjà** un Valkey mutualisé : ne pas le recréer, s'y connecter (règle de la skill `docker-composer`). |
| Secrets et variables Vault `${vault}` | Déductible | Pré-sélection | **Noms, catégorie et état uniquement, jamais de valeur** : [`preselection`](preselection.md) Step 6. |
| Version de l'image `${VERSION}` | Swarm (compose produit) | Cadrage | Dernière version stable de la documentation officielle, avec sa source. Voir Step 4. |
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
- `vault` : liste de `preselection.json` ([`preselection`](preselection.md) Step 6), complétée des clés induites par ce stage (client secret si `oidc`). **Noms, catégories et états uniquement, jamais une valeur**, hors clé de version.
- **Clé de version** (`VERSION`, ou `VERSION_<NOM_DU_SERVICE>` pour un service à version distincte), dans `vault.variables`, catégorie `variable`, état `renseigne`.
  - Valeur : la version de l'image, non secrète, consignée dans `valeur` (seule valeur de `parametres.json`).
  - Source : documentation officielle (dernière version stable), citée avec la proposition.
  - Stack existante : version de la clé en place dans Vault (lecture seule) ; à défaut, tag d'image du compose en cours.
  - Jamais `latest`.
  - Empreinte : `vault-create-version-key.sh --print-digest` (skill `homelab-vault-access`), montrée avec la ligne `version` et consignée sur l'issue à la réponse. Elle lie l'écriture à la version validée.
- **Valeurs Vault inconnues** : pour chaque clé `a_renseigner`, la proposition déduite de la documentation officielle ou des conventions du Homelab, avec sa source ; à défaut, `à définir`. Jamais une valeur inventée ni devinée.
- **Sources et intégrations retenues** : un bloc par source, avec tous les champs requis et le risque connu du jeton ou de l'accès réseau : [`sources-integrations`](../../protocols/sources-integrations.md) (source unique). Aucune question à part.

### Step 5 — Terraform

Variables de `config.tfvars` (format : skill `configuration-applications`). Les demander ici évite un gate en Production. Les tableaux `kuma_*` découlent de `kuma_level` : ne pas les demander.

- `cloudflare_dns_nb` : ligne `exposition` validée de `preselection.json`, écrite en entier dans `terraform`. Un `Corriger` vers une valeur non proposée se reporte d'abord dans la section `exposition`.
- `kuma_enabled` : absent de `parametres.json` quand il vaut `true`. Sur demande explicite : `false`, sans `kuma_level`.
- `kuma_notification_names` : `nodered` par défaut, sauf indication contraire de l'humain. Jamais une question.
- `authentik_mandatory` : `false` quand `auth_type` = `local`, exposé ou non, en « Paramètres déduits ».
- `auth_source` (clé de premier niveau) : quand `auth_type` = `local`, la documentation ou la route en place qui l'atteste.
- Un service exposé sans aucune authentification n'est pas conforme : proposer `cloudflare_dns_nb` = `0` ou une authentification.
- Stack exposée : `auth_type` est toujours renseigné, lu dans la configuration en place pour une stack existante, y compris sous `infra-terraform`.

Une décision par paramètre d'origine **Cadrage** : la valeur est une proposition, jamais une validation implicite, présentée avec sa source.

- `icons` : `python3 "$CORE_HOME/homelab/scripts/terraform_defaults.py" --work-dir "${WORK_DIRECTORY}" --stack <stack>`. Il renvoie `valeur` et `source`, reprises telles quelles. Nom présent dans [dashboard-icons](https://github.com/homarr-labs/dashboard-icons), sinon alternative proposée.
- `publisher` : éditeur donné par la documentation officielle. Introuvable : `À fournir : éditeur de l'application`.
- Script en échec (code 2) ou `valeur` nulle : `aucune — <source>`, jamais une valeur inventée. Une valeur `À fournir` est une dépendance (Step 6).
- Paramètre non requis par `auth_type` : absent de `parametres.json`.

### Step 6 — Dépendances entre paramètres

Identifier les paramètres qui **dépendent d'une valeur que seul l'humain détient** (nom d'un groupe ou d'un mapping Authentik, rôle admin, valeur de `main_group`…).

- Chacun est présenté **dans la même décision** que la valeur dont il dépend, avec la valeur demandée en toutes lettres (« à fournir : nom exact du mapping »).
- Il **n'est pas validé sans elle** (règle : [`conductor.md`](../../conductor.md), « Élément dépendant d'une valeur manquante »).
- Valeur non fournie : l'élément et ses dérivés (scope, variable Vault, action humaine) sont retirés ensemble plutôt que livrés incomplets.

L'écriture des clés Vault est proposée à la validation humaine, sur un « oui » explicite. La clé de version fait exception : sa valeur est validée ici, puis écrite sans question ([`version-key-write`](../deploiement/version-key-write.md)).

### Step 7 — Écrire `parametres.json`

Écrire les paramètres déduits et proposés — noms, catégories et états des clés Vault, jamais une valeur (hors la valeur de la clé de version) — dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/parametres.json`. Format et règles : sensor [`required-parameters`](../../../sensors/sensors/required-parameters.md).

### Step 8 — Contrôler par le sensor

Avant tout message :

```bash
python3 "$CORE_HOME/homelab/scripts/sensor.py" --root "${WORK_DIRECTORY}" fire required-parameters --scope <scope> --path "${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/parametres.json"
```

- Écart : corriger `parametres.json` (Steps 1 à 7), relancer. **Bloquant** sur `new-stack` / `infra-terraform` : aucun message tant que le verdict n'est pas conforme.
- `⛔ indisponible` : jamais lu comme conforme ; le dire dans le message.
- Le verdict devient la ligne `sensor` du message (`gate.py render`, [`output-format`](../../protocols/output-format.md) §2). La complétude est contrôlée par le sensor, jamais en prose.

### Step 9 — Présenter le message

**Un seul message de confirmation** : gate `parametres`, type `granular`, format [`output-format`](../../protocols/output-format.md) §4. Ordre :

1. **Éléments déduits de l'Idéation** (première ligne) : si le gate léger n'a pas été posté, reprendre `elements_deduits_ideation` (intention, scope, axes, cible) avec leur source. Chaque ligne est validée séparément, aucun accord implicite. Gate léger posté : rien à reprendre.
2. Lignes de `preselection.json`, puis paramètres d'origine **Cadrage** (`${oidc_params}` si `oidc`, `icons`, `publisher`).
3. Blocs « Sources et intégrations » (Step 4), puis « Paramètres déduits », « Valeurs Vault » et « Actions humaines à réaliser » ([`output-format`](../../protocols/output-format.md) §4).
4. Dépendances (Step 6) dans la décision de la valeur dont elles dépendent.

Les valeurs déjà validées au gate léger sont reprises sans redemander. Le message ne livre aucune valeur Vault, hors la version de l'image, présentée comme paramètre du Cadrage (ligne `version`), et porte le verdict du sensor (Step 8).

### Step 10 — Lire les réponses, capter les candidats et consigner les verdicts Laya

1. Lire la réponse par `gate.py parse` et consigner chaque ligne `candidats` sur l'issue. Signature de chaque ligne `decision` : nom du paramètre en minuscules et tirets (`fqdn`, `storage`, `icons`…) ; `stage: required-parameters-collection`, ou `stage: preselection` pour une ligne de `preselection.json`. Les lignes qui portent une clé Vault sont `secret: true`, sauf la ligne `version` (`secret: false`). Règle : [`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles ».
2. Pour chaque ligne de `preselection.json` pré-sélectionnée par Laya (`auth`, `database`, `kuma`, `groupe`, `valkey`), skill `laya`, journal : consigner le verdict de l'humain (`accepter`, `corriger` ou `rejeter`) avec la tâche, la stack, la décision et, pour `corriger`, la valeur retenue. Le service est déjà arrêté ([`preselection`](preselection.md) Step 2) : le journal n'en a pas besoin.
   - `corriger` exige la valeur retenue. Un nouveau verdict remplace le précédent. Aucune ligne Laya : rien à consigner.
   - Rapport de scoring à 20 verdicts : [`rules-capitalization`](../deploiement/rules-capitalization.md) Step 1.

### Step 11 — Mettre à jour et passer le gate

1. Appliquer chaque `Corriger` ou `Rejeter` à `parametres.json` (rejet : élément retiré ; nécessaire ou ligne `intention` : [`conductor`](../../conductor.md), « La boucle aux gates »), puis relancer le sensor (Step 8). Un `Corriger` de `auth`, `database` ou `fqdn` recalcule les clés Vault induites ([`preselection`](preselection.md) Step 6), à présenter à l'humain (nom, catégorie, état). Un `Corriger` de la cible ou du scope reprend [`preselection`](preselection.md) aux sections concernées avant la réécriture.
2. Re-présenter les lignes `a_representer` dans le même gate, avec leur identifiant. Une valeur nouvelle exigée par une alternative retenue (ex. nom de mapping) est une nouvelle ligne.
3. Toutes les lignes tranchées : produire `parametres_requis_complets` (dont `auth_type`, figé ou arbitré par l'humain) et `scope_confirme`. Gate léger posté : `scope_confirme` est repris tel quel.
4. Écrire les actions humaines validées dans `actions-humaines.json` du répertoire de relecture ([`review-directory`](../../protocols/review-directory.md)) : liste JSON de textes, sans valeur, `[]` si aucune.
5. Poursuivre par [`service-adr`](service-adr.md) quand sa condition est vraie.
6. Sortie du Cadrage, après l'ADR : gate `phase2-sortie`, [`homelab/sensors/gates.md`](../../../sensors/gates.md).

## Sensors

Outputs: `parametres.json` dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/` (artefact `parametres_requis_complets`, `auth_type` compris) et `actions-humaines.json` au même endroit. Sortie du Cadrage : gate `phase2-sortie`, voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: `required-parameters` (rendu au Step 8, avant le message ; **bloquant sur `new-stack` / `infra-terraform`**).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : paramètres par défaut par stack, réseau Traefik conventionnel, captés à l'arbitrage (Step 10). La règle d'auto-sélection d'authentification est un **invariant** (non abaissable, SEC-1).
