# Changelog — homelab-assistant

Format basé sur [Keep a Changelog](https://keepachangelog.com/) ; versionnage
[SemVer](https://semver.org/).

## [Non publié]

### Changed
- **Skill `kestra-connexion-homelab`** (HOM-914) : `HOMELAB_DOMAIN` dans l'environnement de l'agent, lancement direct sans `vault-run.sh`, mécanisme d'authentification, lecture des 302/401/403 et résultat de référence. `plugin.json` passe en `1.9.1`.
- **Skill `kestra-connexion-homelab`** (HOM-914) : à défaut de `AUTHENTIK_APP_USER` / `AUTHENTIK_APP_PASSWORD`, l'identité de l'agent (`AGENT_OIDC_USERNAME` / `AGENT_OIDC_APP_PASSWORD`) est utilisée. Ordre fixe, paires non mélangées, aucun second essai.
- **Skill `authentik-read`** (HOM-914) : champs Basic du provider proxy, lecture d'un compte (`--user`) et d'un groupe (`--group`) avec les noms d'attributs seuls, `GET` uniquement. `plugin.json` passe en `1.9.0`.
- **Skills `configuration-applications` et `terraform-qa`** (HOM-860, ADR-0173) : `kuma_enabled`, `authentik_mandatory`, exposition validée au cadrage, `securedLocalAuth` classé en authentification locale ; `terraform-qa` exige les URL en clair et refuse `${SNI}`. `plugin.json` passe en `1.8.0`.

### Added
- **Skill `agent-onboarding`** (HOM-833, ADR-0171) : les Tech Leads créent les agents authentifiés. `provision_agent_accounts.py` (commandes `rights`, `accounts`, `vault-identities`, `onboard`) crée le compte Authentik avec son App Password (clé jamais lue), l'entité, l'alias sur le montage `agent-jwt` et l'appartenance au groupe `gaston-agents`, contrôle les droits avant toute écriture et les demande à l'humain s'ils manquent, relit sur chaque entité son lien au groupe `gaston-agents` (échec s'il est absent), puis rappelle les étapes manuelles (App Password renseigné à la main, variables d'environnement, secret de l'agent). `provision` et `setup` restent humains. Tests hors ligne. `plugin.json` passe en `1.7.0`. Après la fusion : import de la skill dans le workspace, rattachement au Tech Lead et variable `VAULT_JWT_ACCESSOR`.

### Changed
- **`homelab-vault-access` 1.6.1** (HOM-839, ADR-0169) : la référence d'écriture de la clé de version couvre la remise de l'ancien numéro sur abandon écrit et ne dit plus que le « oui » autorise le déploiement Kestra.

### Added
- **Skill `kestra-connexion-homelab`** (HOM-837) : versionnée dans le dépôt depuis la version du workspace et adaptée à Authentik (Basic du compte de service à chaque requête, à la place de `KESTRA_BASIC_AUTH`). Script de vérification en lecture seule `kestra_check.py`, tests hors ligne, interdiction de lire la source des flux, `mode=plan` soumis à la double validation. `plugin.json` passe en `1.6.0`.

### Changed
- **Skill `configuration-applications`** (HOM-785) : la variable facultative de notification Uptime Kuma devient la liste `kuma_notification_names`.

### Changed
- **Skill `uptime-kuma-read` : Kuma sans authentification** (HOM-785, ADR-0164 amendée). Sans `UPTIME_KUMA_USERNAME` ni `UPTIME_KUMA_PASSWORD`, aucun événement n'est émis ; un seul des deux est refusé et nommé.

### Added
- **Skills `authentik-read` et `uptime-kuma-read`** (HOM-785, ADR-0164) : lecture seule d'Authentik (API v3, `GET` seuls, aucun secret client restitué) et d'Uptime Kuma (Socket.IO, seul l'événement `login` émis). Bibliothèque standard, tests hors ligne. `plugin.json` passe en `1.5.0`.
- **Skill `pfsense-apex-aliases`** (HOM-570) : ajout et suppression d'aliases sur l'entrée apex (`host: ""`) du DNS Resolver via l'API officielle Netgate Nexus. URL et jeton externalisés (`PFSENSE_NEXUS_URL`, `PFSENSE_JWT` : base64 `user:password` → `POST /api/login`, ou JWT Bearer direct), aucun secret codé en dur ni affiché. Sauvegarde préalable obligatoire de `config` en JSON `0600` hors dépôt, read-modify-write sérialisé par `flock`, `POST .../services/dnsresolver` + `apply`. Trois sensors déterministes (`sensors/`, stdlib, verdicts `✅/⚠️/⛔`) : `apex-config-backup` (bloquant, pré-écriture), `apex-alias-state` (bloquant, présence/absence, intégrité de l'apex et des autres overrides, `dirty_subsystems` vide), `apex-alias-dns` (advisory, `--dns-strict` → bloquant). Rollback automatique de la sauvegarde si une écriture ou un sensor bloquant échoue, avec re-vérification. CLI `backup`/`add`/`delete`/`verify`/`rollback`, `--dry-run`, référence `references/api-nexus.md`, 7 tests hors ligne. `plugin.json` passe en `1.4.0`.

### Fixed
- **Détection de stack : recherche sous `${WORK_DIRECTORY}` uniquement** (HOM-298). `stack-detection` impose la résolution préalable de `${WORK_DIRECTORY}` et interdit de chercher dans le checkout du workflow (`$CORE_HOME`) ; variable non résolue → `blocked` + question à l'humain. Rappel ajouté au Tech Lead Homelab.

### Changed
- **Skills `docker-composer` et `configuration-applications`** (HOM-760) : lancer les outils de formatage et de lint fournis avant de rendre un fichier.
- **Skills : section `## Workflow` ajoutée** (HOM-518). Les 6 skills du plugin reçoivent une checklist `- Step N: …` (règle HOM-512, skill `skill-authoring`). Aucun changement de comportement ; `scripts/validate_skill_workflow.py --strict` passe.
- **`README.md`** (HOM-505) : l'Agent de notifications est défini dans `common/agents/`, non plus `core/`.
- **`homelab-vault-access` — écriture des clés d'une nouvelle stack** (HOM-342). Les clés `humain`
  sont écrites avec une valeur déduite validée par l'humain (sans marqueur) ; le préfixe `to_change`
  est réservé aux clés `generable` ; création seule. Trois écritures encadrées au total. Voir
  `decisions/0057-…`. `README.md` : mapping Vault et arbre des skills alignés (ajout `terraform-qa`).
- **Clés de version par service dans Vault** (HOM-297). Pour une stack docker compose à plusieurs
  services à versions distinctes, une clé `VERSION_<NOM_DU_SERVICE>` par service remplace la clé
  unique `VERSION` (qui reste valable si les versions sont communes). Skill `homelab-vault-access`
  (écriture read-modify-write paramétrée par `$VERSION_KEY`), scope `service-version-update` (nouvelle
  § convention) et stages `version-impact-analysis` / `version-update-application` alignés.

### Added
- **Contrôle bloquant `vault-placeholder-absent` avant le déploiement** (HOM-343). Contrôle par clé
  de stack (présente, non vide, différente de `-`, sans `to_change`) ; Vault injoignable, 403 et 404
  sur un montage attendu bloquent ; sortie limitée au nom de la clé et à un motif. Voir
  `decisions/0058-…` et `decisions/0059-…`.
- **Paramètres OIDC déduits au cadrage** (HOM-308). `required-parameters-collection` : nouveau paramètre `${oidc_params}` (IdP Authentik, client = `${stack_name}`, redirect URI depuis la doc officielle et `${fqdn}`, scopes), proposé en validation globale unique ; aucun secret. Invariant `oidc → forwardauth → local` inchangé (SEC-1).
- **Skill `homelab-vault-access` — écriture encadrée de la clé `VERSION`** (parcours
  `service-version-update`, HOM-263). Nouvelle **Étape 3** : écriture en read-modify-write de la
  **seule** clé `VERSION` du montage `env_variables/data/<service>`, préservant toutes les autres
  clés ; corps POST via stdin (jamais en argument visible), vérification sans divulgation, token
  révoqué en fin. C'est le **seul** cas d'écriture autorisé de la skill (jamais le montage
  `services/`, jamais une autre clé), gardé par le **gate léger unique (A1)** du stage
  `version-update-application`. `description` du front-matter mise à jour en conséquence ; règle
  de sécurité ABSOLUE n° 7 ajoutée (écriture = exception unique). Voir `decisions/0044-…`.
- Skill `terraform-qa` — vérification adversariale d'une configuration Terraform
  (`.tf`/`.tfvars`) : structure HCL, conformité au template de stack, cohérence
  des variables (dont `cloudflare_dns_nb`), absence de `${SNI}` et de secret en
  clair, absence d'exécution Terraform. Skill agnostique du workflow (voir
  `decisions/0028-…`). Rattaché à l'agent **Analyste QA** dans le cadre de la
  réorganisation du workflow (`decisions/0027-…`). Ligne ajoutée au mapping des
  skills de `README.md`.

