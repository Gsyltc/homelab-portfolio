---
slug: version-key-write
phase: deploiement
execution: CONDITIONAL
condition: "Stack Docker (Swarm) dont le compose est déposé — ignoré sans compose (infra-terraform, cible Proxmox), N/A pour les scopes n8n-* et home-assistant-* et service-version-update"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [cle_version_ecrite]
consumes: [{artifact: validation_humaine_explicite, required: true}, {artifact: parametres_requis_complets, required: true}, {artifact: depot_fichiers_confirme, required: true}]
requires_stage: [required-parameters-collection, human-granular-validation, file-deposit]
sensors: [vault-secret-exists]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Version validée au Cadrage (`parametres.json`, clé de version de `vault.variables`) + validation des livrables + dépôt des fichiers confirmé"
outputs: "Clé de version créée dans Vault (création seule), statut par clé consigné sur l'issue ; `parametres.json` conservé jusqu'à `closure`"
---

# Écriture de la clé de version

## Objectif

Créer dans Vault la clé de version que le compose référence (`${VERSION}`), sur la version validée au Cadrage. Aucune sollicitation de l'humain : la validation de la version au gate du Cadrage et celle des livrables ([`human-granular-validation`](../validation/human-granular-validation.md)) valent accord. Seule cette clé est écrite ; les autres clés relèvent de [`vault-keys-write`](vault-keys-write.md).

## Steps

### Step 1 — Contrôler avant d'écrire

- Sans `validation_humaine_explicite` ou sans `depot_fichiers_confirme`, ne rien écrire.
- Lancer `required-parameters` sur `.a-valider/<id-tâche>/<stack>/parametres.json` : forme de `vault` et valeur de la clé de version. Sur écart, ne rien écrire (retour au Cadrage).
- Relever l'empreinte de la version validée : celle montrée avec la ligne `version` du Cadrage et consignée sur l'issue ([`required-parameters-collection`](../cadrage/required-parameters-collection.md) Step 9). Une version modifiée depuis cette validation produit une autre empreinte : l'écriture est refusée et la version revalidée au Cadrage.

### Step 2 — Écrire la clé

Écrire la clé de version (`VERSION`, ou `VERSION_<NOM_DU_SERVICE>`) du montage `env_variables` via la skill `homelab-vault-access` (§ « Créer la clé de version d'une stack »), en **création seule** :

- clé absente : créée avec la version de `parametres.json` ;
- clé présente : jamais écrasée. Même version : `existante, non modifiée`. Version différente : `existante, version différente`, écart signalé à l'humain ; un changement de version relève du parcours `service-version-update`.

### Step 3 — Vault inaccessible

Aucune écriture. Statut `à créer par l'humain` pour la clé, signalé à l'humain avec le nom et la version attendue. Le contrôle bloquant de [`kestra-deployment`](kestra-deployment.md) Step 2 empêche tout lancement tant que la clé manque.

### Step 4 — Tracer et contrôler l'existence

- **Trace sur l'issue** : nom de la clé et statut (`écrite` | `existante, non modifiée` | `existante, version différente` | `à créer par l'humain` | `échec`). La version n'est pas un secret, mais la trace ne porte que le nom et le statut. Token révoqué en fin d'opération.
- Un `échec` arrête le stage : aucun rattrapage automatique, fichiers déposés conservés.
- `vault-secret-exists` contrôle ensuite l'**existence** de la clé (existence seule).

### Step 5 — Conserver le répertoire de relecture

Ne rien supprimer : `parametres.json` reste dans `.a-valider/<id-tâche>/<stack>/` jusqu'à [`closure`](closure.md). Règles du répertoire : [`review-directory.md`](../../protocols/review-directory.md).

## Sensors

Outputs: clé de version écrite (statut consigné).
Imports: `vault-secret-exists` (gate — Step 4 : existence seule, **jamais** la valeur).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : conventions de version d'image.
