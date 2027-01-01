# homelab-assistant

Plugin conforme à **Agent Plugins v1.0.0** regroupant les skills DevOps/Homelab
de l'espace de travail. Il permet à un agent d'accompagner les tâches courantes
du homelab : configuration de stacks (Terraform), génération de
`docker-compose.yml`, validation de Dockerfile (stacks *build-from-source*),
accès aux secrets Vault, connexion à Kestra et lecture de l'état Traefik.

La skill de notifications `ntfy-notifications` est **mutualisée** et n'appartient
pas à ce plugin : elle est conservée dans le plugin `general-purpose-assistant`
(voir CHANGELOG).

## Structure (Agent Plugins v1.0.0)

```text
plugins/homelab-assistant/
├── plugin.json          # manifeste racine ($schema + name, schéma fermé)
├── mcp.json             # config MCP (mcpServers vide — voir « MCP » ci-dessous)
├── CHANGELOG.md
├── README.md
└── skills/
    ├── agent-onboarding/             # SKILL.md + scripts/ + references/ + tests/
    ├── authentik-read/               # SKILL.md + scripts/ + tests/
    ├── configuration-applications/   # SKILL.md + references/
    ├── docker-composer/              # SKILL.md + references/
    ├── dockerfile-validator/         # SKILL.md + scripts/ + references/ + examples/ + tests/
    ├── homelab-vault-access/         # SKILL.md
    ├── kestra-connexion-homelab/     # SKILL.md + scripts/ + tests/
    ├── pfsense-apex-aliases/         # SKILL.md + scripts/ + sensors/ + references/
    ├── terraform-qa/                 # SKILL.md + references/
    ├── traefik-manager-read/         # SKILL.md
    └── uptime-kuma-read/             # SKILL.md + scripts/ + tests/
```

Chaque dossier immédiat sous `skills/` contient un `SKILL.md` conforme à la
spécification [Agent Skills](https://agentskills.io/specification) (frontmatter
`name` + `description`, puis corps Markdown). Le champ `name` du frontmatter
correspond au nom du dossier. La conformité est vérifiée par le validateur
officiel `skills-ref` — `scripts/validate_skills.sh` à la racine du dépôt,
également exécuté par le hook `pre-commit` et la CI GitHub Actions.

## Skills exportés (mapping)

