#!/bin/bash
# Écriture encadrée de la clé de version d'une stack, en CRÉATION SEULE (skill homelab-vault-access).
# Check-and-set KV v2 : une clé existante n'est jamais modifiée ni supprimée.
# Le nom et la valeur de la clé viennent de parametres.json (validés au Cadrage) ;
# la version n'est pas un secret. Sortie : nom de clé + statut, jamais la valeur.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=vault-lib.sh
. "${SCRIPT_DIR}/vault-lib.sh"

usage() {
  cat <<'EOF'
Usage : vault-create-version-key.sh --stack <stack> --parametres <parametres.json>
                                    (--print-digest | --accept-sha256 <empreinte>)

  --stack           stack traitée (^[a-z0-9][a-z0-9_-]*$), égale à stack_name du fichier
  --parametres      parametres.json validé : clés de version de vault.variables
                    (VERSION ou VERSION_<NOM_DU_SERVICE>) avec leur valeur
  --print-digest    affiche l'empreinte sha256 de (stack, clés, versions) et sort,
                    sans contacter Vault ni écrire : c'est l'empreinte à montrer
                    à l'humain avec la ligne de version du Cadrage
  --accept-sha256   empreinte de la version validée par l'humain ; refus si
                    l'empreinte calculée diffère (version modifiée = accord annulé)

Création seule, montage env_variables uniquement. Identité : AppRole d'écriture
dédié (VAULT_WRITE_APPROLE_*), sans repli.
Sortie : « <clé>: <statut> » avec statut = écrite | existante, non modifiée |
existante, version différente | à créer par l'humain | échec. Jamais une valeur.
Codes : 0 succès ; 3 Vault inaccessible (rien écrit) ; 1 échec.
EOF
}

STACK=""
PARAMETRES=""
ACCEPT_SHA=""
PRINT_DIGEST=false
while [ $# -gt 0 ]; do
  case "$1" in
    --stack)         [ $# -ge 2 ] || vault_die "--stack attend une valeur";      STACK="$2";      shift 2 ;;
    --parametres)    [ $# -ge 2 ] || vault_die "--parametres attend une valeur"; PARAMETRES="$2"; shift 2 ;;
    --accept-sha256) [ $# -ge 2 ] || vault_die "--accept-sha256 attend une valeur"; ACCEPT_SHA="$2"; shift 2 ;;
    --print-digest)  PRINT_DIGEST=true; shift ;;
    -h|--help)       usage; exit 0 ;;
    *) vault_die "option inconnue : $1" ;;
  esac
done

[ -n "$STACK" ] || vault_die "--stack est requis"
[ -n "$PARAMETRES" ] || vault_die "--parametres est requis"
vault_check_stack "$STACK"
[ -r "$PARAMETRES" ] || vault_die "parametres.json illisible : ${PARAMETRES}"
if [ "$PRINT_DIGEST" = true ] && [ -n "$ACCEPT_SHA" ]; then
  vault_die "--print-digest et --accept-sha256 sont exclusifs"
fi
if [ "$PRINT_DIGEST" != true ] && [ -z "$ACCEPT_SHA" ]; then
  vault_die "empreinte de la version validée absente : relancer avec --accept-sha256 <empreinte affichée par --print-digest au Cadrage>"
fi
ACCEPT_SHA=$(printf '%s' "$ACCEPT_SHA" | tr '[:upper:]' '[:lower:]')
if [ -n "$ACCEPT_SHA" ] && [[ ! $ACCEPT_SHA =~ ^[0-9a-f]{64}$ ]]; then
  vault_die "empreinte acceptée invalide : sha256 hexadécimal de 64 caractères attendu"
fi

vault_require_all jq sha256sum

