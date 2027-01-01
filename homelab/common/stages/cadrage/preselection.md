---
slug: preselection
phase: cadrage
execution: CONDITIONAL
condition: "`domaine_detecte` = stack ET scope ≠ `service-version-update`"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: none
reviewer: null
review_class: none
human_gate: none
produces: [preselections]
consumes: [{artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: lien_documentation_officielle, required: true}, {artifact: cibles_disponibles, required: true}, {artifact: scope_propose, required: true}, {artifact: scope_confirme, required: false}, {artifact: arbitrage_swarm_proxmox, required: false}]
requires_stage: [stack-detection, official-documentation, deployment-target-preselection, scope-detection, intent-scope-approval]
sensors: [preselection-complete]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Stack détectée, documentation officielle, cibles disponibles, scope et cible retenus"
outputs: "preselection.json : authentification, base de données, criticité Uptime Kuma, groupes Authentik, Valkey, réseau Traefik, FQDN, exposition, stockage et liste Vault, chacun avec sa justification"
---

# Pré-sélection du COMMENT

## Objectif

Écrire `preselection.json` en tête du Cadrage : les valeurs de COMMENT que Laya mesure ou que les conventions du Homelab déterminent. Le message du Cadrage ([`required-parameters-collection`](required-parameters-collection.md)) les présente ; l'humain valide chaque ligne. Aucune question à l'humain dans ce stage.

Laya extrait des faits, la règle du contrat tranche : le modèle ne choisit jamais la valeur. Le doute, l'abstention et l'échec du service donnent une ligne sans proposition (`options`), jamais une valeur implicite.

| Décision | Section de `preselection.json` | Contrat (`homelab/scripts/decisions/<répertoire>/`) | Pages à lire |
| --- | --- | --- | --- |
| Authentification | `auth` | `auth-preselection` | Authentification, **et** éditions ou tarifs (`pricing`, `plans`, `editions`, `license`) quand la page existe : le signal d'offre payante près d'OIDC, SAML et LDAP se cherche dans le texte |
| Base de données | `database` | `database-preselection` | Base de données, stockage |
| Criticité Uptime Kuma | `kuma` | `kuma-level-preselection` | Présentation du service |
| Groupe Authentik principal | `main_group` | `main-group-preselection` | Présentation du service |
| Groupe additionnel OIDC | `groupe_additionnel` | `main-group-preselection` (mêmes réponses) | Présentation du service |
| Valkey | `valkey` | `valkey-need-preselection` | Prérequis, architecture ou installation (`requirements`, `architecture`, `install`, `configuration`) : les pages d'authentification ou de base de données citent rarement Redis. Redis ou Valkey donnent le même résultat. Docker Swarm et Proxmox |

Garde de preuve, échec fermé et journal : skill `laya`. Présentation du service : page de présentation du service (accueil de la documentation officielle). Une page d'authentification ou de base de données parle d'un thème, pas de la fonction du service.

## Steps

### Step 1 — Fichier, cible et scope

