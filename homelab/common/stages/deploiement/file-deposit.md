---
slug: file-deposit
phase: deploiement
execution: CONDITIONAL
condition: "Après validation humaine explicite (autorisation du dépôt) — N/A pour branches n8n / HA"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [depot_fichiers_confirme]
consumes: [{artifact: autorisation_depot, required: true}, {artifact: autorisation_ecriture_vault, required: false}]
requires_stage: [human-granular-validation]
sensors: [workspace-resolved, required-parameters, version-livrables, vault-secret-exists]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Configuration validée + prérequis §répertoire vérifiés + fichiers du répertoire de relecture `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/`"
outputs: "Fichiers déplacés vers les répertoires de travail, vérifiés ; répertoire de relecture nettoyé"
---

# Dépôt des fichiers dans les répertoires de travail (sur confirmation)

## Objectif

Déposer les livrables validés aux emplacements conventionnels, sur confirmation explicite.

## Steps

### Step 1 — Proposer les chemins et attendre confirmation

**Source** : répertoire de relecture `.a-valider/<id-tâche>/<stack>/` ([`review-directory.md`](../../protocols/review-directory.md)).

Avant tout déplacement, le Tech Lead lance :

- `workspace-resolved` : sur écart, il ne dépose rien et passe l'issue en `blocked`.
- `required-parameters` sur `.a-valider/<id-tâche>/<stack>/parametres.json` : forme de la liste `vault` revérifiée avant l'écriture des clés Vault (Step 3 bis) ; sur écart, il ne dépose rien (retour au Cadrage).
- `version-livrables` sur `.a-valider/<id-tâche>/<stack>/versions.json` ; sur écart, il ne propose pas le dépôt (retour en Production).

Les chemins de destination sont **proposés dans le message de validation finale** ([`human-granular-validation`](../validation/human-granular-validation.md) Step 3, décision 2) ; **la confirmation explicite de cette décision** autorise le déplacement, sans second message. Chemins proposés :

- docker-compose : `${WORK_DIRECTORY}/docker/stacks/[domaine]/[nom-stack].yml` (domaine = valeur `domain` du `config.tfvars` ; convention `<stack>.yml`).
- Terraform : `${WORK_DIRECTORY}/terraform/[type]/[nom-de-la-stack]/config.tfvars` (type = `swarm` si Docker Swarm, `service` si Proxmox ; créer le répertoire s'il n'existe pas).

### Step 2 — Déplacer depuis `.a-valider/`

Après confirmation, **déplacer** (et non copier) les fichiers depuis `.a-valider/<id-tâche>/<stack>/` vers leurs emplacements définitifs. `parametres.json`, `preselection.json` et `decisions.json` ne sont pas déposés : ils sont supprimés avec le répertoire au Step 4. Ne jamais écraser un fichier existant sans l'avoir signalé à l'humain.

### Step 3 — Vérifier après déplacement

Vérifier les fichiers déplacés : présence à l'emplacement définitif et **`sha256` identique à la version validée** (`versions.json`, déjà contrôlé par `version-livrables` avant le déplacement ; le déplacement ne change pas le contenu). Si l'empreinte correspond, **aucun sensor d'écriture n'est relancé** (`plaintext-secret`, `terraform-no-sni`, `yaml-validity` : verdicts déjà valables pour ce `sha256`). Si elle diffère, le fichier n'est pas déposé : retour en Production. Le seul sensor lancé au dépôt est `vault-secret-exists`.

### Step 3 bis — Écrire les clés Vault (uniquement si la décision 3 du gate final est « oui »)

Conditions d'écriture :

- Sans l'artefact `autorisation_ecriture_vault` (« oui » explicite à la décision 3 de la validation, **absence de réponse = non**) : **aucune clé n'est écrite**.
- Le « oui » vaut pour la liste `vault` (noms, catégories, états) montrée avec la décision. **Une liste modifiée après le « oui » annule l'accord** ; la décision est reposée.

Sur « oui », le Tech Lead :

1. Valide le nom de stack (celui de l'`active_step`) et les noms de clés.
2. Écrit les clés de la liste `vault` de `parametres.json` via la skill `homelab-vault-access` (§ « Écriture encadrée des clés d'une nouvelle stack »), en **création seule** : jamais d'écrasement.

Règle d'écriture par catégorie :

- `generable` (secret) : valeur générée localement, écrite préfixée `to_change-<valeur générée>`.
- `variable` (non secret, connu et validé) : valeur écrite telle quelle.
- `humain` (non secret, détenu par l'humain ou un tiers) : valeur écrite telle quelle **seulement** si une valeur déduite a été validée par l'humain à l'Idéation ou au Cadrage, **sans marqueur** ; sinon la clé **n'est pas écrite** et reste à créer par l'humain.
- `to_change` est réservé aux `generable` ; `-` et la valeur vide ne sont jamais écrites.

- **Trace sur l'issue** : nom de chaque clé et statut (`écrite` | `existante, non modifiée` | `à créer par l'humain` | `échec`), **jamais une valeur**. Token révoqué en fin d'opération.
- `vault-secret-exists` contrôle ensuite l'**existence** des clés (existence seule). Le contrôle des valeurs provisoires vit au déploiement ([`kestra-deployment`](kestra-deployment.md) Step 2) et à la clôture ([`closure`](closure.md)).

### Step 4 — Nettoyer le répertoire de relecture

Une fois la vérification réussie, supprimer `.a-valider/<id-tâche>/<stack>/` (puis `.a-valider/<id-tâche>/` s'il est vide). En cas d'échec de vérification, **conserver** le répertoire de relecture et le signaler à l'humain.

Exclusion git et règles du répertoire : [`review-directory.md`](../../protocols/review-directory.md).

## Sensors

Outputs: dépôt confirmé + fichiers vérifiés. Action à impact → autorisation produite en amont par la validation humaine explicite (`autorisation_depot`, `autorisation_ecriture_vault`, invariant) ; aucune sollicitation émise par le stage.
Imports: `workspace-resolved` (gate — Step 1 : répertoire de travail défini et existant), `required-parameters` (gate — Step 1 : forme de la liste `vault`, avant l'écriture des clés), `version-livrables` (gate — lancé **avant le déplacement**, Step 1 : fichiers identiques à la version validée), `vault-secret-exists` (gate — existence seule, **jamais** la valeur).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : conventions de chemins de dépôt.
