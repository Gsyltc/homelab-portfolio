#!/usr/bin/env bash
# Charge les secrets Vault de l'agent pour UNE commande (skill agent-secrets).
# Authentik (client_credentials) -> Vault (auth JWT) -> agents_secrets/<workflow>/agent-<nom>.
# Invariants : aucune valeur de secret ni jeton affiché, écrit sur disque ou passé en
# argument ; le jeton Vault est révoqué avant de lancer la commande.
set +x
set -euo pipefail

# Montage JWT et rôle Vault des agents : valeurs par défaut de la skill, surchargeables (non secrètes).
AUTH_PATH="${AGENT_VAULT_AUTH_MOUNT:-agent-jwt}" VAULT_ROLE="${AGENT_VAULT_ROLE:-agents}" MOUNT="agents_secrets"

usage() {
  cat <<'EOF'
Usage : vault-run.sh --workflow <workflow> -- <commande> [arguments...]
        vault-run.sh --workflow <workflow> --keys

  --workflow  segment du chemin agents_secrets/<workflow>/agent-<nom>
  --keys      liste les NOMS de clés du secret (aucune valeur)
  --          la commande reçoit une variable d'environnement par clé

Environnement requis (cinq variables, toutes obligatoires ; l'une absente : arrêt et demande à l'humain) :
VAULT_ADDR, AGENT_OIDC_TOKEN_URL, AGENT_OIDC_CLIENT_ID, AGENT_OIDC_USERNAME (agent-<nom>),
AGENT_OIDC_APP_PASSWORD. Facultatif : AGENT_VAULT_AUTH_MOUNT (défaut agent-jwt), AGENT_VAULT_ROLE (défaut agents).
Code retour : celui de la commande ; 1 si le chargement échoue (commande non lancée).
EOF
}

die() { printf '%s\n' "agent-secrets : $*" >&2; exit 1; }

WORKFLOW="" LIST_KEYS=false
while [ $# -gt 0 ]; do
  case "$1" in
    --workflow) [ $# -ge 2 ] || die "--workflow attend une valeur"; WORKFLOW="$2"; shift 2 ;;
    --keys) LIST_KEYS=true; shift ;;
    -h|--help) usage; exit 0 ;;
    --) shift; break ;;
    *) die "option inconnue : $1 (la commande se place après --)" ;;
  esac
done