| Skill | Fonction (rôle utilisateur) | Contenu annexe |
|---|---|---|
| `agent-onboarding` | Tech Lead Homelab — création d'agents authentifiés : compte de service Authentik, entité, alias et groupe Vault, rappels des étapes manuelles (ADR-0171). Contrôle des droits avant écriture, `provision` réservé à l'humain | `scripts/`, `references/`, `tests/` |
| `authentik-read` | Tech Lead Homelab — lecture seule d'applications, de comptes et de groupes Authentik (contrôle post-déploiement, diagnostic d'accès) | `scripts/`, `tests/` |
| `uptime-kuma-read` | Tech Lead Homelab — lecture seule des moniteurs Uptime Kuma (contrôle post-déploiement) | `scripts/`, `tests/` |
| `configuration-applications` | Spécialiste Terraform — configuration des stacks (`.tf`/`.tfvars`) | `references/` (authentification, criticités Kuma, domaines, template) |
| `docker-composer` | Spécialiste Docker / Analyste QA — génération de `docker-compose.yml` | `references/` (network, template ; tag d'image `${VERSION}`) |
| `dockerfile-validator` | Analyste QA — lint/audit/scan de Dockerfile (stacks *build-from-source* uniquement) | `scripts/`, `references/`, `examples/`, `tests/` |
| `terraform-qa` | Analyste QA — vérification adversariale d'une configuration Terraform (`.tf`/`.tfvars`) | `references/` (cloudflare-dns-nb) |
| `homelab-vault-access` | Spécialiste Docker / Analyste QA / Spécialiste Terraform — accès Vault (AppRole), lecture seule sauf quatre écritures encadrées : les clés de version `VERSION` / `VERSION_<NOM_DU_SERVICE>` (mise à jour d'un service), ces mêmes clés à la création seule sur la version validée au Cadrage (ADR-0111, sans question), les clés `generable` d'une nouvelle stack préfixées `to_change` et les clés `humain` à valeur déduite validée (ADR-0057, sur « oui » explicite) | — |
| `kestra-connexion-homelab` | Spécialiste Kestra — accès à Kestra à travers Authentik (vérification en lecture seule, règles de lancement de `deploy_stack`) | `scripts/`, `tests/` |
| `traefik-manager-read` | Tech Lead / Spécialiste Docker / Analyste QA / Architecte sécurité — lecture Traefik Manager | — |
| `pfsense-apex-aliases` | Ajout / suppression d'aliases sur l'entrée apex du DNS Resolver Netgate Nexus (`PFSENSE_NEXUS_URL`, `PFSENSE_JWT`), sauvegarde préalable, sensors et rollback automatique | `scripts/`, `sensors/` (manifestes + tests), `references/api-nexus.md` |

La skill de notifications (`ntfy-notifications`) est **mutualisée** : son porteur
est l'Agent de notifications, dont la définition est partagée (`common/agents/`). Elle
reste dans le plugin `general-purpose-assistant` et n'est **pas** dupliquée ici.

Les skills non-homelab de l'espace de travail (les 4 skills `investissement-*`
de l'équipe finance et les skills Kestra externes `kestra-ops`, `kestra-flow`, `kestra-flow-hardening`) sont **exclus** de ce
plugin ; les skills `investissement-*` disposent de leur propre plugin
`investment-assistant`.

## MCP

`mcp.json` déclare un objet `mcpServers` **vide** (`{}`), ce qui est valide
selon la spec v1.0.0 (§7.2.1). Aucun serveur MCP spécifique au homelab n'a pu
être confirmé au moment de l'export :

- Les agents Homelab (Tech Lead, Expert Home Assistant, Expert n8n) ont un
  `mcp_config` `null` et aucun serveur MCP d'espace de travail assigné
  (`multica agent mcp list <id>` renvoie une liste vide).
- Aucune configuration MCP non-redacted n'était donc disponible à traduire.

Si des serveurs MCP homelab sont confirmés ultérieurement, ils devront être
ajoutés à `mcp.json` au format v1.0.0 (`stdio` / `streamable-http` / `sse`), en
**externalisant tout secret** (aucun token ni credential dans `headers`/`env`,
la spec l'interdit — §7.2.1 / §9.2).

## Sécurité (dépôt public)

- Aucun secret en clair n'est committé. Tous les identifiants sont référencés
  via des variables d'environnement documentées, jamais leurs valeurs :
  - `homelab-vault-access` : `VAULT_ADDR`, `VAULT_APPROLE_ROLE_ID`,
    `VAULT_APPROLE_SECRET_ID` (jamais de `role_id`/`secret_id` en clair).
  - `traefik-manager-read` : `TRAEFIK_MANAGER_URL`, `TRAEFIK_MANAGER_API_KEY`.
  - `kestra-connexion-homelab` : `HOMELAB_DOMAIN`, puis `AUTHENTIK_APP_USER` / `AUTHENTIK_APP_PASSWORD` ou, à défaut, `AGENT_OIDC_USERNAME` / `AGENT_OIDC_APP_PASSWORD`.
  - `authentik-read` : `AUTHENTIK_URL`, `AUTHENTIK_API_TOKEN`.
  - `agent-onboarding` : `AUTHENTIK_URL`, `AUTHENTIK_PROVISION_TOKEN`, `VAULT_ADDR`, `VAULT_TOKEN` ou `VAULT_WRITE_APPROLE_ROLE_ID` / `VAULT_WRITE_APPROLE_SECRET_ID`, accessor non secret `VAULT_JWT_ACCESSOR` (ou `VAULT_JWT_ROLE`). Aucune valeur d'App Password n'est lue : l'humain la copie depuis Authentik et la saisit à la main.
  - `uptime-kuma-read` : `UPTIME_KUMA_URL` ; `UPTIME_KUMA_USERNAME` et `UPTIME_KUMA_PASSWORD` seulement si Kuma exige une authentification.
  - `pfsense-apex-aliases` : `PFSENSE_NEXUS_URL`, `PFSENSE_JWT` (jamais affichés ni écrits dans les sauvegardes ; cf. `skills/pfsense-apex-aliases/references/api-nexus.md`).
- Les occurrences de `password` / `secret` présentes dans
  `dockerfile-validator` sont des **exemples pédagogiques** (Dockerfiles
  volontairement mauvais) et la logique du script de détection de secrets ;
  ce ne sont pas de vrais secrets.
- Le domaine DNS du homelab est une valeur secrète, jamais écrite dans le dépôt :
  variable d'environnement `HOMELAB_DOMAIN`, fournie par le runtime. Règle :
  `skills/configuration-applications/references/domaine-homelab.md`.

## Conformité des skills

Chaque skill contient une section `## Workflow` (checklist `- Step N: …`), contrôlée par `scripts/validate_skill_workflow.py` (HOM-512, rattrapage HOM-518).