# Plan : clés de version de vault.variables, triées par nom. Aucune autre clé n'est lue.
PLAN=$(jq -cS --arg stack "$STACK" '
  if (.stack_name != $stack) then error("stack_name différent de --stack") else . end
  | [(.vault.variables // [])[]
      | select((.nom | type) == "string" and (.nom | test("^VERSION(_[A-Z0-9]+)*$")))
      | {key: .nom, version: (.valeur // "")}]
  | sort_by(.key)' "$PARAMETRES" 2>/dev/null) ||
  vault_die "parametres.json invalide : objet vault.variables et stack_name = ${STACK} attendus"

[ "$(printf '%s' "$PLAN" | jq 'length')" -gt 0 ] ||
  vault_die "aucune clé de version dans vault.variables (VERSION ou VERSION_<NOM_DU_SERVICE>)"

# Validation avant tout appel Vault : rien n'est écrit si une entrée est invalide.
while IFS=$'\t' read -r name version; do
  vault_check_version_key "$name"
  [ -n "$version" ] || vault_die "version absente pour ${name}"
  [[ $version =~ ^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$ ]] ||
    vault_die "version invalide pour ${name} (lettres, chiffres, . _ + -, 64 caractères au plus)"
  if vault_is_placeholder "$version"; then
    vault_die "version invalide pour ${name} : une valeur provisoire (vide, '-', to_change) est refusée"
  fi
done < <(printf '%s' "$PLAN" | jq -r '.[] | [.key, .version] | @tsv')

# Empreinte de la version montrée à l'humain : (stack, clés, versions) canonisés.
DIGEST=$(printf '%s' "$PLAN" | jq -cS --arg s "$STACK" '{stack: $s, keys: .}' | vault_sha256) ||
  vault_die "calcul de l'empreinte impossible (jq)"

if [ "$PRINT_DIGEST" = true ]; then
  printf '%s\n' "$DIGEST"
  exit 0
fi

[ "$DIGEST" = "$ACCEPT_SHA" ] ||
  vault_die "empreinte différente de la version validée : accord annulé (relancer --print-digest et faire revalider la version au Cadrage)"

KEY_NAMES=()
while IFS= read -r name; do KEY_NAMES+=("$name"); done < <(printf '%s' "$PLAN" | jq -r '.[].key')

declare -A STATUS=()
_print_statuses() {
  local name
  for name in "${KEY_NAMES[@]}"; do printf '%s: %s\n' "$name" "${STATUS[$name]:-échec}"; done
}

# Vault inaccessible : rien n'est écrit, les clés restent à créer par l'humain.
vault_require curl
if [ -z "${VAULT_ADDR:-}" ]; then
  reachable=false
else
  VAULT_ADDR="${VAULT_ADDR%/}"
  reachable=false
  code=$(curl -sS -o /dev/null -w '%{http_code}' --max-time 10 "${VAULT_ADDR}/v1/sys/health" 2>/dev/null) || code=000
  case "$code" in ''|000) ;; *) reachable=true ;; esac
fi
if [ "$reachable" != true ]; then
  for name in "${KEY_NAMES[@]}"; do STATUS["$name"]="à créer par l'humain"; done
  _print_statuses
  exit 3
fi

vault_install_cleanup
vault_login_write

max_attempts=3
attempt=1
while [ "$attempt" -le "$max_attempts" ]; do
  # Lecture stricte : l'objet relu est exactement celui qui sera écrit ;
  # 404 = objet absent (cas 0), aucun repli sur secret/.
  if vault_read_object_strict "env_variables" "$STACK"; then
    current=$(vault_object_json "$VAULT_BODY")
    cas=$(vault_object_version "$VAULT_BODY")
  else
    current='{}'
    cas=0
  fi

  new_data="$current"
  pending=0
  while IFS=$'\t' read -r name version; do
    if vault_has_key "$current" "$name"; then
      existing=$(printf '%s' "$current" | K="$name" jq -r '.[env.K] | if type == "string" then . else "" end')
      if [ "$existing" = "$version" ]; then
        STATUS["$name"]="existante, non modifiée"
      else
        STATUS["$name"]="existante, version différente"
      fi
      continue
    fi
    new_data=$(printf '%s' "$new_data" | K="$name" V="$version" jq -c '. + {(env.K): env.V}')
    pending=$((pending + 1))
  done < <(printf '%s' "$PLAN" | jq -r '.[] | [.key, .version] | @tsv')

  if [ "$pending" -eq 0 ]; then
    _print_statuses
    exit 0
  fi

  payload=$(printf '%s' "$new_data" | jq -c --argjson cas "$cas" '{options: {cas: $cas}, data: .}')
  if vault_post_json "/v1/env_variables/data/${STACK}" "$payload"; then
    while IFS= read -r name; do
      case "${STATUS[$name]:-}" in
        existante*) ;;
        *) STATUS["$name"]="écrite" ;;
      esac
    done < <(printf '%s' "$PLAN" | jq -r '.[].key')
    _print_statuses
    exit 0
  fi

  case "$VAULT_STATUS" in
    403)
      _print_statuses
      vault_die "403 en écriture sur env_variables/data/${STACK} : policy AppRole insuffisante (read+create+update, sans joker) — propriétaire du workspace"
      ;;
    000)
      _print_statuses
      vault_die "Vault injoignable (${VAULT_ADDR})"
      ;;
    *) : ;;  # rejet CAS ou erreur transitoire : relire et recalculer, jamais forcer
  esac
  attempt=$((attempt + 1))
done

for name in "${KEY_NAMES[@]}"; do
  case "${STATUS[$name]:-}" in existante*) ;; *) STATUS["$name"]="échec" ;; esac
done
_print_statuses
printf '%s\n' "écriture env_variables/data/${STACK} : échec après ${max_attempts} tentatives CAS" >&2
exit 1
