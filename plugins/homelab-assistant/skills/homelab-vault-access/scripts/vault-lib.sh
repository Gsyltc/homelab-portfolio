#!/bin/bash
# shellcheck shell=bash

# Bibliothèque partagée de la skill homelab-vault-access.
# Sourcée par vault-read.sh, vault-write-version.sh et vault-create-stack-keys.sh.
# Ne s'exécute jamais seule et ne modifie pas les options du shell appelant.
#
# Invariants :
# - aucun identifiant, token ni valeur n'est passé en argument de commande (visible par `ps`) ;
# - aucune valeur n'est affichée : seuls les noms de clés, statuts et motifs sortent ;
# - le token est révoqué par le trap installé par vault_install_cleanup.

vault_die() { printf '%s\n' "$*" >&2; exit 1; }

# VAULT_ADDR est fourni par l'environnement ; aucune adresse par défaut.
vault_require_addr() {
  [ -n "${VAULT_ADDR:-}" ] || vault_die "adresse Vault absente : définir VAULT_ADDR dans l'environnement de l'agent"
  VAULT_ADDR="${VAULT_ADDR%/}"
}

vault_require() {
  command -v "$1" >/dev/null 2>&1 || vault_die "commande requise absente : $1"
}

vault_require_all() {
  local cmd
  for cmd in "$@"; do vault_require "$cmd"; done
}

# Empreinte sha256 hexadécimale de la donnée lue sur stdin. Sert à lier une
# écriture à la liste montrée à l'humain ; ne reçoit jamais un secret.
vault_sha256() {
  sha256sum | cut -d' ' -f1
}

# Première variable d'environnement non vide parmi les noms fournis.
_vault_env_first() {
  local name
  for name in "$@"; do
    if [ -n "${!name:-}" ]; then printf '%s' "${!name}"; return 0; fi
  done
  return 1
}

# Authentification AppRole. Le payload (role_id + secret_id) transite par stdin,
# jamais par un argument de curl.
_vault_login() {  # $1 = libellé, $2 = role_id, $3 = secret_id
  local label="$1" payload token
  vault_require_addr
  payload=$(printf '%s\n%s\n' "$2" "$3" |
    jq -R -s 'split("\n") | {role_id: .[0], secret_id: .[1]}') ||
    vault_die "préparation de l'authentification impossible (jq)"
  token=$(printf '%s' "$payload" |
    curl -sS --fail-with-body -X POST -H 'Content-Type: application/json' \
      --data-binary @- "${VAULT_ADDR}/v1/auth/approle/login" 2>/dev/null |
    jq -r '.auth.client_token // empty') ||
    vault_die "échec d'authentification AppRole ($label) — identifiants non répétés"
  [ -n "$token" ] || vault_die "échec d'authentification AppRole ($label) : token vide — secret_id expiré ou identifiants invalides"
  VAULT_TOKEN="$token"
}

# Identité de lecture : lecture de toutes les clés + écriture des clés de version.
vault_login_read() {
  local role secret
  role=$(_vault_env_first VAULT_APPROLE_ROLE_ID VAULT_ROLE_ID) ||
    vault_die "identifiants de lecture absents : définir VAULT_APPROLE_ROLE_ID (ou VAULT_ROLE_ID) dans l'environnement de l'agent"
  secret=$(_vault_env_first VAULT_APPROLE_SECRET_ID VAULT_SECRET_ID) ||
    vault_die "identifiants de lecture absents : définir VAULT_APPROLE_SECRET_ID (ou VAULT_SECRET_ID) dans l'environnement de l'agent"
  _vault_login "lecture" "$role" "$secret"
  unset role secret
}

# Identité d'écriture dédiée : création des clés d'une nouvelle stack.
# Aucun repli sur l'identité de lecture.
vault_login_write() {
  local role secret
  role=$(_vault_env_first VAULT_WRITE_APPROLE_ROLE_ID) ||
    vault_die "identifiants d'écriture absents : VAULT_WRITE_APPROLE_ROLE_ID non défini dans l'environnement de l'agent"
  secret=$(_vault_env_first VAULT_WRITE_APPROLE_SECRET_ID) ||
    vault_die "identifiants d'écriture absents : VAULT_WRITE_APPROLE_SECRET_ID non défini dans l'environnement de l'agent"
  _vault_login "écriture" "$role" "$secret"
  unset role secret
}

