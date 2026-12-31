---
slug: closure
phase: deploiement
execution: ALWAYS
condition: "Always executes — dernier stage du Déploiement, après la voie suivie"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [cloture_effectuee]
consumes: [{artifact: parametres_requis_complets, required: false, required_on: [standard]}, {artifact: validation_humaine_explicite, required: false, required_on: [standard, n8n-ecriture, home-assistant-ecriture]}, {artifact: autorisation_ecriture_version, required: false, required_on: [version]}, {artifact: depot_fichiers_confirme, required: false, required_on: [standard]}, {artifact: cles_vault_ecrites, required: false}, {artifact: cle_version_ecrite, required: false}, {artifact: push_distant_confirme, required: false}, {artifact: deploiement_kestra_si_demande, required: false}, {artifact: controle_post_deploiement, required: false, required_on: [standard, version]}, {artifact: adr_service, required: false}, {artifact: type_demande_service, required: false}, {artifact: version_ecrite_vault, required: false, required_on: [version]}, {artifact: flux_n8n_applique, required: false, required_on: [n8n-ecriture]}, {artifact: proposition_n8n, required: false, required_on: [n8n-lecture]}, {artifact: modification_home_assistant_appliquee, required: false, required_on: [home-assistant-ecriture]}, {artifact: proposition_home_assistant, required: false, required_on: [home-assistant-lecture]}]
requires_stage: [intent-capture]
requires_stage_any_of: {standard: [service-adr, required-parameters-collection, human-granular-validation, file-deposit, vault-keys-write, version-key-write, remote-push, kestra-deployment, post-deployment-check], version: [version-update-approval, version-update-application, kestra-deployment, post-deployment-check], n8n-ecriture: [human-granular-validation, n8n-application], n8n-lecture: [n8n-produce], home-assistant-ecriture: [human-granular-validation, home-assistant-application], home-assistant-lecture: [home-assistant-produce]}
sensors: [vault-placeholder-absent]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
inputs: "Autorisation humaine de la voie (validation explicite ou gate léger version) + dépôt / écriture Vault / déploiement / appels MCP"
outputs: "Issue terminée (`cloture_effectuee`), récapitulatif des livrables et emplacements ; répertoire de relecture supprimé"
---

# Clôture

## Objectif

Clore l'issue après l'autorisation humaine de la voie suivie et un contrôle final conforme, avec récapitulatif. Le stage n'émet aucune sollicitation : l'autorisation est `validation_humaine_explicite` (voies `standard`, `n8n-ecriture`, `home-assistant-ecriture`) ou `autorisation_ecriture_version` (voie `version`), déclarées en `required_on`.

## Steps

### Step 1 — Contrôle final (bloquant)

Avant de terminer l'issue, quatre contrôles. Au moindre écart : issue non terminée, statut bloqué, motif factuel.

#### 1.1 Valeurs

Rejouer `vault-placeholder-absent` sur l'ensemble des clés attendues, avec la même règle qu'au déploiement ([`kestra-deployment`](kestra-deployment.md) Step 2) : valeur présente, non vide, différente de `-`, sans `to_change` (casse ignorée).

- Clés attendues : voie standard, `parametres.json` conservé dans `.a-valider/<id-tâche>/<stack>/` + références du compose déposé ; voie version, `cles-version.json` du même répertoire.
- Écart ou contrôle indisponible (403, timeout, lecture partielle) → message `⛔ <nom de clé> — <motif>`.
- **Noms de clés et motif seuls** : aucune valeur, aucune longueur, aucun hash, aucun extrait.
- Voie version avec `version_ecrite_vault` au statut `non écrite` : sans objet, le contrôle n'est pas lancé.
- Sans objet sur `n8n-ecriture` / `n8n-lecture` / `home-assistant-ecriture` / `home-assistant-lecture` (aucune clé de stack attendue) : le contrôle n'est pas lancé.
- Ce contrôle est une **trace finale** ; le blocage qui empêche le déploiement vit dans [`kestra-deployment`](kestra-deployment.md) Step 2.

#### 1.2 Autorisations

L'autorisation de la voie existe. Présence des artefacts : rapports des gates `phase4-phase5` (autorisations) et `phase5-cloture` (artefacts de la voie) ; le Tech Lead juge ici la correspondance voie ↔ autorisation :

