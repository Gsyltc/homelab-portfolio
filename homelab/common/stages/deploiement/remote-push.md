---
slug: remote-push
phase: deploiement
execution: CONDITIONAL
condition: "Après le dépôt des fichiers sur autorisation (`autorisation_depot`) et, si autorisées, les écritures Vault — N/A pour branches n8n / HA et service-version-update"
lead_agent: Tech Lead Homelab
support_agents: [Experte d'archivage]
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [push_distant_confirme]
consumes: [{artifact: autorisation_depot, required: true}, {artifact: depot_fichiers_confirme, required: true}, {artifact: cles_vault_ecrites, required: false}, {artifact: cle_version_ecrite, required: false}]
requires_stage: [human-granular-validation, file-deposit, vault-keys-write, version-key-write]
sensors: [workspace-resolved, plaintext-secret]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Fichiers déposés et vérifiés dans `${WORK_DIRECTORY}` + autorisation de dépôt (dépôt distant, branche) + écritures Vault terminées"
outputs: "Fichiers déposés poussés sur une branche dédiée du dépôt distant (push seul), ou avertissement consigné sur l'issue sans blocage"
---

# Push des fichiers déposés vers le dépôt distant

## Objectif

Publier sur le dépôt distant de `${WORK_DIRECTORY}` les fichiers que [`file-deposit`](file-deposit.md) a déposés, après les écritures Vault. Aucune sollicitation de l'humain : l'autorisation de dépôt (`autorisation_depot`) couvre le push, dont le dépôt distant et la branche ont été montrés à la décision 2 de [`human-granular-validation`](../validation/human-granular-validation.md) Step 3.

## Steps

### Step 1 — Contrôler avant de déléguer

- Sans `autorisation_depot`, ou si les fichiers, le dépôt distant ou la branche ont changé depuis l'accord : ne rien pousser, avertir l'humain (Step 4).
- Lancer `workspace-resolved` : sur écart, ne rien pousser et avertir.
- Pour chaque fichier déposé : `sha256` identique à la version validée (contrôlé par [`file-deposit`](file-deposit.md) Step 3). `plaintext-secret` sans écart sur ces fichiers.
- Périmètre : les seuls fichiers déposés (compose, `config.tfvars`). Jamais `.a-valider/` ni `parametres.json`.

### Step 2 — Déléguer le push

Le Tech Lead délègue à l'**Experte d'archivage** (mention active, identifiant résolu dans l'annuaire : [`plateforme.md`](../../protocols/plateforme.md)). Le message de délégation porte des paramètres **déjà résolus** :

- fichiers déposés, avec leur chemin relatif dans le dépôt ;
- dépôt distant et branche de base ;
- nom de la branche à créer : une branche dédiée par issue, nouvelle, qui suit la convention du dépôt et contient l'identifiant de l'issue et la stack ;
- livraison attendue : `push-seul` (aucune PR / MR) ;
- accord humain explicite : `autorisation_depot` ;
- message de commit.

L'Experte exécute sans décider : jamais de push sur la branche par défaut, jamais de force push, aucune fusion.

### Step 3 — Consigner le retour

L'Experte remonte forge, dépôt, branche, hash du commit et `sha256` des fichiers. Le Tech Lead les consigne sur l'issue. Le stage produit `push_distant_confirme`.

### Step 4 — Échec : avertir sans bloquer

Push impossible (autorisation absente ou annulée, authentification, base absente, branche existante, outil manquant, accusé de déclenchement refusé) :

- avertir l'humain par un commentaire sur l'issue : cause factuelle, fichiers non poussés, aucune valeur secrète ;
- ne pas bloquer l'issue ni retarder [`kestra-deployment`](kestra-deployment.md) ;
- les fichiers déposés restent en place ;
- [`closure`](closure.md) indique « non poussé » dans le récapitulatif.

## Sensors

Outputs: push consigné (dépôt, branche, commit) ou avertissement.
Imports: `workspace-resolved` (gate — Step 1), `plaintext-secret` (gate — Step 1 : verdict valable pour le `sha256` déposé).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : convention de nom de branche du dépôt distant.
