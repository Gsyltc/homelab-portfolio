---
auteurs: Sylvain Goubaud
parties_prenantes: Propriétaire de la plateforme, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2027-01-01"
supersedes: "0171"
superseded_by: ""
---

# Chargement des secrets Vault par tous les agents

## Status

Accepted

## Date de création

2027-01-01

## Contexte

- **Problème** : un agent a abandonné un envoi faute de variables d'environnement, alors que les secrets d'agent sont prévus dans Vault et que la capacité de chargement lui était attribuée.
- **Existant** : aucune définition d'agent ne demande de charger ces secrets.
- **Technique** : une variable chargée ne survit pas à la commande qui l'a reçue.
- **Technique** : les agents partagés entre les workflows n'appartiennent à aucun d'eux, alors que le chemin d'un secret contient un nom de workflow.
- **Sécurité** : les identités d'agent restent limitées à un groupe pilote.
- **Décision en place** : ADR-0171 impose l'arrêt sans repli quand l'identité est absente et exige ses cinq variables d'amorçage ; les agents hors groupe pilote seraient bloqués.
- **Tension** : une règle unique pour tous les agents ⇄ des identités que tous n'ont pas encore.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Même comportement dans les trois workflows | must |
| CRI-002 | Aucune extension des accès à Vault | must |
| CRI-003 | Un seul exemplaire à maintenir pour le secret d'un agent partagé | should |
| CRI-004 | Les agents partagés restent agnostiques des workflows | should |

## Décision

Chaque agent des workflows et des agents partagés charge ses secrets Vault avec la capacité `agent-secrets`.

- **Moment** : l'agent lit cette capacité juste après ses instructions.
- **Usage** : chaque commande qui a besoin d'un secret est lancée par le script de chargement, qui lit Vault pour cette seule commande.
- **Chemin** : `agents_secrets/<workflow>/agent-<nom>` ; un agent partagé utilise `common`, un segment de chemin Vault qui ne désigne aucun workflow.
- **Sans identité** (aucune variable `AGENT_OIDC_*`) : l'agent utilise les secrets de son environnement et ne s'arrête que si un secret nécessaire manque. Remplace, pour ce seul cas, l'arrêt sans repli d'ADR-0171.
- **Identité partielle** : arrêt et signalement, comme dans ADR-0171.
- **Identités** : le groupe pilote ne change pas.

## Conséquences

### Positives

- **POS-001** : un secret présent dans Vault est utilisé sans être recopié dans l'environnement de l'agent.
- **POS-002** : le secret d'un agent partagé existe en un seul exemplaire, quel que soit l'appelant.

### Négatives

- **NEG-001** : la consigne est répétée dans chaque définition d'agent.
  - Mitigation : une consigne courte qui renvoie à la capacité, seule source du mode d'emploi.
- **NEG-002** : un agent sans identité ne profite pas de Vault.
  - Mitigation : il conserve les secrets déjà présents dans son environnement jusqu'à la création de son identité.
- **NEG-003** : un secret requis au démarrage du processus d'un agent reste hors de portée.
- **NEG-004** : une panne d'Authentik ou de Vault bloque toute tâche qui dépend d'un secret d'agent.
- **NEG-005** : Vault est relu à chaque commande qui a besoin d'un secret.

## Alternatives étudiées

### ALT-001 - Nom du workflow transmis par l'appelant

Un agent partagé reçoit le nom du workflow dans le message qui le déclenche.

**Raison du rejet** : il faudrait maintenir un secret par workflow appelant et modifier le format des appels.

### ALT-002 - Consigne pour le seul agent de notifications

Seul l'agent en défaut reçoit la consigne.

**Raison du rejet** : les autres agents reproduiraient le même abandon.

### ALT-003 - Identités pour tous les agents immédiatement

Chaque agent reçoit une identité en même temps que la consigne.

**Raison du rejet** : les agents ne sont pas isolés les uns des autres et le groupe porte des accès aux secrets des stacks.

### ALT-004 - Chargement unique au démarrage de l'agent

Un lanceur exporte tous les secrets avant le démarrage du processus de l'agent.

**Raison du rejet** : toutes les valeurs resteraient lisibles pendant la tâche, et un script serait à installer sur les machines d'exécution.

### ALT-005 - Chargement unique dans un fichier temporaire

L'agent écrit les secrets dans un fichier que chaque commande relit.

**Raison du rejet** : les valeurs seraient écrites sur disque.

## Notes d'implémentation

- **IMP-001** : ajouter la consigne et la capacité `agent-secrets` aux définitions d'agents des trois workflows et aux définitions partagées.
- **IMP-002** : faire envoyer la notification par le script de chargement et adapter la capacité `ntfy-notifications`.
- **IMP-003** : décrire dans `agent-secrets` le choix du segment de chemin et l'arrêt limité au besoin réel d'un secret.
- **IMP-004** : créer à la main les secrets Vault du groupe pilote, dont ceux de notification sous `common`.
- **IMP-005** : mettre à jour les instructions et les capacités des agents déployés après la fusion.

## Références

- **REF-001** : [ADR-0171 - Secrets Vault propres à chaque agent](0171-secrets-vault-propres-a-chaque-agent.md) — remplace
- **REF-002** : [ADR-0113 - Agents communs à plusieurs workflows](0113-agents-communs-a-la-racine-common-agents.md) — dépend de
