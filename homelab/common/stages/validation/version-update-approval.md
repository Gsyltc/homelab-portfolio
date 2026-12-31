---
slug: version-update-approval
phase: validation
execution: CONDITIONAL
condition: "Scope service-version-update, analyse d'impact OK, ou enjeux acceptés par l'acceptation formelle dédiée de l'humain"
lead_agent: Tech Lead Homelab
support_agents: [Expert n8n]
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

Après l'analyse d'impact (OK, ou enjeux acceptés par l'humain), obtenir **une seule** acceptation humaine légère qui autorise l'écriture de la clé `VERSION` dans Vault **et** consigne l'intention de mettre à jour le service. Elle n'autorise pas le lancement : celui-ci exige un accord distinct, recueilli par [`kestra-deployment`](../deploiement/kestra-deployment.md) après contrôle des valeurs. L'écriture relève du Déploiement ([`version-update-application`](../deploiement/version-update-application.md)).

## Steps

### Step 1 — Garde-fou absolu

Aucune écriture Vault ni aucun lancement de `configure_services` **sans** l'acceptation humaine légère unique du Step 2.
Un refus ou une demande d'ajustement laisse Vault et le déploiement inchangés ; un refus ouvre le retour du Step 3. Sans réponse, l'issue reste
En revue.

### Step 2 — Présenter l'analyse et demander le gate léger unique

Le Tech Lead présente à l'humain, de façon concise : le **scope proposé** (`scope_propose`) et l'**intention déduite** de la demande (mettre à jour le service vers la version visée), que cette acceptation confirme (aucun gate de QUOI en Idéation pour ce scope : [`intent-scope-approval`](../ideation/intent-scope-approval.md)) ; le service visé, l'écart de version (version
actuelle → version visée, **sans** divulguer d'autres clés Vault), le résultat de l'analyse
d'impact (aucun breaking change, aucun enjeu de configuration) et ce qu'une
acceptation couvre : l'écriture et l'intention de mettre à jour, **pas** le lancement. Si un enjeu a été relevé, le Tech Lead présente aussi la version et
chaque enjeu acceptés, avec la référence de l'acceptation dédiée :

1. l'**écriture de la clé de version** (`VERSION`, ou chaque clé `VERSION_<NOM_DU_SERVICE>` concernée pour une stack multi-services) du montage `env_variables/data/<service>` dans Vault, au moment fixé par [`version-update-application`](../deploiement/version-update-application.md) Step 2 ;
2. l'**intention de mettre à jour** le service, selon son type :
   - **Docker Swarm** : déploiement via Kestra (`configure_services`), à partir du fichier Terraform **existant** (`terraform/swarm/<service>`). La clé est écrite si le déploiement est possible, et l'ancien numéro est remis sur abandon écrit. Le lancement reste soumis au contrôle des valeurs et à l'accord distinct de `kestra-deployment`.
   - **Proxmox** : mise à jour **manuelle** par l'humain, sans flux Kestra. La clé est écrite après sa confirmation.

Le message annonce aussi les exécutions du flux n8n du Step 3 (`refusée`, `terminée` ou `échec`), qui agissent sur le mail et le suivi de la demande : la réponse de l'humain les autorise, et `Rejeter` fait supprimer ce mail par n8n.

`Rejeter` sur cette acceptation, qui porte l'intention (signature `intention`), annule la demande ([`conductor`](../../conductor.md), « La boucle aux gates »). Une demande d'ajustement du scope ou de l'intention n'engage rien : le Tech Lead re-route le parcours. Le scope n'est jamais engagé en silence : sans cette présentation, aucune écriture Vault.

**Précondition** : si l'analyse a bloqué l'issue (halt), ce stage ne démarre que si l'acceptation formelle dédiée est tracée sur l'issue ([`version-impact-analysis`](../ideation/version-impact-analysis.md) Step 4) et le sensor [`version-impact-acceptance`](../../../sensors/sensors/version-impact-acceptance.md) est ✅ (gate `phase1-sortie-version-update`) ; sinon, rien n'est présenté ni écrit.

C'est un gate **léger** (`human_gate: light`) et **unique** : **une seule**
acceptation couvre l'écriture et l'intention de déployer. Il reste **non supprimable** — aucune action à impact sans
accord humain explicite (invariant du conductor). Ce gate ne vaut pas l'acceptation dédiée d'un enjeu : un `Accepter` ne la remplace pas. Rien n'est écrit ni déployé tant que l'humain n'a pas accepté.

### Step 3 — Retour vers n8n

Source unique de la mission, reprise par [`post-deployment-check`](../deploiement/post-deployment-check.md).

| Situation | `statut` | Stage |
|---|---|---|
| `Rejeter` sur l'acceptation du Step 2 | `refusée` | celui-ci |
| Refus écrit pendant un halt d'enjeu | `refusée` | [`version-impact-analysis`](../ideation/version-impact-analysis.md) Step 4 |
| Contrôle post-déploiement conforme | `terminée` | `post-deployment-check` |
| Exécution Kestra en échec ou interrompue, contrôle en écart ou indisponible | `échec` | `post-deployment-check` |
| Abandon écrit du déploiement | `refusée` | `post-deployment-check` |

**Missions du Tech Lead**

- Déléguer à l'[Expert n8n](../../../agents/n8n-expert-agent.md) (message A2A `delegation`), dans les situations du tableau.
- Fournir dans `perimetre` : `service` (un des services mis à jour par l'issue), la `version` visée (`analyse_impact_version`) et `statut`.
- Fournir en `reference_audit` la réponse de l'humain au Step 2, ou son refus pendant le halt d'enjeu.
- Refus pendant le halt : le compte-rendu de blocage annonce l'exécution et la suppression du mail, et le refus qui suit vaut autorisation. Un refus antérieur à cette annonce exige en plus une demande écrite de l'humain pour le transmettre, fournie aussi en `reference_audit`.
- Accorder `statut` à cette réponse : le refus pendant le halt ouvre `refusée` seul ; `Rejeter` ouvre `refusée` ; `Accepter` ouvre `terminée`, `échec`, ou `refusée` après l'abandon validé au Step 1 de [`post-deployment-check`](../deploiement/post-deployment-check.md).
- Demander une exécution par service mis à jour.
- Consigner sur l'issue chaque exécution : `service`, `version`, `statut` et résultat.
- Vérifier le format de `service` et `version` : `^[A-Za-z0-9][A-Za-z0-9._+-]{0,63}$`. Une valeur conforme ouvre la délégation ; tout autre cas est signalé sur l'issue.
- Attendre le retour de l'Expert avant la suite, annulation de la demande comprise.
- Signaler sur l'issue une exécution impossible ou en erreur. Le rejeu se décide avec l'humain et le résultat de la mise à jour reste acquis.

**Bornes d'exécution**

- Les situations du tableau sont les seules à déclencher une exécution. L'absence de réponse, l'ajustement du scope ou de l'intention, l'analyse bloquée sans refus écrit, le service introuvable, le contrôle indisponible, une autre version visée, le reroutage vers `security-patch`, le contrôle des valeurs non conforme et le refus du seul lancement Kestra laissent n8n inchangé.
- Une exécution unique par `service`, `version` et `statut`.
- Après `échec`, un `terminée` ou un `refusée` reste possible, et il clôt la série.

## Sensors

Outputs: `autorisation_ecriture_version` et `intention_deploiement` consignées sous la **seule** acceptation légère unique. Gate humain **léger unique** : c'est le point de validation du parcours `service-version-update`.
Imports: `version-impact-acceptance` (précondition d'un enjeu accepté).
Upstream targets: `analyse_impact_version` (analyse d'impact OK), `scope_propose` (présenté au Step 2).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Ce stage porte le gate léger unique ; corrections captées à la lecture de la réponse.
