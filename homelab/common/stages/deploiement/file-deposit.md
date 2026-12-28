---
slug: file-deposit
phase: deploiement
execution: CONDITIONAL
condition: "Après validation humaine explicite (autorisation du dépôt) — N/A pour les scopes n8n-* et home-assistant-*"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [depot_fichiers_confirme]
consumes: [{artifact: autorisation_depot, required: true}, {artifact: autorisation_ecriture_vault, required: false}, {artifact: livrable_tfvars, required: false, required_on: [compose-terraform, terraform]}, {artifact: livrable_compose, required: false, required_on: [compose-terraform, compose]}]
requires_stage: [human-granular-validation]
requires_stage_any_of: {compose-terraform: [terraform-configuration, docker-compose-creation], compose: [docker-compose-creation], terraform: [terraform-configuration]}
sensors: [workspace-resolved, version-livrables]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Configuration validée + prérequis du répertoire vérifiés + fichiers du répertoire de relecture `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/`"
outputs: "Fichiers déplacés vers les répertoires de travail, vérifiés ; répertoire de relecture réduit à `parametres.json`, `decisions.json`, `actions-humaines.json` et `versions.json`"
---

# Dépôt des fichiers dans les répertoires de travail (sur confirmation)

## Objectif

Déposer les livrables validés aux emplacements conventionnels, sur confirmation explicite.

## Steps

### Step 1 — Proposer les chemins et attendre confirmation

**Source** : répertoire de relecture `.a-valider/<id-tâche>/<stack>/` ([`review-directory.md`](../../protocols/review-directory.md)).

Avant tout déplacement, le Tech Lead lance :

- `workspace-resolved` : sur écart, il ne dépose rien et bloque l'issue (statut bloqué).
- `version-livrables` sur `.a-valider/<id-tâche>/<stack>/versions.json` ; sur écart, il ne propose pas le dépôt (retour en Production).

Les chemins de destination sont **proposés dans le message de validation finale** ([`human-granular-validation`](../validation/human-granular-validation.md) Step 3, décision 2) ; **la confirmation explicite de cette décision** autorise le déplacement, sans second message. Chemins proposés :

- docker-compose : `${WORK_DIRECTORY}/docker/stacks/[domaine]/[nom-stack].yml` (domaine = valeur `domain` du `config.tfvars` ; convention `<stack>.yml`).
- Terraform : `${WORK_DIRECTORY}/terraform/[type]/[nom-de-la-stack]/config.tfvars` (type = `swarm` si Docker Swarm, `service` si Proxmox ; créer le répertoire s'il n'existe pas).

### Step 2 — Déplacer depuis `.a-valider/`

Après confirmation, **déplacer** (et non copier) les fichiers depuis `.a-valider/<id-tâche>/<stack>/` vers leurs emplacements définitifs. `parametres.json` n'est pas déposé : il reste en place (Step 4). `decisions.json` et `actions-humaines.json` restent en place jusqu'à la clôture. `preselection.json` n'est pas déposé : il est supprimé au Step 4. `versions.json` n'est pas déposé : il reste en place pour [`remote-push`](remote-push.md). Ne jamais écraser un fichier existant sans l'avoir signalé à l'humain.

### Step 3 — Vérifier après déplacement

Vérifier les fichiers déplacés : présence à l'emplacement définitif et **`sha256` identique à la version validée** (`versions.json`, déjà contrôlé par `version-livrables` avant le déplacement ; le déplacement ne change pas le contenu). Si l'empreinte correspond, **aucun sensor d'écriture n'est relancé** (`plaintext-secret`, `terraform-no-sni`, `yaml-validity` : verdicts déjà valables pour ce `sha256`). Si elle diffère, le fichier n'est pas déposé : retour en Production.

### Step 4 — Réduire le répertoire de relecture

Une fois la vérification réussie, supprimer de `.a-valider/<id-tâche>/<stack>/` tout fichier **sauf `parametres.json`, `decisions.json`, `actions-humaines.json` et `versions.json`**, y compris sans `autorisation_ecriture_vault`. `parametres.json` reste lisible par [`vault-keys-write`](vault-keys-write.md), [`version-key-write`](version-key-write.md), [`kestra-deployment`](kestra-deployment.md) Step 2 et [`closure`](closure.md), qui supprime le répertoire. `parametres.json` ne contient aucune valeur (noms, catégories, états), hors la version de l'image, non secrète ; `decisions.json` ne contient aucun secret ([`review-directory.md`](../../protocols/review-directory.md)).

- La suppression fait partie du dépôt autorisé par `autorisation_depot` ; consigner sur l'issue les noms des fichiers supprimés.
- Échec de vérification : **conserver** le répertoire entier et le signaler à l'humain.

Le push des fichiers déposés vers le dépôt distant relève de [`remote-push`](remote-push.md), après les écritures Vault. Exclusion git et règles du répertoire : [`review-directory.md`](../../protocols/review-directory.md).

## Sensors

Outputs: dépôt confirmé + fichiers vérifiés. Action à impact → autorisation produite en amont par la validation humaine explicite (`autorisation_depot`, invariant) ; aucune sollicitation émise par le stage. L'écriture des clés Vault relève de [`vault-keys-write`](vault-keys-write.md).
Imports: `workspace-resolved` (gate — Step 1 : répertoire de travail défini et existant), `version-livrables` (gate — lancé **avant le déplacement**, Step 1 : fichiers identiques à la version validée).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : conventions de chemins de dépôt.
