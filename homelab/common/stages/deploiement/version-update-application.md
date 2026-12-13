---
slug: version-update-application
phase: deploiement
execution: CONDITIONAL
condition: "Scope service-version-update, après l'acceptation légère unique de version-update-approval"
lead_agent: Tech Lead Homelab
support_agents: [Spécialiste Déploiement Kestra]
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [version_ecrite_vault]
consumes: [{artifact: autorisation_ecriture_version, required: true}]
requires_stage: [version-update-approval]
sensors: [vault-secret-exists]
scopes: [service-version-update]
inputs: "Autorisation d'écrire la clé de version dans Vault (acceptation légère unique) + fichier Terraform existant du service"
outputs: "Clé de version écrite dans Vault (env_variables/data/<service>), noms des clés consignés dans cles-version.json ; le lancement Kestra relève de kestra-deployment"
---

# Application de la mise à jour de version

## Objectif

Écrire la clé de version autorisée par l'acceptation légère unique. Aucune sollicitation de l'humain ici : l'autorisation est consommée. Ce stage n'écrit que la clé de version : aucun livrable n'est déposé, aucun flux n'est lancé.

## Steps

### Step 1 — Garde-fou absolu

Aucune écriture Vault **sans** l'artefact `autorisation_ecriture_version`. Sans lui, rien n'est écrit et l'exécution s'arrête. Toute clé hors de la liste autorisée annule l'accord et arrête l'exécution.

### Step 2 — Écrire la clé de version dans Vault (exception d'écriture étroite)

Avec l'autorisation consommée, écrire **uniquement** les clés de version (`VERSION` ou `VERSION_<NOM_DU_SERVICE>`, selon la convention du scope) du montage `env_variables/data/<service>`
via la skill `homelab-vault-access`,
en **read-modify-write** (les autres clés sont relues puis réécrites à l'identique — jamais
écrasées). Garde-fous **non débordables** :

- **jamais** un secret du montage `services/` ni une autre clé qu'une clé de version (`VERSION` / `VERSION_<NOM_DU_SERVICE>`) ;
- la valeur n'est **jamais** affichée, loggée ni transmise ;
- l'écriture est **tracée sur l'issue** : nom(s) de clé de version + statut (écrite / échec) **seulement** ;
- le token Vault est **révoqué** en fin d'opération.

C'est le **seul** cas d'écriture autorisé de la skill (voir son `SKILL.md` § écriture encadrée).

### Step 3 — Fin du stage

Consigner `version_ecrite_vault` (statut seul) et écrire `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/cles-version.json` : `{"stack_name": "<service>", "cles": ["VERSION"]}`, soit les seuls **noms** des clés écrites (`VERSION` ou `VERSION_<NOM_DU_SERVICE>`), jamais une valeur. Ce fichier de travail est la source des clés attendues du contrôle des valeurs ([`vault-placeholder-absent`](../../../sensors/sensors/vault-placeholder-absent.md)) dans [`kestra-deployment`](kestra-deployment.md) Step 2 et [`closure`](closure.md) Step 1.1 ; [`closure`](closure.md) le supprime. Le lancement relève de [`kestra-deployment`](kestra-deployment.md), qui réutilise le **fichier Terraform existant** du service et reste soumis à ses propres contrôles et à son propre accord (Steps 2 à 6).

## Sensors

Outputs: `VERSION` écrite (statut consigné, valeur jamais révélée).
Imports: `vault-secret-exists` (confirme l'existence du chemin `env_variables/data/<service>` avant écriture — voir [`homelab/sensors/README.md`](../../../sensors/README.md)).
Upstream targets: `autorisation_ecriture_version` (acceptation légère unique).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : conventions d'écriture de clés de version.
