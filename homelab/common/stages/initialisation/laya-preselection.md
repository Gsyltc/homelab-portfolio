---
slug: laya-preselection
phase: initialisation
execution: CONDITIONAL
condition: "`domaine_detecte` = stack"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [auth_type_preselectionne, database_service_preselectionne, kuma_level_preselectionne, main_group_preselectionne, groupe_additionnel_propose, valkey_enabled_preselectionne]
consumes: [{artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: lien_documentation_officielle, required: true}, {artifact: cibles_disponibles, required: true}]
requires_stage: [stack-detection, deployment-target-preselection, official-documentation]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Stack détectée + documentation officielle (stage `official-documentation`) + cibles disponibles"
outputs: "Authentification, base de données, criticité Uptime Kuma, groupe Authentik principal, groupe additionnel et activation de Valkey recommandés + justification"
---

# Pré-sélection Laya

## Objectif

Pré-sélectionner en une exécution les décisions que Laya mesure sur la documentation officielle, pour que l'humain les valide au gate léger. Laya extrait des faits, la règle du contrat tranche : le modèle ne choisit jamais la valeur. Le doute, l'abstention et l'échec du service donnent une ligne sans proposition (`options`), jamais une valeur implicite.

| Décision | Section de `preselection.json` | Contrat (`homelab/scripts/decisions/<répertoire>/`) | Pages à lire |
| --- | --- | --- | --- |
| Authentification | `auth` | `auth-preselection` | Authentification, **et** éditions ou tarifs (`pricing`, `plans`, `editions`, `license`) quand la page existe : le signal d'offre payante près d'OIDC, SAML et LDAP se cherche dans le texte |
| Base de données | `database` | `database-preselection` | Base de données, stockage |
| Criticité Uptime Kuma | `kuma` | `kuma-level-preselection` | Présentation du service |
| Groupe Authentik principal | `main_group` | `main-group-preselection` | Présentation du service |
| Groupe additionnel OIDC | `groupe_additionnel` | `main-group-preselection` (mêmes réponses) | Présentation du service |
| Valkey | `valkey` | `valkey-need-preselection` | Prérequis, architecture ou installation (`requirements`, `architecture`, `install`, `configuration`) : les pages d'authentification ou de base de données citent rarement Redis. Redis ou Valkey donnent le même résultat. Docker Swarm et Proxmox |

Garde de preuve, échec fermé et journal : skill `laya`. Présentation du service : README du projet, accueil de la documentation. Une page d'authentification ou de base de données parle d'un thème, pas de la fonction du service.

## Steps

### Step 1 — Stack existante

Si `stack-detection` a trouvé la stack : consigner les valeurs actuelles en `recommande` avec `deduit: true`, `source` = fichier lu. Fin du stage : Laya n'est pas exécuté.

| Section | Valeur actuelle lue dans |
| --- | --- |
| `auth` | La configuration de la stack (règle de la skill `configuration-applications`) |
| `database` | La configuration de la stack |
| `kuma` | `config.tfvars` : `${WORK_DIRECTORY}/terraform/swarm` (Docker Swarm) ou `${WORK_DIRECTORY}/terraform/services` (Proxmox) |
| `main_group`, `groupe_additionnel` | `config.tfvars` de `${WORK_DIRECTORY}/terraform/swarm` (`main_group`, `oauth_additionnal_mapping`) |
| `valkey` | Le compose de la stack (`true` si elle se connecte à Valkey ou Redis, sinon `false`) ; stack Proxmox : sa configuration |

### Step 2 — Nouvelle stack : pages

Lire la documentation officielle (artefact `lien_documentation_officielle`) **une seule fois** : un fichier texte par page, hors dépôt, et un manifeste JSON qui affecte chaque page aux décisions concernées.

```json
{"source": "<lien de la documentation officielle>",
 "pages": [{"fichier": "auth.txt", "url": "<lien>", "decisions": ["auth"]},
           {"fichier": "accueil.txt", "url": "<lien>", "decisions": ["kuma", "main_group"]}]}
```

- `decisions` : `auth`, `database`, `kuma`, `main_group`, `valkey`. Une page peut servir plusieurs décisions.
- `url` de la première page d'une décision : `source` de sa section. Liens publics, sans jeton ni paramètre d'accès. Décision sans page : `options`, sans appel à Laya.

### Step 3 — Exécution

```bash
python3 "$CORE_HOME/homelab/scripts/laya_preselection.py" --preselection "${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json" \
  --pages <manifeste.json> --task <id-tâche> --stack <stack> --laya-dir <scripts/ de la skill laya> [--sans-objet <décision>=<raison>]
```

Le script démarre le service (skill `laya`, une fois), mesure chaque décision, journalise les passages et écrit les sections dans `preselection.json` (déjà créé par `deployment-target-preselection`). `--sans-objet <décision>=<raison>` : décision sans objet pour le scope. `auth` n'est sans objet que pour `infra-terraform` (toute autre raison : code 2) ; alors le groupe principal et le groupe additionnel le sont aussi.

