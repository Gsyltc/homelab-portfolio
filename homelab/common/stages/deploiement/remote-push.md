---
slug: remote-push
phase: deploiement
execution: CONDITIONAL
condition: "Après le dépôt des fichiers sur autorisation (`autorisation_depot`) et, si autorisées, les écritures Vault — N/A pour les scopes n8n-* et home-assistant-* et service-version-update"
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
inputs: "Fichiers déposés et vérifiés dans `${WORK_DIRECTORY}` + autorisation de dépôt (niveau de livraison, dépôt distant, branche cible) + écritures Vault terminées"
outputs: "Livraison autorisée par la décision 2 (par défaut commit + push + PR/MR), lien PR/MR et récapitulatif consignés, ou avertissement sans blocage ; fusion humaine sur seconde approbation, alignement local non destructif après confirmation du merge"
---

# Mise à disposition des fichiers déposés par Git

## Objectif

Exécuter exactement la livraison autorisée à la décision 2 de [`human-granular-validation`](../validation/human-granular-validation.md) Step 3 : par défaut **commit + push + PR/MR** (GitHub et GitLab de façon symétrique), **commit seul** s'il a été proposé après `Rejeter` puis accepté, après `Corriger` ce que l'humain a décidé. Aucune sollicitation de l'humain ici : l'autorisation (`autorisation_depot`) couvre le niveau retenu, le dépôt distant et la branche. La fusion est **toujours** soumise à une seconde approbation humaine explicite ; aucun agent ne fusionne.

## Steps

### Step 1 — Contrôler avant de déléguer

- Sans `autorisation_depot`, ou si les fichiers, le dépôt distant, la branche cible ou le niveau de livraison ont changé depuis l'accord : ne rien commiter ni pousser, avertir l'humain (Step 4).
- Lancer `workspace-resolved` : sur écart, ne rien commiter ni pousser et avertir.
- Pour chaque fichier déposé : `sha256` identique à la version validée (contrôlé par [`file-deposit`](file-deposit.md) Step 3). `plaintext-secret` sans écart sur ces fichiers, toujours désignés par `--path` : `python3 "$CORE_HOME/homelab/scripts/sensor.py" --root "${WORK_DIRECTORY}" fire plaintext-secret --path "<fichier déposé>"...` (chaque chemin entre guillemets).
- Périmètre : les seuls fichiers déposés (compose, `config.tfvars`). Jamais `.a-valider/` ni `parametres.json`.
- Si `pr` est attendu : vérifier les prérequis d'ouverture de la forge détectée (outil et authentification fournis par l'environnement, hors dépôt), sans jamais afficher ni journaliser de secret. Un échec d'authentification (`401`), un jeton absent ou un outil manquant est signalé comme blocage de la création de PR/MR (Step 4), sans repli sur un lien « nouvelle PR / MR ».

### Step 2 — Déléguer la mise à disposition

Le Tech Lead délègue à l'**Experte d'archivage** (mention active, identifiant résolu dans l'annuaire : [`plateforme.md`](../../protocols/plateforme.md)). Le message de délégation porte des paramètres **déjà résolus** :

- fichiers déposés, avec leur chemin relatif dans le dépôt ;
- dépôt distant, branche de base et **branche cible** résolue ;
- nom de la branche dédiée à créer : une branche nouvelle par issue, suivant la convention du dépôt, contenant l'identifiant de l'issue et la stack ;
- **livraison attendue** : `pr` (par défaut), `commit-seul` (accepté après `Rejeter`) ou la livraison exactement autorisée après `Corriger` ;
- accord humain explicite : `autorisation_depot`, qui n'autorise **jamais** la fusion ;
- message de commit, identité du commit et prérequis techniques d'authentification (jeton fourni par l'environnement, hors dépôt).

L'Experte exécute sans décider : jamais de push sur `main`/`ci`/`master`, jamais de force push, aucune fusion, aucun secret dans un commit ni une sortie. Sur `pr`, elle ouvre la PR ou la MR de façon symétrique (capacité Git portée par la skill `git-delivery`) et remonte son lien.

### Step 3 — Consigner le retour

L'Experte remonte forge, dépôt, branches (source et cible), hash du commit, `sha256` des fichiers, **lien de la PR/MR** (ou statut `commit-seul`, non poussé) et statut. Le Tech Lead consigne ce récapitulatif sur l'issue. Le stage produit `push_distant_confirme`.

### Step 4 — Échec : avertir sans bloquer

Commit, push ou ouverture de PR/MR impossible (autorisation absente ou annulée, authentification, `401`, base absente, branche existante, outil manquant, accusé de déclenchement refusé) :

- avertir l'humain par un commentaire sur l'issue : cause factuelle, fichiers non poussés ou PR/MR non créée, aucune valeur secrète, aucun repli silencieux sur un lien « nouvelle PR / MR » ;
- ne pas bloquer l'issue ni retarder [`kestra-deployment`](kestra-deployment.md) ;
- les fichiers déposés restent en place ;
- [`closure`](closure.md) indique « non poussé » ou « PR/MR non créée » dans le récapitulatif.

### Step 5 — Fusion et alignement local après confirmation humaine

- **Fusion** : uniquement sur **seconde approbation humaine explicite**, distincte de l'accord de livraison et postérieure à la remontée du lien ou du hash. Aucun agent ne fusionne ni n'initie de fusion ; sans PR/MR, l'approbation porte sur la branche ou le commit remontés.
- **Après confirmation humaine du merge**, dans le dépôt local concerné :
  1. `git fetch origin master` puis vérifier que le commit fusionné est présent dans `origin/master` ;
  2. `git status --porcelain` pour relever les modifications non commitées de l'humain ;
  3. `git checkout master` puis `git pull --ff-only origin master`, en préservant ces modifications ;
  4. sur commit absent d'`origin/master`, bascule ou `pull --ff-only` en échec, divergence ou conflit : **arrêter et signaler** à l'humain sur l'issue, sans `reset --hard`, `clean`, `stash` automatique ni force push.
- Consigner sur l'issue le résultat de l'alignement ou le motif exact de l'arrêt.

## Sensors

Outputs: livraison consignée (dépôt, branche, commit, lien PR/MR ou statut), ou avertissement.
Imports: `workspace-resolved` (gate — Step 1), `plaintext-secret` (gate — Step 1 : verdict valable pour le `sha256` déposé).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : convention de nom de branche du dépôt distant.
