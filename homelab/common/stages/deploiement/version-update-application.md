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
sensors: []
scopes: [service-version-update]
inputs: "Autorisation d'écrire la clé de version dans Vault (acceptation légère unique) + fichier Terraform existant du service"
outputs: "Statut de la clé de version (env_variables/data/<service>) : écrite, restaurée, conservée, non écrite ou échec ; noms des clés écrites consignés dans cles-version.json ; le lancement Kestra relève de kestra-deployment"
---

# Application de la mise à jour de version

## Objectif

Écrire la clé de version autorisée par l'acceptation légère unique, au moment où la version peut être installée, et la restaurer si le déploiement est abandonné. La clé indique la version installée. Ce stage écrit la seule clé de version : aucun livrable n'est déposé, aucun flux n'est lancé.

## Steps

### Step 1 — Garde-fou absolu

Aucune écriture Vault **sans** l'artefact `autorisation_ecriture_version`. Sans lui, rien n'est écrit et l'exécution s'arrête. Toute clé hors de la liste autorisée annule l'accord et arrête l'exécution.

### Step 2 — Choisir le moment de l'écriture

Le type du service est celui de `analyse_impact_version`.

- **Proxmox** (mise à jour manuelle) : écrire après la confirmation de l'humain, recueillie par [`post-deployment-check`](post-deployment-check.md) Step 1. Jusque-là, rien n'est écrit.
- **Docker Swarm** : le Tech Lead délègue au **Spécialiste Déploiement Kestra** la vérification, en lecture seule, de l'accès au flux `configure_services`.
  - Accès disponible : écrire (Step 3).
  - Accès indisponible : rien n'est écrit, l'issue passe au statut bloqué et l'humain en est informé. Il rétablit l'accès (refaire la vérification) ou annonce un déploiement manuel.
  - Déploiement manuel : présenter l'annonce écrite de l'humain en décision (gate `actions-humaines`, une ligne `decision`, signature `action-humaine`, `stage: version-update-application`, proposition « déploiement manuel ») et lire sa réponse par `gate.py parse`. La ligne `validee` dans `decisions.json` permet d'écrire (Step 3). La parole d'un agent n'annonce rien.
  - Abandon écrit par l'humain : [`post-deployment-check`](post-deployment-check.md) Step 1.

### Step 3 — Écrire la clé de version dans Vault (exception d'écriture étroite)

Avec l'autorisation consommée, écrire **uniquement** les clés de version (`VERSION` ou `VERSION_<NOM_DU_SERVICE>`, selon la convention du scope) du montage `env_variables/data/<service>`
via la skill `homelab-vault-access`,
en **read-modify-write** (les autres clés sont relues puis réécrites à l'identique — jamais
écrasées). Garde-fous **non débordables** :

- **jamais** un secret du montage `services/` ni une autre clé qu'une clé de version (`VERSION` / `VERSION_<NOM_DU_SERVICE>`) ;
- aucune valeur n'est **jamais** affichée, loggée ni transmise, hors les numéros `actuelle` et `visee` de l'analyse ;
- l'écriture est **tracée sur l'issue** : nom(s) de clé de version + statut (écrite / échec) **seulement** ;
- le token Vault est **révoqué** en fin d'opération.

C'est le **seul** cas d'écriture autorisé de la skill (voir son `SKILL.md` § écriture encadrée).

### Step 4 — Restaurer sur abandon (Docker Swarm)

Ouvert par le seul abandon écrit du déploiement, validé à [`post-deployment-check`](post-deployment-check.md) Step 1, après une écriture du Step 3. Un échec d'exécution conserve la nouvelle valeur, pour relancer.

Pour chaque clé de `cles-version.json`, prendre l'entrée de `services` de même `cle` dans `analyse-impact-version.json` : `actuelle` (ancien numéro) et `visee` (version visée).

**Avant la décision d'abandon** : `actuelle` est identique au numéro présenté au gate léger, consigné sur l'issue, et conforme à `^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$`. Calculer alors l'empreinte de restauration de (stack, clé, ancien numéro) par `vault-write-version.sh --print-digest`, et la montrer avec la décision. Tout autre cas : statut `échec`, issue bloquée.

**Après la validation de l'abandon**, enchaîner la lecture et l'écriture sans attente :

1. Lire la valeur courante (`homelab-vault-access`, lecture de version).
2. Valeur égale à la version visée : réécrire l'ancien numéro avec `--accept-sha256 <empreinte montrée avec la décision>` et les garde-fous du Step 3. Statut `restaurée`.
3. Valeur différente : la clé a changé depuis l'écriture. La laisser, statut `conservée`, et le signaler sur l'issue par le nom de clé et le statut seuls.
4. Lecture ou écriture en échec : statut `échec`, issue bloquée.

La restauration précède la clôture. La validation de l'abandon l'autorise. Limite : la comparaison précède l'écriture sans la verrouiller, un changement fait entre les deux serait remplacé.

### Step 5 — Fin du stage

Consigner `version_ecrite_vault` (statut seul : `écrite`, `restaurée`, `conservée`, `non écrite` ou `échec`). `non écrite` atteste un déploiement abandonné avant toute écriture. Après une écriture, écrire `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/cles-version.json` : `{"stack_name": "<service>", "cles": ["VERSION"]}`, soit les seuls **noms** des clés écrites (`VERSION` ou `VERSION_<NOM_DU_SERVICE>`), jamais une valeur. Ce fichier de travail est la source des clés attendues du contrôle des valeurs ([`vault-placeholder-absent`](../../../sensors/sensors/vault-placeholder-absent.md)) dans [`kestra-deployment`](kestra-deployment.md) Step 2 et [`closure`](closure.md) Step 1.1 ; [`closure`](closure.md) le supprime. Le lancement relève de [`kestra-deployment`](kestra-deployment.md), qui réutilise le **fichier Terraform existant** du service et reste soumis à ses propres contrôles et à son propre accord (Steps 2 à 6).

## Sensors

Outputs: clé de version écrite ou restaurée (statut consigné).
Imports: none.
Upstream targets: `autorisation_ecriture_version` (acceptation légère unique).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : conventions d'écriture de clés de version.
