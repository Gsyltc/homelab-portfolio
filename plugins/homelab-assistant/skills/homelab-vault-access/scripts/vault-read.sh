#!/bin/bash
# Lecture seule du Vault du Homelab (skill homelab-vault-access).
# N'émet jamais de valeur de secret : noms de clés, présence et numéro de version.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=vault-lib.sh
. "${SCRIPT_DIR}/vault-lib.sh"

usage() {
  cat <<'EOF'
Usage : vault-read.sh <commande> [options]

Commandes (identité de lecture) :
  keys     --stack <stack> [--mount env_variables|services]
           Liste les NOMS de clés du montage (une par ligne). Aucune valeur.
  has      --stack <stack> --key <CLE> [--mount env_variables|services]
           Présence seule. « présente » (code 0) ou « absente » (code 2) ; erreur (code 1).
  version  --stack <stack> --key <VERSION|VERSION_<NOM_DU_SERVICE>>
           Numéro de version courant. Seule lecture qui affiche une valeur, car une
           version n'est pas un secret ; aucune autre clé ne peut être lue ici.
  mounts   Liste les montages KV et leur version (diagnostic ; peut être refusé par la policy).

Identifiants : VAULT_APPROLE_ROLE_ID / VAULT_APPROLE_SECRET_ID (ou VAULT_ROLE_ID / VAULT_SECRET_ID).
EOF
}

COMMAND="${1:-}"
[ -n "$COMMAND" ] || { usage; exit 2; }
shift

STACK=""
KEY=""
MOUNT=""
while [ $# -gt 0 ]; do
  case "$1" in
    --stack) [ $# -ge 2 ] || vault_die "--stack attend une valeur"; STACK="$2"; shift 2 ;;
    --key)   [ $# -ge 2 ] || vault_die "--key attend une valeur";   KEY="$2";   shift 2 ;;
    --mount) [ $# -ge 2 ] || vault_die "--mount attend une valeur"; MOUNT="$2"; shift 2 ;;
    -h|--help) usage; exit 0 ;;
    *) vault_die "option inconnue : $1" ;;
  esac
done

vault_require_all curl jq
vault_install_cleanup

case "$COMMAND" in
  mounts)
    vault_login_read
    vault_get_path "/v1/sys/mounts" ||
      vault_die "lecture de sys/mounts refusée (HTTP ${VAULT_STATUS}) — utiliser les chemins documentés"
    printf '%s' "$VAULT_BODY" |
      jq -r '.data | to_entries[] | select(.value.type == "kv")
             | "\(.key)\t\(.value.options.version // "?")"'
    ;;

  keys)
    [ -n "$STACK" ] || vault_die "--stack est requis"
    MOUNT="${MOUNT:-env_variables}"
    vault_check_stack "$STACK"
    case "$MOUNT" in services|env_variables) ;; *) vault_die "montage inconnu : services | env_variables" ;; esac
    vault_login_read
    vault_read_object "$MOUNT" "$STACK" ||
      vault_die "${MOUNT}/data/${STACK} : absent (404)"
    printf '%s' "$VAULT_BODY" | jq -r '.data.data // {} | keys[]'
    ;;

  has)
    [ -n "$STACK" ] || vault_die "--stack est requis"
    [ -n "$KEY" ] || vault_die "--key est requis"
    MOUNT="${MOUNT:-env_variables}"
    vault_check_stack "$STACK"
    vault_check_key "$KEY"
    case "$MOUNT" in services|env_variables) ;; *) vault_die "montage inconnu : services | env_variables" ;; esac
    vault_login_read
    if ! vault_read_object "$MOUNT" "$STACK"; then
      printf 'absente\n'
      exit 2
    fi
    if vault_has_key "$(vault_object_json "$VAULT_BODY")" "$KEY"; then
      printf 'présente\n'
    else
      printf 'absente\n'
      exit 2
    fi
    ;;

  version)
    [ -n "$STACK" ] || vault_die "--stack est requis"
    [ -n "$KEY" ] || vault_die "--key est requis"
    vault_check_stack "$STACK"
    vault_check_version_key "$KEY"
    vault_login_read
    vault_read_object "env_variables" "$STACK" ||
      vault_die "${KEY} : absente (env_variables/data/${STACK} absent)"
    value=$(printf '%s' "$VAULT_BODY" | jq -r --arg k "$KEY" '.data.data[$k] // empty')
    [ -n "$value" ] || vault_die "${KEY} : absente"
    printf '%s\n' "$value"
    ;;

  -h|--help|help)
    usage
    ;;

  *)
    usage
    vault_die "commande inconnue : ${COMMAND}"
    ;;
esac
