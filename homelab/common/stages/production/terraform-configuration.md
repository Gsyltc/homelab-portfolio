---
slug: terraform-configuration
phase: production
execution: CONDITIONAL
condition: "OBLIGATOIRE et inconditionnelle sur scope ∈ {new-stack, infra-terraform} (livrable .tfvars non abaissable, conditionne la clôture) ; accentuée sous stack-update / security-patch ; ignorée sous config-change et les scopes n8n-* et home-assistant-*"
lead_agent: Spécialiste Terraform
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [livrable_tfvars]
consumes: [{artifact: parametres_requis_complets, required: true}, {artifact: scope_confirme, required: true}, {artifact: adr_service, required: false}]
requires_stage: [required-parameters-collection, service-adr]
sensors: [terraform-no-sni, plaintext-secret, lint-terraform]
scopes: [stack-update, new-stack, security-patch, infra-terraform]
inputs: "Paramètres collectés en Cadrage"
outputs: "Fichiers .tf / .tfvars de la stack, déposés dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/` (jamais d'apply)"
---

# Configuration Terraform (Spécialiste Terraform)

## Objectif

Préparer les variables Terraform de la stack, sans jamais déployer. Ce stage s'exécute **en parallèle** du docker-compose ([`docker-compose-creation.md`](docker-compose-creation.md)) : les valeurs proviennent des **paramètres collectés en Cadrage**, pas d'une déduction depuis un docker-compose.

## Steps

Prérequis ADR : si `adr_service` existe, lancer le [contrôle avant la Production](../cadrage/service-adr.md#contrôle-avant-la-production) ; ne rien déléguer sans code 0.

### Step 1 — Déléguer

Le Tech Lead ordonne au **Spécialiste Terraform** (mission + mention valide) de créer / modifier les **variables Terraform** de la stack (skill `configuration-applications`).

- La délégation se fait **en parallèle** de celle au Spécialiste Docker (deux sous-issues de l'étape 1). Verrou par artefact : [`governance-security.md`](../../protocols/governance-security.md) § concurrence.
- Les variables sont cohérentes avec les **paramètres collectés en Cadrage** : auth, `cloudflare_dns_nb`, domaine / FQDN d'exposition, etc. `cloudflare_dns_nb`, `kuma_level`, `kuma_enabled`, `authentik_mandatory`, `icons`, `main_group` et `publisher` sont repris de `terraform` dans `parametres.json` : aucune question à l'humain pour eux.
- `config.tfvars` porte toujours `kuma_enabled` (`true` par défaut). Avec `false`, aucun autre `kuma_*`. `kuma_notification_names` : défaut `nodered`, écrit seulement s'il diffère.
- `authentik_mandatory = false` est écrit pour un service à authentification locale, absent sinon.
- La sous-issue Terraform passe en cours dès que son travail démarre. Cycle : [`stage-protocol.md` § Cycle de statut des sous-issues & barrière de stage](../../protocols/stage-protocol.md#cycle-de-statut-des-sous-issues--barrière-de-stage).

Sur scope `new-stack` / `infra-terraform`, ce stage est **obligatoire et inconditionnel** : le Tech Lead ne peut ni le sauter ni le déclarer « non requis ». Ne pas produire le livrable `.tfvars` sur ces scopes est un **écart bloquant** (frontière `phase3-phase4`), non une décision légitime d'un coordinateur (invariant — SEC-1).

### Step 2 — Produire les fichiers (jamais d'apply)

Préparer uniquement les fichiers `.tf` / `.tfvars` :

- **JAMAIS** `terraform init/apply/destroy` (invariant absolu).
- **Jamais `${SNI}`** : écrire les domaines / URLs en clair.
- Commenter en une ligne concise chaque bloc du `config.tfvars` (rôle ou raison du choix), sans bannière ni secret (skill `configuration-applications`).
- À chaque écriture, lancer `terraform-no-sni` et `plaintext-secret` (`--scope` = `scope_confirme`) ; les verdicts vont dans `sensors_resultats` du message `retour`.
- **Avant de rendre le livrable**, sur `config.tfvars` dans le répertoire de relecture, dans cet ordre :
  1. `python3 "$CORE_HOME/homelab/scripts/format_livrable.py" --type terraform --root "${WORK_DIRECTORY}" --path "<fichier>"` (formateur) ;
  2. `python3 "$CORE_HOME/homelab/scripts/lint_livrable.py" --type terraform --root "${WORK_DIRECTORY}" --path "<fichier>"` (lint) ; corriger à la main les écarts restants, puis relancer 1 et 2 ;
  3. `python3 "$CORE_HOME/homelab/scripts/sensor.py" --root "${WORK_DIRECTORY}" fire lint-terraform --path "<fichier>"`.
- `lint-terraform` doit être conforme : sur écart ou `⛔`, le livrable n'est pas rendu (`resultat: halt`, cause factuelle).
- Toute modification du fichier après ces commandes oblige à les relancer, avec les autres sensors.

Livraison :

1. Déposer les fichiers dans le **répertoire de relecture** (voir ci-dessous).
2. Appliquer le **geste de fin de mission** [`producer-report.md`](../../protocols/producer-report.md) : joindre le livrable `.tf` / `.tfvars` **et** le message A2A `retour` (`retour-terraform-<stack>.yaml`).
3. Livrable produit et compte-rendu rendu : la sous-issue Terraform est close (statut terminé) et le Tech Lead est rappelé par mention ([`producer-report.md`](../../protocols/producer-report.md)) ; la revue unique suit ([`reviewer.md`](../../protocols/reviewer.md)). Cycle : [`stage-protocol.md` § Cycle de statut des sous-issues & barrière de stage](../../protocols/stage-protocol.md#cycle-de-statut-des-sous-issues--barrière-de-stage).

### Step 3 — Vérification QA en aval

Le livrable `.tfvars` passe **obligatoirement** par l'**Analyste QA** ([`quality-assurance.md`](quality-assurance.md), volet Terraform, skill `terraform-qa`) dans la revue unique de fin de Production, avant l'aiguillage du Tech Lead ([`central-quality-control.md`](central-quality-control.md)). Sur défaut, la QA émet un `RENVOI` dans son rapport YAML remis au **Tech Lead**, qui renvoie au Spécialiste Terraform après synthèse avec la revue sécurité ; la QA ne modifie jamais le livrable.

> **Répertoire de relecture.** Fichiers générés déposés uniquement dans `.a-valider/<id-tâche>/<stack>/` : [`review-directory.md`](../../protocols/review-directory.md).

## Sensors

Outputs: livrable `.tfvars` lisible dans `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/` (et joint à l'issue), puis vérifié par l'Analyste QA. Aucun gate humain propre : le travail final est validé en [`human-granular-validation`](../validation/human-granular-validation.md).
Imports: `terraform-no-sni` (write — **bloquant sur `security-patch` / `new-stack`**), `plaintext-secret` (write — **bloquant sur `security-patch` / `new-stack`**), `lint-terraform` (gate — Step 2, **bloquant**). L'auteur en est **propriétaire** : ses verdicts, avec le `sha256` du `.tfvars`, voyagent dans le YAML `retour` et sont repris par la QA ([`governance-security.md`](../../protocols/governance-security.md) § « Un contrôle, un propriétaire »).
Upstream targets: `parametres_requis_complets` (required), `scope_confirme` (required, sévérité des sensors).

## Learn

L'interdiction `terraform apply`, l'interdiction `${SNI}` et le caractère **obligatoire du livrable `.tfvars` sur `new-stack` / `infra-terraform`** sont des **invariants** non abaissables (SEC-1).
