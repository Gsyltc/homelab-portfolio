---
auteurs: Sylvain Goubaud
parties_prenantes: Propriétaire de la plateforme, Tech Lead Homelab, Expert n8n
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-31"
supersedes: ""
superseded_by: ""
---

# Secrets Vault propres à chaque agent, authentification OIDC par Authentik

## Status

Accepted

## Date de création

2026-12-31

## Contexte

- **Problème** : les agents gardent des secrets applicatifs dans leurs variables d'environnement.
- **Existant** : Vault contient des secrets au chemin `agents_secrets/<workflow>/agent-<nom>` (KV v2), dont les clés sont nommées comme des variables d'environnement.
- **Technique** : l'accès Vault actuel repose sur des identités AppRole partagées, réservées aux secrets des stacks ; Authentik est disponible comme fournisseur OIDC.
- **Technique** : chaque commande d'un agent s'exécute dans son propre processus, et la plateforme n'offre aucun point d'exécution avant une tâche.
- **Sécurité** : un agent ne lit que ses propres secrets et n'en écrit aucun.
- **Tension** : une identité par agent ⇄ une administration limitée à ajouter un agent.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Isolation : un agent ne lit que ses secrets | must |
| CRI-002 | Aucune valeur de secret dans les sorties, les arguments ou les fichiers | must |
| CRI-003 | Identités gérées au même endroit que les autres comptes | should |
| CRI-004 | Une seule policy Vault pour tous les agents | should |

## Décision

Chaque agent s'authentifie auprès d'Authentik, puis de Vault, et charge ses secrets **pour une seule commande**.

- **Identité** : compte de service Authentik `agent-<nom>` sous `goauthentik.io/service-accounts/agents`, membre de `gaston-agents`, avec un app password expirant.
- **Jeton** : flux `client_credentials` sur un provider OAuth2 dédié, puis méthode JWT de Vault (`user_claim` = `preferred_username`, groupe `gaston-agents` exigé).
- **Vault** : une entité `agent-<nom>` par agent ; toutes les entités sont dans un groupe qui porte une policy unique, en lecture seule sur `agents_secrets/data/+/{{identity.entity.name}}` et sur la lecture de sa propre entité.
- **Chargement** : un script exporte les clés du secret pour la commande qu'il lance, puis révoque le jeton Vault.
- **Identité absente ou inattendue** : arrêt et erreur adressée à l'humain, sans repli.
- **Porteur** : une skill partagée `agent-secrets`, distincte de `homelab-vault-access`, qui garde son accès AppRole aux secrets des stacks.

## Conséquences

### Positives

- **POS-001** : seuls les identifiants d'accès restent dans l'environnement des agents.
- **POS-002** : ajouter un agent demande un compte, une entité et un alias, sans nouvelle policy.
- **POS-003** : les droits d'écriture sur les secrets des stacks ne sont pas diffusés avec la nouvelle skill.

### Négatives

- **NEG-001** : un agent peut afficher ses propres secrets par la commande qu'il lance.
  - Mitigation : règle d'usage dans la skill ; la policy borne l'exposition à ses secrets.
- **NEG-002** : la détention d'un app password donne accès aux secrets de l'agent.
  - Mitigation : expiration, rotation et journal d'audit Vault.
- **NEG-003** : un compte capable de modifier les utilisateurs Authentik ou les entités Vault peut usurper un agent.
  - Mitigation : ces droits restent réservés à l'humain.
- **NEG-004** : une panne d'Authentik empêche tout chargement de secret.
- **NEG-005** : un secret requis au démarrage du processus d'un agent n'est pas couvert.

## Alternatives étudiées

### ALT-001 - AppRole par agent

Chaque agent reçoit un `role_id` et un `secret_id`.

**Raison du rejet** : les identités seraient gérées hors d'Authentik, avec une rotation propre à Vault.

### ALT-002 - Chargement au démarrage du processus

Un lanceur sur la machine d'exécution exporte tous les secrets avant le démarrage de l'agent.

**Raison du rejet** : toutes les valeurs resteraient lisibles pendant la tâche, et la configuration d'exécution devrait changer.

### ALT-003 - Une policy par agent

**Raison du rejet** : une policy à créer et maintenir par agent, alors qu'une policy à gabarit produit la même isolation.

## Notes d'implémentation

- **IMP-001** : skill `agent-secrets` et script `vault-run.sh --workflow <workflow> -- <commande>` ; app password transmis par l'entrée standard.
- **IMP-002** : vérifier que l'entité lue porte le nom `agent-<nom>` ; un refus de lecture signale un groupe manquant.
- **IMP-003** : refuser les clés qui ne sont pas des noms de variables, ainsi que `PATH`, `HOME`, `BASH_ENV`, `LD_*` et `MULTICA_*`.
- **IMP-004** : variables d'amorçage : `VAULT_ADDR`, `AGENT_OIDC_TOKEN_URL`, `AGENT_OIDC_CLIENT_ID`, `AGENT_OIDC_USERNAME`, `AGENT_OIDC_APP_PASSWORD`.
- **IMP-005** : documenter les actions humaines : provider Authentik, méthode JWT, policy, groupe, entités, alias, audit et rotation.
- **IMP-006** : premier consommateur : l'agent n8n, pour le retour du webhook ; les autres agents ensuite.
- **IMP-007** : tests du script à valeurs synthétiques.

## Historique des amendements

