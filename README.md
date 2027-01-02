# homelab-portfolio

Sylvain Goubaud | Director of Expertise in Architecture | Montréal, QC | [LinkedIn](https://www.linkedin.com/in/sylvain-goubaud-47891b5b)

Monorepo de **plugins d'agents** ([Agent Plugins](https://agent-plugins.org), spécification v1.0.0) et de **workflows d'orchestration multi-agents (A2A)** pour la conception d'architecture de solution et l'exploitation d'un homelab de niveau production.

---

## À propos

Ce dépôt documente et outille une infrastructure réelle, prête pour la production — ce n'est pas un tutoriel. Il rassemble :

- des **plugins d'agents** portables (manifestes conformes au schéma v1.0.0) ;
- une **bibliothèque de skills** portées par les plugins, sous [`plugins/<nom>/skills/`](plugins/), conformes à la norme [Agent Skills](https://agentskills.io/specification) ;
- trois **workflows A2A cloisonnés** qui pilotent la façon dont les agents collaborent, tracent leurs décisions et sollicitent une validation humaine.

## Les trois workflows

Le dépôt porte **trois workflows d'orchestration totalement indépendants**. Une demande relève de **l'un d'entre eux**, jamais de plusieurs ; il n'existe aucune passerelle entre eux (règle de routage complète dans [`AGENTS.md`](AGENTS.md)).

| Workflow | Périmètre | Coordinateur | Source |
| --- | --- | --- | --- |
| **Architecture de solution** | Documentation d'architecture, décisions structurantes, diagrammes (C4 / Archimate / PlantUML / CALM), choix technologiques, intégration, cybersécurité, AWS, cycle spec-driven (OpenSpec) | Architecture Solution & Intégration | [`core/common/conductor.md`](core/common/conductor.md) |
| **Homelab** | Stacks Docker Swarm / Proxmox, `docker-compose`, Terraform, flux n8n, Home Assistant, secrets Vault, routes Traefik | Tech Lead | [`homelab/common/conductor.md`](homelab/common/conductor.md) |
| **Matching AO ↔ CV** | Analyse de PDF d'appels d'offres, extraction de profils, croisement profils ↔ exigences, scoring, remplissage de grille d'évaluation | Coordinateur Matching | [`matching-cv-ao/common/conductor.md`](matching-cv-ao/common/conductor.md) |

Le workflow d'architecture est structuré selon le modèle **conductor / stages / protocols** :

- [`core/common/conductor.md`](core/common/conductor.md) — instructions du coordinateur (le *comment*).
- [`core/common/stages/`](core/common/stages/) — 20 fiches de stage sur les 5 phases (`Initialization → Ideation → Inception → Construction → Operation`), le *quoi*.
- [`core/common/protocols/`](core/common/protocols/) — mécanismes transverses (définition de stage, protocole d'exécution, gouvernance & sécurité, revue, scopes & axes).
- [`core/rules/`](core/rules/) — mémoire de règles multi-couches (boucle d'apprentissage).
- [`core/sensors/`](core/sensors/) — manifestes des verification gates & sensors.
- [`core/agents/`](core/agents/) — définitions versionnées des agents du workflow (coordinateur, architectes, cybersécurité, reviewers de cohérence et de sécurité, OpenSpec, vente).

Le workflow **Homelab** suit le **même modèle déclaratif** (aligné sur les contrats AI-DLC *Harness Engineer Guide*, décisions [ADR-0018](decisions/0018-adaptation-modele-conductor-stages-protocols-homelab.md)…[ADR-0023](decisions/0023-alignement-sensors-homelab-sur-ai-dlc.md)) sous [`homelab/`](homelab/) :

- [`homelab/common/conductor.md`](homelab/common/conductor.md) — instructions du coordinateur (Tech Lead Homelab), la *source unique*.
- [`homelab/common/stages/`](homelab/common/stages/) — 35 fiches de stage sur les 6 phases (`Initialisation → Idéation → Cadrage → Production → Validation → Déploiement`), corps en 3 compartiments (`## Steps` / `## Sensors` / `## Learn`) et front-matter normalisé (`mode`, `review_class`, `human_gate`, `sensors:`, `scopes:`, `produces`/`consumes`/`requires_stage`).
- [`homelab/common/protocols/`](homelab/common/protocols/) — mécanismes transverses (définition de stage, exécution, gouvernance & sécurité, reviewer, scopes & axes).
- [`homelab/rules/`](homelab/rules/) — mémoire de règles multi-couches (`global > stack > phase > scope`) + boucle d'apprentissage, garde-fous absolus **non surchargeables**.
- [`homelab/scopes/`](homelab/scopes/) — un fichier par scope (9 scopes : `name`, `depth`, `verification`, `keywords`).
- [`homelab/sensors/`](homelab/sensors/) — manifestes des sensors (`id`/`kind`/`command`/`default_severity`/`fire_on`/`matches`).
- [`common/agents/`](common/agents/) — définitions des agents communs à plusieurs workflows, agnostiques (Agent de notifications, Experte d'archivage).
- [`homelab/agents/`](homelab/agents/) — définitions des agents DevOps Homelab (front-matter `disallowedTools: Task`, `tier`, skills).

Le workflow **Matching AO ↔ CV** suit le même modèle déclaratif sous [`matching-cv-ao/`](matching-cv-ao/) :

- [`matching-cv-ao/common/conductor.md`](matching-cv-ao/common/conductor.md) — instructions du coordinateur (Coordinateur Matching), la *source unique*.
- [`matching-cv-ao/common/stages/`](matching-cv-ao/common/stages/) et [`matching-cv-ao/common/protocols/`](matching-cv-ao/common/protocols/) — fiches de stage et mécanismes transverses.
- [`matching-cv-ao/agents/`](matching-cv-ao/agents/) — 4 agents : Coordinateur Matching, Analyste RFP, Gestionnaire CV, Matcher de profils.

## Structure du dépôt

```
homelab-portfolio/
├── AGENTS.md                 # Standards du dépôt + règle de routage entre les trois workflows
├── README.md
├── CONTRIBUTING.md           # Comment contribuer
├── CODE_OF_CONDUCT.md        # Code de conduite de la communauté
├── LICENCE                   # MIT
├── common/                   # Ressources communes aux workflows
│   └── agents/               #   Agents partagés, agnostiques (notifications, archivage)
├── core/                     # Workflow d'architecture + ressources partagées
│   ├── common/               #   conductor.md + stages/ + protocols/ (20 fiches de stage)
│   ├── rules/                #   Règles persistantes multi-couches
│   ├── scopes/               #   Un fichier par scope (identité en données : depth, keywords…)
│   ├── sensors/              #   Verification gates & sensors (advisory)
│   ├── agents/               #   Définitions des agents du workflow (12 fichiers .md)
├── homelab/                  # Workflow Homelab (A2A) — forme déclarative AI-DLC (un fichier par élément, front-matter)
│   ├── common/               #   conductor.md + stages/<phase>/ + protocols/ (source unique — 35 fiches de stage sur 6 phases)
│   ├── rules/                #   Mémoire de règles multi-couches (global > stack > phase > scope) + learning loop
│   ├── scopes/               #   Un fichier par scope (9 scopes : name, depth, verification, keywords)
│   ├── sensors/              #   Manifestes des sensors (id/kind/command/default_severity/fire_on/matches)
│   └── agents/               #   Définitions d'agents DevOps Homelab (front-matter disallowedTools: Task, tier)
├── matching-cv-ao/           # Workflow Matching AO ↔ CV (A2A) — analyse d'AO, profils, scoring
│   ├── common/               #   conductor.md + stages/ + protocols/ (source unique — Coordinateur Matching)
│   └── agents/               #   4 agents : Coordinateur Matching, Analyste RFP, Gestionnaire CV, Matcher
├── decisions/                # Registre des décisions structurantes (0001…0028)
├── docs/                     # Guides d'utilisation (architecture, matching) + PDF + stub de redirection core-workflow
└── plugins/                  # Packages de plugins d'agents (spec v1.0.0) — portent les skills
    ├── architecture-assistant/    #   OpenSpec, décision, gabarits, cybersécurité, AWS, Windows, supports de vente, présentations client
    ├── general-purpose-assistant/ #   workflow de stack, notifications, skill-authoring
    ├── homelab-assistant/         #   docker-composer, traefik
    ├── investment-assistant/      #   analyse, data provider, liste de titres
    └── medical-assistant/         #   dossiers médicaux
```

## Skills

Les skills sont **portées par les plugins**, à l'emplacement canonique [`plugins/<nom>/skills/<skill>/SKILL.md`](plugins/). **Toute skill respecte la norme [Agent Skills](https://agentskills.io/specification)** — une skill est un répertoire contenant un `SKILL.md` dont le front-matter YAML :

- a un `name` (obligatoire, 1–64 car., minuscules/chiffres/tirets) **identique au nom du répertoire** ;
- a une `description` (obligatoire, ≤ 1024 car.) qui dit **ce que** fait la skill **et quand** l'utiliser ;
- n'utilise que les champs autorisés — `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools` — tout champ maison allant **sous `metadata:`**.

La conformité est **vérifiée automatiquement** par le validateur officiel `skills-ref` :

```bash
scripts/validate_skills.sh                                   # toutes les skills
scripts/validate_skills.sh plugins/<plugin>/skills/<skill>   # une seule
```

Il est aussi exécuté par un hook `pre-commit` versionné (à activer : `git config core.hooksPath .githooks`) et par la CI GitHub Actions ([`.github/workflows/validate-skills.yml`](.github/workflows/validate-skills.yml)). La skill [`skill-authoring`](plugins/general-purpose-assistant/skills/skill-authoring/SKILL.md) décrit la procédure de création/modification d'une skill conforme. Détails dans [`AGENTS.md`](AGENTS.md) et [`CONTRIBUTING.md`](CONTRIBUTING.md).

> **Important** — sur Multica, un `SKILL.md` présent dans le dépôt n'est **pas** utilisé automatiquement. Une skill devient utilisable après avoir été **importée** dans le workspace (`multica skill import`) puis **assignée** à un agent (`multica agent skills add|set`). Voir [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Plugins

Chaque sous-répertoire de [`plugins/`](plugins/) est un plugin auto-contenu, avec un manifeste `plugin.json` conforme au [schéma Agent Plugins v1.0.0](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json) et ses skills sous `skills/`.

| Plugin | Rôle |
| --- | --- |
| `architecture-assistant` | Architecture de solution : OpenSpec, décision, gabarits DAS, cybersécurité, AWS, Windows, supports de vente, présentations client |
| `general-purpose-assistant` | Skills transverses (workflow de stack, notifications, création de skills conformes `skill-authoring`) |
| `homelab-assistant` | Homelab : `docker-compose`, Traefik |
| `investment-assistant` | Domaine investissement |
| `medical-assistant` | Domaine médical |

## Décisions structurantes

Les décisions d'architecture sont tracées dans [`decisions/`](decisions/) (format court, numéroté). Toute décision structurante fait l'objet d'un enregistrement, conformément aux invariants des workflows.

## Contribuer

Lire [`CONTRIBUTING.md`](CONTRIBUTING.md) avant d'ouvrir une *pull request*, et respecter le [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

## Licence

Distribué sous licence **AGPL-3.0** — voir [`LICENCE`](LICENCE).
