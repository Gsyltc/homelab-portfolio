---
name: agent-onboarding
description: "Créer un agent authentifié : compte de service Authentik agent-<nom>, entité, alias et appartenance au groupe dans Vault, puis rappels des étapes manuelles (App Password, variables d'environnement, secret de l'agent). Contrôle les droits avant toute écriture et s'arrête pour les demander à l'humain. Utiliser pour ajouter un agent au dispositif d'authentification des agents (Authentik + Vault) ou vérifier ses droits de provisionnement. Déclencheurs : ajouter un agent, créer un agent authentifié, agent-<nom>, onboarding d'agent, entité Vault d'agent, compte de service Authentik d'agent."
compatibility: "python3 (>= 3.9, bibliothèque standard), multica CLI ; accès HTTPS à Authentik et à Vault"
metadata:
  author: Gsyltc
---

# Création d'agents authentifiés (Authentik et Vault)

Rôle du Tech Lead : créer, pour un agent du workspace, son compte Authentik et ses identités Vault, afin
que la skill `agent-secrets` lise ses secrets avec sa propre identité. Ce que la skill ne peut pas
faire (copier l'App Password créé et le saisir dans l'environnement de l'agent, variables d'environnement, secret de l'agent) revient à l'humain et lui est rappelé en fin de commande.

## Workflow

- Step 1: Lire [`references/mode-d-emploi.md`](references/mode-d-emploi.md), puis nommer l'agent à ajouter (`--only <Nom>`) ; plusieurs agents seulement si l'humain les a listés
- Step 2: Contrôler les droits : `python3 $SKILL_DIR/scripts/provision_agent_accounts.py rights --only <Nom>`
- Step 3: Droit manquant : arrêt, demander à l'humain ce qui est affiché, ne rien contourner ; reprendre au Step 2 une fois accordé
- Step 4: Simuler : `python3 $SKILL_DIR/scripts/provision_agent_accounts.py onboard --only <Nom> --dry-run`, puis présenter le résultat à l'humain
- Step 5: Après l'accord humain explicite sur ce résultat, lancer sans `--dry-run`
- Step 6: Rapporter le résultat et le rappel final tels qu'affichés ; la saisie de l'App Password dans l'environnement de l'agent, les variables et le secret restent à l'humain

## Critères de complétion

- [ ] Les droits ont été contrôlés avant la première écriture ; un manque a été demandé à l'humain, sans contournement.
- [ ] La simulation a été montrée et l'accord humain explicite obtenu avant l'écriture.
- [ ] Chaque entité Vault traitée est liée au groupe `gaston-agents`, et le script l'a relu sur l'entité (`Lien au groupe … : lié`).
- [ ] Les droits de provisionnement encore attachés sont signalés à l'humain pour qu'il les détache.
- [ ] Le compte rendu liste ce qui a été créé, ce qui existait déjà et le rappel final (App Password à copier depuis Authentik et à saisir à la main, variables d'environnement, secret de l'agent, retrait des droits temporaires).
- [ ] Aucun secret (App Password, jeton, mot de passe) n'apparaît dans l'issue, les commentaires ou les livrables.

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Règles

- Seuls `rights`, `accounts`, `vault-identities` et `onboard` sont lancés par un Tech Lead. `provision` et `setup` sont réservés à l'humain.
- Le script crée l'App Password du nouveau compte dans Authentik mais ne le lit ni ne l'affiche ; un agent n'écrit **jamais** l'environnement d'un autre agent : l'humain copie l'App Password depuis Authentik et le saisit à la main (clé `AGENT_OIDC_APP_PASSWORD`). Compte déjà existant : aucun App Password créé, à créer à la main.
- Création seule : un compte, une entité ou un alias existant n'est ni modifié ni supprimé. Pas de création de groupe.
- Les droits de provisionnement viennent d'un groupe (Vault `gaston-agent-manager`, Authentik) que l'humain attache puis **détache** ; les groupes ne sont pas supprimés. Les demander, ne pas se les attribuer.
- Ne traiter que les agents nommés par l'humain, avec `--only`. `--all` est réservé à l'humain.
- Aucun secret affiché, journalisé ou passé en argument. Les jetons viennent de l'environnement (`AUTHENTIK_PROVISION_TOKEN`, `VAULT_TOKEN` ou l'AppRole d'écriture `VAULT_WRITE_APPROLE_*`). L'accessor non secret du montage `agent-jwt` vient de `VAULT_JWT_ACCESSOR` (ou `VAULT_JWT_ROLE`, nom plus ancien), sinon il est lu sur Vault.
- Variable d'environnement obligatoire absente : halt-and-ask, sans la deviner.

## Références

- [`references/mode-d-emploi.md`](references/mode-d-emploi.md) : commandes, droits contrôlés, rappel final, mise en place côté Vault, cas particuliers.
- Skill `agent-secrets` : lecture par l'agent de ses propres secrets ; sa mise en place (variables, Authentik, Vault) est dans `references/mise-en-place.md`.

`$SKILL_DIR` désigne le répertoire de ce `SKILL.md`.
