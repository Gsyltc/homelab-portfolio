---
slug: home-assistant-application
phase: deploiement
execution: CONDITIONAL
condition: "Scope `home-assistant-ecriture`, après la Validation : `autorisation_appels_home_assistant` existe"
lead_agent: Expert Home Assistant
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [modification_home_assistant_appliquee]
consumes: [{artifact: autorisation_appels_home_assistant, required: true}, {artifact: proposition_home_assistant, required: true}]
requires_stage: [home-assistant-produce, human-granular-validation]
sensors: []
scopes: [home-assistant-ecriture]
inputs: "Autorisation des appels (liste retenue, annulations, empreinte `sha256`) et proposition Home Assistant"
outputs: "Modification appliquée (appels exécutés) ou issue bloquée après annulation ; appels exécutés, annulés et non exécutés consignés"
---

# Application Home Assistant (sur autorisation)

## Objectif

Exécuter exactement la liste d'appels autorisée par l'humain, sans nouvelle sollicitation : l'autorisation est consommée. Au premier échec, défaire ce qui a été fait.

## Steps

### Step 1 — Garde-fou absolu

- Sans `autorisation_appels_home_assistant` : aucun appel n'est exécuté, l'exécution s'arrête.
- Recalculer l'empreinte `sha256` de la liste. Elle diffère de celle de l'autorisation : aucun appel, issue bloquée. Une liste modifiée après l'accord annule l'autorisation.
- `proposition_home_assistant` sert de référence de l'état attendu. Aucun appel hors de la liste autorisée : l'appel d'activation d'une automatisation n'y figure que sur « oui » explicite à `home-assistant-activation`.

### Step 2 — Exécuter la liste

Pour chaque appel, dans l'ordre de la liste :

1. Relire l'état de l'élément cible. Tout écart avec l'état attendu de la proposition compte comme un échec.
2. Appel qui exige l'attestation du serveur d'outils : relire le guide du serveur et fournir l'attestation juste avant l'appel ([`plateforme`](../../protocols/plateforme.md) § Serveur d'outils Home Assistant). Une valeur lue plus tôt n'est jamais réutilisée.
3. Exécuter l'appel via le serveur MCP officiel Home Assistant.
4. Consigner l'appel : numéro `home-assistant-appel-<n>`, opération, élément cible, résultat. Aucun secret : ni jeton, ni URL interne.

### Step 3 — Premier échec : annuler

Au premier échec (appel refusé, y compris avant écriture pour attestation absente ou périmée, erreur, état différent de l'attendu) :

1. Ne plus exécuter aucun appel.
2. Annuler **tous les appels déjà passés**, par leurs appels d'annulation autorisés, dans l'ordre inverse.
3. Une annulation échoue : arrêt, issue bloquée, état réel de chaque élément touché consigné pour l'humain.
4. Consigner trois listes : appels exécutés, annulés, non exécutés.
5. Passer l'issue en statut **bloqué**, motif factuel.

L'annulation ne défait pas les effets physiques (appareil déjà actionné, serrure, alarme, volet) ni un déclenchement déjà exécuté : le consigner.

Une nouvelle tentative exige une nouvelle autorisation : retour à [`home-assistant-produce`](../production/home-assistant-produce.md), puis à la Validation. Aucun rejeu automatique.

### Step 4 — Vérifier et rendre compte

1. Relire l'état des entités modifiées et le comparer à la proposition.
2. Consigner sur l'issue les appels exécutés, leur résultat et l'état final. Une automatisation modifiée : tracer la pose de l'étiquette `IA Optimized`.
3. Appliquer le geste de fin de mission : [`producer-report`](../../protocols/producer-report.md), ligne de statut `appliqué` ou `bloqué`. Aucun fichier à joindre en général (livrable appliqué via MCP).

## Sensors

Outputs: `modification_home_assistant_appliquee` consignée sur l'issue. Gate humain : aucun (l'autorisation vient de [`human-granular-validation`](../validation/human-granular-validation.md)).
Imports: none.
Upstream targets: `autorisation_appels_home_assistant` (`human-granular-validation`), `proposition_home_assistant` (`home-assistant-produce`).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : appels d'annulation fiables par opération, écarts d'état fréquents avant appel. Aucun secret n'est capté.
