---
alwaysApply: true
---

This is a monorepo of [Agent Plugins](https://agent-plugins.org) maintained by Sylvain G., compliant with the Agent Plugins Specification v1.0.0.

## Key Directories

- `/plugins`: Agent Plugin packages — each subdirectory is a self-contained plugin
- `/plugins/<name>/plugin.json`: Required manifest (v1.0.0 schema)
- `/plugins/<name>/skills/`: Portable Agent Skills (each skill is an immediate child directory with a `SKILL.md`)
- `/docs`: Architecture Workflow

## Code Standards

- Plugin manifests (`plugin.json`) must conform to the [Agent Plugins v1.0.0 schema](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json). The schema is closed — only `$schema`, `name`, `version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords`, and `extensions` are allowed at the top level.
- Plugin directory names must match the `name` field in their `plugin.json`.
- Plugin names use lowercase alphanumeric characters with hyphens and dots (no consecutive `--` or `..`).
- Skills are immediate child directories of `skills/` and must contain a `SKILL.md` with YAML front matter.
- **Every skill MUST conform to the [Agent Skills specification](https://agentskills.io/specification).** This is non-negotiable and checked automatically (see below). A skill always lives inside an Agent Plugin (`plugins/<plugin>/skills/<skill>/`). Constraints:
  - `name` (required): 1–64 chars, lowercase `a-z`, digits, hyphens; no leading/trailing or consecutive hyphen; **must equal the skill's directory name**.
  - `description` (required): 1–1024 chars, non-empty; says **what** the skill does **and when** to use it, with trigger keywords.
  - **Allowed frontmatter fields only**: `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`. Any other field (`user-invocable`, `keywords`, `agent_created`, …) goes **under `metadata:`** as string key/value pairs.
  - Keep `SKILL.md` under 500 lines; move detail to `references/`.
  - **Every skill MUST contain a `## Workflow` section**: a list of steps (`- Step N: …`, no checkbox, no intro sentence, no code block), one step per action to carry out (model: the OpenSpec skills). Checked by `python3 scripts/validate_skill_workflow.py` (`--strict` blocks: pre-commit on touched skills, CI on skills changed by the PR; otherwise it lists the gaps). Details in `skill-authoring`.
- **At every creation or modification of a skill, verify conformance before delivering**: run `scripts/validate_skills.sh` (official `skills-ref` validator). A `pre-commit` hook (`git config core.hooksPath .githooks`) and the `validate-skills` GitHub Actions workflow enforce this. Use the `skill-authoring` skill (plugin `general-purpose-assistant`) when creating or editing skills. Guides: [best practices](https://agentskills.io/skill-creation/best-practices), [optimizing descriptions](https://agentskills.io/skill-creation/optimizing-descriptions), [evaluating skills](https://agentskills.io/skill-creation/evaluating-skills), [using scripts](https://agentskills.io/skill-creation/using-scripts).
- **At every creation or modification of an agent definition** (`<workflow>/agents/*.md`, `common/agents/*.md`), verify conformance before delivering: run `python3 scripts/validate_agents.py` (front-matter: `name` = file stem, `display_name`, `description`, `disallowedTools: Task`, `tier` ∈ `judgment|balanced|templated`, no `model`/`allowedTools`; see ADR-0008/0019). The same `pre-commit` hook (`git config core.hooksPath .githooks`) and the `validate-agents` GitHub Actions workflow enforce this.
- **At every creation or modification of a workflow stage card** (`<workflow>/common/stages/<phase>/*.md`), run `python3 scripts/stage_lint.py` (consistency of `consumes`/`requires_stage`, guards, links; blocking for `homelab`, advisory for the other workflows). The same `pre-commit` hook (`git config core.hooksPath .githooks`) and the `validate-stages` GitHub Actions workflow run it. Details in [`CONTRIBUTING.md`](CONTRIBUTING.md#fiches-de-stage).
- MCP server configuration goes in a root-level `mcp.json` per plugin, never inside `plugin.json`.
- Client-specific extensions use reverse-domain namespaces (e.g., `com.vendor.client/`).

## Writing Standards

- Skill instructions in `SKILL.md` should be concise and actionable.
- Use imperative mood in skill descriptions ("Summarize the document" not "Summarizes the document").
- One concern per skill — prefer multiple small skills over one large one.

## Mise à jour de la documentation des workflows (consigne agent)

Lorsqu'un humain demande la **création ou la mise à jour de la documentation d'un workflow**
(`core`, `homelab`, `matching-cv-ao`) — ou de la documentation du dépôt relative à ces
workflows — l'agent **doit utiliser la skill [`guide-utilisation-workflow-generation`](plugins/general-purpose-assistant/skills/guide-utilisation-workflow-generation/SKILL.md)**
(plugin `general-purpose-assistant`). Elle porte le **mode opératoire unique** : trame éditoriale,
charte graphique, pied de page, gabarit HTML de construction et régénération WeasyPrint, pour que
chaque mise à jour suive **toujours la même procédure**.

- Livrable : **PDF uniquement**, dans `docs/`, nommé `guide-utilisation-workflow-<workflow>.pdf`.
  Le HTML est un élément de construction (non conservé dans `docs/`).
- Ne référencer **que le workflow visé** (cloisonnement — voir « Architecture Flow »).
- Gouvernance inchangée : branche git dédiée à l'issue ; **aucun commit, PR ou push sans accord
  explicite de l'humain**.

## Modification d'un workflow (consigne agent)

Pour toute **création, modification ou retrait** d'un fichier d'un workflow (`core`, `homelab`, `matching-cv-ao`) et pour toute évolution d'une décision passée, l'agent **doit utiliser la skill [`workflow-modification`](plugins/general-purpose-assistant/skills/workflow-modification/SKILL.md)** (plugin `general-purpose-assistant`) : consultation ciblée des ADR via l'index, carte du workflow, fiche de changement, ADR si la modification est structurante, deux accords humains.

- Ne jamais relire toutes les ADR : `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py` (présélection, `show --sections`).
- À chaque rédaction ou amendement d'ADR, mettre à jour l'index local `decisions/index/` (`add` / `valider`, puis `check`). Cet index est ignoré par git.

## Architecture Flow

Ce dépôt porte **trois workflows d'orchestration multi-agents (A2A) totalement
indépendants**. Ils ne se côtoient jamais : une demande relève de **l'un d'entre eux**,
jamais de plusieurs. Il n'existe **aucune passerelle, bascule ni chevauchement** entre eux, et
ils ne s'exécutent jamais conjointement sur une même issue ou un même livrable.

### Règle de routage (à appliquer en premier)

1. **La demande porte-t-elle sur le Homelab** — une stack Docker Swarm / Proxmox, un
   `docker-compose`, une config Terraform de stack, un flux n8n, une automatisation
   Home Assistant, des secrets Vault, des routes Traefik ?
   → Suivre **`homelab/common/conductor.md`** (coordinateur : **Tech Lead Homelab** ; source unique — stages sous `homelab/common/stages/`, protocoles sous `homelab/common/protocols/`).
   - n8n : flux standard, triage `domain-triage` ; le Tech Lead ne lit ni n'analyse aucun contenu n8n, l'Expert N8n intervient dès `n8n-documentation`, et pour le retour de mise à jour de version.

2. **La demande porte-t-elle sur l'architecture d'une solution / d'un système** —
   documentation d'architecture (DAS), ADR, diagrammes C4/Archimate/PlantUML/CALM,
   choix technologiques, intégration, cybersécurité, architecture AWS, cycle spec-driven
   (OpenSpec) ?
   → Suivre **`core/common/conductor.md`** (coordinateur : **Architecture Solution & Intégration**).

3. **La demande porte-t-elle sur le matching entre appels d'offres et CV** —
   analyse de PDF d'AO, extraction de profils, croisement profils ↔ exigences, scoring,
   remplissage de grille d'évaluation ?
   → Suivre **`matching-cv-ao/common/conductor.md`** (coordinateur : **Coordinateur Matching**).

4. **En cas de doute sur la classification** : ne pas engager de workflow, ne rien
   supposer — demander à l'humain de trancher entre les trois workflows,
   puis router vers le workflow retenu. Ne jamais combiner plusieurs workflows.

### Invariants communs aux trois workflows

Ces invariants s'appliquent à chaque workflow **pris séparément** ; ils ne créent aucun
lien entre eux.

- **Coordination par l'issue** : la piste d'audit vit sur l'issue Multica, jamais dans un
  fichier séparé. Elle est portée par les **artefacts joints** (YAML de mission / retour /
  rapport) et par le **commentaire minimal qui les référence** (mention active + nom du
  fichier), **pas par un récit d'étape**. L'**entrée brute** des demandes et arbitrages
  humains est consignée sans être résumée ; l'historique n'est jamais écrasé.
- **Délégation A2A par mention valide** `[@Label](mention://agent/<uuid>)` : la **mission
  claire** (objectif, périmètre, critères d'acceptation) vit dans le **YAML de mission
  joint**, jamais en prose dans le commentaire — celui-ci se limite à la mention active + le
  nom du fichier. Le **retour** suit la même forme : YAML joint + **mention active de
  l'assigneur en dernière action**, c'est ce lien qui déclenche la reprise. Formes exactes :
  `message A2A` du `governance-security` de la fiche de workflow applicable.
  **Ne jamais deviner un UUID** : le résoudre via `multica agent list --output json`.
  Vérifier `trigger_outcomes` après chaque mention.
- **Le coordinateur coordonne, les spécialistes produisent** — le coordinateur ne produit
  pas les livrables (hors vérification / domaines sans agent dédié).
- **Validation humaine granulaire** : chaque choix est validé / rejeté séparément ; rien
  n'avance sur un élément non validé.
- **Chargement de contexte optimisé** : au démarrage, seulement les métadonnées légères
  (descriptions d'agents et de skills, index) ; contenu complet et secrets chargés à la
  demande uniquement.
- **Aucune action à impact sans validation humaine explicite** ; **aucun secret** dans les
  livrables, commentaires ou notifications.

### Vue d'ensemble

```mermaid
flowchart TD
    D[Demande humain ou agent] --> R{Classification}
    R -->|Solution / système / ADR / AWS / OpenSpec| C[core-workflow<br/>Coordinateur : Architecture Solution & Intégration]
    R -->|Stack / service / config Homelab / n8n / Home Assistant| H[homelab-workflow<br/>Coordinateur : Tech Lead]
    R -->|Matching AO ↔ CV| M[matching-cv-ao-workflow<br/>Coordinateur : Coordinateur Matching]
    C -.-x H
    C -.-x M
    H -.-x M
```

> Les trois branches sont **cloisonnées** : aucune transition de l'une vers l'autre
> (représentée par `-.-x`). Une demande suit une seule branche de bout en bout.

## Repository Structure

```
homelab-portfolio/
├── AGENTS.md                              # Standards du dépôt + règle de routage entre workflows
├── README.md
├── CONTRIBUTING.md
├── CODE_OF_CONDUCT.md
├── LICENCE                                # MIT
├── common/                                # Ressources communes aux workflows
│   └── agents/                            #   Agents partagés, agnostiques (notifications, archivage)
├── core/                                  # Workflow d'architecture de solution (A2A) + ressources partagées
│   ├── common/                            #   conductor.md + stages/<phase>/ + protocols/
│   │   ├── conductor.md                   #   Instructions du coordinateur (source unique du workflow)
│   │   ├── stages/                        #   20 fiches de stage sur 5 phases (front-matter conforme)
│   │   └── protocols/                     #   Protocoles transverses (stage-definition, gouvernance, reviewer…)
│   ├── rules/                             #   Mémoire de règles multi-couches (boucle d'apprentissage)
│   ├── scopes/                            #   Un fichier par scope (identité en données : depth, keywords…)
│   ├── sensors/                           #   Manifestes des verification gates & sensors (advisory)
│   ├── agents/                            #   Définitions d'agents du workflow (12 fichiers .md exportés)
│   └── common/ (ci-dessus)                #   (le workflow d'architecture vit sous core/common/)
├── homelab/                               # Workflow Homelab (A2A) — modèle conductor / stages / protocols
│   ├── common/                            #   conductor.md + stages/<phase>/ + protocols/ (source unique)
│   │   ├── conductor.md                   #   Instructions du Tech Lead Homelab (source unique du workflow)
│   │   ├── stages/                        #   35 fiches de stage sur 6 phases (front-matter conforme)
│   │   └── protocols/                     #   Protocoles transverses (stage-definition, gouvernance, reviewer…)
│   ├── rules/                             #   Mémoire de règles multi-couches (boucle d'apprentissage)
│   ├── scopes/                            #   Un fichier par scope (identité en données : depth, keywords…)
│   ├── sensors/                           #   Manifestes des verification gates & sensors (advisory)
│   └── agents/                            #   Définitions d'agents de l'équipe DevOps Homelab
├── matching-cv-ao/                        # Workflow Matching AO ↔ CV (A2A)
│   ├── common/                            #   conductor.md + stages/<phase>/ + protocols/ + scopes/ + sensors/
│   ├── agents/                            #   4 agents : Coordinateur, Analyste RFP, Gestionnaire CV, Matcher
│   └── README.md                          #   Documentation du workflow
├── decisions/                             # Registre des décisions structurantes (0001…0028)
├── docs/                                  # Guides d'utilisation (architecture, matching) + stubs de redirection
└── plugins/                               # Packages de plugins d'agents (spec Agent Plugins v1.0.0) — portent les skills
    ├── architecture-assistant/            #   plugin.json + skills/ (OpenSpec, décision, gabarits, cybersécurité, AWS, Windows, supports de vente)
    ├── general-purpose-assistant/         #   plugin.json + skills/ (workflow de stack, notifications)
    ├── homelab-assistant/                 #   plugin.json + skills/ (docker-composer, traefik)
    ├── investment-assistant/              #   plugin.json + skills/ (analyse, data provider, liste de titres)
    └── medical-assistant/                 #   plugin.json + skills/ (dossiers médicaux)
```

> **Les skills sont portées par les plugins** (`plugins/<nom>/skills/<skill>/SKILL.md`),
> conformément à la spécification Agent Plugins v1.0.0 — c'est l'emplacement canonique.
> Les fichiers `SKILL.md` du dépôt sont une **source**. Sur Multica, une skill n'est
> utilisable qu'une fois **importée** dans le workspace (`multica skill import`) puis
> **assignée** à un agent (`multica agent skills add|set`) — un `SKILL.md` dans le dépôt
> n'est pas découvert automatiquement à l'exécution.