### Changed
- **Renommage `QA Docker` → `Analyste QA`** dans le mapping des skills de
  `README.md` : l'agent QA couvre désormais les livrables Docker Compose **et**
  Terraform (skill `terraform-qa` en plus de `docker-composer` /
  `dockerfile-validator`). Voir `decisions/0027-…` (réorganisation Phase 3 :
  Terraform avant compose, QA élargi au Terraform).

## [1.0.0]

### Added
- Manifeste `plugin.json` conforme Agent Plugins v1.0.0 (schéma fermé :
  `$schema` + `name` + métadonnées autorisées uniquement).
- `mcp.json` avec `mcpServers: {}` (aucun serveur MCP homelab confirmé — voir
  `README.md`).
- 5 skills homelab sous `skills/`, chacun avec un `SKILL.md` conforme Agent
  Skills et ses fichiers annexes :
  - `configuration-applications` (+ `references/`)
  - `docker-composer` (+ `references/`)
  - `dockerfile-validator` (+ `scripts/`, `references/`, `examples/`, `tests/`)
  - `homelab-vault-access`
  - `traefik-manager-read`
- `README.md` documentant le mapping des skills (par **fonction** d'agent), le
  statut MCP et les règles de sécurité.

### Changed (corrections HOM-147 — cohérence workflow ↔ skills)
- **A2** — Retrait de **SAML** et **LDAP** de la sélection d'authentification
  (skill `configuration-applications` : `SKILL.md`, `references/authentification.md`,
  `references/template-stack.md`). Ordre ramené à `oidc → forwardauth → local`.
  Décision et actions de ré-intégration tracées dans `decisions/0024-…`.
- **A4** — Note ajoutée à `docker-composer/references/network.md` : `${SNI}`
  autorisée dans les labels compose, **interdite** dans les livrables Terraform.
- **A5 / A6** — La skill `docker-composer` est déclarée **source unique** de la
  règle des services mutualisés (Traefik/Redis-Valkey/PostgreSQL) et de la liste
  des réseaux Traefik ; le workflow la référence au lieu de la réénoncer.
- **A7** — `dockerfile-validator` : périmètre précisé (stacks *build-from-source*
  uniquement).

### Removed
- **A3** — La skill `ntfy-notifications` n'est **plus** embarquée ici : elle est
  **mutualisée** et conservée dans le plugin `general-purpose-assistant` (son
  porteur, l'Agent de notifications, est un agent partagé `core/`).

### Security
- Aucun secret committé : tous les identifiants (Vault AppRole, clé API Traefik)
  sont référencés via variables d'environnement, jamais leurs valeurs.
