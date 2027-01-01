---
name: agent-secrets
description: "Charger depuis Vault les secrets propres à l'agent (agents_secrets/<workflow>/agent-<nom>) comme variables d'environnement d'UNE commande, avec l'identité OIDC Authentik de l'agent. Lire juste après les instructions de l'agent, et utiliser dès qu'une commande a besoin d'un secret personnel de l'agent : jeton ou clé d'API, secret de webhook, mot de passe d'application. Ne couvre pas les secrets des stacks. Déclencheurs : secret d'agent, agents_secrets, variable d'environnement depuis Vault, vault-run."
compatibility: "bash, curl, jq ; accès HTTPS à Authentik et à Vault"
metadata:
  author: Gsyltc
---

# Secrets de l'agent

Chaque agent ne garde dans son environnement que ses identifiants d'accès. Ses secrets restent dans
Vault et sont chargés **par commande** : chaque commande d'un agent tourne dans son propre
processus, une variable chargée ne survit pas à la suivante.

## Workflow

- Step 0: Vérifier les variables d'identité, sans afficher de valeur. Aucune variable `AGENT_OIDC_*` : agent sans identité, ne pas appeler le script, utiliser les secrets déjà présents ; un secret nécessaire manque : arrêt et demande à l'humain (halt-and-ask). Au moins une variable `AGENT_OIDC_*` mais pas les cinq variables : arrêt et signalement à l'humain
- Step 1: Relever le segment `<workflow>` : le workflow de la définition de l'agent, ou `common` pour un agent partagé ; s'il n'est pas connu, le demander à l'humain
- Step 2: Lister les noms de clés : `bash $SKILL_DIR/scripts/vault-run.sh --workflow <workflow> --keys`
- Step 3: Lancer la commande : `bash $SKILL_DIR/scripts/vault-run.sh --workflow <workflow> -- <commande>`
- Step 4: Sur erreur, rapporter le message tel quel à l'humain et arrêter la tâche qui dépend du secret

## Critères de complétion

- [ ] Les cinq variables d'environnement étaient présentes ; sans identité, seuls des secrets déjà présents ont servi ; identité partielle, l'humain a été sollicité.
- [ ] Avec les cinq variables, la commande a été lancée par `vault-run.sh` et son code retour est rapporté.
- [ ] Aucune valeur de secret n'apparaît dans les sorties, commentaires, livrables ou notifications.
- [ ] Une identité absente, un refus ou un secret manquant est signalé à l'humain, sans contournement.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Usage

Vérification de Step 0 (noms seulement) :

```bash
for v in VAULT_ADDR AGENT_OIDC_TOKEN_URL AGENT_OIDC_CLIENT_ID AGENT_OIDC_USERNAME AGENT_OIDC_APP_PASSWORD; do
  [ -n "${!v:-}" ] && echo "$v présente" || echo "$v absente"
done
```

La commande voit une variable par clé du secret. Pour qu'elle soit développée dans la commande et
non par le shell appelant, l'écrire entre apostrophes dans `bash -c`.

Un secret passé en argument est visible par `ps` : le transmettre par l'entrée standard ou un
descripteur. Exemple avec un en-tête HTTP (`printf` est interne au shell, curl 7.55 ou plus ; la
valeur doit tenir sur une ligne) :

```bash
bash "$SKILL_DIR/scripts/vault-run.sh" --workflow <workflow> -- bash -c '
  curl -sS -H @<(printf "X-Webhook-Token: %s\n" "$WEBHOOK_TOKEN") "$0"
' "https://service.example/webhook/cible"
```

`WEBHOOK_TOKEN` est un nom d'exemple : employer un nom rendu par `--keys`.

`$SKILL_DIR` désigne le répertoire de ce `SKILL.md`.

## Règles

- Ne jamais lancer une commande qui affiche l'environnement ou une valeur (`env`, `printenv`, `set`,
  `echo "$CLE"`, `set -x`, `curl -v`).
- Ne jamais écrire une valeur dans un fichier.
- Aucun appel direct à Authentik ou à Vault pour lire un secret : passer par le script.
- Ne lire que son propre secret. Aucune écriture dans `agents_secrets` : réservée à l'humain.
- Aucun repli sur une autre identité (AppRole des stacks comprise).
- Identité partielle, ou secret nécessaire absent sans identité : halt-and-ask à l'humain. Le montage Vault (`agent-jwt`) et le rôle (`agents`) sont des valeurs par défaut de la skill : ne pas les demander.

## Références

- [`references/mise-en-place.md`](references/mise-en-place.md) : actions humaines dans Authentik et
  Vault, variables d'environnement, rotation, erreurs. À lire pour mettre en service un agent ou
  traiter une erreur.
