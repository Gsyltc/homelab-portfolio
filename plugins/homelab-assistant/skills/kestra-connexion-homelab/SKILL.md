---
name: kestra-connexion-homelab
description: "Joindre le Kestra du Homelab à travers Authentik : hôte, tenant, API, serveur MCP, identifiants par variables d'environnement, flux de déploiement exposé par l'outil deploy_stack. Utiliser avant toute opération sur Kestra : vérifier l'accès, lister les outils MCP, lancer un déploiement validé. Déclencheurs : Kestra, MCP, deploy_stack, configure_services, Authentik, 302, 401."
compatibility: "curl et python3 ; dans l'environnement de l'agent : HOMELAB_DOMAIN et, au choix, AUTHENTIK_APP_USER / AUTHENTIK_APP_PASSWORD ou AGENT_OIDC_USERNAME / AGENT_OIDC_APP_PASSWORD ; accès réseau à kestra.<HOMELAB_DOMAIN>."
metadata:
  user-invocable: "false"
  author: Gsyltc
---

# Connexion Kestra du Homelab

## Workflow

- Step 1: Vérifier, sans lire leurs valeurs, que HOMELAB_DOMAIN et une paire d'identifiants (section Authentification) sont définies
- Step 2: Lancer directement `python3 scripts/kestra_check.py` (lecture seule), sans `vault-run.sh`
- Step 3: Contrôler le code retour et rapporter tout échec tel quel
- Step 4: Pour un lancement, exiger les deux validations explicites (Tech Lead puis humain)
- Step 5: Rendre compte sans secret, sans source de flux et sans en-tête HTTP

## Critères de complétion

- [ ] `kestra_check.py` se termine avec le code 0, ou son motif d'échec est rapporté.
- [ ] Aucun `tools/call` n'a été envoyé sans les deux validations.
- [ ] Ni identifiant, ni domaine, ni source de flux n'apparaît dans le compte rendu.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Prérequis

- `HOMELAB_DOMAIN`, valeur non secrète, est définie dans l'**environnement de l'agent**, pas dans Vault. Absente : la demander à l'humain, sans la fixer soi-même.
- Une paire d'identifiants (section Authentification) est définie dans le même environnement.
- Lancer `kestra_check.py` et les requêtes à Kestra **directement**, jamais à travers `vault-run.sh` de la skill `agent-secrets` : ce script retire `AGENT_OIDC_APP_PASSWORD` de l'environnement de la commande, et `kestra_check.py` s'arrête alors en code 2 (« variables absentes »).

## Coordonnées

| Paramètre | Valeur |
| --- | --- |
| Hôte | `https://kestra.${HOMELAB_DOMAIN}` |
| Tenant | `main` |
| API REST | `/api/v1/main` (`/api/v1/configs` est hors tenant) |
| Serveur MCP | `/api/v1/main/mcp/default` (JSON-RPC, réponse JSON ou SSE) |
| Flux de déploiement | `gaston.deploiement/configure_services` |
| Outil MCP de ce flux | `deploy_stack` |

## Authentification

Authentik précède Kestra et attend un compte Authentik avec son App Password. La skill ne porte aucun identifiant propre à Kestra.

Mécanisme : Authentik valide le Basic (App Password), retire `Authorization`, puis réinjecte un Basic de Kestra tiré des attributs `kestra_username` / `kestra_password` du groupe `kestra-users`, seul groupe lié à l'application.

Paires de variables, dans cet ordre fixe. La première dont les deux variables sont définies est retenue, sans mélanger les paires :

1. `AUTHENTIK_APP_USER` / `AUTHENTIK_APP_PASSWORD`
2. `AGENT_OIDC_USERNAME` / `AGENT_OIDC_APP_PASSWORD` (identité de l'agent)

- En-tête Basic à **chaque requête** : un cookie de session seul reçoit un 302.
- Un 302, un 401 ou un 403 se rapporte tel quel : aucun second essai, ni avec l'autre paire ni avec d'autres identifiants.

Lecture des échecs :

| Statut | Cause à vérifier |
| --- | --- |
| 302 | Basic non reconnu par Authentik |
| 401 | attributs `kestra_*` absents, ou différents du Basic de Kestra |
| 403 | politique de l'application |

## Secrets

- Référencer les identifiants par leur nom de variable. Ne jamais les afficher.
- Les passer à `curl` par l'entrée standard (`-K -`) : jamais en argument (`-u`, `-H`), jamais dans un fichier.
- Ne pas utiliser `-v`, `--trace`, `-L` ni `set -x`.
- **Ne jamais lire, exporter ou afficher la source d'un flux** : elle a contenu des secrets en clair. Cela exclut `GET /api/v1/main/flows/...` (recherche comprise), `kestractl flows` et l'export par l'interface. Pour savoir si le flux est exposé, `tools/list` suffit.

## Vérifier l'accès

```bash
python3 scripts/kestra_check.py
```

Le script lit `/api/v1/configs`, puis ouvre une session MCP et appelle `tools/list`. Il n'envoie jamais `tools/call` et n'affiche que le statut, la version, les noms d'outils et de leurs entrées.

| Code | Sens |
| --- | --- |
| 0 | API à 200 et `deploy_stack` exposé |
| 1 | Kestra joint, `deploy_stack` absent |
| 2 | Kestra non joint (variable manquante, redirection, refus, réponse illisible) |

Résultat de référence (HOM-914) : code 0, `/api/v1/configs` à 200, outils `hello_world` et `deploy_stack`.

## Lancer `deploy_stack`

Aucun lancement sans la **double validation explicite** : Tech Lead Homelab, puis humain. L'accès prouvé par le Step 2 n'autorise rien.

**`mode=plan` n'est pas en lecture seule** : le flux exécute `terraform init --upgrade`, peut créer le workspace Terraform et, selon `middleware`, écrit dans Valkey. Il exige les mêmes validations qu'un `apply`.

| Entrée | Valeurs |
| --- | --- |
| `service_name` | nom du service ou de la stack |
| `environment` | `production` (branche `master`) ou `developpement` (branche `ci`) |
| `type` | `swarm` ou `services` |
| `mode` | `plan`, `apply` ou `destroy` |
| `middleware` | laisser la valeur par défaut (`Ne pas configurer Traefik`) |
| `service_url` | laisser la valeur par défaut |

Une requête MCP s'envoie ainsi. Le corps ne contient aucun secret.

```bash
kestra_mcp() {  # $1 : corps JSON-RPC ; arguments suivants : options curl
  local body=$1; shift
  local user=AUTHENTIK_APP_USER password=AUTHENTIK_APP_PASSWORD
  if [ -z "${AUTHENTIK_APP_USER:-}" ] || [ -z "${AUTHENTIK_APP_PASSWORD:-}" ]; then
    user=AGENT_OIDC_USERNAME password=AGENT_OIDC_APP_PASSWORD
  fi
  printf 'user = "%s:%s"\n' "${!user}" "${!password}" |
    curl -q -sS -K - "$@" \
      -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
      --data "$body" "https://kestra.${HOMELAB_DOMAIN}/api/v1/main/mcp/default"
}
```

1. `initialize` avec `-D -`, pour relever l'en-tête de réponse `mcp-session-id`.
2. `notifications/initialized` avec `-H "mcp-session-id: <id>"`.
3. `tools/call` avec le même en-tête, `"name": "deploy_stack"` et les entrées dans `"arguments"`. Cet appel n'a pas encore été éprouvé.

Ne pas réémettre un `tools/call` resté sans réponse : le flux a pu démarrer. Un état d'exécution illisible n'est jamais rendu réussi.