1. Créer `${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json` avec la section `cibles` : le fait `cibles_disponibles` de [`deployment-target-preselection`](../ideation/deployment-target-preselection.md), recopié.
2. Cible retenue : `arbitrage_swarm_proxmox` (choix de l'humain au gate léger), sinon la cible actuelle de la stack existante, sinon la seule cible disponible. Docker et Proxmox disponibles sans choix de l'humain : ne pas choisir, le lui demander ([`stage-protocol`](../../protocols/stage-protocol.md), halt-and-ask).
3. Scope : `scope_confirme`, sinon `scope_propose`.

Stack existante (`detection_stack_existante_vs_nouvelle`) : Laya n'est pas démarré. Lire les valeurs en place. Avant l'appel, `<stack>` respecte `^[a-z0-9-]+$` ; sinon halt-and-ask, sans lancer la commande :

```bash
python3 "$CORE_HOME/homelab/scripts/existing_config.py" --work-dir "${WORK_DIRECTORY}" --stack "<stack>" --cible <docker-swarm|proxmox>
```

- `sections` : recopier telles quelles dans `preselection.json`.
- `non_lues` : aucune valeur déduite à la main. Ligne à choix : `options`, motif en `justification`, fichier en `source` ; `groupe_additionnel` : `propositions` vides ; `fqdn` et `exposition` : le demander à l'humain (halt-and-ask).
- Code 2 : stack introuvable, halt-and-ask.
- `sans_objet`, prioritaire sur la sortie du script : règles des steps suivants ; `main_group` si `auth` (Step 2) n'est ni `forwardauth` ni `oidc` ; `groupe_additionnel` si `auth` n'est pas `oidc`.

### Step 2 — Laya : authentification, base de données, Kuma, groupes, Valkey

**Stack existante**, hors script (l'agent les lit ; `recommande`, `deduit: true`, `source` = fichier lu) :

| Section | Valeur actuelle lue dans |
| --- | --- |
| `auth` | La configuration de la stack. Middleware `securedLocalAuth` sur la route en place (lue en lecture seule, ou label du compose) : `local`. Route illisible ou ambiguë : `options` |
| `database` | La configuration de la stack |
| `valkey`, stack Proxmox | Sa configuration (`true` si elle se connecte à Valkey ou Redis, sinon `options`, jamais `false`) |

**Supervision** : active par défaut (`kuma_enabled = true`), sans question ni décision. `kuma_enabled = false` uniquement si l'humain le précise : passer `--sans-objet kuma="kuma_enabled = false : <citation de la demande>"` ; sur une stack existante, la section `kuma` vaut `{"sans_objet": "kuma_enabled = false : <citation de la demande ou configuration en place>"}`.

**Nouvelle stack, pages** : lire la documentation officielle (artefact `lien_documentation_officielle`) **une seule fois** : un fichier texte par page, hors dépôt, et un manifeste JSON qui affecte chaque page aux décisions concernées.

```json
{"source": "<lien de la documentation officielle>",
 "pages": [{"fichier": "auth.txt", "url": "<lien>", "decisions": ["auth"]},
           {"fichier": "accueil.txt", "url": "<lien>", "decisions": ["kuma", "main_group"]}]}
```

- `decisions` : `auth`, `database`, `kuma`, `main_group`, `valkey`. Une page peut servir plusieurs décisions.
- `url` de la première page d'une décision : `source` de sa section. Liens publics, sans jeton ni paramètre d'accès. Décision sans page : `options`, sans appel à Laya.

**Nouvelle stack, exécution** :

```bash
python3 "$CORE_HOME/homelab/scripts/laya_preselection.py" --preselection "${WORK_DIRECTORY}/.a-valider/<id-tâche>/<stack>/preselection.json" \
  --pages <manifeste.json> --task <id-tâche> --stack <stack> --laya-dir <scripts/ de la skill laya> --cible <docker-swarm|proxmox> [--sans-objet <décision>=<raison>]
```

Le script démarre le service (skill `laya`, une fois), attend sa disponibilité, mesure chaque décision, journalise les passages et écrit les sections dans `preselection.json`.

- `--sans-objet <décision>=<raison>` : décision sans objet. `auth` n'est sans objet que pour `infra-terraform` (toute autre raison : code 2) ; alors le groupe principal et le groupe additionnel le sont aussi.
- `--cible` : la cible retenue (Step 1). Le script refuse de choisir entre Docker et Proxmox (code 2). Cible Proxmox : groupe principal et groupe additionnel sans objet.

| Cas | Section écrite |
| --- | --- |
| `route: auto` | `recommande`, plus `alternatives` (kuma, groupes et Valkey : les autres valeurs ; authentification et base : les autres réponses « oui »). Authentification seule : `deduit: true` à la place si l'extrait ne parle pas du sujet (motif `defaut_forwardauth_sans_information`). `justification` cite le motif et les exclusions d'édition payante |
| `route: review`, abstention, échec du canal, contrat invalide | `options` : toutes les valeurs du contrat, aucune `recommande` |
| Service indisponible après `--delai` (180 s) | **Mode dégradé** : `options` pour toutes les décisions applicables, motif `mode_degrade` |
| `main_group` | `sans_objet` si la cible n'est pas Docker Swarm, ou si ni `forwardauth` ni `oidc` n'est possible |
| `groupe_additionnel` | `propositions` (mode choix, jamais le groupe principal), `sans_objet` si `oidc` n'est pas possible |
| `valkey` | Redis ou Valkey cité dans une section ou par des variables `REDIS_*` ou `VALKEY_*` : `true`. Aucune mention : `false` (règle du contrat, motif `aucune_mention_valkey_redis`, alternative `true`). Doute : `options` |

**Arrêt** : dès que le script a rendu la main, quel que soit son code retour :

```bash
python3 <scripts/ de la skill laya>/laya_ensure.py stop
```

N'arrête que le serveur démarré par le script. Code 2 : corriger l'entrée (manifeste, `preselection.json`, `--laya-dir`) et relancer ; rien n'est écrit.

### Step 3 — Réseau Traefik (`reseau`)

- Stack existante : section `reseau` du script (Step 1).
- Nouvelle stack : réseau de la liste de [`environnement-homelab`](../../protocols/environnement-homelab.md) (source unique) correspondant à la nature de l'application : sécurité / authentification, administration, télémétrie, sinon le réseau par défaut (`traefik_frontend`).
- `deduit: true` (convention unique), sauf si deux réseaux conviennent : `alternatives`. `justification` et `source` renseignées.
- Cible non Docker Swarm : `sans_objet`.

### Step 4 — FQDN (`fqdn`)

- Stack existante : section `fqdn` du script (Step 1).
- Nouvelle stack : `<stack_name>.<domaine du homelab>` ([`environnement-homelab`](../../protocols/environnement-homelab.md), source unique), calculé par `python3 "$CORE_HOME/homelab/scripts/fqdn.py" --stack "<stack>" [--sous-domaine "<préfixe>"]`. `--sous-domaine` : convention différente des stacks existantes. Avant l'appel, `<stack>` respecte `^[a-z0-9-]+$` et `<préfixe>` `^[a-z0-9.-]+$` ; sinon halt-and-ask, sans lancer la commande. Code 2 : aucun FQDN, halt-and-ask.
- Nouvelle stack : `deduit: true`, sauf deux noms plausibles : `alternatives`. Stack existante à plusieurs URL : aucune proposition (Step 1).
- Un `Corriger` limité au sous-domaine se recompose avec `--sous-domaine`.

`exposition` (`cloudflare_dns_nb`, écrite dans ce Step) :

| Service | `recommande` | Alternative |
| --- | --- | --- |
| Nouveau, de gestion, de supervision ou sensible (impact sur la sécurité du Homelab ou des données) | `0` | `alternatives` : le nombre d'hôtes publics. La ligne demande à l'humain s'il veut exposer le service |
| Autre nouveau service | Nombre d'hôtes publics (`1` en général) | `alternatives: ["0"]` |
| Stack existante | Valeur en place (script du Step 1) | `deduit: true` |

- En cas de doute sur la sensibilité : le service est sensible.
- `justification` : le classement retenu et sa raison. `source` : documentation officielle ou configuration actuelle.
- Les lignes `exposition` et `auth` sont validées au gate du Cadrage, dans le tableau du message.

### Step 5 — Stockage (`storage`)

- NFS du Homelab : serveur et chemin dans [`environnement-homelab`](../../protocols/environnement-homelab.md) (source unique). Ne jamais demander le serveur ni le chemin.
- Un chemin par volume persistant relevé dans la documentation officielle : `services` (configuration) ou `databases` (données). Forme `{server, paths}` : sensor [`preselection-complete`](../../../sensors/sensors/preselection-complete.md).
- Stack existante : volumes de son compose. Cible non Docker Swarm : `sans_objet`.

### Step 6 — Liste Vault (`vault`)

Noms, catégories et états uniquement, **jamais une valeur**.

- Deux listes, `secrets` et `variables`, selon les besoins de la stack.
  - Noms attendus par l'application : sa documentation fait foi, aucun nom imposé par le workflow.
  - Sources : éléments exigés par la documentation officielle, plus ceux induits par les valeurs pré-sélectionnées. Sources et intégrations retenues : champs et risques selon [`sources-integrations`](../../protocols/sources-integrations.md) (source unique). Exemples : secrets (client secret si `oidc`, mot de passe si base dédiée, compte admin initial) ; variables (URL publique `fqdn`, hôte ou nom de la base, issuer OIDC).
- Cible Docker Swarm : la liste `variables` porte la clé de version (`VERSION`, ou `VERSION_<NOM_DU_SERVICE>` pour un service à version distincte), catégorie `variable`, état `a_renseigner`. Sa valeur est proposée par [`required-parameters-collection`](required-parameters-collection.md) Step 4.
- Champs `nom`, `besoin`, `categorie`, `etat` : sensor [`required-parameters`](../../../sensors/sensors/required-parameters.md) § « Champs de `vault` » (source unique)
- Valeur inconnue : jamais inventée ni devinée, `a_renseigner` ; l'élément qui en dépend attend ([`conductor.md`](../../conductor.md), « Élément dépendant d'une valeur manquante »).
- Emplacements (skill `homelab-vault-access`) : secrets → `services/<stack_name>` ; variables → `env_variables/<stack_name>`.
- Stack existante : clés présentes (noms seuls). Aucun besoin : listes vides.
- Un `Corriger` de `auth`, `database` ou `fqdn` recalcule les clés induites.

### Step 7 — Consignation

Tracer sur l'issue la sortie du script : mode (`nominal` ou `degrade`), état du service, route et motif par décision, erreur éventuelle. Mode dégradé : le dire explicitement, l'humain tranche toutes les lignes Laya au gate du Cadrage.

Lancer le sensor [`preselection-complete`](../../../sensors/sensors/preselection-complete.md) sur `preselection.json` avant le message du Cadrage. Un écart renvoie au Step concerné.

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

Outputs: `preselections` : `preselection.json` (format et contrôle : sensor [`preselection-complete`](../../../sensors/sensors/preselection-complete.md)), présenté ligne à ligne au gate du Cadrage ([`required-parameters-collection`](required-parameters-collection.md)). Aucun gate humain propre.
Imports: `preselection-complete` (Step 7 ; **bloquant sur `new-stack` / `infra-terraform`**).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Corrections Corriger et Rejeter captées à la lecture des réponses, par [`required-parameters-collection`](required-parameters-collection.md) Step 10 (`stage: preselection`). La règle de sélection de l'authentification (contrat et script) est un **invariant** (non abaissable, SEC-1). Pour chaque décision, contrat, seuil, garde de preuve et libellé changent par ADR, après confirmation humaine et contrôle sécurité.
