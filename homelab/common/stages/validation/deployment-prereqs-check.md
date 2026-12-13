---
slug: deployment-prereqs-check
phase: validation
execution: ALWAYS
condition: "Always executes en premier en Validation — contrôle bloquant de référence"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [prerequis_deploiement_verifies]
consumes: [{artifact: controle_qualite_central_go, required: true}, {artifact: controle_securite_posture, required: false}, {artifact: flux_n8n_propose_ou_applique, required: false}, {artifact: modification_home_assistant_proposee_ou_appliquee, required: false}]
requires_stage: [central-quality-control, security-delegation, n8n-branch, home-assistant-branch]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, n8n, home-assistant]
inputs: "Livrables contrôlés (QA, contrôle central) + revue sécurité close"
outputs: "Prérequis de dépôt vérifiés (bloquant si manquant)"
---

# Vérification des prérequis de dépôt (bloquant, avant toute action de Validation)

## Objectif

Garantir que le dépôt des fichiers est possible et que la liste des clés Vault attendues est exploitable avant toute action à impact. L'accès Kestra et le contrôle des valeurs sont vérifiés au déploiement ([`kestra-deployment`](kestra-deployment.md) Steps 2 et 4), pas ici.

## Steps

### Step 1 — Variable de dépôt (bloquant)

Confirmer que la variable `[répertoire de travail]` du Tech Lead est **définie et non vide**. Si absente → **ne pas** tenter le dépôt, passer l'issue en `blocked` et signaler à l'humain : « Variable d'environnement du répertoire de travail non définie : impossible de calculer les chemins de dépôt. Merci de la renseigner avant déploiement. »

### Step 2 — Liste des clés attendues (bloquant)

Lire `parametres.json` et confirmer que `vault.secrets` et `vault.variables` existent (listes éventuellement vides) et que chaque clé porte `nom` et `etat` (`a_renseigner` / `renseigne`) ; une catégorie absente vaut `humain`. Aucune valeur n'est lue ni affichée.

- Une clé `humain` sans valeur déduite validée reste `a_renseigner` : elle n'est pas écrite et bloquera par absence au déploiement.
- `to_change` est réservé aux valeurs `generable` ; `-` et le vide ne sont jamais des valeurs valides.
- Liste illisible ou `etat` manquant → **ne pas** poursuivre la Validation, passer l'issue en `blocked` et signaler les **noms** des clés en cause, sans valeur.
- Ce contrôle porte sur la forme de la liste ; le contrôle des **valeurs** vit au déploiement ([`kestra-deployment`](kestra-deployment.md) Step 2).

## Sensors

Outputs: prérequis vérifiés, dont la liste des clés attendues exploitable (noms, catégories, états ; jamais de valeur). Ce contrôle est le **contrôle bloquant de référence** ; il est anticipé en advisory au gate `phase3-phase4` de [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: none.

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : prérequis d'environnement récurrents.
