# Layout Vault et identifiants AppRole

Prérequis commun à tous les cas de lecture et d'écriture. Ce fichier ne s'ouvre qu'une fois par
tâche, avant le premier appel.

## Layout Vault

Chaque catégorie est un **montage KV dédié** (KV version 2), pas un dossier sous `secret/`.
Pour une stack `<stack>` :

| Contenu | Montage | Chemin API complet |
| --- | --- | --- |
| Secrets | `services/` | `${VAULT_ADDR}/v1/services/data/<stack>` |
| Variables d'environnement | `env_variables/` | `${VAULT_ADDR}/v1/env_variables/data/<stack>` |

Le segment `data/` fait partie de la convention KV v2 : il apparaît dans l'URL API mais pas dans
le nom logique du chemin. Les commandes de **lecture** (`vault-read.sh`) tentent une fois le
montage générique `secret/data/<montage>/<stack>` (layout historique) si le montage dédié répond
404, puis s'arrêtent. Les **écritures** lisent en mode strict : uniquement le montage dédié, où un
404 vaut « objet absent » — jamais de repli sur `secret/`.

## Identifiants

- **Lecture** (tous les agents) : `VAULT_APPROLE_ROLE_ID` / `VAULT_APPROLE_SECRET_ID`
  (ou `VAULT_ROLE_ID` / `VAULT_SECRET_ID`) ; `VAULT_ADDR` **obligatoire**
  (aucune adresse par défaut ; absente : erreur explicite).
- **Écriture dédiée** (Tech Lead seul, pour les clés d'une nouvelle stack) :
  `VAULT_WRITE_APPROLE_ROLE_ID` / `VAULT_WRITE_APPROLE_SECRET_ID`. Aucun repli sur l'identité de
  lecture, jamais.

Ces identifiants sont fournis par l'environnement de l'agent, configuré par le propriétaire du
workspace. Variables absentes : **STOP**. Signaler que les identifiants AppRole ne sont pas
configurés et demander au propriétaire du workspace de les définir. Ne jamais inventer, déduire
ou chercher ailleurs une valeur d'identifiant.

Un `secret_id` AppRole peut avoir une durée de vie ou un nombre d'utilisations limités : un échec d'authentification persistant se signale au propriétaire du workspace, sans jamais répéter `role_id` ni `secret_id`. Voir [`diagnostic.md`](diagnostic.md).
