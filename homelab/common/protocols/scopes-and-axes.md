# Protocole — scopes & axes d'exécution (Homelab)

Source unique des scopes, des axes et de la matrice stage × scope, référencée par le [`conductor.md`](../conductor.md) et les fiches de stage. Le routage repose sur un **scope** nommé (parcours d'étapes déterministe et auditable) et deux **axes indépendants** : **Depth** (détail des artefacts) et **Stratégie de vérification** (intensité de la vérification QA).

> **Identité et appartenance.** L'**identité** de chaque scope (nom, `depth`, `verification`, `keywords`) est portée par un fichier [`../../scopes/<name>.md`](../../scopes/) : en cas d'écart, **ce fichier fait foi**. L'**appartenance** (quels stages tournent sous un scope) est portée par le champ `scopes:` des fiches de stage ; la matrice ci-dessous en est la vue lisible.

## Table des scopes

| Scope | Intention type | Depth | Vérification | Traitement |
| --- | --- | --- | --- | --- |
| [`stack-update`](../../scopes/stack-update.md) *(défaut)* | Modification d'une stack existante | standard | standard | Parcours standard complet |
| [`new-stack`](../../scopes/new-stack.md) | Création complète d'une nouvelle stack | comprehensive | renforcé *(plancher)* | Complet, plancher sécurité |
| [`config-change`](../../scopes/config-change.md) | Variable existante, sans impact sécurité | minimal | advisory | Chemin court |
| [`security-patch`](../../scopes/security-patch.md) | Tout impact sécurité (auth, réseau, exposition, secrets, hardening, Traefik) | comprehensive | renforcé *(plancher)* | **Architecte de sécurité Homelab pilote**, sensors sécurité bloquants |
| [`infra-terraform`](../../scopes/infra-terraform.md) | Infra Terraform / Proxmox | standard | standard | Accent Spécialiste Terraform, compose ignoré |
| [`service-version-update`](../../scopes/service-version-update.md) | Mise à jour d'un service existant sur une nouvelle version disponible | standard | standard | Analyse d'impact de version → gate léger unique → écriture Vault `VERSION` + déploiement Kestra (Proxmox : mise à jour manuelle) |
| [`n8n-ecriture`](../../scopes/n8n-ecriture.md) | Demande n8n qui change un flux (ajout, création, modification, suppression, publication) | standard | standard | Flux standard, Expert n8n |
| [`n8n-lecture`](../../scopes/n8n-lecture.md) | Demande n8n sans changement (analyse, diagnostic, optimisation) ; défaut en cas de doute | standard | standard | Flux standard sans Cadrage ni écriture, Expert n8n |
| [`home-assistant-ecriture`](../../scopes/home-assistant-ecriture.md) | Demande Home Assistant qui change un élément (ajout, création, modification, suppression, activation, désactivation, commande d'un appareil) | standard | standard | Flux standard, Expert Home Assistant |
| [`home-assistant-lecture`](../../scopes/home-assistant-lecture.md) | Demande Home Assistant sans changement (analyse, diagnostic, état, historique, optimisation) ; défaut en cas de doute | standard | standard | Flux standard sans Cadrage ni écriture, Expert Home Assistant |

Défaut : `stack-update`. **Aucun scope ne désactive les invariants non contournables** : leur liste autoritaire unique est portée par [`governance-security.md` § Invariants non contournables](governance-security.md#invariants-non-contournables).

## Axes

- **Axe 1 : Depth** (`minimal` / `standard` / `comprehensive`) : détail des artefacts (docker-compose, config Terraform, documentation). Contrôle *combien on écrit*.
- **Axe 2 : Stratégie de vérification** (`advisory` / `standard` / `renforcé`) : intensité de la vérification QA et du contrôle qualité central. Contrôle *à quel point on vérifie*.
  - `advisory` : validité YAML + cohérence de base (syntaxe seule), signalée sans bloquer.
  - `standard` : vérification QA complète : compatibilité Swarm (`deploy`), réseaux/volumes/secrets, hardening standard, cohérence Traefik (`traefik-manager-read`).
  - `renforcé` : vérification `standard` **plus** audit de sécurité approfondi (secrets `_FILE`, exposition, permissions, absence de `${SNI}`, revue durcissement).

**Points d'override** : à l'invocation, à la confirmation de scope, ou à un verification gate (relever seulement). **Garde-fou sécurité** : sur `security-patch` / `new-stack`, `depth` ≥ `standard` et vérification ≥ `renforcé` ne sont **jamais** abaissables ; tout re-scoping abaissant le contrôle exige une validation humaine tracée (voir [`governance-security.md`](governance-security.md)).

## Auto-détection & désambiguïsation

Scope auto-détecté par mots-clés (FR / EN) puis **confirmé explicitement** avant démarrage (aucun démarrage silencieux). Les mots-clés sont déclarés dans le champ `keywords:` de chaque fichier de scope. Ordre de priorité en cas de correspondances multiples (**le niveau le plus élevé l'emporte**) :

`security-patch` > `new-stack` > `infra-terraform` > `service-version-update` > `stack-update` > `config-change`

**Scopes n8n.** `n8n-ecriture` et `n8n-lecture` sont détectés sous le domaine `n8n` seulement ([`scope-detection`](../stages/ideation/scope-detection.md)) : ils ne concurrencent pas les scopes de stack. Verbes contradictoires ou absents, mot `flux` / `workflow` absent : `n8n-lecture` (défaut), avec `scope_a_arbitrer`.

**Scopes Home Assistant.** `home-assistant-ecriture` et `home-assistant-lecture` sont détectés sous le domaine `home-assistant` seulement ([`scope-detection`](../stages/ideation/scope-detection.md)) : ils ne concurrencent pas les scopes de stack. Objet (`automatisation`, `scène`, `script`, `entité`, `appareil`) absent, verbes contradictoires ou absents : `home-assistant-lecture` (défaut), avec `scope_a_arbitrer`.

**`service-version-update` vs `stack-update`.** `service-version-update` est une **spécialisation ciblée** de `stack-update` : il l'emporte dès qu'un déclencheur « nouvelle version / montée de version / release » vise un service **existant**. Il reste **sous** `security-patch` : si la montée de version porte un enjeu sécurité (CVE, auth, exposition, secrets), `security-patch` l'emporte et impose son plancher renforcé ; un halt en cours est d'abord levé par l'acceptation dédiée.

**Le doute ne bascule jamais vers `config-change`** : dès qu'un seul déclencheur d'un scope plus élevé s'applique, ou en cas de doute sur l'impact sécurité, le scope supérieur s'impose. L'auto-détection est un **plancher** : la confirmation humaine peut monter le contrôle, et ne le descend pas sans trace.

**Ambiguïté `n8n` vs `home-assistant` (hors stack).** Si la demande est **ambiguë** (mot « automatisation », nommage pouvant viser un flux n8n comme une automatisation Home Assistant) **et** ne concerne pas une stack Docker/Swarm ou Proxmox :

- le domaine n'est **pas** tranché par mots-clés de scope ;
- le stage d'Idéation [`domain-triage`](../stages/ideation/domain-triage.md) le décide d'après la plateforme nommée avec l'objet, **sans aucune recherche d'existence** : `n8n` ou `home-assistant` ;
- aucune plateforme nommée : ligne de domaine du gate léger (`domaine_a_arbitrer`) ;
- une demande n8n ou Home Assistant explicite suit le flux standard ([`n8n-documentation`](../stages/ideation/n8n-documentation.md), [`home-assistant-documentation`](../stages/ideation/home-assistant-documentation.md)) ; une demande de stack conserve son routage stack.

## Matrice stage × scope

Légende : ✅ stage actif sous ce scope · ❌ stage ignoré (`SKIP`) · 🔒 vérification `renforcé` par défaut. Une cellule se déduit du champ `scopes:` de la fiche ; la `condition` de la fiche (domaine, cible, autorisation) filtre ensuite l'exécution. Les scopes `n8n-ecriture`, `n8n-lecture`, `home-assistant-ecriture` et `home-assistant-lecture` n'exécutent que les stages cochés pour eux.

| Phase | Stage | `stack-update` | `new-stack` | `config-change` | `security-patch` | `infra-terraform` | `service-version-update` | `n8n-ecriture` | `n8n-lecture` | `home-assistant-ecriture` | `home-assistant-lecture` |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 0 · Initialisation | [`labels-audit-init`](../stages/initialisation/labels-audit-init.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
|  | [`stack-detection`](../stages/initialisation/stack-detection.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
|  | [`concurrency-lock-read`](../stages/initialisation/concurrency-lock-read.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| 1 · Idéation | [`domain-triage`](../stages/ideation/domain-triage.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
|  | [`intent-capture`](../stages/ideation/intent-capture.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
|  | [`scope-detection`](../stages/ideation/scope-detection.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
|  | [`official-documentation`](../stages/ideation/official-documentation.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
|  | [`deployment-target-preselection`](../stages/ideation/deployment-target-preselection.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
|  | [`n8n-documentation`](../stages/ideation/n8n-documentation.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ |
|  | [`home-assistant-documentation`](../stages/ideation/home-assistant-documentation.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
|  | [`version-impact-analysis`](../stages/ideation/version-impact-analysis.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
|  | [`intent-scope-approval`](../stages/ideation/intent-scope-approval.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ✅ | ✅ | ✅ |
| 2 · Cadrage | [`preselection`](../stages/cadrage/preselection.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`required-parameters-collection`](../stages/cadrage/required-parameters-collection.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`service-adr`](../stages/cadrage/service-adr.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`n8n-proposal`](../stages/cadrage/n8n-proposal.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
|  | [`home-assistant-proposal`](../stages/cadrage/home-assistant-proposal.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
| 3 · Production | [`terraform-configuration`](../stages/production/terraform-configuration.md) | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`docker-compose-creation`](../stages/production/docker-compose-creation.md) | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`quality-assurance`](../stages/production/quality-assurance.md) | ✅ | ✅ 🔒 | ✅ | ✅ 🔒 | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`security-delegation`](../stages/production/security-delegation.md) | ✅ | ✅ 🔒 | ✅ | ✅ 🔒 | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`n8n-produce`](../stages/production/n8n-produce.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ |
|  | [`home-assistant-produce`](../stages/production/home-assistant-produce.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ✅ |
|  | [`central-quality-control`](../stages/production/central-quality-control.md) | ✅ | ✅ 🔒 | ✅ | ✅ 🔒 | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| 4 · Validation | [`human-granular-validation`](../stages/validation/human-granular-validation.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ✅ | ❌ | ✅ | ❌ |
|  | [`version-update-approval`](../stages/validation/version-update-approval.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
| 5 · Déploiement | [`file-deposit`](../stages/deploiement/file-deposit.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`vault-keys-write`](../stages/deploiement/vault-keys-write.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`version-key-write`](../stages/deploiement/version-key-write.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`remote-push`](../stages/deploiement/remote-push.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
|  | [`version-update-application`](../stages/deploiement/version-update-application.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ | ❌ |
|  | [`kestra-deployment`](../stages/deploiement/kestra-deployment.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
|  | [`post-deployment-check`](../stages/deploiement/post-deployment-check.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
|  | [`n8n-application`](../stages/deploiement/n8n-application.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ | ❌ | ❌ |
|  | [`home-assistant-application`](../stages/deploiement/home-assistant-application.md) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ | ❌ |
|  | [`closure`](../stages/deploiement/closure.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
|  | [`rules-capitalization`](../stages/deploiement/rules-capitalization.md) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

> **Stages exécutés avant que le scope soit connu.** `scopes:` liste les 10 scopes et la `condition` du stage (domaine) porte le filtre. Les lignes d'Initialisation, `domain-triage`, `intent-capture` et `scope-detection` se lisent ainsi.

> **Voies d'Idéation.** `intent-scope-approval` suit une seule voie (`requires_stage_any_of`), selon le domaine :
>
> | Voie | Scopes | Stage requis |
> | --- | --- | --- |
> | `standard` | `stack-update`, `new-stack`, `config-change`, `security-patch`, `infra-terraform` | `deployment-target-preselection` |
> | `n8n` | `n8n-ecriture`, `n8n-lecture` | `n8n-documentation` |
> | `home-assistant` | `home-assistant-ecriture`, `home-assistant-lecture` | `home-assistant-documentation` |

> **Voies de Production.** `quality-assurance`, `security-delegation`, `central-quality-control` et, au Déploiement, `file-deposit` suivent une seule voie (`requires_stage_any_of`), selon les livrables produits :
>
> | Voie | Scopes | Stages producteurs requis |
> | --- | --- | --- |
> | `compose-terraform` | `stack-update`, `new-stack`, `security-patch` | `terraform-configuration`, `docker-compose-creation` |
> | `compose` | `config-change` | `docker-compose-creation` |
> | `terraform` | `infra-terraform` | `terraform-configuration` |

> **Lecture du parcours `service-version-update`.**
>
> - Idéation resserrée et Cadrage ignoré (pas de création d'artefact de stack).
> - L'essentiel se joue dans [`version-impact-analysis`](../stages/ideation/version-impact-analysis.md) (analyse de la release, breaking change → issue bloquée si enjeu), puis en Validation dans [`version-update-approval`](../stages/validation/version-update-approval.md) et en Déploiement dans [`version-update-application`](../stages/deploiement/version-update-application.md).
>   - `version-update-approval` **porte le gate léger unique**.
>   - Sur une **seule** acceptation humaine, en Docker Swarm, `version-update-application` écrit `VERSION` dans Vault si le déploiement est possible, puis `kestra-deployment` déploie ; sous Proxmox, l'humain met à jour, puis la clé est écrite.
> - Les stages de production d'artefacts (`terraform-configuration`, `docker-compose-creation`, `quality-assurance`) sont **ignorés** : la mise à jour réutilise le fichier Terraform **existant** du service.
> - Enjeu sécurité sur la montée de version : le scope bascule sur `security-patch` (report de priorité), après l'acceptation dédiée si un halt est en cours.

**Ce que change chaque scope.** Le chemin court (`config-change`) ignore le seul stage `terraform-configuration`, avec une Depth `minimal` et une vérification `advisory`. Dans tous les cas, la validation humaine avant toute action à impact et la répartition des rôles restent inchangées. **Un scope joue sur le nombre d'étapes, jamais sur qui les exécute** : raccourcir le parcours ne transfère jamais la responsabilité d'un spécialiste vers le Tech Lead.

Affectation des agents par scope, renforcements sécurité (`security-patch` / `new-stack` plancher renforcé + sensors bloquants) : voir [`governance-security.md`](governance-security.md).
