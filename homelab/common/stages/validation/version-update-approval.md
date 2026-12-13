---
slug: version-update-approval
phase: validation
execution: CONDITIONAL
condition: "Scope service-version-update, analyse d'impact OK, ou enjeux acceptés par l'acceptation formelle dédiée de l'humain"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: light
produces: [autorisation_ecriture_version, intention_deploiement]
consumes: [{artifact: analyse_impact_version, required: true}, {artifact: scope_propose, required: true}]
requires_stage: [version-impact-analysis, scope-detection]
sensors: [version-impact-acceptance]
scopes: [service-version-update]
inputs: "Analyse d'impact de version (service, version visée, type de service, fichier Terraform existant) ; si un enjeu a été relevé, acceptation formelle dédiée tracée"
outputs: "Acceptation légère unique : autorisation d'écrire la clé de version dans Vault et intention de déployer, consignées"
---

# Approbation de la mise à jour de version (gate léger unique)

## Objectif

Après l'analyse d'impact (OK, ou enjeux acceptés par l'humain), obtenir **une seule** acceptation humaine légère qui autorise l'écriture de la clé `VERSION` dans Vault **et** consigne l'intention de déployer le service. Elle n'autorise pas le lancement : celui-ci exige un accord distinct, recueilli par [`kestra-deployment`](../deploiement/kestra-deployment.md) après contrôle des valeurs ([ADR-0094](../../../../decisions/0094-gate-leger-version-et-accord-de-lancement-distinct.md)). L'écriture relève du Déploiement ([`version-update-application`](../deploiement/version-update-application.md)).

## Steps

### Step 1 — Garde-fou absolu

Aucune écriture Vault ni aucun lancement de `configure_service` **sans** l'acceptation humaine légère unique du Step 2.
Un refus (ou une demande d'ajustement) n'écrit rien et ne déploie rien ; l'issue reste en
`in_review` jusqu'à décision.

### Step 2 — Présenter l'analyse et demander le gate léger unique

Le Tech Lead présente à l'humain, de façon concise : le **scope proposé** (`scope_propose`) et l'**intention déduite** de la demande (mettre à jour le service vers la version visée), que cette acceptation confirme (aucun gate de QUOI en Idéation pour ce scope : [`intent-scope-approval`](../ideation/intent-scope-approval.md)) ; le service visé, l'écart de version (version
actuelle → version visée, **sans** divulguer d'autres clés Vault), le résultat de l'analyse
d'impact (aucun breaking change, aucun enjeu de configuration) et ce qu'une
acceptation couvre : l'écriture et l'intention de déployer, **pas** le lancement. Si un enjeu a été relevé, le Tech Lead présente aussi la version et
chaque enjeu acceptés, avec la référence de l'acceptation dédiée ([ADR-0085](../../../../decisions/0085-analyse-d-impact-de-version-en-ideation.md)) :

1. l'**écriture de la clé de version** (`VERSION`, ou chaque clé `VERSION_<NOM_DU_SERVICE>` concernée pour une stack multi-services) du montage `env_variables/data/<service>` dans Vault ;
2. l'**intention de déployer** le service via Kestra (`configure_service`), à partir du fichier Terraform **existant** (`terraform/swarm/<service>` pour Docker Swarm, `terraform/services/<service>` pour Proxmox). Le lancement reste soumis au contrôle des valeurs et à l'accord distinct de `kestra-deployment`.

Un refus ou une demande d'ajustement du scope ou de l'intention n'engage rien : le Tech Lead re-route le parcours. Le scope n'est jamais engagé en silence : sans cette présentation, aucune écriture Vault.

**Précondition** : si l'analyse a bloqué l'issue (halt), ce stage ne démarre que si l'acceptation formelle dédiée est tracée sur l'issue ([`version-impact-analysis`](../ideation/version-impact-analysis.md) Step 4) et le sensor [`version-impact-acceptance`](../../../sensors/sensors/version-impact-acceptance.md) est ✅ (gate `phase1-sortie-version-update`) ; sinon, rien n'est présenté ni écrit.

C'est un gate **léger** (`human_gate: light`) et **unique** : **une seule**
acceptation couvre l'écriture et l'intention de déployer. Il reste **non supprimable** — aucune action à impact n'est
autonome (invariant du conductor). Ce gate ne vaut pas l'acceptation dédiée d'un enjeu : un Keep ne la remplace pas. Rien n'est écrit ni déployé tant que l'humain n'a pas accepté.

## Sensors

Outputs: `autorisation_ecriture_version` et `intention_deploiement` consignées sous la **seule** acceptation légère unique. Gate humain **léger unique** : c'est le point de validation du parcours `service-version-update`.
Imports: `version-impact-acceptance` (précondition d'un enjeu accepté).
Upstream targets: `analyse_impact_version` (analyse d'impact OK).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Ce stage porte le gate léger unique ; corrections captées à la lecture de la réponse ([ADR-0081](../../../../decisions/0081-capture-des-candidats-regles-a-l-arbitrage.md)).
