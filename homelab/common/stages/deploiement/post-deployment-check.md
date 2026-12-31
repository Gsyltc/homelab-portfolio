---
slug: post-deployment-check
phase: deploiement
execution: CONDITIONAL
condition: "Voie standard ou version ; sous suppression de service, seule l'attestation « sans objet » est produite"
lead_agent: Tech Lead Homelab
support_agents: [Agent de notifications, Expert n8n]
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: explicit
produces: [controle_post_deploiement]
consumes: [{artifact: validation_humaine_explicite, required: false, required_on: [standard]}, {artifact: autorisation_ecriture_version, required: false, required_on: [version]}, {artifact: intention_deploiement, required: false}, {artifact: deploiement_kestra_si_demande, required: false}, {artifact: parametres_requis_complets, required: false, required_on: [standard]}, {artifact: depot_fichiers_confirme, required: false, required_on: [standard]}, {artifact: type_demande_service, required: false}]
requires_stage: [intent-capture, kestra-deployment]
requires_stage_any_of: {standard: [required-parameters-collection, human-granular-validation, file-deposit], version: [version-update-approval]}
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, service-version-update]
inputs: "État final du déploiement (Kestra) ou confirmation humaine d'un déploiement manuel ; config.tfvars et compose déposés"
outputs: "Rapport de contrôle post-déploiement (`controle_post_deploiement`) : conforme, écart, indisponible ou non effectué, avec motif"
---

# Contrôle post-déploiement (lecture seule)

## Objectif

Vérifier que le service déployé correspond à la configuration attendue dans Authentik, Traefik Manager et Uptime Kuma. Le Tech Lead contrôle lui-même, sans jamais écrire ni corriger.

## Steps

### Step 1 — Établir le déploiement

- **Suppression de service** (`type_demande_service`) : produire `controle_post_deploiement` « sans objet : suppression de service », sans question.
- **Exécution Kestra réussie** (`deploiement_kestra_si_demande`) : passer au Step 2.
- **Exécution Kestra en échec ou interrompue** : issue bloquée, notification, retour n8n `échec` sous `service-version-update` (Step 5), aucun contrôle.
- Sous Proxmox (`service-version-update`), `kestra-deployment` est ignoré et ce pré-requis est tenu pour satisfait.
- **Aucun lancement Kestra** (service Proxmox sous `service-version-update`, déploiement manuel, refus ou flux injoignable) : demander à l'humain de confirmer le déploiement (gate `actions-humaines`, une ligne `decision`, signature `action-humaine`, `stage: post-deployment-check`, proposition « service déployé » ; sur Proxmox, « service mis à jour », avec la version visée en contexte), avec notification, puis attendre.
  - `Accepter` : déployé, passer au Step 2. Sur Proxmox sous `service-version-update`, faire d'abord écrire la clé par [`version-update-application`](version-update-application.md) Step 3, quel que soit ensuite le verdict du contrôle.
  - `Rejeter` ou absence de réponse : issue bloquée, attendre. Avec une clé de version écrite, l'issue signale le nom de la clé et son statut `écrite` : l'humain choisit un déploiement manuel ou l'abandon.
  - Renonciation explicite au déploiement, écrite par l'humain : la présenter en décision au même gate (proposition « déploiement abandonné ») et lire sa réponse par `gate.py parse`. Seule cette ligne `validee` dans `decisions.json` permet de produire « non effectué : déploiement abandonné », sans contrôle, avec le retour n8n `refusée` (Step 5). Sous `service-version-update`, avec une clé écrite, le `contexte` de cette décision montre, par clé, l'ancien numéro, la version visée et l'empreinte de restauration ([`version-update-application`](version-update-application.md) Step 4) : sa validation autorise cette écriture. Solder ensuite la clé : clé écrite, Step 4 ; sinon statut `non écrite`.
  - La parole d'un agent ne confirme ni ne renonce.
  - « Accepter sauf … » ne confirme rien et `Rejeter` ne produit pas de candidat-règle, comme à [`kestra-deployment`](kestra-deployment.md) Step 3 bis.
