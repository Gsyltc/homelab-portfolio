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
human_gate: explicit
produces: []
consumes: [{artifact: validation_humaine_explicite, required: true}, {artifact: depot_fichiers_confirme, required: false}, {artifact: cles_vault_ecrites, required: false}, {artifact: deploiement_kestra_si_demande, required: false}, {artifact: flux_n8n_propose_ou_applique, required: false}, {artifact: modification_home_assistant_proposee_ou_appliquee, required: false}]
requires_stage: [human-granular-validation, file-deposit, vault-keys-write, kestra-deployment, n8n-branch, home-assistant-branch]
sensors: [vault-placeholder-absent]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, n8n, home-assistant]
inputs: "Validation humaine + dépôt / déploiement / appels MCP"
outputs: "Issue passée à Done, récapitulatif des livrables et emplacements"
---

# Clôture

## Objectif

Clore l'issue uniquement après la validation humaine, avec récapitulatif.

## Steps

### Step 1 — Contrôle final des valeurs (bloquant)

Avant `Done`, rejouer `vault-placeholder-absent` sur l'ensemble des clés attendues (`parametres.json` + références du compose), avec la même règle qu'au déploiement ([`kestra-deployment`](kestra-deployment.md) Step 2) : valeur présente, non vide, différente de `-`, sans `to_change` (casse ignorée).

- Écart ou contrôle indisponible (403, timeout, lecture partielle) → **pas de `Done`**, issue `blocked`, message `⛔ <nom de clé> — <motif>`.
- **Noms de clés et motif seuls** : aucune valeur, aucune longueur, aucun hash, aucun extrait.
- Sans objet sur `n8n` / `home-assistant` (aucune clé de stack attendue) : le contrôle n'est pas lancé.
- Ce contrôle est une **trace finale** ; le blocage qui empêche le déploiement vit dans [`kestra-deployment`](kestra-deployment.md) Step 2.

### Step 2 — Passer à Done après validation humaine

Passer l'issue à **Done** **uniquement** après la validation humaine et un Step 1 conforme, avec le récapitulatif des livrables et leur emplacement. `Done` reste une décision humaine.

### Step 2 bis — Rapport de scoring Laya

En fin de workflow, si le journal de la skill `laya` compte au moins 20 verdicts pour une décision, produire son rapport. Seuils et gardes proposés deviennent un candidat-règle **structurant**, qualifié au Step 3. Le rapport ne modifie rien. Moins de 20 verdicts : rien à produire.

### Step 3 — Capitalisation des règles (fin de workflow, message séparé)

Qualification, récapitulatif et signature : [`homelab/rules/README.md`](../../../rules/README.md#qualification-des-candidats). Les candidats-règles ne sont **jamais** présentés pendant un gate de validation de livrable. Ils sont captés à l'arbitrage par `gate.py parse` ([`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles »), consignés sur l'issue (balise `[candidat-règle]`), puis qualifiés et remontés **une seule fois, ici**.

- **Quand** : après la décision finale de l'humain sur les livrables (validation, dépôt, déploiement ou refus), jamais avant.
- **Qualifier** : chaque candidat est structurant, récurrent ou ordinaire. Un candidat ordinaire est ajouté à [`recapitulatif.md`](../../../rules/recapitulatif.md), sans message ni notification.
- **Forme** : un message **distinct** de celui de la validation des livrables, du dépôt et du déploiement. [`output-format`](../../protocols/output-format.md), une décision par candidat structurant ou récurrent (règle courte, couche et portée proposées, **proposition par défaut**), réponse ✅ Keep / 💬 Modify / ❌ Redo par candidat. Le récapitulatif s'y ajoute quand il compte 10 lignes ou sur demande de l'humain. Une notification courte accompagne le message (`<Prénom>, merci de statuer sur les règles proposées de la phase de clôture pour la stack <stack>`).
- **Rien à présenter** : aucun message, aucune notification.
- **Après réponse** : contrôle de conflit à l'admission, contrôle sécurité de l'Architecte de sécurité Homelab pour toute règle `global` ou touchant la sécurité, écriture dans `homelab/rules/` avec identifiant, date et lien vers l'issue. Une règle écrite s'applique au **prochain** workflow, jamais au run courant. Le candidat sans réponse n'est **pas** écrit.
- Ce message ne bloque pas la clôture : `Done` reste la décision humaine du Step 2.

Contrôles :

1. Un candidat ordinaire n'a produit ni message ni notification, et a une ligne au récapitulatif (signature, issue, date).
2. Un candidat structurant ou récurrent figure au message, avec sa proposition par défaut.
3. Aucune écriture dans une couche avant la réponse humaine, le contrôle de conflit et, si requis, le contrôle sécurité.

## Sensors

Outputs: issue close + récapitulatif. `vault-placeholder-absent` est exécuté par le stage (Step 1, bloquant) ; le gate `phase5-cloture` n'en garde qu'une trace. Frontière **Déploiement → Clôture** : gate `artefacts-presents` (dépôt confirmé, déploiement si demandé) + sensor `vault-secret-exists` — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: none.

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Ce stage porte le bilan des candidats-règles captés à l'arbitrage et la persistance des apprentissages **confirmés** dans `homelab/rules/`.