- `standard` : `validation_humaine_explicite` ; pour chaque stage d'action exécuté (dépôt, écriture Vault, mise à disposition par Git, lancement Kestra), ses autorisations `required: true` existent. La mise à disposition consomme `autorisation_depot` (niveau de livraison retenu). L'écriture de la clé de version (`version-key-write`) n'a pas d'autorisation propre : la version validée au Cadrage (`parametres_requis_complets`) et la validation des livrables (`validation_humaine_explicite`) en tiennent lieu.
- `version` : `autorisation_ecriture_version` (gate léger de `version-update-approval`) ; le lancement Kestra a son accord propre (`kestra-deployment` Step 4). Le statut de `version_ecrite_vault` concorde avec l'issue du déploiement : déployé, `écrite` ; abandonné, `restaurée`, `conservée` ou `non écrite` ([`version-update-application`](version-update-application.md) Steps 4 et 5).
- `n8n-ecriture` : `validation_humaine_explicite` et `autorisation_appels_n8n` (empreinte `sha256` identique à celle de la liste exécutée) ; `flux_n8n_applique` atteste l'exécution. Issue bloquée par `n8n-application` : pas de clôture.
- `n8n-lecture` : aucune autorisation (analyse sans écriture) ; `proposition_n8n` (rapport d'analyse) existe.
- `home-assistant-ecriture` : `validation_humaine_explicite` et `autorisation_appels_home_assistant` (empreinte `sha256` identique à celle de la liste exécutée) ; `modification_home_assistant_appliquee` atteste l'exécution. Issue bloquée par `home-assistant-application` : pas de clôture.
- `home-assistant-lecture` : aucune autorisation (analyse sans écriture) ; `proposition_home_assistant` (rapport d'analyse) existe.

#### 1.3 Livrables

Avec dépôt : `depot_fichiers_confirme` atteste que les fichiers déposés ont le `sha256` de la version validée (`versions.json`, contrôlé par `version-livrables` avant le déplacement, puis après). Le contrôle lit la confirmation et ne relance rien. Sans dépôt : sans objet.

#### 1.4 Contrôle post-déploiement

Voies `standard` et `version` ([`post-deployment-check`](post-deployment-check.md)) :

```bash
python3 "$CORE_HOME/homelab/scripts/post_deploy_check.py" --verify <dir>/controle/rapport.json --environment <prod|lab du déploiement>
```

- Code 0 exigé : verdict conforme, environnement du déploiement, entrées inchangées. La phrase publiée sur l'issue ne suffit pas.
- Sans rapport, deux cas seulement : « sans objet » si `type_demande_service` est une suppression ; « non effectué » si la renonciation de l'humain est dans `decisions.json`.
- Sinon pas de clôture. La clôture ne relance aucune lecture.

### Step 2 — Récapitulatif puis clôture

1. Publier sur l'issue le récapitulatif des livrables, leur emplacement, le résultat du contrôle post-déploiement (voies `standard` et `version`), le statut de la clé de version (voie version), les actions exécutées et les actions humaines confirmées (`decisions.json`, gate `actions-humaines`, statut `validee`). Indiquer le niveau de livraison de [`remote-push`](remote-push.md) : « PR/MR créée » avec son lien (dépôt distant, branches, commit), « poussé » sans PR/MR, « commit seul (non poussé) » ou « non poussé / PR/MR non créée » (avertissement avec cause factuelle). La fusion et l'alignement local ne sont consignés comme réalisés que sur confirmation humaine explicite ; un arrêt sur divergence est signalé tel quel.
2. **ADR remplacée** : si `adr_service` est `Accepted` et porte `supersedes`, ne pas modifier l'ancienne ADR à la clôture. Ajouter au récapitulatif la demande à l'humain de confirmer que le service remplacé est bien retiré, ou, pour une modification (`type_demande_service`), que la nouvelle configuration est en place, le service restant (aucun stage de ce workflow ne l'atteste). À sa confirmation explicite, donnée par l'humain demandeur et jamais par un agent, sur l'issue (rouverte au besoin), passer l'ancienne ADR à `Superseded` et renseigner son `superseded_by` vers `adr_service` (chemins relatifs). C'est la seule modification admise d'une ADR `Accepted`, hors `## Historique des amendements`. La cible de `supersedes` reste sous `architecture/decisions/` (sinon ne rien modifier et bloquer l'issue). Consigner sur l'issue le chemin de l'ancienne ADR et son `sha256` avant et après, puis lancer sur les deux fichiers le contrôle de forme prévu par les instructions de rédaction d'ADR de l'agent et consigner le résultat (un changement de statut n'est pas une rédaction : l'écart est signalé, sans blocage). Sans confirmation : ne rien modifier.
3. Supprimer `.a-valider/<id-tâche>/` (`parametres.json`, `decisions.json`, `actions-humaines.json`, `versions.json`, `cles-version.json`, `proposition_n8n`, `autorisation_appels_n8n`, `cadrage-home-assistant.md`, `controle/`, `proposition_home_assistant` et `autorisation_appels_home_assistant` compris), sans effet sur les livrables déposés. Consigner la suppression sur l'issue ; elle fait partie de la clôture autorisée par l'autorisation de la voie.
4. Passer l'issue au statut **terminé**, sans question à l'humain, si le Step 1 est conforme. L'humain peut rouvrir l'issue.

## Sensors

Outputs: issue close + récapitulatif. `vault-placeholder-absent` est exécuté par le stage (Step 1.1, bloquant) ; le gate `phase5-cloture` n'en garde qu'une trace. Frontière **Déploiement → Clôture** : gate `artefacts-presents` (dépôt confirmé, déploiement si demandé) + sensor `vault-secret-exists` — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: `vault-placeholder-absent` (Step 1.1, bloquant).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). La capitalisation des règles (candidats captés, rapport de scoring Laya) est portée par [`rules-capitalization`](rules-capitalization.md).