- **Reprise après une exécution en échec** : retour à [`kestra-deployment`](kestra-deployment.md) Step 2 pour un nouveau lancement, ou déploiement manuel confirmé comme ci-dessus.
- L'environnement est celui du déploiement (`intention_deploiement` ou confirmation) : production = `prod`, développement = `lab`. Inconnu : le demander dans la même question.
- Relever la fin du déploiement (fin de l'exécution Kestra, ou heure de la confirmation), en ISO 8601 avec fuseau.

### Step 2 — Lire l'état réel

Supprimer puis recréer `.a-valider/<id-tâche>/<stack>/controle/`. Lire par les skills seules, chaque sortie écrite par redirection, jamais à la main :

| Cible | Skill | Lecture | Fichier |
| --- | --- | --- | --- |
| Authentik | `authentik-read` | une application par entrée de `forwardauth` et `oauth` | `authentik.json` |
| Traefik Manager | `traefik-manager-read` | `GET /api/routes/all` | `routes.json` |
| Traefik Manager | `traefik-manager-read` | `GET /api/routes` (`configErrors`) | `config.json` |
| Traefik Manager | `traefik-manager-read` | `GET /api/traefik/services` | `services.json` |
| Uptime Kuma | `uptime-kuma-read` | les noms de `kuma_http_name` et `kuma_tcp_name` | `kuma.json` |

- Authentik et Uptime Kuma ne sont lus qu'en production, et seulement si `config.tfvars` les déclare.
- Traefik Manager : la réponse n'est écrite qu'après réduction aux champs comparés, `<GET de la skill> | python3 "$CORE_HOME/homelab/scripts/post_deploy_check.py" --reduce <routes|config|services> > <fichier>`.
- Une lecture en échec laisse un fichier absent ou vide, lu comme indisponible : ne jamais le reconstituer.

### Step 3 — Comparer

```bash
python3 "$CORE_HOME/homelab/scripts/post_deploy_check.py" \
  --tfvars "<config.tfvars de la stack>" --environment <prod|lab> \
  --compose "<compose déposé>" \
  --since "<fin du déploiement>" --report <dir>/rapport.json \
  --authentik <dir>/authentik.json --kuma <dir>/kuma.json \
  --traefik-routes <dir>/routes.json --traefik-config <dir>/config.json --traefik-services <dir>/services.json
```

- `config.tfvars` : `${WORK_DIRECTORY}/terraform/swarm/<stack>/` ou `terraform/services/<stack>/`.
- Sur Proxmox, remplacer `--compose` par `--no-compose`. Omettre l'option d'une lecture sans objet.
- Une lecture antérieure à la fin du déploiement ou de plus de 15 minutes est indisponible : relire.
- Le verdict est celui du script, sans réinterprétation. Code 0 : conforme ; 1 : écart ; 2 : indisponible.

### Step 4 — Rendre compte

1. Publier la sortie du script sur l'issue. `controle_post_deploiement` est `controle/rapport.json`, écrit par le script seul.
2. **Écart ou indisponible** : issue bloquée et notification par l'Agent de notifications. Ne rien corriger.
3. Après correction signalée par l'humain, rejouer les Steps 2 à 4.

### Step 5 — Retour vers n8n

Scope `service-version-update` seul. Déléguer à l'Expert n8n selon [`version-update-approval`](../validation/version-update-approval.md) Step 3 : `terminée` sur un verdict conforme, `échec` sur un écart ou un contrôle indisponible, et les cas du Step 1. Après correction ou nouveau déploiement, un nouveau retour suit les bornes d'exécution de ce Step 3.

## Sensors

Outputs: rapport sur l'issue ; gate humain **explicite**, réservé à la confirmation d'un déploiement manuel.
Imports: none.

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : écarts récurrents entre configuration et service réel.
