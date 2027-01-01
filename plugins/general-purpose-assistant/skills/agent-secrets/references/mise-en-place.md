# Mise en place (actions humaines)

## Variables d'environnement de l'agent

Cinq variables, **toutes obligatoires** pour `vault-run.sh`, qui s'arrête si l'une manque. Un agent sans aucune
variable `AGENT_OIDC_*` n'appelle pas le script ; une identité partielle est signalée à l'humain (Step 0 de la
skill). Aucune variable n'est devinée, aucune autre identité n'est utilisée.

| Variable | Contenu |
|---|---|
| `VAULT_ADDR` | URL de Vault (`https://`) |
| `AGENT_OIDC_TOKEN_URL` | `https://<authentik>/application/o/token/` |
| `AGENT_OIDC_CLIENT_ID` | `client_id` du provider de l'application `vault` (non secret) |
| `AGENT_OIDC_USERNAME` | `agent-<nom>` |
| `AGENT_OIDC_APP_PASSWORD` | app password du compte : **secret, renseigné à la main par l'humain** |

Le montage `agent-jwt` et le rôle `agents` sont des valeurs par défaut de la skill, pas des variables de
l'agent. `AGENT_VAULT_AUTH_MOUNT` et `AGENT_VAULT_ROLE` les remplacent seulement pour un essai.

## Authentik

