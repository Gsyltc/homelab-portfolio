#!/bin/bash
# Écriture encadrée d'une clé de version (skill homelab-vault-access).
# Read-modify-write + check-and-set : une seule clé remplacée, toutes les autres
# clés du montage env_variables sont relues puis réécrites à l'identique.
# La version est lue sur stdin ; aucune valeur n'est jamais affichée.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=vault-lib.sh
. "${SCRIPT_DIR}/vault-lib.sh"

usage() {
  cat <<'EOF'
Usage : vault-write-version.sh --stack <stack> --key <VERSION|VERSION_<NOM_DU_SERVICE>>
                               (--print-digest | --accept-sha256 <empreinte>)

  --stack           stack traitée (^[a-z0-9][a-z0-9_-]*$)
  --key             clé de version uniquement : VERSION ou VERSION_<NOM_DU_SERVICE>
  --print-digest    affiche l'empreinte sha256 de (stack, clé, version) et sort,
                    sans contacter Vault ni écrire : c'est l'empreinte à montrer
                    à l'humain avec la décision
  --accept-sha256   empreinte de la décision acceptée par l'humain ; refus si
                    l'empreinte calculée diffère (accord annulé)

La version est lue sur stdin, jamais en argument :

  printf '%s\n' "$VERSION" | bash vault-write-version.sh \
    --stack <stack> --key VERSION --print-digest
  printf '%s\n' "$VERSION" | bash vault-write-version.sh \
    --stack <stack> --key VERSION --accept-sha256 <empreinte affichée>

Identité : AppRole de lecture (seule habilitée à écrire les clés de version).
Sortie d'écriture : « <clé>: écrite » ou « <clé>: échec » — jamais la valeur.
EOF
}

STACK=""
KEY=""
ACCEPT_SHA=""
PRINT_DIGEST=false
while [ $# -gt 0 ]; do
  case "$1" in
    --stack)         [ $# -ge 2 ] || vault_die "--stack attend une valeur"; STACK="$2"; shift 2 ;;
    --key)           [ $# -ge 2 ] || vault_die "--key attend une valeur";   KEY="$2";   shift 2 ;;
    --accept-sha256) [ $# -ge 2 ] || vault_die "--accept-sha256 attend une valeur"; ACCEPT_SHA="$2"; shift 2 ;;
    --print-digest)  PRINT_DIGEST=true; shift ;;
    -h|--help)       usage; exit 0 ;;
    *) vault_die "option inconnue : $1" ;;
  esac
done

[ -n "$STACK" ] || vault_die "--stack est requis"
[ -n "$KEY" ] || vault_die "--key est requis"
vault_check_stack "$STACK"
vault_check_version_key "$KEY"

if [ "$PRINT_DIGEST" = true ] && [ -n "$ACCEPT_SHA" ]; then
  vault_die "--print-digest et --accept-sha256 sont exclusifs"
fi
if [ "$PRINT_DIGEST" != true ] && [ -z "$ACCEPT_SHA" ]; then
  vault_die "accord humain absent : fournir --accept-sha256 (empreinte affichée par --print-digest) après le « oui » au gate léger unique"
fi
ACCEPT_SHA=$(printf '%s' "$ACCEPT_SHA" | tr '[:upper:]' '[:lower:]')
if [ -n "$ACCEPT_SHA" ] && [[ ! $ACCEPT_SHA =~ ^[0-9a-f]{64}$ ]]; then
  vault_die "empreinte acceptée invalide : sha256 hexadécimal de 64 caractères attendu"
fi

# La version vient exclusivement de stdin.
if [ -t 0 ]; then
  vault_die "version attendue sur stdin : printf '%s\\n' \"\$VERSION\" | $0 --stack $STACK --key $KEY ..."
fi
VALUE=""
EXTRA=""
IFS= read -r VALUE || true
IFS= read -r EXTRA || true
[ -z "$EXTRA" ] || vault_die "stdin : une seule ligne attendue (version)"
[ -n "$VALUE" ] || vault_die "version absente sur stdin"
case "$VALUE" in
  *[[:space:]]*) vault_die "version invalide : aucun espace autorisé" ;;
esac
if vault_is_placeholder "$VALUE"; then
  vault_die "version invalide : une valeur provisoire (vide, '-', to_change) est hors du périmètre de VERSION"
fi

vault_require jq
DIGEST=$(jq -n -cS --arg s "$STACK" --arg k "$KEY" --arg v "$VALUE" \
  '{stack: $s, key: $k, version: $v}' | vault_sha256) ||
  vault_die "calcul de l'empreinte impossible (jq)"

if [ "$PRINT_DIGEST" = true ]; then
  printf '%s\n' "$DIGEST"
  exit 0
fi

[ "$DIGEST" = "$ACCEPT_SHA" ] ||
  vault_die "empreinte différente de celle montrée à l'humain : accord annulé (relancer --print-digest et obtenir un nouveau « oui »)"

vault_require_all curl jq sha256sum
vault_install_cleanup
vault_login_read

ATTEMPTS=3
attempt=1
while [ "$attempt" -le "$ATTEMPTS" ]; do
  # Lecture stricte : l'objet relu est exactement celui qui sera écrit.
  if ! vault_read_object_strict "env_variables" "$STACK"; then
    vault_die "${KEY}: échec — env_variables/data/${STACK} absent"
  fi

  CURRENT=$(vault_object_json "$VAULT_BODY")
  CAS=$(vault_object_version "$VAULT_BODY")
  NEW_DATA=$(printf '%s' "$CURRENT" | K="$KEY" V="$VALUE" jq -c '.[env.K] = env.V')
  PAYLOAD=$(printf '%s' "$NEW_DATA" | jq -c --argjson cas "$CAS" '{options: {cas: $cas}, data: .}')

  if vault_post_json "/v1/env_variables/data/${STACK}" "$PAYLOAD"; then
    # Vérification sans divulgation : la clé vaut-elle la nouvelle version ?
    vault_read_object_strict "env_variables" "$STACK" ||
      vault_die "${KEY}: échec (relecture de vérification impossible)"
    written=$(printf '%s' "$VAULT_BODY" | jq -r --arg k "$KEY" '.data.data[$k] // empty')
    if [ "$written" = "$VALUE" ]; then
      printf '%s: écrite\n' "$KEY"
      exit 0
    fi
    vault_die "${KEY}: échec (valeur relue différente de la valeur écrite)"
  fi

  case "$VAULT_STATUS" in
    403) vault_die "${KEY}: échec — 403 en écriture : policy AppRole insuffisante sur env_variables/data/${STACK} (propriétaire du workspace)" ;;
    000) vault_die "${KEY}: échec — Vault injoignable (${VAULT_ADDR})" ;;
    *)   : ;;  # rejet CAS ou erreur transitoire : relire et recalculer, jamais forcer
  esac
  attempt=$((attempt + 1))
done

printf '%s: échec (écriture concurrente persistante)\n' "$KEY" >&2
exit 1