[[ $WORKFLOW =~ ^[a-z0-9][a-z0-9_-]*$ ]] || die "--workflow requis (minuscules, chiffres, - et _)"
if [ "$LIST_KEYS" = true ]; then
  [ $# -eq 0 ] || die "--keys ne prend pas de commande"
else
  [ $# -gt 0 ] || die "commande absente après --"
fi

for name in VAULT_ADDR AGENT_OIDC_TOKEN_URL AGENT_OIDC_CLIENT_ID AGENT_OIDC_USERNAME AGENT_OIDC_APP_PASSWORD; do
  [ -n "${!name:-}" ] || die "variable ${name} absente : arrêt, à demander à l'humain (à définir dans l'environnement de l'agent)"
done
[[ $AUTH_PATH =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]] || die "AGENT_VAULT_AUTH_MOUNT invalide"
[[ $VAULT_ROLE =~ ^[A-Za-z0-9][A-Za-z0-9_-]*$ ]] || die "AGENT_VAULT_ROLE invalide"
[[ $AGENT_OIDC_USERNAME =~ ^agent-[a-z0-9][a-z0-9-]*$ ]] || die "AGENT_OIDC_USERNAME doit valoir agent-<nom>"
[[ $VAULT_ADDR == https://* ]] || die "VAULT_ADDR doit commencer par https://"
[[ $AGENT_OIDC_TOKEN_URL == https://* ]] || die "AGENT_OIDC_TOKEN_URL doit commencer par https://"
VAULT_URL="${VAULT_ADDR%/}"
command -v curl >/dev/null 2>&1 || die "commande requise absente : curl"
command -v jq >/dev/null 2>&1 || die "commande requise absente : jq"

VAULT_TOKEN_VALUE=""
STATUS="" BODY=""

# Jeton fourni à curl par un descripteur, jamais par argv.
auth_config() { printf 'header = "X-Vault-Token: %s"\n' "$VAULT_TOKEN_VALUE"; }

# Positionne STATUS (000 si réseau) et BODY. Le corps éventuel arrive sur stdin.
request() {
  local raw
  raw=$(curl -q -sS --max-time 20 -w '\n%{http_code}' "$@" 2>/dev/null) || true
  STATUS="${raw##*$'\n'}"
  BODY="${raw%$'\n'*}"
  [ -n "$STATUS" ] || STATUS=000
}

revoke() {
  [ -n "$VAULT_TOKEN_VALUE" ] || return 0
  request -X POST -K <(auth_config) "${VAULT_URL}/v1/auth/token/revoke-self"
  VAULT_TOKEN_VALUE=""
  [[ $STATUS == 2?? ]] || printf '%s\n' "agent-secrets : révocation du jeton Vault échouée (HTTP ${STATUS}), il expirera seul" >&2
}
trap revoke EXIT

# 1. Jeton Authentik. Les valeurs passent à jq par l'environnement.
form=$(jq -rn '"grant_type=client_credentials&scope=openid%20profile%20email"
  + "&client_id=" + (env.AGENT_OIDC_CLIENT_ID | @uri)
  + "&username=" + (env.AGENT_OIDC_USERNAME | @uri)
  + "&password=" + (env.AGENT_OIDC_APP_PASSWORD | @uri)')
request -X POST -H 'Content-Type: application/x-www-form-urlencoded' --data-binary @- \
  "$AGENT_OIDC_TOKEN_URL" < <(printf '%s' "$form")
unset form
[ "$STATUS" != 000 ] || die "Authentik injoignable"
[[ $STATUS == 2?? ]] || die "Authentik refuse l'authentification (HTTP ${STATUS}) : compte ${AGENT_OIDC_USERNAME} absent, hors du groupe ou app password expiré. À corriger par un humain"
jwt=$(printf '%s' "$BODY" | jq -r '.access_token // empty' 2>/dev/null) || jwt=""
[ -n "$jwt" ] || die "réponse d'Authentik sans jeton"

# 2. Connexion à Vault.
login=$(JWT="$jwt" ROLE="$VAULT_ROLE" jq -cn '{role: env.ROLE, jwt: env.JWT}')
unset jwt
request -X POST -H 'Content-Type: application/json' --data-binary @- \
  "${VAULT_URL}/v1/auth/${AUTH_PATH}/login" < <(printf '%s' "$login")
unset login
[ "$STATUS" != 000 ] || die "Vault injoignable"
[[ $STATUS == 2?? ]] || die "Vault refuse la connexion (HTTP ${STATUS}) : vérifier la méthode auth/${AUTH_PATH}, le rôle ${VAULT_ROLE} et le groupe du compte. À corriger par un humain"
token=$(printf '%s' "$BODY" | jq -r '.auth.client_token // empty' 2>/dev/null) || token=""
entity_id=$(printf '%s' "$BODY" | jq -r '.auth.entity_id // empty' 2>/dev/null) || entity_id=""
BODY=""
[[ $token =~ ^[A-Za-z0-9._-]+$ ]] || die "jeton Vault absent ou inattendu"
VAULT_TOKEN_VALUE="$token"
unset token
[[ $entity_id =~ ^[A-Za-z0-9-]+$ ]] || die "identité Vault absente pour ${AGENT_OIDC_USERNAME}. À créer par un humain"

# 3. L'entité doit être celle attendue. Vault en crée une automatiquement à la
#    première connexion : elle n'a ni le nom attendu ni le groupe.
identity_error="identité Vault absente ou incomplète : attendu l'entité ${AGENT_OIDC_USERNAME} (alias sur auth/${AUTH_PATH}), membre du groupe des agents. À corriger par un humain (entité reçue : ${entity_id})"
request -K <(auth_config) "${VAULT_URL}/v1/identity/entity/id/${entity_id}"
[ "$STATUS" != 000 ] || die "Vault injoignable"
[[ $STATUS == 2?? ]] || die "${identity_error}"
entity_name=$(printf '%s' "$BODY" | jq -r '.data.name // empty' 2>/dev/null) || entity_name=""
[ "$entity_name" = "$AGENT_OIDC_USERNAME" ] || die "${identity_error}"

# 4. Lecture du secret de l'agent.
secret_path="${MOUNT}/data/${WORKFLOW}/${AGENT_OIDC_USERNAME}"
request -K <(auth_config) "${VAULT_URL}/v1/${secret_path}"
case "$STATUS" in
  2??) ;;
  000) die "Vault injoignable" ;;
  403) die "lecture refusée sur ${secret_path} : policy des agents à vérifier par un humain" ;;
  404) die "aucun secret sur ${secret_path}. À créer par un humain" ;;
  *) die "lecture de ${secret_path} : HTTP ${STATUS}" ;;
esac
SECRET=$(printf '%s' "$BODY" | jq -c '.data.data | select(type == "object")' 2>/dev/null) || SECRET=""
BODY=""
[ -n "$SECRET" ] || die "secret vide ou illisible sur ${secret_path}"
revoke

# 5. Contrôle de tout le secret avant d'exporter quoi que ce soit. Sont refusés les
#    noms invalides et ceux qui changent le comportement de la commande lancée.
rejected=$(printf '%s' "$SECRET" | jq -r '[keys[] | select(
    (test("\\A[A-Za-z_][A-Za-z0-9_]*\\z") | not)
    or test("\\A(PATH|HOME|ENV|IFS|PS4|BASH_ENV|SHELLOPTS|BASHOPTS|PROMPT_COMMAND|NODE_OPTIONS|NODE_PATH|PERL5OPT|RUBYOPT|CURL_HOME|CURL_CA_BUNDLE|GCONV_PATH|LOCPATH|NLSPATH)\\z")
    or test("\\A(LD_|DYLD_|PYTHON|GIT_|SSL_CERT_|MULTICA_|AGENT_OIDC_|_as_)")
    or (ascii_downcase | endswith("_proxy"))
  ) | @json] | join(", ")' 2>/dev/null) || die "contrôle des clés impossible sur ${secret_path}"
[ -z "$rejected" ] ||
  die "clé refusée dans ${secret_path} : ${rejected} (nom invalide ou réservé, voir references/mise-en-place.md)"
printf '%s' "$SECRET" | jq -e 'all(.[];
    (type == "string" or type == "number" or type == "boolean")
    and (tostring | contains("\u0000") | not))' >/dev/null 2>&1 ||
  die "valeur refusée dans ${secret_path} : chaîne, nombre ou booléen attendu"

if [ "$LIST_KEYS" = true ]; then
  printf '%s' "$SECRET" | jq -r 'keys[]' 2>/dev/null
  exit 0
fi

# 6. Export pour la seule commande. Préfixe _as_ : une clé du secret ne doit pas
#    écraser une variable de ce script. La marque « x » préserve les fins de ligne.
mapfile -t _as_keys < <(printf '%s' "$SECRET" | jq -r 'keys[]' 2>/dev/null)
_as_secret="$SECRET"
_as_cmd=("$@")
unset SECRET AGENT_OIDC_APP_PASSWORD
for _as_key in "${_as_keys[@]}"; do
  _as_value=$(printf '%s' "$_as_secret" | jq -j --arg k "$_as_key" '.[$k] | tostring' 2>/dev/null && printf x)
  export "$_as_key=${_as_value%x}" || die "variable non exportable : ${_as_key}"
done
unset _as_secret _as_value _as_key _as_keys
trap - EXIT
exec "${_as_cmd[@]}"
