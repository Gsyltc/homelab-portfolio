---
slug: rules-capitalization
phase: deploiement
execution: ALWAYS
condition: "Always executes — après closure, en fin de workflow ; sans candidat à présenter, ni message ni notification"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: granular
produces: []
consumes: [{artifact: cloture_effectuee, required: true}]
requires_stage: [closure]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
inputs: "Candidats-règles consignés sur l'issue (balise `[candidat-règle]`), récapitulatif des règles, journal de la skill `laya`"
outputs: "Message séparé des règles proposées (structurantes ou récurrentes), récapitulatif mis à jour, règles confirmées écrites dans `homelab/rules/`"
---

# Capitalisation des règles

## Objectif

Qualifier les candidats-règles captés pendant le workflow, proposer à l'humain les seuls candidats structurants ou récurrents, puis écrire les règles confirmées. Qualification, récapitulatif et signature : [`learning-loop.md`](../../protocols/learning-loop.md#qualification-des-candidats).

## Steps

Les candidats-règles ne sont **jamais** présentés pendant un gate de validation de livrable. Ils sont captés à l'arbitrage par `gate.py parse` ([`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles »), consignés sur l'issue, puis qualifiés et remontés **une seule fois, ici**, après la décision finale de l'humain sur les livrables et après [`closure`](closure.md). Ce stage ne bloque pas la clôture : l'issue est déjà terminée.

### Step 1 — Rapport de scoring Laya

En fin de workflow, si le journal de la skill `laya` compte au moins 20 verdicts pour une décision, produire son rapport. Le rapport ne modifie rien. Les seuils et gardes proposés deviennent un candidat-règle **structurant**. Moins de 20 verdicts : rien à produire.

### Step 2 — Qualifier

Chaque candidat est structurant, récurrent ou ordinaire. Un candidat ordinaire est ajouté à [`recapitulatif.md`](../../../rules/recapitulatif.md), sans message ni notification.

### Step 3 — Présenter

- **Rien à présenter** : aucun message, aucune notification, fin du stage.
- **Forme** : un message **distinct** de celui de la validation des livrables, du dépôt et du déploiement. [`output-format`](../../protocols/output-format.md), une décision par candidat structurant ou récurrent (règle courte, couche et portée proposées, **proposition par défaut**), réponse ✅ Accepter / 💬 Corriger / ❌ Rejeter par candidat (`Rejeter` : la règle n'est pas écrite). Une alternative nomme la règle, sa couche et sa portée.
- **Récapitulatif** : ajouté au message quand il compte 10 lignes ou sur demande de l'humain.
- **Notification** : une phrase courte accompagne le message (`<Prénom>, merci de statuer sur les règles proposées de la phase de clôture pour la stack <stack>`).

### Step 4 — Écrire après réponse

1. Contrôle de conflit à l'admission.
2. Contrôle sécurité de l'Architecte de sécurité Homelab pour toute règle `global` ou touchant la sécurité.
3. Écriture dans `homelab/rules/` avec identifiant, date et lien vers l'issue.

Une règle écrite s'applique au **prochain** workflow, jamais au run courant. Le candidat sans réponse n'est **pas** écrit.

Contrôles :

1. Un candidat ordinaire n'a produit ni message ni notification, et a une ligne au récapitulatif (signature, issue, date).
2. Un candidat structurant ou récurrent figure au message, avec sa proposition par défaut.
3. Aucune écriture dans une couche avant la réponse humaine, le contrôle de conflit et, si requis, le contrôle sécurité.

## Sensors

Outputs: message des règles proposées sur l'issue (gate `granular`), lignes du récapitulatif, règles écrites dans `homelab/rules/`.
Imports: none.
Upstream targets: `cloture_effectuee` (produit par [`closure`](closure.md)).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Ce stage porte le bilan des candidats-règles captés à l'arbitrage et la persistance des apprentissages **confirmés** dans `homelab/rules/`.
