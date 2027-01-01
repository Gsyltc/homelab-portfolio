# general-purpose-assistant

Plugin conforme à **Agent Plugins v1.0.0** regroupant les skills **transverses**
de l'espace de travail — celles qui ne sont rattachées à aucun domaine métier
précis et sont **mutualisées** entre les agents : notifications push, génération
des guides d'utilisation des workflows, création/validation d'Agent Skills et
chargement des secrets propres à chaque agent depuis Vault.

## Structure (Agent Plugins v1.0.0)

```text
plugins/general-purpose-assistant/
├── plugin.json          # manifeste racine ($schema + name, schéma fermé)
├── mcp.json             # config MCP (mcpServers vide — voir « MCP » ci-dessous)
├── CHANGELOG.md
├── README.md
└── skills/
    ├── agent-secrets/                            # SKILL.md + scripts/ + references/ + tests/
    ├── guide-utilisation-workflow-generation/   # SKILL.md + assets/
    ├── laya/                                     # SKILL.md + scripts/ + references/
    ├── ntfy-notifications/                       # SKILL.md + scripts/ + references/ + tests/
    ├── skill-authoring/                          # SKILL.md
    └── workflow-modification/                    # SKILL.md + references/
```

Chaque dossier immédiat sous `skills/` contient un `SKILL.md` conforme à la
spécification [Agent Skills](https://agentskills.io/specification) (frontmatter
`name` + `description`, puis corps Markdown). Le champ `name` du frontmatter
correspond au nom du dossier. La conformité est vérifiée par le validateur
officiel `skills-ref` — `scripts/validate_skills.sh` à la racine du dépôt,
également exécuté par le hook `pre-commit` et la CI GitHub Actions.

## Skills exportés (mapping)

| Skill | Fonction (rôle utilisateur) | Contenu annexe |
|---|---|---|
| `agent-secrets` | Capacité technique, tous agents : charger les secrets `agents_secrets/<workflow>/agent-<nom>` comme variables d'environnement d'une commande, avec l'identité OIDC Authentik de l'agent ; lue juste après les instructions, segment `common` pour les agents partagés, sans identité les secrets déjà présents servent (ADR-0171, ADR-0172). Environnement : `VAULT_ADDR`, `AGENT_OIDC_TOKEN_URL`, `AGENT_OIDC_CLIENT_ID`, `AGENT_OIDC_USERNAME`, `AGENT_OIDC_APP_PASSWORD` | `scripts/`, `references/`, `tests/` |
| `ntfy-notifications` | Agent de notifications (partagé, `common/agents/`) — envoi de notifications push via ntfy pour tout évènement à partager avec l'humain, par `send.py --fichier`, sans texte sur la ligne de commande | `scripts/`, `references/`, `tests/` |
| `guide-utilisation-workflow-generation` | Rédaction documentaire — production et mise à jour des guides d'utilisation des workflows (`core`, `homelab`, `matching-cv-ao`) au format PDF (trame éditoriale, conventions de diagrammes, charte graphique, sources HTML, régénération WeasyPrint) | `assets/` (source HTML de chacun des trois guides) |
| `laya` | Capacité technique — démarrer `laya-serve` si injoignable (jamais deux fois), l'appeler avec un contrat fourni, mesurer (extrait ciblé, garde de preuve, règle `premier_oui`, `plus_fort_score`, `etapes` ou `tous_les_oui` du contrat, échec fermé), tenir le journal des passages et le scoring, garder les données privées hors git, l'arrêter ; aucune règle ni valeur de workflow | `scripts/`, `references/` |
| `workflow-modification` | Modification de workflow — consultation ciblée des ADR via l'index local (`plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py`), carte générée (`scripts/workflow_map.py`), fiche de changement non versionnée avec carte de changement en un graphe coloré des seuls éléments touchés (phases, stages, gates), ADR si la modification est structurante, deux accords humains ; une tâche et une PR par ADR quand il y en a plusieurs, en parallèle si leurs fichiers sont disjoints ; règles de rédaction des fichiers de workflow ; protocole Multica | `references/` |
| `skill-authoring` | Auteur de skills — création, modification et validation d'une Agent Skill conforme à agentskills.io (frontmatter autorisé, contraintes de nom/description, organisation `scripts/`/`references/`/`assets/`, validation via le validateur officiel `skills-ref` ; mise à jour obligatoire du README et du CHANGELOG à chaque ajout/modification/retrait de skill ; section `## Workflow` avec checklist obligatoire dans chaque skill) | — |

La skill de notifications `ntfy-notifications` est **mutualisée** : son porteur
est l'Agent de notifications, dont la définition est partagée (`common/agents/`). C'est
ce plugin qui l'héberge ; elle n'est **pas** dupliquée dans les autres plugins
(voir le README et le CHANGELOG de `homelab-assistant`).

## MCP

`mcp.json` déclare un objet `mcpServers` **vide** (`{}`), ce qui est valide
selon la spec v1.0.0 (§7.2.1) : aucune de ces skills transverses ne dépend d'un
serveur MCP. Si un serveur MCP transverse est confirmé ultérieurement, il devra
être ajouté à `mcp.json` au format v1.0.0 (`stdio` / `streamable-http` / `sse`),
en **externalisant tout secret** (aucun token ni credential dans `headers`/`env`,
la spec l'interdit — §7.2.1 / §9.2).

## Sécurité (dépôt public)

- Aucun secret en clair n'est committé. La skill `ntfy-notifications` référence
  les paramètres d'accès ntfy via des variables d'environnement documentées
  (`NTFY_URL`, `NTFY_CHANNEL`, `NTFY_USER`, `NTFY_PASSWORD`), jamais leurs
  valeurs ; le mot de passe n'est jamais affiché ni loggé en clair.
- `agent-secrets` ne garde dans l'environnement que les identifiants d'accès ;
  les valeurs lues dans Vault ne vivent que le temps de la commande lancée.
- Les skills de ce plugin décrivent des **mécaniques** (envoi de notifications,
  génération de guides, création de skills) et n'embarquent aucune donnée
  sensible.

## Conformité des skills

Chaque skill contient une section `## Workflow` (checklist `- Step N: …`), contrôlée par `scripts/validate_skill_workflow.py` (HOM-512, rattrapage HOM-518).
