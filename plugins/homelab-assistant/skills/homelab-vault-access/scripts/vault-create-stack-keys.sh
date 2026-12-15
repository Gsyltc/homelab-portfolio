#!/bin/bash
# Écriture encadrée des clés d'une NOUVELLE stack (skill homelab-vault-access).
# Création seule, check-and-set KV v2 : une clé existante n'est jamais modifiée
# ni supprimée. Les noms, catégories et montages viennent de parametres.json ;
# les valeurs validées sont lues sur stdin (jamais en argument, jamais sur disque).
# Les clés de version (VERSION, VERSION_<NOM>) sont ignorées : vault-create-version-key.sh.
# Sortie : nom de clé + statut, jamais une valeur.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source-path=SCRIPTDIR source=vault-lib.sh
. "${SCRIPT_DIR}/vault-lib.sh"

usage() {
  cat <<'EOF'
Usage : vault-create-stack-keys.sh --stack <stack> --parametres <parametres.json>
                                   (--print-digest | --accept-sha256 <empreinte>)
                                   [--hex-key <CLE>]...

  --stack           stack traitée (^[a-z0-9][a-z0-9_-]*$), égale à stack_name du fichier
  --parametres      parametres.json validé : noms, catégories, montages (aucune valeur)
  --print-digest    affiche l'empreinte sha256 de la section vault (noms et
                    catégories, canonisée par jq) et sort, sans contacter Vault
                    ni écrire : c'est l'empreinte à montrer à l'humain avec la
                    décision d'écriture des clés
  --accept-sha256   empreinte de la liste acceptée par l'humain ; refus si
                    l'empreinte calculée diffère (liste modifiée = accord annulé)
  --hex-key         clé `generable` dont la valeur doit être hexadécimale (répétable)

Valeurs validées (facultatif) sur stdin : objet JSON {"NOM_CLE": "valeur"}.
Une clé `generable` n'en a pas besoin (valeur générée et préfixée to_change-).
Une clé `humain` sans valeur validée n'est pas écrite : statut « à créer par l'humain ».

Identité : AppRole d'écriture dédié (VAULT_WRITE_APPROLE_*), sans repli.
Sortie : « <clé>: <statut> » — jamais une valeur.
EOF
}