- `2026-12-31` : Ajouter un agent demande aussi un app password et son appartenance au groupe Vault (précise POS-002).
- `2026-12-31` : La liste des noms refusés d'IMP-003 couvre aussi le préfixe `_as_` et les variables qui changent le comportement d'une commande (interpréteurs, chargeur, Git, certificats, mandataires) ainsi que `AGENT_OIDC_*`. La liste de référence, qui remplace celle d'IMP-003, est dans la [documentation de mise en place](../plugins/general-purpose-assistant/skills/agent-secrets/references/mise-en-place.md).
- `2026-12-31` : Conséquence négative : des processus du même utilisateur système peuvent lire l'environnement des autres, donc leur app password ; CRI-001 n'est tenu qu'avec un utilisateur ou un conteneur par agent.
- `2026-12-31` : Mise en service limitée à un agent pilote (l'agent n8n) ; les autres agents ne reçoivent d'identifiants qu'une fois isolés les uns des autres. Le risque de lecture de l'environnement du pilote est accepté pendant cette période.
- `2026-12-31` : Remplace « provider OAuth2 dédié » (Décision) : l'application Authentik `vault` existante sert aux agents. Le montage Vault est `agent-jwt`, le rôle `agents`, le groupe `gaston-agents` est interne. Le `client_id` est partagé avec la connexion humaine.
- `2026-12-31` : Le rôle `agents` exige le groupe `gaston-agents`, avec un jeton de 5 minutes et 3 usages (validé par Sylvain Goubaud). La restriction par adresse (`token_bound_cidrs`) reste facultative.
- `2026-12-31` : Les cinq variables d'amorçage sont obligatoires, l'une absente provoque un arrêt et une demande à l'humain (précise IMP-004).
- `2026-12-31` : Remplace l'entrée « Mise en service limitée à un agent pilote » : le groupe pilote comprend l'agent n8n et l'agent de notifications, conservé à titre de test. Le risque de lecture de l'environnement est accepté pour ces deux agents. Validé par Sylvain Goubaud.
- `2026-12-31` : Le groupe pilote comprend aussi le Tech Lead Homelab et l'agent Kestra, qui portent déjà un App Password ; le risque de lecture de l'environnement est accepté pour ces quatre agents. L'App Password du Tech Lead garde son échéance de décembre 2027, par exception aux 180 jours ; celui de l'agent Kestra, expiré, le reste jusqu'à son renouvellement. Validé par Sylvain Goubaud.
- `2026-12-31` : Remplace la mitigation de NEG-003 : les Tech Leads créent les agents (compte, App Password, entité, alias, groupe) avec des droits que l'humain attache pour l'opération puis détache, bornés par une policy. Un porteur de ces droits peut encore usurper un agent en rattachant un alias ou en changeant les membres du groupe ; la mitigation est le détachement et le journal d'audit. Validé par Sylvain Goubaud.
- `2026-12-31` : Le Tech Lead reçoit la clé de l'App Password dans la réponse de création : l'outil ne la conserve ni ne l'affiche, mais le contrôle reste comportemental, avec le journal d'audit Authentik (précise NEG-002). L'humain saisit la clé dans l'environnement de l'agent.
- `2026-12-31` : L'identité Vault de provisionnement peut être l'AppRole d'écriture de l'ADR-0057, à qui les droits d'identité sont attachés temporairement. La policy nominative de l'ADR-0057 s'en trouve élargie pendant l'attache. Validé par Sylvain Goubaud, qui conserve cette identité.
- `2026-12-31` : Chaque entité créée est liée au groupe `gaston-agents` et ce lien est relu après l'écriture ; un lien absent est un échec (précise IMP-002).
- `2026-12-31` : Les App Passwords expirent après 180 jours ; un contrôle hebdomadaire signale à l'humain ceux qui expirent sous 30 jours, et l'humain fait la rotation.
- `2026-12-31` : Le groupe `gaston-agents` porte aussi des policies sur les secrets des stacks. Tant que leur analyse, reportée par l'humain, n'est pas faite, CRI-001 et POS-003 ne sont pas garantis. Analyse reportée par Sylvain Goubaud (HOM-853).
- `2027-01-01` : Remplacement partiel par [ADR-0172](0172-chargement-des-secrets-vault-par-tous-les-agents.md). Pour un agent sans aucune variable `AGENT_OIDC_*`, l'arrêt sans repli et l'obligation des cinq variables d'amorçage ne s'appliquent plus : il utilise les secrets de son environnement et s'arrête seulement si un secret nécessaire manque. Une identité partielle, refusée ou inattendue provoque toujours l'arrêt.
- `2027-01-01` : L'App Password de l'agent sert aussi à l'authentifier auprès de Kestra, à travers Authentik, en plus d'obtenir le jeton Vault (PR #525). Cette authentification lit le mot de passe dans l'environnement de l'agent, hors du script de chargement des secrets.

## Références

- **REF-001** : [ADR-0057 - Écriture des clés Vault d'une nouvelle stack](0057-ecriture-cles-vault-nouvelle-stack.md) — dépend de
- **REF-002** : [ADR-0059 - Contrôle des valeurs Vault sans émission](0059-controle-valeurs-vault-sans-emission.md) — dépend de
- **REF-003** : [ADR-0164 - Contrôle en lecture seule après le déploiement d'un service](0164-homelab-controle-en-lecture-seule-apres-le-deploiement-d-un-service.md) — dépend de
- **REF-004** : [Authentification machine à machine Authentik](https://docs.goauthentik.io/add-secure-apps/providers/oauth2/machine_to_machine/)
- **REF-005** : [Méthode JWT/OIDC de Vault](https://developer.hashicorp.com/vault/api-docs/auth/jwt)
