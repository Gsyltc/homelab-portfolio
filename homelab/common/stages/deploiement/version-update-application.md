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
produces: [version_ecrite_vault, depot_fichiers_confirme]
consumes: [{artifact: autorisation_ecriture_version, required: true}]
requires_stage: [version-update-approval]
sensors: [vault-secret-exists]
scopes: [service-version-update]
inputs: "Autorisation d'écrire la clé de version dans Vault (acceptation légère unique) + fichier Terraform existant du service"
outputs: "Clé VERSION écrite dans Vault (env_variables/data/<service>), déploiement Kestra poursuivi par kestra-deployment"
---

# Application de la mise à jour de version

## Objectif

Écrire la clé de version autorisée par l'acceptation légère unique, puis poursuivre vers le déploiement Kestra. Aucune sollicitation de l'humain ici : l'autorisation est consommée.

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

### Step 3 — Poursuivre vers le déploiement Kestra

L'acceptation légère consigne l'intention de déployer : poursuivre en
[`kestra-deployment.md`](kestra-deployment.md) (flux `configure_service` à partir du fichier
Terraform existant), dont le lancement reste soumis à ses Steps 2 à 5. L'artefact `depot_fichiers_confirme` produit ici matérialise l'autorisation attendue par
`kestra-deployment` (le parcours `service-version-update` ne dépose pas de nouveaux fichiers : il
réutilise le Terraform existant).

## Sensors

Outputs: `VERSION` écrite (statut consigné, valeur jamais révélée).
Imports: `vault-secret-exists` (confirme l'existence du chemin `env_variables/data/<service>` avant écriture — voir [`homelab/sensors/README.md`](../../../sensors/README.md)).
Upstream targets: `autorisation_ecriture_version` (acceptation légère unique).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : conventions d'écriture de clés de version.