1. Groupe `gaston-agents`.
2. Application `vault` et son provider OAuth2 : client confidentiel, clé de signature renseignée, scope
   `profile` mappé, « Include claims in id_token » activé, grant `client_credentials`. L'application est liée
   au groupe `gaston-agents` (en plus des groupes humains qui l'utilisent déjà).
3. Par agent : compte de service `agent-<nom>` sous `goauthentik.io/service-accounts/agents`, membre de
   `gaston-agents`, avec un App Password qui expire. La clé est saisie à la main par l'humain dans
   l'environnement de l'agent.

## Vault

À faire **une fois**, par un administrateur, avant la première connexion d'un agent.

Montage JWT dédié aux agents. Le montage `oidc` de l'interface ne convient pas : avec un
`oidc_client_id` il ne valide que le flux interactif et refuse un JWT (`unsupported config type`).

```bash
vault auth enable -path=agent-jwt jwt
vault write auth/agent-jwt/config \
  oidc_discovery_url="https://<authentik>/application/o/vault/" \
  bound_issuer="https://<authentik>/application/o/vault/"
vault write auth/agent-jwt/role/agents - <<'JSON'
{"role_type": "jwt", "user_claim": "preferred_username", "groups_claim": "groups",
 "bound_audiences": ["<client_id>"], "bound_claims": {"groups": "gaston-agents"},
 "token_ttl": "5m", "token_max_ttl": "5m", "token_num_uses": 3}
JSON
```

`bound_claims` et les bornes du jeton sont obligatoires : le `client_id` est partagé avec la connexion
humaine, et `vault-run.sh` fait trois appels authentifiés. Écrire le rôle en JSON : la CLI refuse un objet
en clé=valeur. `token_bound_cidrs` (adresse de la machine d'exécution vue par Vault) peut être ajouté.

Groupe `gaston-agents` (**interne**) : ses membres sont les entités `agent-<nom>`. Il porte la policy de lecture des secrets d'agent. Cette policy doit contenir :

```hcl
path "agents_secrets/data/+/{{identity.entity.name}}" {
  capabilities = ["read"]
}

path "identity/entity/id/{{identity.entity.id}}" {
  capabilities = ["read"]
}
```

Le second chemin permet à `vault-run.sh` de vérifier que l'entité reçue est bien `agent-<nom>`. Contrôler
que la policy réellement portée par le groupe les contient (`vault policy read <policy>`).

**Aucune autre policy ne doit être portée par ce groupe sans décision** : une policy sur les secrets des
stacks (`services/`, `env_variables/`) donnerait ces secrets à tous les agents.
Exception provisoire : des policies sur les stacks sont encore portées par le groupe, en attente d'analyse
(historique de l'ADR-0171).

Entité et alias par agent : entité `agent-<nom>`, alias de même nom sur le montage `agent-jwt`, membre du
groupe. Une connexion faite avant la création de l'alias laisse une entité créée automatiquement par
Vault ; la supprimer (`vault delete identity/entity/id/<id reçu dans le message>`) avant de créer l'entité
`agent-<nom>` et son alias.

### Droits de provisionnement

Un agent peut être autorisé à créer les identités, le temps d'une opération : policy bornée portée par le
groupe `gaston-agent-manager`, auquel l'humain l'ajoute puis dont il le **détache**.

```hcl
path "identity/entity" {
  capabilities       = ["create", "update"]
  allowed_parameters = { "name" = [] }
}
path "identity/entity-alias" {
  capabilities       = ["create", "update"]
  allowed_parameters = { "name" = [], "canonical_id" = [], "mount_accessor" = ["<accessor de agent-jwt>"] }
}
path "identity/group/name/gaston-agents" {
  capabilities       = ["read", "update"]
  allowed_parameters = { "member_entity_ids" = [] }
}
path "identity/entity/name/agent-*" {
  capabilities = ["read"]
}
path "identity/entity/id/{{identity.entity.id}}" {
  capabilities = ["read"]
}
path "identity/group/name/gaston-agent-manager" {
  capabilities = ["read"]
}
path "sys/auth/agent-jwt" {
  capabilities = ["read"]
}
```

La policy interdit d'attribuer des policies et de désactiver ou fusionner des entités. Elle permet encore
de rattacher un alias à une autre entité connue et de changer les membres de `gaston-agents` : ces droits
permettent d'usurper un agent, ne pas les laisser attachés.

## Secrets

Chemin `agents_secrets/<workflow>/agent-<nom>` (KV v2) ; `<workflow>` vaut `common` pour un agent partagé. Les clés deviennent des variables : lettres,
chiffres et `_`, sans commencer par un chiffre. Valeurs : chaîne, nombre ou booléen.

Une seule clé refusée bloque tout le secret. Noms refusés : `PATH`, `HOME`, `ENV`, `IFS`, `PS4`,
`BASH_ENV`, `SHELLOPTS`, `BASHOPTS`, `PROMPT_COMMAND`, `NODE_OPTIONS`, `NODE_PATH`, `PERL5OPT`,
`RUBYOPT`, `CURL_HOME`, `CURL_CA_BUNDLE`, `GCONV_PATH`, `LOCPATH`, `NLSPATH` ; préfixes `LD_`,
`DYLD_`, `PYTHON`, `GIT_`, `SSL_CERT_`, `MULTICA_`, `AGENT_OIDC_`, `_as_` ; suffixe `_PROXY`
(toute casse).

## Isolation sur le runtime

Des processus du même utilisateur système peuvent lire l'environnement des autres
(`/proc/<pid>/environ`), donc leur app password. Exécuter chaque agent sous son propre utilisateur ou
conteneur.

Tant que cette isolation n'existe pas, mettre en service **un seul agent pilote** (ADR-0171).

## Audit et rotation

- Activer un audit device Vault s'il n'y en a pas (`vault audit list`).
- Renouveler chaque app password avant son expiration, puis mettre à jour
  `AGENT_OIDC_APP_PASSWORD`.
- Retrait d'un agent : désactiver le compte Authentik, supprimer son entité et son secret.

## Erreurs

| Message | Cause probable |
|---|---|
| `variable … absente` | script appelé sans les cinq variables : voir Step 0 de la skill |
| `Authentik refuse l'authentification` | compte absent ou désactivé, hors du groupe, app password expiré, `client_id` faux |
| `Vault refuse la connexion` | montage `agent-jwt` ou rôle `agents` absent, audience non conforme ; `unsupported config type` : montage configuré avec un `oidc_client_id` |
| `identité Vault absente ou incomplète` | entité ou alias non créé avant la première connexion, ou agent hors du groupe Vault |
| `lecture refusée` | la policy de lecture des secrets d'agent est absente du groupe ou ne couvre pas ce chemin |
| `aucun secret` | secret non créé pour ce workflow |
