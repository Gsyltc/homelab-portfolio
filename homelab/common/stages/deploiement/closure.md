---
slug: closure
phase: deploiement
execution: ALWAYS
condition: "Always executes — dernier stage du Déploiement, après toutes les voies"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: []
consumes: [{artifact: validation_humaine_explicite, required: true}, {artifact: depot_fichiers_confirme, required: false}, {artifact: cles_vault_ecrites, required: false}, {artifact: deploiement_kestra_si_demande, required: false}, {artifact: version_ecrite_vault, required: false}, {artifact: flux_n8n_propose_ou_applique, required: false}, {artifact: modification_home_assistant_proposee_ou_appliquee, required: false}]
requires_stage: [human-granular-validation]
requires_stage_any_of: {standard: [file-deposit, vault-keys-write, kestra-deployment], version: [version-update-application, kestra-deployment], n8n: [n8n-branch], home-assistant: [home-assistant-branch]}
sensors: [vault-placeholder-absent]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, n8n, home-assistant]
inputs: "Validation humaine explicite + dépôt / déploiement / appels MCP"
outputs: "Issue passée à Done, récapitulatif des livrables et emplacements ; répertoire de relecture supprimé"
---

# Clôture

## Objectif

Clore l'issue après la validation humaine explicite et un contrôle final conforme, avec récapitulatif. Le stage n'émet aucune sollicitation : l'autorisation est celle de `validation_humaine_explicite` ([ADR-0096](../../../../decisions/0096-cloture-sans-gate-et-dependance-par-voie-exclusive.md)).

## Steps

### Step 1 — Contrôle final (bloquant)

Avant `Done`, trois contrôles. Au moindre écart : pas de `Done`, issue `blocked`, motif factuel.

#### 1.1 Valeurs

Rejouer `vault-placeholder-absent` sur l'ensemble des clés attendues (`parametres.json` conservé dans `.a-valider/<id-tâche>/<stack>/` + références du compose déposé), avec la même règle qu'au déploiement ([`kestra-deployment`](kestra-deployment.md) Step 2) : valeur présente, non vide, différente de `-`, sans `to_change` (casse ignorée).

- Écart ou contrôle indisponible (403, timeout, lecture partielle) → message `⛔ <nom de clé> — <motif>`.
- **Noms de clés et motif seuls** : aucune valeur, aucune longueur, aucun hash, aucun extrait.
- Sans objet sur `n8n` / `home-assistant` (aucune clé de stack attendue) : le contrôle n'est pas lancé.
- Ce contrôle est une **trace finale** ; le blocage qui empêche le déploiement vit dans [`kestra-deployment`](kestra-deployment.md) Step 2.

#### 1.2 Autorisations

`validation_humaine_explicite` existe. Pour chaque stage d'action exécuté (dépôt, écriture Vault, écriture de `VERSION`, lancement Kestra), ses autorisations `required: true` existent. Sur `n8n` et `home-assistant`, l'autorisation est celle du gate du stage de branche, tracé dans `validation_humaine_explicite`.

#### 1.3 Livrables

Avec dépôt : `depot_fichiers_confirme` atteste que les fichiers déposés ont le `sha256` de la version validée (`versions.json`, contrôlé par `version-livrables` avant le déplacement, puis après). `versions.json` est supprimé au dépôt : le contrôle lit la confirmation et ne relance rien. Sans dépôt : sans objet.

### Step 2 — Récapitulatif puis clôture

1. Publier sur l'issue le récapitulatif des livrables, leur emplacement et les actions exécutées.
2. Supprimer `.a-valider/<id-tâche>/` (`parametres.json` compris), sans effet sur les livrables déposés. Consigner la suppression sur l'issue ; elle fait partie de la clôture autorisée par `validation_humaine_explicite`. Sans `.a-valider/<id-tâche>/` (`n8n`, `home-assistant`) : rien à supprimer.
3. Passer l'issue à **Done**, sans question à l'humain, si le Step 1 est conforme. L'humain peut rouvrir l'issue.

### Step 3 — Capitalisation des règles (fin de workflow, message séparé)

Qualification, récapitulatif et signature : [`homelab/rules/README.md`](../../../rules/README.md#qualification-des-candidats). Les candidats-règles ne sont **jamais** présentés pendant un gate de validation de livrable. Ils sont captés à l'arbitrage par `gate.py parse` ([`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles »), consignés sur l'issue (balise `[candidat-règle]`), puis qualifiés et remontés **une seule fois, ici**.

- **Quand** : après la décision finale de l'humain sur les livrables (validation, dépôt, déploiement ou refus), jamais avant.
- **Qualifier** : chaque candidat est structurant, récurrent ou ordinaire. Un candidat ordinaire est ajouté à [`recapitulatif.md`](../../../rules/recapitulatif.md), sans message ni notification.
- **Forme** : un message **distinct** de celui de la validation des livrables, du dépôt et du déploiement. [`output-format`](../../protocols/output-format.md), une décision par candidat structurant ou récurrent (règle courte, couche et portée proposées, **proposition par défaut**), réponse ✅ Keep / 💬 Modify / ❌ Redo par candidat. Le récapitulatif s'y ajoute quand il compte 10 lignes ou sur demande de l'humain. Une notification courte accompagne le message (`<Prénom>, merci de statuer sur les règles proposées de la phase de clôture pour la stack <stack>`).
- **Rien à présenter** : aucun message, aucune notification.
- **Après réponse** : contrôle de conflit à l'admission, contrôle sécurité de l'Architecte de sécurité Homelab pour toute règle `global` ou touchant la sécurité, écriture dans `homelab/rules/` avec identifiant, date et lien vers l'issue. Une règle écrite s'applique au **prochain** workflow, jamais au run courant. Le candidat sans réponse n'est **pas** écrit.
- Ce message ne bloque pas la clôture : `Done` est posé au Step 2.

Contrôles :

1. Un candidat ordinaire n'a produit ni message ni notification, et a une ligne au récapitulatif (signature, issue, date).
2. Un candidat structurant ou récurrent figure au message, avec sa proposition par défaut.
3. Aucune écriture dans une couche avant la réponse humaine, le contrôle de conflit et, si requis, le contrôle sécurité.

## Sensors

Outputs: issue close + récapitulatif. `vault-placeholder-absent` est exécuté par le stage (Step 1.1, bloquant) ; le gate `phase5-cloture` n'en garde qu'une trace. Frontière **Déploiement → Clôture** : gate `artefacts-presents` (dépôt confirmé, déploiement si demandé) + sensor `vault-secret-exists` — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: none.

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Ce stage porte le bilan des candidats-règles captés à l'arbitrage et la persistance des apprentissages **confirmés** dans `homelab/rules/`.

**Rapport de scoring Laya** : en fin de workflow, si le journal de la skill `laya` compte au moins 20 verdicts pour une décision, produire son rapport. Seuils et gardes proposés deviennent un candidat-règle **structurant**, qualifié au Step 3. Le rapport ne modifie rien. Moins de 20 verdicts : rien à produire.
