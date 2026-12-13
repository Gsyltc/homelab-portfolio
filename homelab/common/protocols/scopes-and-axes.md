# Protocole — scopes & axes d'exécution (Homelab)

Table partagée référencée par le [`conductor.md`](../conductor.md) et les fiches de stage. Le routage repose sur un **scope** nommé (parcours d'étapes déterministe et auditable) et deux **axes indépendants** — **Depth** (détail des artefacts) et **Stratégie de vérification** (intensité de la vérification QA).

> **Source d'identité vs vue lisible.** L'**identité** de chaque scope (nom, `depth`, `verification`, `keywords`, `branch`) est portée en données, **un fichier par scope**, sous [`../../scopes/`](../../scopes/README.md) (contrat amont « Scopes »). Ce document reste la **vue lisible** consolidée — table des scopes, axes, ordre de désambiguïsation, matrice stage × scope. **En cas d'écart sur l'identité d'un scope, le fichier `homelab/scopes/<name>.md` fait foi.** L'appartenance (quels stages tournent sous un scope) est transposée sur le champ `scopes:` des fiches de stage.

## Table des scopes

| Scope                                                     | Intention type                                                               | Traitement                                                                               |
| --------------------------------------------------------- | ---------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------- |
| [`stack-update`](../../scopes/stack-update.md) *(défaut)* | Modification d'une stack existante                                           | Parcours standard complet                                                                |
| [`new-stack`](../../scopes/new-stack.md)                  | Création complète d'une nouvelle stack                                       | Complet + Depth comprehensive + vérification renforcée (plancher sécurité)               |
| [`config-change`](../../scopes/config-change.md)          | Variable existante, sans impact sécurité (≈ « allégé »)                      | Chemin court, Depth minimale, vérification advisory                                      |
| [`security-patch`](../../scopes/security-patch.md)        | Tout impact sécurité (auth, réseau, exposition, secrets, hardening, Traefik) | **Architecte de sécurité Homelab pilote**, plancher renforcé, sensors sécurité bloquants |
| [`infra-terraform`](../../scopes/infra-terraform.md)      | Infra Terraform / Proxmox                                                    | Accent Spécialiste Terraform, compose ignoré                                             |
| [`service-version-update`](../../scopes/service-version-update.md) | Mise à jour d'un service existant sur une nouvelle version disponible | Analyse d'impact de version → gate léger unique → écriture Vault `VERSION` + déploiement Kestra |
| [`n8n`](../../scopes/n8n.md)                              | Toute demande n8n — **branche autonome**                                     | Court-circuit immédiat → Expert n8n                                                      |
| [`home-assistant`](../../scopes/home-assistant.md)        | Toute demande Home Assistant — **branche autonome**                          | Court-circuit immédiat → Expert Home Assistant                                           |

Défaut : `stack-update`. **Aucun scope ne désactive les invariants non contournables** : leur liste autoritaire unique est portée par [`governance-security.md` § Invariants non contournables](governance-security.md#invariants-non-contournables).

## Auto-détection & désambiguïsation

Scope auto-détecté par mots-clés (FR / EN) puis **confirmé explicitement** avant démarrage (aucun démarrage silencieux). Les mots-clés déclencheurs sont **déclarés en données** dans le champ `keywords:` de chaque fichier [`../../scopes/<name>.md`](../../scopes/README.md) (source d'identité). Ordre de priorité en cas de correspondances multiples (**le niveau le plus élevé l'emporte**, héritage direct de la règle « allégé vs complet ») :

`n8n` = `home-assistant` (branches autonomes, court-circuit immédiat) > `security-patch` > `new-stack` > `infra-terraform` > `service-version-update` > `stack-update` > `config-change`

**`service-version-update` vs `stack-update`.** `service-version-update` est une **spécialisation ciblée** de `stack-update` : il l'emporte dès qu'un déclencheur « nouvelle version / montée de version / release » vise un service **existant**. Il reste **sous** `security-patch` : si la montée de version porte un enjeu sécurité (CVE, auth, exposition, secrets), `security-patch` l'emporte et impose son plancher renforcé.

**Le doute ne bascule jamais vers `config-change`** : dès qu'un seul déclencheur d'un scope plus élevé s'applique — ou en cas de doute sur l'impact sécurité — le scope supérieur s'impose. L'auto-détection est un **plancher** : la confirmation humaine peut monter le contrôle, et ne le descend pas sans trace.

**Ambiguïté `n8n` vs `home-assistant` (hors stack).** Si la demande est **ambiguë** (mot « automatisation », nommage pouvant viser un flux n8n comme une automatisation Home Assistant) **et** ne concerne pas une stack Docker/Swarm ou Proxmox :

- le domaine n'est **pas** tranché par mots-clés ;
- le stage d'Idéation [`domain-triage`](../stages/ideation/domain-triage.md) le détermine par **recherche d'existence** via les deux MCP (**aucune analyse**), puis aiguille :
  - n8n seul → Expert n8n ;
  - Home Assistant seul → Expert Home Assistant ;
  - les deux → ligne du gate léger ;
  - nulle part → création vers le spécialiste du type demandé, ou ligne du gate léger si vérification / modification d'un élément inexistant ;
- un déclencheur n8n **explicite** conserve la règle absolue n8n ; une demande de stack conserve son routage stack.

## Axes

- **Axe 1 — Depth** : `minimal` / `standard` / `comprehensive` (détail des artefacts : docker-compose, config Terraform, documentation). Contrôle *combien on écrit*.
- **Axe 2 — Stratégie de vérification** : `advisory` / `standard` / `renforcé` (**intensité de la vérification QA** et du contrôle qualité central). Contrôle *à quel point on vérifie*. Distinct de la Depth.
  - `advisory` — validité YAML + cohérence de base (syntaxe seule), signalée sans bloquer.
  - `standard` — vérification QA complète : compatibilité Swarm (`deploy`), réseaux/volumes/secrets, hardening standard, cohérence Traefik (`traefik-manager-read`).
  - `renforcé` — vérification `standard` **plus** audit de sécurité approfondi (secrets `_FILE`, exposition, permissions, absence de `${SNI}`, revue durcissement).

Les valeurs par défaut ci-dessous sont la **projection lisible** des champs `depth` / `verification` des fichiers de scope. **Le fichier `homelab/scopes/<name>.md` fait foi.**

| Scope             | Depth défaut  | Vérification défaut                    |
| ----------------- | ------------- | -------------------------------------- |
| `stack-update`    | standard      | standard                               |
| `new-stack`       | comprehensive | renforcé *(plancher — jamais abaissé)* |
| `config-change`   | minimal       | advisory                               |
| `security-patch`  | comprehensive | renforcé *(plancher — jamais abaissé)* |
| `infra-terraform` | standard      | standard                               |
| `service-version-update` | standard | standard                        |
| `n8n`             | standard      | standard                               |
| `home-assistant`  | standard      | standard                               |

**Points d'override** : à l'invocation, à la confirmation de scope, ou à un verification gate (relever seulement). **Garde-fou sécurité** : sur `security-patch` / `new-stack`, `depth` ≥ `standard` et vérification ≥ `renforcé` ne sont **jamais** abaissables ; tout re-scoping abaissant le contrôle exige une validation humaine tracée (voir [`governance-security.md`](governance-security.md)).

## Matrice stage × scope

Légende : ✅ activé · ➖ allégé / au juste nécessaire · ❌ ignoré · 🔒 renforcé · ⏭ branche autonome (ne passe pas par ce flux). Stages nommés par leur slug (voir [`../stages/`](../stages/)).

| Stage                            | `stack-update` | `new-stack` | `config-change` | `security-patch` | `infra-terraform` | `service-version-update` | `n8n`       | `home-assistant` |
| -------------------------------- | -------------- | ----------- | --------------- | ---------------- | ----------------- | ------------------------ | ----------- | ---------------- |
| Initialisation (0.x)             | ✅              | ✅           | ✅               | ✅                | ✅                 | ✅                        | ✅           | ✅                |
| Idéation (1.x)                   | ✅              | ✅           | ➖               | ✅                | ✅                 | ➖                        | ⏭           | ⏭                |
| `n8n-absolute-rule`              | ✅              | ✅           | ✅               | ✅                | ✅                 | ✅                        | 🔒 déclenche | ✅                |
| `domain-triage`                  | ✅ ambigu       | ✅ ambigu    | ✅ ambigu        | ✅ ambigu         | ✅ ambigu          | ✅ ambigu                 | ✅ ambigu    | ✅ ambigu         |
| `version-impact-analysis`        | ❌              | ❌           | ❌               | ❌                | ❌                 | ✅                        | ❌           | ❌                |
| `required-parameters-collection` | ✅              | ✅           | ➖               | ✅                | ➖                 | ❌                        | ⏭           | ⏭                |
| `terraform-configuration`        | ➖              | ✅           | ❌               | ➖                | ✅                 | ❌                        | ⏭           | ⏭                |
| `docker-compose-creation`        | ✅              | ✅           | ➖               | ✅                | ❌                 | ❌                        | ⏭           | ⏭                |
| `quality-assurance`              | ✅              | ✅ 🔒         | ➖               | ✅ 🔒              | ✅                 | ❌                        | ⏭           | ⏭                |
| `n8n-branch`                     | ❌              | ❌           | ❌               | ❌                | ❌                 | ❌                        | ✅           | ❌                |
| `home-assistant-branch`          | ❌              | ❌           | ❌               | ❌                | ❌                 | ❌                        | ❌           | ✅                |
| `central-quality-control`        | ✅              | ✅ 🔒         | ➖               | ✅ 🔒              | ✅                 | ❌                        | ❌           | ❌                |
| Validation (4.x)                 | ✅              | ✅           | ✅               | ✅                | ✅                 | ✅                        | ✅           | ✅                |
| `version-update-approval`        | ❌              | ❌           | ❌               | ❌                | ❌                 | ✅ (gate léger unique)        | ❌           | ❌                |
| Déploiement (5.x)                | ✅              | ✅           | ✅               | ✅                | ✅                 | ✅                        | ✅           | ✅                |
| `version-update-application`     | ❌              | ❌           | ❌               | ❌                | ❌                 | ✅                        | ❌           | ❌                |
| `kestra-deployment`              | ✅              | ✅           | ✅               | ✅                | ✅                 | ✅                        | ❌           | ❌                |
| `closure`                        | ✅              | ✅           | ✅               | ✅                | ✅                 | ✅                        | ✅           | ✅                |
| `rules-capitalization`           | ✅              | ✅           | ✅               | ✅                | ✅                 | ✅                        | ✅           | ✅                |

> **Stages exécutés avant `scope-detection`.** Le scope n'est pas encore connu : `scopes:` liste les 8 scopes et la `condition` du stage (domaine) porte le filtre. Les lignes `domain-triage` et Initialisation de la matrice se lisent ainsi.

> **Voies de Production.** `quality-assurance`, `security-delegation`, `central-quality-control` et, au Déploiement, `file-deposit` suivent une seule voie (`requires_stage_any_of`), selon les livrables produits :
>
> | Voie | Scopes | Stages producteurs requis |
> | --- | --- | --- |
> | `compose-terraform` | `stack-update`, `new-stack`, `security-patch` | `terraform-configuration`, `docker-compose-creation` |
> | `compose` | `config-change` | `docker-compose-creation` |
> | `terraform` | `infra-terraform` | `terraform-configuration` |

> **Lecture du parcours `service-version-update`.**
>
> - Idéation est **resserrée** et le Cadrage ignoré (pas de création d'artefact de stack).
> - L'essentiel se joue dans [`version-impact-analysis`](../stages/ideation/version-impact-analysis.md) (analyse de la release, breaking change → `blocked` si enjeu), puis en Validation dans [`version-update-approval`](../stages/validation/version-update-approval.md) et en Déploiement dans [`version-update-application`](../stages/deploiement/version-update-application.md).
>   - `version-update-approval` **porte le gate léger unique**.
>   - Sur une **seule** acceptation humaine, `version-update-application` écrit `VERSION` dans Vault, puis `kestra-deployment` déploie.
> - Les stages de production d'artefacts (`terraform-configuration`, `docker-compose-creation`, `quality-assurance`) sont **ignorés** : la mise à jour réutilise le fichier Terraform **existant** du service.
> - Enjeu sécurité sur la montée de version : le scope bascule sur `security-patch` (report de priorité).

**Ce que change chaque scope.** Un scope allégé (`config-change`) réduit le **nombre d'étapes** (Idéation resserrée, cadrage resserré, moins de contrôles intermédiaires) ; les scopes complets appliquent l'intégralité des phases 0 à 4. Dans tous les cas, la validation humaine avant toute action à impact et la répartition des rôles restent inchangées. **Un scope joue sur le nombre d'étapes, jamais sur qui les exécute** : alléger ne transfère jamais la responsabilité d'un spécialiste vers le Tech Lead.

Affectation des agents par scope, renforcements sécurité (`security-patch` / `new-stack` plancher renforcé + sensors bloquants, branches autonomes n8n / Home Assistant) : voir [`governance-security.md`](governance-security.md).
