---
slug: docker-compose-creation
phase: production
execution: CONDITIONAL
condition: "Stack Docker (Swarm) — ignoré sous infra-terraform et les scopes n8n-* et home-assistant-*. Produit en parallèle de terraform-configuration."
lead_agent: Spécialiste Docker
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [livrable_compose]
consumes: [{artifact: parametres_requis_complets, required: true}, {artifact: scope_confirme, required: true}, {artifact: adr_service, required: false}]
requires_stage: [required-parameters-collection, service-adr]
sensors: [yaml-validity, plaintext-secret, lint-compose]
scopes: [stack-update, new-stack, config-change, security-patch]
inputs: "Paramètres requis (collectés en Cadrage — domaine / FQDN, auth, version de l'image) + documentation officielle"
outputs: "Fichier docker-compose optimisé Swarm, déposé dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/`"
---

# Création du docker-compose (Spécialiste Docker)

## Objectif

Produire le docker-compose optimisé Swarm, cohérent avec les **paramètres collectés en Cadrage** (domaine / FQDN, auth, version de l'image) et la documentation officielle. Ce stage s'exécute **en parallèle** de la configuration Terraform ([`terraform-configuration.md`](terraform-configuration.md)) : il ne dépend pas du `.tfvars`, et la cohérence `.tfvars` ↔ compose est réconciliée par l'Analyste QA en aval.

## Steps

Prérequis ADR : si `adr_service` existe, lancer le [contrôle avant la Production](../cadrage/service-adr.md#contrôle-avant-la-production) ; ne rien déléguer sans code 0.

### Step 1 — Déléguer au Spécialiste Docker (en parallèle du Terraform)

Le Tech Lead délègue au **Spécialiste Docker** par mention valide (mission + périmètre + critères).

- La délégation se fait **en parallèle** de celle au Spécialiste Terraform (deux sous-issues de l'étape 1). Verrou de concurrence par artefact : [`governance-security.md`](../../protocols/governance-security.md) § concurrence.
- La sous-issue Docker passe en cours dès que son travail démarre. Cycle : [`stage-protocol.md` § Cycle de statut des sous-issues & barrière de stage](../../protocols/stage-protocol.md#cycle-de-statut-des-sous-issues--barrière-de-stage).
- Le compose s'appuie sur les **paramètres collectés en Cadrage**, pas sur un `.tfvars` en amont.
- Le **relevé fin** (variables d'environnement supportées, convention de secrets `_FILE` ou non, volumes, port, healthcheck) est établi par le Spécialiste Docker, **pas le Tech Lead**, à partir de la documentation officielle. La version de l'image fait exception : elle est un paramètre de Cadrage (`parametres_requis_complets`), le Spécialiste Docker ne la choisit pas.

### Step 2 — Produire le livrable

Produire le fichier (skill `docker-composer`) :

1. Commenter en une ligne concise chaque bloc (rôle ou raison du choix), règle de la skill `docker-composer` ; ni bannière ni paraphrase champ par champ, même issues d'un gabarit.
   - **Tag d'image** : `${VERSION}` (ou `${VERSION_<NOM_DU_SERVICE>}` pour un service à version distincte, selon la clé de `vault.variables`). Jamais la version réelle, jamais de valeur par défaut (`${VERSION:-x}`).
2. À chaque écriture, lancer `yaml-validity` et `plaintext-secret` (`--scope` = `scope_confirme`) ; les verdicts vont dans `sensors_resultats` du message `retour`.
   - **Avant de rendre le livrable**, sur `docker-compose.yml` dans le répertoire de relecture, dans cet ordre :
     1. `python3 "$CORE_HOME/homelab/scripts/format_livrable.py" --type compose --root "${WORK_DIRECTORY}" --path "<fichier>"` (formateur) ;
     2. `python3 "$CORE_HOME/homelab/scripts/lint_livrable.py" --type compose --root "${WORK_DIRECTORY}" --path "<fichier>"` (lint) ; corriger à la main les écarts restants, puis relancer 1 et 2 ;
     3. `python3 "$CORE_HOME/homelab/scripts/sensor.py" --root "${WORK_DIRECTORY}" fire lint-compose --path "<fichier>"`.
   - `lint-compose` doit être conforme : sur écart ou `⛔`, le livrable n'est pas rendu (`resultat: halt`, cause factuelle).
   - Toute modification du fichier après ces commandes oblige à les relancer, avec les autres sensors.
3. Déposer les fichiers dans le **répertoire de relecture** (voir ci-dessous).
4. Appliquer le **geste de fin de mission** [`producer-report.md`](../../protocols/producer-report.md) : joindre `docker-compose.yml` **et** le message A2A `retour` (`retour-docker-<stack>.yaml`).
5. Livrable produit et compte-rendu rendu : la sous-issue Docker est close (statut terminé) et le Tech Lead est rappelé par mention ([`producer-report.md`](../../protocols/producer-report.md)) ; la revue unique suit ([`reviewer.md`](../../protocols/reviewer.md)). Cycle : [`stage-protocol.md` § Cycle de statut des sous-issues & barrière de stage](../../protocols/stage-protocol.md#cycle-de-statut-des-sous-issues--barrière-de-stage).

> **Autorité des règles techniques (A5/A6).**
>
> - La skill `docker-composer` est la **source unique** de la règle des **services mutualisés** (ne jamais recréer Traefik / Redis-Valkey / PostgreSQL, réutiliser les instances existantes).
> - La **liste des réseaux Traefik** et le réseau par défaut : [`environnement-homelab`](../../protocols/environnement-homelab.md) (source unique du workflow).
>
> Le workflow ne réénonce pas ces règles : il les référence et collecte les paramètres associés (`${traefik_network}`, `${valkey_enabled}`, `${database_service}`, voir [`required-parameters-collection.md`](../cadrage/required-parameters-collection.md)).

> **Répertoire de relecture.** Fichiers générés déposés uniquement dans `.a-valider/<id-tâche>/<stack>/` : [`review-directory.md`](../../protocols/review-directory.md).

## Sensors

Outputs: livrable compose lisible dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/` (et joint à l'issue). Aucun gate humain propre : le travail final est validé en [`human-granular-validation`](../validation/human-granular-validation.md).
Imports: `yaml-validity` (write), `plaintext-secret` (write — **bloquant sur `security-patch` / `new-stack`**), `lint-compose` (gate — Step 2, **bloquant**). L'auteur en est **propriétaire** : ses verdicts, avec le `sha256` du compose, voyagent dans le YAML `retour` et sont repris par la QA ([`governance-security.md`](../../protocols/governance-security.md) § « Un contrôle, un propriétaire »).
Upstream targets: `parametres_requis_complets` (required), `scope_confirme` (required, sévérité des sensors). Le compose est produit en parallèle du `.tfvars` : aucune dépendance à `livrable_tfvars`.

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : conventions compose Swarm, `_FILE`, placement healthcheck, réseau Traefik par défaut.
