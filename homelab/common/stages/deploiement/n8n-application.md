---
slug: n8n-application
phase: deploiement
execution: CONDITIONAL
condition: "Scope `n8n-ecriture`, après la Validation : `autorisation_appels_n8n` existe"
lead_agent: Expert n8n
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [flux_n8n_applique]
consumes: [{artifact: autorisation_appels_n8n, required: true}, {artifact: proposition_n8n, required: true}]
requires_stage: [n8n-produce, human-granular-validation]
sensors: []
scopes: [n8n-ecriture]
inputs: "Autorisation des appels (liste retenue, annulations, empreinte `sha256`) et proposition n8n"
outputs: "Flux appliqué (appels exécutés) ou issue bloquée après annulation ; appels exécutés, annulés et non exécutés consignés"
---

# Application n8n (sur autorisation)

## Objectif

Exécuter exactement la liste d'appels autorisée par l'humain, sans nouvelle sollicitation : l'autorisation est consommée. Au premier échec, défaire ce qui a été fait.

## Steps

### Step 1 — Garde-fou absolu

- Sans `autorisation_appels_n8n` : aucun appel n'est exécuté, l'exécution s'arrête.
- Recalculer l'empreinte `sha256` de la liste. Elle diffère de celle de l'autorisation : aucun appel, issue bloquée. Une liste modifiée après l'accord annule l'autorisation.
- `proposition_n8n` sert de référence de l'état attendu. Aucun appel hors de la liste autorisée, publication comprise : l'appel de publication n'y figure que sur « oui » explicite à `n8n-publication`.

### Step 2 — Exécuter la liste

Pour chaque appel, dans l'ordre de la liste :

1. Relire l'état du flux cible. Tout écart avec l'état attendu de la proposition compte comme un échec.
2. Exécuter l'appel via le serveur MCP n8n.
3. Consigner l'appel : numéro `n8n-appel-<n>`, opération, flux cible, résultat. Aucun secret : un identifiant n'est cité que par son nom.

### Step 3 — Premier échec : annuler

Au premier échec (appel refusé, erreur, état différent de l'attendu) :

1. Ne plus exécuter aucun appel.
2. Annuler **tous les appels déjà passés**, par leurs appels d'annulation autorisés, dans l'ordre inverse.
3. Une annulation échoue : arrêt, issue bloquée, état réel de chaque flux touché consigné pour l'humain.
4. Consigner trois listes : appels exécutés, annulés, non exécutés.
5. Passer l'issue en statut **bloqué**, motif factuel.

Une nouvelle tentative exige une nouvelle autorisation : retour à [`n8n-produce`](../production/n8n-produce.md), puis à la Validation. Aucun rejeu automatique.

### Step 4 — Vérifier et rendre compte

1. Relire l'état de chaque flux modifié et le comparer à la proposition.
2. Consigner sur l'issue les appels exécutés, leur résultat et l'état final.
3. Appliquer le geste de fin de mission : [`producer-report`](../../protocols/producer-report.md), ligne de statut `appliqué` ou `bloqué`. Joindre l'export du flux s'il existe sous forme de fichier.

## Sensors

Outputs: `flux_n8n_applique` consigné sur l'issue. Gate humain : aucun (l'autorisation vient de [`human-granular-validation`](../validation/human-granular-validation.md)).
Imports: none.
Upstream targets: `autorisation_appels_n8n` (`human-granular-validation`), `proposition_n8n` (`n8n-produce`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : appels d'annulation fiables par opération, écarts d'état fréquents avant appel. Aucun secret n'est capté.