STACK=""
PARAMETRES=""
ACCEPT_SHA=""
PRINT_DIGEST=false
HEX_KEYS=""
while [ $# -gt 0 ]; do
  case "$1" in
    --stack)         [ $# -ge 2 ] || vault_die "--stack attend une valeur";      STACK="$2";      shift 2 ;;
    --parametres)    [ $# -ge 2 ] || vault_die "--parametres attend une valeur"; PARAMETRES="$2"; shift 2 ;;
    --hex-key)       [ $# -ge 2 ] || vault_die "--hex-key attend une valeur";    HEX_KEYS="${HEX_KEYS} $2"; shift 2 ;;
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
  vault_die "acceptation humaine explicite absente : relancer avec --accept-sha256 <empreinte affichée par --print-digest> après le « oui » à la décision d'écriture des clés"
fi
ACCEPT_SHA=$(printf '%s' "$ACCEPT_SHA" | tr '[:upper:]' '[:lower:]')
if [ -n "$ACCEPT_SHA" ] && [[ ! $ACCEPT_SHA =~ ^[0-9a-f]{64}$ ]]; then
  vault_die "empreinte acceptée invalide : sha256 hexadécimal de 64 caractères attendu"
fi

vault_require_all jq sha256sum

# Plan d'écriture : liste à plat [mount, nom, catégorie]. Aucune valeur lue.
PLAN=$(jq -c --arg stack "$STACK" '
  if (.vault | type) != "object" then error("vault absent") else . end
  | if .stack_name != $stack then error("stack_name différent de --stack") else . end
  | [(.vault.secrets // [])[] | {mount: "services", name: .nom, categorie: (.categorie // "humain")}]
  + [(.vault.variables // [])[] | select((.nom | type) != "string" or (.nom | test("^VERSION(_[A-Z0-9]+)*$") | not))
      | {mount: "env_variables", name: .nom, categorie: (.categorie // "humain")}]
' "$PARAMETRES" 2>/dev/null) ||
  vault_die "parametres.json invalide : objet vault et stack_name = ${STACK} attendus"

# Validation avant tout appel Vault : rien n'est écrit si une entrée est invalide.
while IFS=$'\t' read -r mount name categorie; do
  [ -n "$name" ] || vault_die "parametres.json : nom de clé vide"
  vault_check_key "$name"
  case "$categorie" in
    generable|variable|humain) ;;
    *) vault_die "catégorie invalide pour ${name} : ${categorie} (generable|variable|humain)" ;;
  esac
  if [ "$mount" = "services" ] && [ "$categorie" = "variable" ]; then
    vault_die "catégorie incohérente pour ${name} : variable attendue dans vault.variables (env_variables)"
  fi
  if [ "$mount" = "env_variables" ] && [ "$categorie" = "generable" ]; then
    vault_die "catégorie incohérente pour ${name} : generable attendue dans vault.secrets (services)"
  fi
done < <(printf '%s' "$PLAN" | jq -r '.[] | [.mount, .name, .categorie] | @tsv')

# Empreinte de la liste montrée à l'humain : section vault canonisée (noms et
# catégories). Une liste modifiée après le « oui » produit une autre empreinte.
# Les clés de version relèvent de vault-create-version-key.sh : hors plan, hors empreinte.
DIGEST=$(jq -cS '.vault | if (.variables | type) == "array"
    then .variables |= map(select((.nom | type) != "string" or (.nom | test("^VERSION(_[A-Z0-9]+)*$") | not)))
    else . end' "$PARAMETRES" 2>/dev/null | vault_sha256) ||
  vault_die "calcul de l'empreinte impossible (jq)"

if [ "$PRINT_DIGEST" = true ]; then
  printf '%s\n' "$DIGEST"
  exit 0
fi

[ "$DIGEST" = "$ACCEPT_SHA" ] ||
  vault_die "empreinte différente de la liste montrée à l'humain : accord annulé (relancer --print-digest et obtenir un nouveau « oui »)"

vault_require curl

if [ "$(printf '%s' "$PLAN" | jq '[.[] | select(.categorie == "generable")] | length')" -gt 0 ]; then
  vault_require openssl
fi

# Valeurs validées, lues une fois sur stdin (objet JSON, jamais en argument).
VALUES_JSON='{}'
if [ ! -t 0 ]; then
  input=$(cat)
  if [ -n "${input//[[:space:]]/}" ]; then
    printf '%s' "$input" | jq -e 'type == "object"' >/dev/null 2>&1 ||
      vault_die "valeurs sur stdin : objet JSON {\"NOM_CLE\": \"valeur\"} attendu"
    VALUES_JSON="$input"
  fi
fi

_value_of() {  # $1 = nom de clé ; stdout = valeur validée ou vide
  printf '%s' "$VALUES_JSON" | jq -r --arg k "$1" '
    if (has($k) and (.[$k] | type) == "string") then .[$k] else empty end'
}

declare -A STATUS=()

_print_statuses() {
  local entry name
  for entry in "$@"; do
    name="${entry%%|*}"
    printf '%s: %s\n' "$name" "${STATUS[$name]:-échec}"
  done
}

# Une écriture CAS par montage : lit l'objet, n'ajoute que les clés absentes,
# réécrit l'objet entier avec options.cas. Rejet CAS : relire et recalculer.
_process_mount() {  # $1 = montage ; $2.. = entrées « nom|catégorie »
  local mount="$1"
  shift
  local entries=("$@")
  local max_attempts=3 attempt=1
  local current cas new_data payload entry name categorie value
  local pending_names=()
  local pending_values=()
  local -A generated=()

  for entry in "${entries[@]}"; do
    name="${entry%%|*}"
    categorie="${entry#*|}"
    [ "$categorie" = "generable" ] || continue
    case " ${HEX_KEYS} " in
      *" ${name} "*)
        generated["$name"]="to_change-$(openssl rand -hex 32)" ;;
      *)
        generated["$name"]="to_change-$(openssl rand -base64 32)" ;;
    esac
  done

  while [ "$attempt" -le "$max_attempts" ]; do
    # Lecture stricte : l'objet relu est exactement celui qui sera écrit ;
    # 404 = objet absent (cas 0), aucun repli sur secret/.
    if vault_read_object_strict "$mount" "$STACK"; then
      current=$(vault_object_json "$VAULT_BODY")
      cas=$(vault_object_version "$VAULT_BODY")
    else
      current='{}'
      cas=0
    fi

    pending_names=()
    pending_values=()
    for entry in "${entries[@]}"; do
      name="${entry%%|*}"
      categorie="${entry#*|}"
      if vault_has_key "$current" "$name"; then
        STATUS["$name"]="existante, non modifiée"
        continue
      fi
      case "$categorie" in
        generable)
          value="${generated[$name]}"
          ;;
        variable|humain)
          value="$(_value_of "$name")"
          if vault_is_placeholder "$value"; then
            STATUS["$name"]="à créer par l'humain"
            continue
          fi
          ;;
      esac
      pending_names+=("$name")
      pending_values+=("$value")
    done

    if [ "${#pending_names[@]}" -eq 0 ]; then
      _print_statuses "${entries[@]}"
      return 0
    fi

    new_data="$current"
    for i in "${!pending_names[@]}"; do
      new_data=$(printf '%s' "$new_data" |
        K="${pending_names[$i]}" V="${pending_values[$i]}" \
        jq -c 'if has(env.K) then . else . + {(env.K): env.V} end')
    done
    payload=$(printf '%s' "$new_data" | jq -c --argjson cas "$cas" '{options: {cas: $cas}, data: .}')

    if vault_post_json "/v1/${mount}/data/${STACK}" "$payload"; then
      for name in "${pending_names[@]}"; do STATUS["$name"]="écrite"; done
      _print_statuses "${entries[@]}"
      return 0
    fi

    case "$VAULT_STATUS" in
      403)
        for name in "${pending_names[@]}"; do STATUS["$name"]="échec"; done
        _print_statuses "${entries[@]}"
        vault_die "403 en écriture sur ${mount}/data/${STACK} : policy AppRole insuffisante (read+create+update, sans joker) — propriétaire du workspace"
        ;;
      000)
        for name in "${pending_names[@]}"; do STATUS["$name"]="échec"; done
        _print_statuses "${entries[@]}"
        vault_die "Vault injoignable (${VAULT_ADDR})"
        ;;
      *) : ;;  # rejet CAS ou erreur transitoire : relire et recalculer, jamais forcer
    esac
    attempt=$((attempt + 1))
  done

  for name in "${pending_names[@]}"; do STATUS["$name"]="échec"; done
  _print_statuses "${entries[@]}"
  printf '%s\n' "écriture ${mount}/data/${STACK} : échec après ${max_attempts} tentatives CAS" >&2
  return 1
}

vault_install_cleanup
vault_login_write

EXIT_CODE=0
for mount in services env_variables; do
  entries=()
  while IFS=$'\t' read -r name categorie; do
    [ -n "$name" ] && entries+=("${name}|${categorie}")
  done < <(printf '%s' "$PLAN" | jq -r --arg m "$mount" '.[] | select(.mount == $m) | [.name, .categorie] | @tsv')
  [ "${#entries[@]}" -gt 0 ] || continue
  _process_mount "$mount" "${entries[@]}" || EXIT_CODE=1
done

exit "$EXIT_CODE"
