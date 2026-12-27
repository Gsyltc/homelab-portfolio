---
slug: vault-keys-write
phase: deploiement
execution: CONDITIONAL
condition: "Uniquement sur « oui » explicite à l'écriture des clés Vault (autorisation_ecriture_vault), après le dépôt des fichiers — N/A pour les scopes n8n-* et home-assistant-* et service-version-update"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [cles_vault_ecrites]
consumes: [{artifact: autorisation_ecriture_vault, required: true}, {artifact: depot_fichiers_confirme, required: true}, {artifact: parametres_requis_complets, required: true}]
requires_stage: [required-parameters-collection, human-granular-validation, file-deposit]
sensors: [required-parameters, vault-secret-exists]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Autorisation d'écriture des clés Vault + dépôt confirmé + `parametres.json` (liste `vault`) conservé dans `.a-valider/<id-tâche>/<stack>/`"
outputs: "Clés Vault de la stack créées (création seule), statut par clé consigné sur l'issue ; `parametres.json` conservé jusqu'à `closure`"
---

# Écriture des clés Vault (sur autorisation)

## Objectif

Créer dans Vault les clés de la stack autorisées par l'humain, sans valeur dans les traces. Aucune sollicitation de l'humain ici : l'autorisation est consommée.

## Steps

### Step 1 — Garde-fou absolu

- Sans l'artefact `autorisation_ecriture_vault` (« oui » explicite à la décision 3 de [`human-granular-validation`](../validation/human-granular-validation.md) Step 3, **absence de réponse = non**) : **aucune clé n'est écrite** et l'exécution s'arrête.
- Le « oui » vaut pour la liste `vault` (noms, catégories, états) montrée avec la décision. **Une liste modifiée après le « oui » annule l'accord** ; l'exécution s'arrête et la décision est reposée par la validation.

### Step 2 — Contrôler avant d'écrire

Le Tech Lead lance `required-parameters` sur `.a-valider/<id-tâche>/<stack>/parametres.json` : forme de la liste `vault`. Sur écart, il n'écrit rien (retour au Cadrage). Il valide ensuite le nom de stack (celui de l'`active_step`) et les noms de clés.

### Step 3 — Écrire les clés

Écrire les clés de la liste `vault` de `parametres.json`, **hors clé de version** (`VERSION`, `VERSION_<NOM_DU_SERVICE>`, écrite par [`version-key-write`](version-key-write.md)), via la skill `homelab-vault-access` (§ « Écriture encadrée des clés d'une nouvelle stack »), en **création seule** : jamais d'écrasement.

Règle d'écriture par catégorie :

- `generable` (secret) : valeur générée localement, écrite préfixée `to_change-<valeur générée>`.
- `variable` (non secret, connu et validé) : valeur écrite telle quelle.
- `humain` (non secret, détenu par l'humain ou un tiers) : valeur écrite telle quelle **seulement** si une valeur déduite a été validée par l'humain à l'Idéation ou au Cadrage, **sans marqueur** ; sinon la clé **n'est pas écrite** et reste à créer par l'humain.
- `to_change` est réservé aux `generable` ; `-` et la valeur vide ne sont jamais écrites.

### Step 4 — Tracer et contrôler l'existence

- **Trace sur l'issue** : nom de chaque clé et statut (`écrite` | `existante, non modifiée` | `à créer par l'humain` | `échec`), **jamais une valeur**. Token révoqué en fin d'opération.
- Un `échec` arrête le stage : aucun rattrapage automatique, fichiers déposés conservés. Le contrôle bloquant de [`kestra-deployment`](kestra-deployment.md) Step 2 empêche tout lancement tant que des clés manquent.
- `vault-secret-exists` contrôle ensuite l'**existence** des clés (existence seule). Le contrôle des valeurs provisoires vit au déploiement ([`kestra-deployment`](kestra-deployment.md) Step 2) et à la clôture ([`closure`](closure.md)).

### Step 5 — Conserver le répertoire de relecture

Ne rien supprimer : `parametres.json` reste dans `.a-valider/<id-tâche>/<stack>/` jusqu'à [`closure`](closure.md), qui lit les clés attendues au contrôle des valeurs. Sur `échec`, le signaler à l'humain. Règles du répertoire : [`review-directory.md`](../../protocols/review-directory.md).

## Sensors

Outputs: clés écrites (statut consigné, valeur jamais révélée). Action à impact → autorisation produite en amont par la validation humaine explicite (`autorisation_ecriture_vault`, invariant) ; aucune sollicitation émise par le stage.
Imports: `required-parameters` (gate — Step 2 : forme de la liste `vault`, avant l'écriture), `vault-secret-exists` (gate — Step 4 : existence seule, **jamais** la valeur).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : conventions d'écriture de clés Vault.
