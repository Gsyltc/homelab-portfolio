---
slug: version-update-application
phase: validation
execution: CONDITIONAL
condition: "Scope service-version-update, analyse d'impact OK, ou enjeux acceptés par l'acceptation formelle dédiée de l'humain"
lead_agent: Tech Lead Homelab
support_agents: [Spécialiste Déploiement Kestra]
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: light
produces: [version_ecrite_vault, depot_fichiers_confirme]
consumes: [{artifact: analyse_impact_version, required: true}, {artifact: scope_propose, required: true}]
requires_stage: [version-impact-analysis, scope-detection]
sensors: [vault-secret-exists, version-impact-acceptance]
scopes: [service-version-update]
inputs: "Analyse d'impact de version (service, version visée, type de service, fichier Terraform existant) ; si un enjeu a été relevé, acceptation formelle dédiée tracée"
outputs: "Clé VERSION écrite dans Vault (env_variables/data/<service>) + déploiement Kestra autorisé — sous une seule acceptation humaine (gate léger unique)"
---

# Application de la mise à jour de version (gate léger unique)

## Objectif

Après l'analyse d'impact (OK, ou enjeux acceptés par l'humain), obtenir **une seule** acceptation humaine légère qui autorise **à la
fois** l'écriture de la clé `VERSION` dans Vault **et** le déploiement Kestra du service — sans
aller-retour ni double validation.

## Steps

### Step 1 — Garde-fou absolu

Aucune écriture Vault ni aucun lancement de `configure_service` **sans** l'acceptation humaine légère unique du Step 2.
Un refus (ou une demande d'ajustement) n'écrit rien et ne déploie rien ; l'issue reste en
`in_review` jusqu'à décision.

### Step 2 — Présenter l'analyse et demander le gate léger unique

Le Tech Lead présente à l'humain, de façon concise : le **scope proposé** (`scope_propose`) et l'**intention déduite** de la demande (mettre à jour le service vers la version visée), que cette acceptation confirme (aucun gate de QUOI en Idéation pour ce scope : [`intent-scope-approval`](../ideation/intent-scope-approval.md)) ; le service visé, l'écart de version (version
actuelle → version visée, **sans** divulguer d'autres clés Vault), le résultat de l'analyse
d'impact (aucun breaking change, aucun enjeu de configuration) et les **deux actions** qu'une
acceptation autorise en une seule étape. Si un enjeu a été relevé, le Tech Lead présente aussi la version et
chaque enjeu acceptés, avec la référence de l'acceptation dédiée ([ADR-0085](../../../../decisions/0085-analyse-d-impact-de-version-en-ideation.md)) :

1. l'**écriture de la clé de version** (`VERSION`, ou chaque clé `VERSION_<NOM_DU_SERVICE>` concernée pour une stack multi-services) du montage `env_variables/data/<service>` dans Vault ;
2. le **déploiement Kestra** (`configure_service`) à partir du fichier Terraform **existant** du
   service (`terraform/swarm/<service>` pour Docker Swarm, `terraform/services/<service>` pour
   Proxmox).

Un refus ou une demande d'ajustement du scope ou de l'intention n'engage rien : le Tech Lead re-route le parcours. Le scope n'est jamais engagé en silence : sans cette présentation, aucune écriture Vault.

**Précondition** : si l'analyse a bloqué l'issue (halt), ce stage ne démarre que si l'acceptation formelle dédiée est tracée sur l'issue ([`version-impact-analysis`](../ideation/version-impact-analysis.md) Step 4) et le sensor [`version-impact-acceptance`](../../../sensors/sensors/version-impact-acceptance.md) est ✅ (gate `phase1-sortie-version-update`) ; sinon, rien n'est présenté ni écrit.

C'est un gate **léger** (`human_gate: light`) et **unique** : **une seule**
acceptation couvre les deux actions. Il reste **non supprimable** — aucune action à impact n'est
autonome (invariant du conductor). Ce gate ne vaut pas l'acceptation dédiée d'un enjeu : un Keep ne la remplace pas. Rien n'est écrit ni déployé tant que l'humain n'a pas accepté.

### Step 3 — Sur acceptation : écriture Vault de `VERSION` (exception d'écriture étroite)

Sur « oui » explicite, écrire **uniquement** les clés de version (`VERSION` ou `VERSION_<NOM_DU_SERVICE>`, selon la convention du scope) du montage `env_variables/data/<service>`
via la skill `homelab-vault-access`,
en **read-modify-write** (les autres clés sont relues puis réécrites à l'identique — jamais
écrasées). Garde-fous **non débordables** :

- **jamais** un secret du montage `services/` ni une autre clé qu'une clé de version (`VERSION` / `VERSION_<NOM_DU_SERVICE>`) ;
- la valeur n'est **jamais** affichée, loggée ni transmise ;
- l'écriture est **tracée sur l'issue** : nom(s) de clé de version + statut (écrite / échec) **seulement** ;
- le token Vault est **révoqué** en fin d'opération.

C'est le **seul** cas d'écriture autorisé de la skill (voir son `SKILL.md` § écriture encadrée).

### Step 4 — Enchaîner le déploiement Kestra (même acceptation)

La **même** acceptation autorise le déploiement : poursuivre en
[`kestra-deployment.md`](kestra-deployment.md) (flux `configure_service` à partir du fichier
Terraform existant). Aucune **nouvelle** validation n'est demandée — le gate léger unique couvre les temps 2
et 3. L'artefact `depot_fichiers_confirme` produit ici matérialise l'autorisation attendue par
`kestra-deployment` (le parcours `service-version-update` ne dépose pas de nouveaux fichiers : il
réutilise le Terraform existant).

## Sensors

Outputs: `VERSION` écrite (statut consigné, valeur jamais révélée) + déploiement Kestra lancé —
sous la **seule** acceptation légère unique. Gate humain **léger unique** : c'est le point de
validation du parcours `service-version-update`.
Imports: `vault-secret-exists` (confirme l'existence du chemin `env_variables/data/<service>` avant
écriture — voir [`homelab/sensors/README.md`](../../../sensors/README.md)).
Upstream targets: `analyse_impact_version` (analyse d'impact OK).

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : ce stage porte le gate léger unique. Les corrections humaines sont capturées à la lecture de la réponse ([ADR-0081](../../../../decisions/0081-capture-des-candidats-regles-a-l-arbitrage.md)) ; qualification et remontée à la clôture ([`closure`](closure.md)). Persistance des apprentissages **confirmés** dans `homelab/rules/` (jamais dans le run courant).