# Appel authentifié. Le token est fourni à curl par un fichier de configuration
# sur descripteur (pipe), jamais par argv.
_vault_curl() {
  [ -n "${VAULT_TOKEN:-}" ] || vault_die "token absent : s'authentifier d'abord"
  case "$VAULT_TOKEN" in
    *'"'*|*\\*|*$'\n'*) vault_die "token Vault inattendu : caractères non autorisés" ;;
  esac
  curl -sS --fail-with-body \
    -K <(printf 'header = "X-Vault-Token: %s"\n' "$VAULT_TOKEN") "$@"
}

# GET authentifié. Positionne VAULT_STATUS (code HTTP, 000 si réseau) et VAULT_BODY.
# Retourne 0 sur 2xx, 1 sinon.
vault_get_path() {  # $1 = chemin absolu (/v1/...)
  local raw
  raw=$(_vault_curl -w '\n%{http_code}' "${VAULT_ADDR}$1" 2>/dev/null) || true
  VAULT_STATUS="${raw##*$'\n'}"
  VAULT_BODY="${raw%$'\n'*}"
  case "$VAULT_STATUS" in
    ''|000) VAULT_STATUS=000; return 1 ;;
    2??) return 0 ;;
    *) return 1 ;;
  esac
}

# POST authentifié. $2 = corps JSON (valeur injectée par stdin dans curl).
# Positionne VAULT_STATUS et VAULT_BODY ; retourne 0 sur 2xx.
vault_post_json() {  # $1 = chemin absolu, $2 = corps JSON
  local raw
  raw=$(printf '%s' "$2" | _vault_curl -X POST -H 'Content-Type: application/json' \
    --data-binary @- -w '\n%{http_code}' "${VAULT_ADDR}$1" 2>/dev/null) || true
  VAULT_STATUS="${raw##*$'\n'}"
  # shellcheck disable=SC2034  # consommé par les scripts appelants
  VAULT_BODY="${raw%$'\n'*}"
  case "$VAULT_STATUS" in
    ''|000) VAULT_STATUS=000; return 1 ;;
    2??) return 0 ;;
    *) return 1 ;;
  esac
}

# Lit l'objet KV v2 d'une stack. Positionne VAULT_BODY (réponse complète).
# Retourne 0 si l'objet existe, 1 s'il est absent (404) — l'appelant décide.
# Toute autre erreur (403, réseau) arrête avec un motif actionnable.
#
# RÉSERVÉ À LA LECTURE (vault-read.sh) : comporte le repli historique sur
# secret/data/<montage>/<stack>. Ne jamais l'utiliser avant une écriture ;
# dans ce cas, appeler vault_read_object_strict.
vault_read_object() {  # $1 = montage (services|env_variables), $2 = stack
  local mount="$1" stack="$2"
  if vault_get_path "/v1/${mount}/data/${stack}"; then return 0; fi
  if [ "$VAULT_STATUS" = "404" ]; then
    # Repli documenté : montage générique secret/, uniquement sur 404.
    if vault_get_path "/v1/secret/data/${mount}/${stack}"; then return 0; fi
    case "$VAULT_STATUS" in
      404) return 1 ;;
      403) vault_die "403 sur /v1/secret/data/${mount}/${stack} : policy insuffisante — signaler au propriétaire du workspace" ;;
      000) vault_die "Vault injoignable (${VAULT_ADDR})" ;;
      *) vault_die "lecture ${mount}/${stack} : HTTP ${VAULT_STATUS}" ;;
    esac
  fi
  case "$VAULT_STATUS" in
    403) vault_die "403 sur /v1/${mount}/data/${stack} : policy insuffisante — ajouter read sur ce chemin (propriétaire du workspace)" ;;
    000) vault_die "Vault injoignable (${VAULT_ADDR})" ;;
    *) vault_die "lecture /v1/${mount}/data/${stack} : HTTP ${VAULT_STATUS}" ;;
  esac
}

