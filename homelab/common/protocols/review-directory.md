# Protocole — répertoire de relecture `.a-valider/` (Homelab)

Source unique du répertoire où sont déposés les fichiers générés en attente de validation humaine. Fiches de stage et de sensor le **référencent** sans le redéfinir.

## Chemin

- `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/`
  - `<id-tâche>` : identifiant de l'issue (ex. `T-303`)
  - `${WORK_DIRECTORY}` vide ou introuvable : issue bloquée (sensor [`workspace-resolved`](../../sensors/sensors/workspace-resolved.md))

## Contenu

- Livrables générés : fichiers Docker Compose, `.tf`, `.tfvars`. Aucun fichier hors de ce répertoire avant la validation humaine explicite
- Fichiers de travail : `parametres.json`, `preselection.json`, `decisions.json`, `versions.json`, `actions-humaines.json` (liste des actions à la charge de l'humain) (jamais déposés) ; `outillage-<type>.json` (exécutions du formateur et du lint, par `sha256`) ; `valide/` (copie de la version validée pendant un renvoi de [`remote-push`](../stages/deploiement/remote-push.md)) ; `cles-version.json` (parcours `service-version-update` : noms des clés de version écrites, sans valeur) ; `controle/` (lectures réduites aux champs comparés et `rapport.json` de [`post-deployment-check`](../stages/deploiement/post-deployment-check.md))
- `decisions.json` : registre des décisions de gate, écrit par [`gate.py`](../../scripts/gate.py) seulement ([`output-format.md`](output-format.md) § 2). Champs de chaque décision : `id` (`D<n>`, global, jamais réutilisé), `gate`, `contexte`, `proposition`, `alternatives` (liste de 4 valeurs au plus), `justification`, `compromis`, `impact`, `statut` (`en_attente`, `a_representer`, `validee`, `rejetee`), `propose_le`, `historique` (`reponse`, `valeur`, `le`). Aucun secret ni valeur Vault
- Le commentaire de livraison consigne le chemin résolu

## Cycle de vie

- **Alimentation** : spécialistes, Production ([`docker-compose-creation.md`](../stages/production/docker-compose-creation.md), [`terraform-configuration.md`](../stages/production/terraform-configuration.md))
- **Déplacement** (non copie) des livrables vers les emplacements définitifs, puis suppression de tout fichier sauf `parametres.json`, `decisions.json`, `actions-humaines.json` et `versions.json` : [`file-deposit.md`](../stages/deploiement/file-deposit.md). Cette suppression fait partie du dépôt autorisé (`autorisation_depot`) et est consignée sur l'issue
- **Conservation** : `parametres.json`, `decisions.json`, `actions-humaines.json` et `versions.json` restent jusqu'à la clôture. [`vault-keys-write.md`](../stages/deploiement/vault-keys-write.md), [`version-key-write.md`](../stages/deploiement/version-key-write.md) et [`kestra-deployment.md`](../stages/deploiement/kestra-deployment.md) lisent `parametres.json` ; `decisions.json` garde la numérotation `D<n>` et les confirmations, `actions-humaines.json` la liste des actions ; le sensor [`vault-placeholder-absent`](../../sensors/sensors/vault-placeholder-absent.md) lit les références Vault du compose sur le fichier déposé
- **Parcours version** : [`version-update-application.md`](../stages/deploiement/version-update-application.md) écrit `cles-version.json` ; `parametres.json` n'existe pas sur cette voie. `analyse-impact-version.json` reste dans le répertoire jusqu'à la clôture
- **Suppression finale** : [`closure.md`](../stages/deploiement/closure.md) supprime `.a-valider/<id-tâche>/` après le contrôle final, sur l'autorisation de `validation_humaine_explicite`, et la consigne sur l'issue
- **Échec de vérification** : conserver le répertoire et le signaler à l'humain

## Règles

- **Hors détection** : exclu de toute recherche de stack existante (un fichier présent n'est pas une preuve)
- **Hors git** : à exclure via le `.gitignore` du répertoire de travail ; le Tech Lead le vérifie et le signale à l'humain sinon
