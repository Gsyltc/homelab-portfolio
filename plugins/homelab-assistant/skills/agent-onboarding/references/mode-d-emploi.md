# Création d'agents authentifiés : mode d'emploi

Script : `scripts/provision_agent_accounts.py` (Python 3.9+, bibliothèque standard). Tests :
`tests/test_provision_agent_accounts.py`. `$SKILL_DIR` désigne le répertoire de la skill.

## Sous-commandes

| Commande | Qui | Ce qu'elle fait |
| --- | --- | --- |
| `rights` | tout acteur | Contrôle en lecture seule des droits de l'acteur courant. Aucune écriture. |
| `onboard` | Tech Lead ou humain | Compte Authentik et App Password, identités Vault, rappels. |
| `accounts` | Tech Lead ou humain | Compte Authentik `agent-<nom>` et son App Password seulement. |
| `vault-identities` | Tech Lead ou humain | Entité, alias et appartenance au groupe dans Vault. |
| `provision` | **humain seulement** | Environnement des agents, rotation et réparation des App Passwords. |
| `setup` | **humain seulement** | Groupe, provider et application s'ils manquent. Inutile quand l'application `vault` existe. |

`accounts`, `vault-identities`, `onboard` et `provision` refusent de s'exécuter sans `--only <Nom>`
(répétable). `--all` traite tous les agents : réservé à l'humain. La mise en service est limitée aux
agents désignés par l'humain.

Le nom de compte vient du nom de l'agent : premier mot avant ` - ` (`Stuart - Tech Lead Homelab` donne
`agent-stuart`), sinon dernier mot (`Spécialiste Kestra` donne `agent-kestra`). `--name-map "Nom=slug"`
impose un nom.

## Ajouter un agent

```bash
export AUTHENTIK_URL="https://authentik.example" VAULT_ADDR="https://vault.example"
read -rs AUTHENTIK_PROVISION_TOKEN && export AUTHENTIK_PROVISION_TOKEN
python3 "$SKILL_DIR/scripts/provision_agent_accounts.py" rights --only <Nom>
python3 "$SKILL_DIR/scripts/provision_agent_accounts.py" onboard --only <Nom> --dry-run
python3 "$SKILL_DIR/scripts/provision_agent_accounts.py" onboard --only <Nom> --client-id <Client ID>
```

Identité Vault : `VAULT_TOKEN`, sinon l'AppRole `VAULT_WRITE_APPROLE_ROLE_ID` /
`VAULT_WRITE_APPROLE_SECRET_ID`. Accessor du montage (non secret) : `--auth-accessor`, sinon
`VAULT_JWT_ACCESSOR`, sinon `VAULT_JWT_ROLE` (nom plus ancien), sinon lu sur `sys/auth/agent-jwt`.

`onboard` s'arrête au premier problème et le demande à l'humain :

1. Contrôle des droits Vault avant la première écriture.
2. Compte Authentik (`accounts`) : `POST core/users/service_account/` crée le compte et son App Password,
   `POST core/groups/<pk>/add_user/` l'ajoute à `gaston-agents`, `PATCH core/users/<pk>/` pose le chemin
   `goauthentik.io/service-accounts/agents` et le nom. La clé est dans la réponse du premier appel : le
   script ne la conserve pas et ne l'affiche pas. Le porteur du jeton API peut toutefois l'obtenir en
   refaisant l'appel à la main : seul le journal d'audit d'Authentik le montre.
3. Identités Vault : entité `agent-<nom>`, alias sur `agent-jwt`, membre de `gaston-agents`. Le lien au
   groupe est relu sur l'entité ; un lien absent est un échec. Les policies du groupe sont affichées.
4. Rappels et étapes manuelles.

Création seule : un compte, une entité ou un alias existant n'est jamais modifié. Un compte existant ne
reçoit pas d'App Password (Authentik le créerait sur le compte du porteur du jeton) : l'humain le crée.

## Droits de l'acteur

| Système | Droits |
| --- | --- |
| Authentik, globaux | `add_user`, `add_token` |
| Authentik, limités au groupe `gaston-agents` | `view_group`, `add_user_to_group` |
| Authentik, limités aux comptes créés (permissions initiales) | `view_user`, `change_user` |
| Vault | la policy bornée du groupe `gaston-agent-manager` (skill `agent-secrets`, `references/mise-en-place.md`) |

Les droits Vault sont contrôlés avant toute écriture. Les droits Authentik `add_user` et `add_token` ne
se testent pas sans écrire : la première écriture s'arrête sur un refus. Un droit manquant se demande à
l'humain, qui l'attache pour l'opération puis le **détache**. Les groupes ne sont pas supprimés. Ces
droits permettent de modifier les identités des agents : ne pas les laisser attachés.

## Après la création (humain)

1. Copier l'App Password dans Authentik (Directory, Tokens and App passwords, identifiant
   `service-account-agent-<nom>-password`).
2. Le saisir à la main dans l'environnement de l'agent, clé `AGENT_OIDC_APP_PASSWORD`. Jamais dans une
   issue, un commentaire ni un fichier.
3. Ajouter `VAULT_ADDR`, `AGENT_OIDC_TOKEN_URL`, `AGENT_OIDC_CLIENT_ID` et `AGENT_OIDC_USERNAME`.
   `multica agent env set` remplace tout l'environnement : relire d'abord avec `multica agent env get`
   (valeurs masquées conservées), jamais `--show-values`.
4. Créer le secret `agents_secrets/<workflow>/agent-<nom>`.
5. Détacher les droits de provisionnement de l'acteur.

Les cinq variables sont obligatoires : si l'une manque, l'agent s'arrête et demande à l'humain.

## Rotation des App Passwords

Un App Password expire (180 jours par défaut, `--expires-days`) et Authentik le supprime alors. Un
contrôle hebdomadaire des dates ouvre une issue quand il reste moins de 30 jours. L'**humain** fait la
rotation avec un jeton de superutilisateur dans `AUTHENTIK_API_TOKEN`, qu'il révoque ensuite :

```bash
python3 "$SKILL_DIR/scripts/provision_agent_accounts.py" provision --only <Nom> --rotate-token --client-id <client_id> --dry-run
python3 "$SKILL_DIR/scripts/provision_agent_accounts.py" provision --only <Nom> --rotate-token --client-id <client_id>
```

L'ancien App Password est supprimé avant la création du nouveau : en cas d'échec, relancer la même
commande.

## `provision`

- Jeton de **superutilisateur** obligatoire : `POST core/tokens/` crée sinon le jeton sur le compte du
  porteur. Le script le vérifie avant toute écriture, puis contrôle le propriétaire du jeton créé.
- Lancé par le propriétaire de l'agent ou un administrateur du workspace (un agent reçoit 403).
- L'App Password va d'Authentik à l'entrée standard de `multica agent env set`, sans affichage. Si le
  dépôt échoue, il est supprimé. La lecture de sa clé laisse un événement « secret view » dans Authentik.

| Situation | Action |
| --- | --- |
| Compte existant hors du groupe ou d'un autre chemin | `--repair-account` |
| App Password existant mais absent de l'environnement | `--rotate-token` |
| Variable non secrète à changer | `--force-env` |

Codes retour : `0` fait ou déjà conforme ; `1` à revoir ; `2` le script ne démarre pas.

## Vérification

Parcours validé sur l'instance pour la création de comptes, d'identités et la lecture d'un secret par un
script de test. `provision`, `setup` et `vault-run.sh` (skill `agent-secrets`) n'ont été vérifiés que sur
des réponses simulées.