# Lecture STRICTE, obligatoire pour toute lecture préalable à une écriture.
# Seul /v1/<montage>/data/<stack> est lu : aucun repli sur secret/, donc 404
# signifie « objet absent » (cas 0) et l'objet relu est bien celui qui sera écrit.
vault_read_object_strict() {  # $1 = montage, $2 = stack
  local mount="$1" stack="$2"
  if vault_get_path "/v1/${mount}/data/${stack}"; then return 0; fi
  case "$VAULT_STATUS" in
    404) return 1 ;;
    403) vault_die "403 sur /v1/${mount}/data/${stack} : policy insuffisante — ajouter read sur ce chemin (propriétaire du workspace)" ;;
    000) vault_die "Vault injoignable (${VAULT_ADDR})" ;;
    *) vault_die "lecture /v1/${mount}/data/${stack} : HTTP ${VAULT_STATUS}" ;;
  esac
}

vault_object_json() { printf '%s' "$1" | jq -c '.data.data // {}'; }
vault_object_version() { printf '%s' "$1" | jq -r '.data.metadata.version // 0'; }

# Présence d'une clé dans un objet JSON (nom seul, aucune valeur lue).
vault_has_key() {  # $1 = objet JSON, $2 = nom de clé
  printf '%s' "$1" | jq -e --arg k "$2" 'has($k)' >/dev/null
}

# Validation de chaîne entière : un saut de ligne est refusé explicitement, puis
# le motif est appliqué avec [[ =~ ]] (ancres sur toute la chaîne, pas ligne par
# ligne comme grep).
_vault_single_line() { [[ $1 != *$'\n'* && $1 != *$'\r'* ]]; }

vault_check_stack() {
  _vault_single_line "$1" && [[ $1 =~ ^[a-z0-9][a-z0-9_-]*$ ]] ||
    vault_die "nom de stack invalide (attendu ^[a-z0-9][a-z0-9_-]*$, une seule ligne)"
}

vault_check_key() {
  _vault_single_line "$1" && [[ $1 =~ ^[A-Za-z_][A-Za-z0-9_.-]{0,127}$ ]] ||
    vault_die "nom de clé invalide (attendu ^[A-Za-z_][A-Za-z0-9_.-]{0,127}$, une seule ligne)"
}

vault_check_version_key() {
  _vault_single_line "$1" && [[ $1 =~ ^(VERSION|VERSION_[A-Z0-9_]+)$ ]] ||
    vault_die "clé de version attendue (VERSION ou VERSION_<NOM_DU_SERVICE>, une seule ligne)"
}

# Valeur refusée comme placeholder : vide, espaces seuls, '-', ou contenant
# 'to_change' (casse ignorée).
vault_is_placeholder() {
  local value="$1"
  [ -n "${value//[[:space:]]/}" ] || return 0
  [ "$value" != "-" ] || return 0
  case "$(printf '%s' "$value" | tr '[:upper:]' '[:lower:]')" in
    *to_change*) return 0 ;;
  esac
  return 1
}

# Trap : efface les variables sensibles et révoque le token, succès comme échec.
vault_install_cleanup() {
  trap '_vault_cleanup' EXIT
}

_vault_cleanup() {
  local status=$?
  trap - EXIT
  if [ -n "${VAULT_TOKEN:-}" ]; then
    _vault_curl -X POST "${VAULT_ADDR}/v1/auth/token/revoke-self" >/dev/null 2>&1 || true
  fi
  unset VAULT_TOKEN VAULT_BODY VAULT_PAYLOAD ROLE_ID SECRET_ID PAYLOAD \
    CURRENT NEW_DATA KEY_VALUE VALIDATED_VALUE VALUES_JSON PLAN \
    ACCEPT_SHA DIGEST VALUE written
  exit "$status"
}