| Cas | Section écrite |
| --- | --- |
| `route: auto` | `recommande`, plus `alternatives` (kuma et groupes : les autres valeurs ; authentification et base : les autres réponses « oui »), ou `deduit: true` si l'extrait ne parle pas du sujet (valeur de repli du contrat) ; `justification` cite le motif et les exclusions d'édition payante |
| `route: review`, abstention, échec du canal, contrat invalide | `options` : toutes les valeurs du contrat, aucune `recommande` |
| Service indisponible après `--delai` (180 s) | **Mode dégradé** : `options` pour toutes les décisions applicables, motif `mode_degrade` |
| `main_group` | `sans_objet` si la cible n'est pas Docker Swarm, ou si ni `forwardauth` ni `oidc` n'est possible |
| `groupe_additionnel` | `propositions` (mode choix, jamais le groupe principal), `sans_objet` si `oidc` n'est pas possible |
| `valkey` | Redis ou Valkey cité dans une section ou par des variables `REDIS_*` ou `VALKEY_*` : `true`. Aucune mention : `false` (règle du contrat, motif `aucune_mention_valkey_redis`, alternative `true`). Doute : `options` |

Le service n'est pas arrêté ici : l'arrêt suit l'acceptation du gate léger ([`intent-scope-approval`](../ideation/intent-scope-approval.md) Step 4).

### Step 4 — Consignation

Tracer sur l'issue la sortie du script : mode (`nominal` ou `degrade`), état du service, route et motif par décision, erreur éventuelle. Mode dégradé : le dire explicitement, l'humain tranche toutes les lignes au gate léger. Code 2 : corriger l'entrée (manifeste, `preselection.json`, `--laya-dir`) et relancer ; rien n'est écrit.

Le verdict humain est consigné après la réponse au gate léger ([`intent-scope-approval`](../ideation/intent-scope-approval.md) Step 2 bis).

## Référentiel

Source unique des correspondances question → valeur de D7 et D8 ; le contrat en porte la copie (`regle.valeurs`), vérifiée par les tests.

**Criticité Uptime Kuma** (`kuma`), du plus au moins critique. Un service relevant de plusieurs types reçoit le niveau le plus élevé ; le niveau est une proposition.

| Ordre | Question | Type de service | Niveau |
| --- | --- | --- | --- |
| 1 | `dependance_multiple` | Plusieurs autres services en dépendent : serveur de fichiers, base de données, reverse proxy, serveur d'authentification, courtier de messages | `FATAL` |
| 2 | `domotique_critique` | Système domotique critique : serveur domotique, serveur d'équipements, serveur MQ | `FATAL` |
| 3 | `securite_reseau_alertes` | Sécurité, réseau ou alertes | `ERROR` |
| 4 | `automatisation` | Serveur d'automatisation | `ERROR` |
| 5 | `sauvegarde` | Serveur de sauvegarde | `WARN` |
| 6 | `administration` | Serveur d'administration | `WARN` |
| 7 | `developpement` | Serveur ou outil de développement | `INFO` |
| 8 | `application` | Application d'usage courant | `INFO` |

**Groupes Authentik** (`main_group`, `groupe_additionnel`), du plus restreint au plus large. Un groupe plus large que nécessaire élargit l'accès : les propositions ne sont jamais validées implicitement.

| Ordre | Question | Usage | Groupe |
| --- | --- | --- | --- |
| 1 | `administratif_technique` | Applications administratives ou techniques | `Gestion Gaston` |
| 2 | `developpement` | Applications de développement | `Développeurs` |
| 3 | `usage_courant` | Applications pour les utilisateurs standard | `Canada` |

## Sensors

Outputs: `auth_type_preselectionne`, `database_service_preselectionne`, `kuma_level_preselectionne`, `main_group_preselectionne`, `groupe_additionnel_propose` et `valkey_enabled_preselectionne` consignés sur l'issue et dans les sections `auth`, `database`, `kuma`, `main_group`, `groupe_additionnel` et `valkey` de `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json` (format : sensor [`initial-proposal`](../../../sensors/sensors/initial-proposal.md)). Présentés au gate léger, repris sans redemander au Cadrage.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles tracés, remontés **en fin de workflow**, dans un message séparé. La règle de sélection de l'authentification (contrat et script) est un **invariant** (non abaissable par une règle apprise, SEC-1). Pour chaque décision, contrat, seuil, garde de preuve et libellé changent par ADR, après confirmation humaine et contrôle sécurité.

**Boucle de scoring Laya** : en fin de workflow, si le journal compte au moins 20 verdicts pour une décision, produire le rapport de la skill `laya`. Seuils et gardes proposés deviennent un candidat-règle **structurant** ; le rapport ne modifie rien.
