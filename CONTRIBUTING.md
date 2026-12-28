# Contribuer à homelab-portfolio

Merci de votre intérêt pour ce dépôt. Il rassemble des **plugins d'agents** (spécification [Agent Plugins v1.0.0](https://agent-plugins.org)), une **bibliothèque de skills** et deux **workflows d'orchestration multi-agents (A2A)**. Ce guide décrit comment proposer une contribution cohérente avec ces standards.

Avant toute contribution, lisez également [`AGENTS.md`](AGENTS.md) (standards du dépôt et règle de routage) et le [`CODE_OF_CONDUCT.md`](CODE_OF_CONDUCT.md).

## Prérequis

- **Git** et un compte GitHub.
- Un éditeur avec support Markdown et YAML.
- Pour valider un manifeste de plugin : un validateur JSON Schema (schéma de référence : [`plugin.schema.json` v1.0.0](https://agent-plugins.org/schemas/1.0.0/plugin.schema.json)).
- Pour les diagrammes : les rendre **en code** (Mermaid, PlantUML, Structurizr DSL, CALM, Archimate) et valider leur syntaxe avant de committer.

## Flux de contribution

1. **Forkez** le dépôt et créez une branche depuis `main` :
   `git checkout -b <type>/<description-courte>` (ex. `docs/mise-a-jour-readme`, `feat/skill-x`).
2. Faites des **commits atomiques** avec des messages clairs, au format [Conventional Commits](https://www.conventionalcommits.org/) : `type(scope): résumé` (types courants : `feat`, `fix`, `docs`, `refactor`, `chore`).
3. **Vérifiez** votre changement (voir « Checklist » plus bas).
4. Ouvrez une **pull request** vers `main` avec un titre concis (< 70 caractères) et une description qui explique le *quoi*, le *pourquoi* et ce qui a été testé.
5. La PR est **relue** ; un contrôle de cohérence (et un contrôle sécurité si l'architecture est touchée) peut être demandé avant fusion.

> Ne poussez jamais directement sur `main`. Toute modification passe par une pull request.

## Types de contributions

### Skills

Les skills sont **portées par les plugins**, à l'emplacement canonique [`plugins/<nom>/skills/<skill>/SKILL.md`](plugins/). **Toute skill DOIT respecter la [norme Agent Skills](https://agentskills.io/specification)** — c'est obligatoire et vérifié automatiquement. Chaque skill :

- est un répertoire contenant un `SKILL.md` avec un **front-matter YAML** (`name` et `description` obligatoires) ;
- porte un `name` en minuscules alphanumériques avec tirets (1–64 car., sans tiret en tête/fin ni `--`), **identique au nom du répertoire** ;
- a une `description` non vide de **1024 caractères maximum** qui dit **ce que** fait la skill **et quand** l'utiliser, avec des mots-clés déclencheurs ;
- n'utilise que les champs de front-matter **autorisés** : `name`, `description`, `license`, `compatibility`, `metadata`, `allowed-tools`. Tout champ maison (`user-invocable`, `keywords`, …) va **sous `metadata:`** en valeurs de type chaîne ;
- garde son `SKILL.md` **sous 500 lignes** (détail déporté dans `references/`) ;
- décrit une **seule préoccupation** — préférez plusieurs petits skills à un gros ;
- utilise l'**impératif** dans sa description (« Résume le document », pas « Résumé du document »).

> **Avant toute livraison d'une skill (création ou modification), validez la conformité :**
>
> ```
> scripts/validate_skills.sh                 # toutes les skills
> scripts/validate_skills.sh plugins/<plugin>/skills/<skill>   # une seule
> ```
>
> Le validateur officiel `skills-ref` ([agentskills.io](https://agentskills.io/specification)) est aussi exécuté par le hook `pre-commit` (`git config core.hooksPath .githooks`) et par la CI GitHub Actions (`validate-skills`). La skill `skill-authoring` (plugin `general-purpose-assistant`) décrit la procédure complète.
>
> **Section `## Workflow`** — toute skill contient une checklist `- Step N: …`. `scripts/validate_skill_workflow.py` la contrôle : le hook `pre-commit` et la CI (`validate-skills`) bloquent une skill créée ou modifiée sans cette section ; sans `--strict`, le script liste seulement les skills à rattraper.

> **Fiches d'agents** (`<workflow>/agents/*.md`, `common/agents/*.md`) — le script `scripts/validate_agents.py` (front-matter : `name` = nom de fichier, `display_name`, `description`, `disallowedTools: Task`, `tier` ∈ `judgment|balanced|templated`, ni `model` ni `allowedTools` ; cf. ADR-0008 / ADR-0019) est exécuté par le même hook `pre-commit` avant tout commit touchant un agent, et par la CI GitHub Actions (`validate-agents`).
>
> **Déploiement couplé** — le corps de la fiche (après le front-matter) **est** le texte d'instructions de l'agent déployé. Toute modification de fiche se couple au **re-déploiement** de l'agent (nom, description, instructions) : la modification n'est pas livrée tant que l'agent déployé n'a pas été re-synchronisé. Commandes et contrôle de non-divergence : protocole `plateforme.md` du workflow concerné (§ Multica). Ne jamais corriger une instruction directement dans la plateforme — la correction repasse par la fiche.

> **Utilisation sur Multica** — déposer un `SKILL.md` dans le dépôt **ne suffit pas** : la plateforme ne le découvre pas automatiquement. Une skill devient utilisable seulement après avoir été **importée** dans le workspace, puis **assignée** à un agent :
>
> ```
> multica skill import <url-ou-archive>        # enregistre la skill dans le workspace
> multica skill list                            # vérifie l'enregistrement
> multica agent skills add <agent> <skill…>     # rend la skill utilisable par l'agent
> ```
>
> Après un changement de skill, réimportez/rafraîchissez (`multica skill refresh`) et vérifiez l'assignation ; les agents chargent leurs skills au démarrage de session.

### Plugins

- Chaque plugin est un sous-répertoire auto-contenu de [`plugins/`](plugins/) avec un `plugin.json` **conforme au schéma v1.0.0** (schéma fermé : seuls `$schema`, `name`, `version`, `description`, `author`, `homepage`, `repository`, `license`, `keywords`, `extensions` sont autorisés au niveau racine).
- Le **nom du répertoire du plugin doit correspondre** au champ `name` de son `plugin.json`.
- Les noms de plugins utilisent des minuscules alphanumériques avec tirets et points (pas de `--` ni `..` consécutifs).
- La configuration d'un serveur MCP va dans un `mcp.json` racine par plugin, **jamais** dans `plugin.json`.
- Les extensions spécifiques à un client utilisent un namespace *reverse-domain* (ex. `com.vendor.client/`).

### Workflows A2A

Le dépôt porte **deux workflows cloisonnés** (voir la règle de routage dans [`AGENTS.md`](AGENTS.md)) :

- **Architecture de solution** → [`core/common/conductor.md`](core/common/conductor.md) + [`core/common/stages/`](core/common/stages/) + [`core/common/protocols/`](core/common/protocols/).
- **Homelab** → [`homelab/common/conductor.md`](homelab/common/conductor.md) + [`homelab/common/stages/`](homelab/common/stages/) + [`homelab/common/protocols/`](homelab/common/protocols/).

Toute modification de workflow suit la skill [`workflow-modification`](plugins/general-purpose-assistant/skills/workflow-modification/SKILL.md) : décisions pertinentes présélectionnées par l'index (jamais toutes les ADR), carte du workflow (`scripts/workflow_map.py`), fiche de changement non versionnée, ADR si la modification est structurante.

Toute évolution d'un workflow doit :

- respecter les **invariants** communs (coordination sur l'issue, délégation A2A par mention valide, validation humaine granulaire, chargement de contexte optimisé, aucun secret dans les livrables) ;
- rester **ouvert aux méthodologies** (méthodologie du projet découverte, OpenSpec proposé si elle est inconnue ; BMAD, autre ou aucune au choix de l'humain) ;
- ne **jamais créer de passerelle** entre les deux workflows ;
- pour une fiche de stage, porter un **front-matter conforme** à [`core/common/protocols/stage-definition.md`](core/common/protocols/stage-definition.md).

### Fiches de stage

Le linter `scripts/stage_lint.py` contrôle les fiches `<workflow>/common/stages/<phase>/*.md` de **tous** les workflows (un contrôle isolé par workflow, sans agent). Il est exécuté par le hook `pre-commit` (`git config core.hooksPath .githooks`) quand un commit touche une fiche, un `stage-definition.md`, un `stage-lint.json`, le linter ou un fichier contrôlé par une règle facultative (`scopes-and-axes.md`, `sensors/gates.md`, manifestes de sensors, agents, `conductor.md`, protocoles, `rules/`, `scopes/`, scripts Python du workflow), et par la CI GitHub Actions (`validate-stages`).

```bash
python3 scripts/stage_lint.py [--workflow <w> ...] [--phase <phase>] [--format text|json] [--strict]
python3 -m unittest discover -s scripts/tests
```

- **Phases** : l'ordre est lu dans la ligne `phase: <a|b|c>` de `<workflow>/common/protocols/stage-definition.md`.
- **Phase d'observation** (facultatif) : `<workflow>/common/stage-lint.json` (`{"observer_phase": "<phase>"}`) active les règles `observer-*`. Sans ce fichier, elles ne s'appliquent pas.
- **Règles de scopes et de gates** (facultatif) : `stage-lint.json` porte `route_scopes` ({voie: [scope]}), `gate_ceilings` ({phase: gate}), `gate_exceptions` ({stage: gate}) et `tolerated` ([{rule, stage, reason}], écart connu non bloquant). Sans clé, la règle associée est inactive. `scope-prerequis`, `imports-miroir` et `tolerance` s'appliquent à tout workflow dont les fiches déclarent `scopes` ou `sensors`.
- **Règles facultatives** : `stage-lint.json` les active une à une dans `enabled_rules` ; sans cette clé, aucune ne s'applique (`homelab` et `matching-cv-ao` ne changent pas). `scope_matrix` donne le chemin, relatif au workflow, de la matrice stage × scope ; `conductor` celui du conducteur dont le tableau des phases est contrôlé ; `interventions_table` celui du tableau des interventions humaines par scope. Activées pour `core`, avec `gate_ceilings` et un `tolerated` motivé.
- **Modes** : advisory par défaut (code 0, écarts listés). Bloquant (code 1 en cas d'écart ou de `⛔`) : option `--strict`, hook `STAGE_LINT_STRICT=1`, ou clé `"strict": true` de `stage-lint.json` (limitée à son workflow, lue par le hook et la CI sans option). Le workflow `homelab` est en mode bloquant (`"strict": true`).

| Règle | Écart signalé |
| --- | --- |
| `frontmatter` | fiche illisible, champ obligatoire absent, slug ou phase différents du chemin, `gate_par_scope` mal formé (mapping `{scope: none\|conditional}`, scopes déclarés, `human_gate` autre que `none`), `review_class` hors de l'énumération de la ligne `review_class: <a\|b\|c>` du `stage-definition.md` du workflow (énumération introuvable alors qu'une fiche déclare le champ : `⛔ indisponible`) |
| `consumes-producteur` | `consumes` sans producteur, ou obligatoire produit plus tard (phase suivante, ou stage qui dépend du consommateur) |
| `consumes-requires` | `consumes` dont aucun producteur n'est dans `requires_stage` |
| `consumes-incomplet` | stage de `requires_stage` qui produit des artefacts dont aucun n'est dans `consumes` : ajouter un artefact ou retirer le stage |
| `consumes-en-trop` | `consumes` en double, ou artefact que seul le stage produit : supprimer |
| `artefact-orphelin` | artefact produit qu'aucun stage du workflow ne consomme : l'ajouter au `consumes` d'un stage dépendant ou le retirer de `produces` |
| `observer-gate` | phase d'observation : `human_gate` autre que `none` |
| `observer-question` | phase d'observation : interrogation de l'humain (`halt-and-ask`, « demander à l'humain », …) |
| `observer-learn` | phase d'observation : `## Learn` avec remontée (hors phrase niée) |
| `garde-fou-ordre` | titre `###` « garde-fou » ou « pré-requis » placé après un titre d'action (lancer, déployer, écrire, …) |
| `renvoi-invalide` | `requires_stage` inconnu, sensor sans manifeste, lien Markdown ou ancre introuvable |
| `scope-prerequis` | prérequis ou artefact obligatoire sans producteur actif sous un scope du stage ou de sa voie : étendre les `scopes` du producteur, ou retirer le scope |
| `voie-scope` | scope d'une voie (`route_scopes`) absent des `scopes` du stage : l'ajouter ou supprimer la voie |
| `voie-artefact` | voie sans artefact obligatoire produit par ses stages : ajouter `required_on` ou supprimer la voie |
| `gate-plafond` | `human_gate` au-dessus du plafond de la phase (`gate_ceilings`, `gate_exceptions`) : abaisser ou déclarer l'exception |
| `imports-miroir` | `Imports:` différent de `sensors:` : ajouter ou supprimer l'id |
| `tolerance` | entrée de `tolerated` mal formée ou sans écart : compléter ou supprimer |
| `matrice-scopes` *(facultative)* | matrice stage × scope (`scope_matrix`) en désaccord avec les `scopes` de la fiche et les `scopes_alleges` de la fiche (❌ sur un stage actif, ✅ ou ➖ sur un stage inactif, ✅ sur un scope allégé, ➖ hors `scopes_alleges`), ligne illisible, stage à scopes restreints sans ligne nommée : la fiche fait foi |
| `autorisation-validation` *(facultative)* | stage de `deployment_phase` (hors `autorisation_exempt`) qui n'exige aucun artefact produit dans `validation_phase` : ajouter l'autorisation à `consumes` (`required: true` ou `required_on`). Activée pour `homelab` |
| `gate-artefact` *(facultative)* | artefact de `artefacts_requis` (`<workflow>/sensors/gates.md`) sans stage producteur : l'ajouter au `produces` du stage ou le retirer de la frontière |
| `agent-inconnu` *(facultative)* | `lead_agent`, `reviewer` ou `support_agents` absent des `display_name` de `<workflow>/agents/` et `common/agents/` |
| `adr-dans-workflow` *(facultative)* | numéro ou lien d'ADR dans un `.md` ou `.json` du workflow, hors `README.md` et `scripts/` : le lien composant → ADR vit dans `decisions/` |
| `conducteur-stages` *(facultative)* | tableau des phases du conducteur (`conductor`) qui ne liste pas exactement les stages des fiches, ou qui range un stage sous une autre phase que son dossier : corriger le tableau (tableau introuvable : `⛔ indisponible`) |
| `readme-reference` *(facultative)* | fichier `.md`, `.json` ou `.py` du workflow ou de `common/agents/` (hors `README.md`, `tests`) qui renvoie à un `README.md` : lien ou chemin avec dossier (`rules/README.md`) vers un README existant, ou chemin qualifié par le nom du workflow. Un `README.md` nu (projet, client) lu comme donnée et un chemin à variable (`<projet>/README.md`) ne sont jamais signalés : renvoyer vers le protocole qui porte le contrat |
| `interventions-humaines` *(facultative)* | tableau `Scopes \| Interventions \| Toujours \| Selon le cas` (`interventions_table`) en désaccord avec les gates des fiches (`human_gate`, `gate_par_scope`, `scopes`, `execution`) : scope de `<workflow>/scopes/` absent, en double ou inconnu, nombre faux (« N », ou « N à M » avec des gates selon le cas), stage manquant ou en trop dans une colonne. Le texte des conditions n'est pas contrôlé ; un slug entre backticks y compte comme stage : la fiche fait foi |
| `schema-scopes` *(facultative)* | fichiers de `<workflow>/scopes/` et vue des axes (`view`) en désaccord avec le schéma `scope_schema` de `stage-lint.json` (énumérations ordonnées, mapping `verification` → `review_cap`, exceptions nommées avec motif, plancher des scopes gardés `guarded`, `priority`, `default`) : front-matter illisible, `name` différent du fichier, clé requise absente ou inconnue, valeur hors énumération, `review_cap` différent du mapping hors exception, exception périmée, inconnue ou sur un scope gardé, scope gardé sous son plancher ou avec un `review_cap`, `priority` incomplète ou en double ; dans la vue : ligne d'ordre `a` > `b` > ..., ligne « Défaut : » et tableau `Scope \| Depth \| Vérification \| review_cap` différents. Schéma mal formé ou `view` hors du workflow : `⛔ indisponible`. La prose des fichiers de scope et des garde-fous, et le marqueur *(défaut)* de la table des scopes, ne sont pas contrôlés |
| `compartiments` *(facultative)* | titres `##` du corps d'une fiche (hors blocs de code) différents de `body_sections` de `stage-lint.json` : titre hors gabarit (le rétrograder en `###` sous la section qui le porte, ou modifier le gabarit), section absente, ordre différent ou section en double. `body_sections` absent ou mal formé : `⛔ indisponible`. Activée pour `core` (`Objectif`, `Steps`, `Sensors`, `Learn`) ; `homelab` et `matching-cv-ao` gardent leurs sections propres |

Les listes de mots des règles textuelles (`QUESTION_RE`, `GUARD_RE`, `ACTION_RE`) sont en tête du script ; les modifier relève de SG-1 et SG-6.

### Contrôle final d'un workflow

Après une modification de workflow, `python3 scripts/workflow_check.py <workflow>` (`core`, `homelab`, `matching-cv-ao`) contrôle l'ensemble du workflow : `stage_lint`, `validate_agents`, `adr_index.py check`, liens relatifs (du workflow et de ses ADR ; l'index absent est d'abord reconstitué), ADR communes comprises, fichiers non référencés, cloisonnement, sécurité heuristique, règles de rédaction, ADR actives touchant les fichiers modifiés. Le contrôle de rédaction signale en ⚠️ chaque commande d'outil (liste fermée `COMMAND` : `git`, `python3`, `gh`, `curl`, `docker`, `terraform`, …) écrite en code (`...`, bloc de code, valeur `command:`) dans un `.md` de `core` hors `plateforme.md` et `README.md`, sauf les exemptions de `plateforme.md` : `python3` lançant un script de `core/scripts/`, `core/sensors/` ou de la skill `laya` (sans `..`), et `git add|apply|commit|branch|switch|checkout|status|diff|log|show` sans `--amend`, `--force`, `-f`, `-d`, `-D`, `--delete`, `--hard` ni `--no-verify`. Chaque commande d'une chaîne (`;`, `&`, `&&`, `|`, `||`, `$(`, `<(`) est contrôlée seule, y compris appelée par un chemin absolu (`/usr/bin/git`). Limites de l'heuristique : la prose n'est pas lue, les outils hors liste (`rm`, `perl`, …) ne sont pas vus, la valeur de `$CORE_HOME` n'est pas vérifiée ; la revue de sécurité reste le plancher. Une nouvelle exemption s'écrit d'abord dans `plateforme.md`, puis dans le script. Un ⛔ ou un contrôle `indisponible` bloque la livraison ; un ⚠️ est signalé. Le script ne remplace pas les deux revues indépendantes (cohérence, sécurité) prévues par la skill `workflow-modification` ([`references/controle-final.md`](plugins/general-purpose-assistant/skills/workflow-modification/references/controle-final.md)). Option `--base REF` : référence git des fichiers modifiés (défaut `origin/main`). Le rapport se termine par le verdict et un indice de conformité indicatif, sans effet sur le code retour. Aucune suite de tests n'est exécutée : les tests d'un script modifié sont mis à jour et lancés pendant la modification ; `--reference rapport.json` donne son évolution. Les skills et plugins sont hors de ce contrôle. Les liens des ADR se vérifient aussi seuls (`python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_links.py`, hook et CI).

### Impacts de sécurité (`core`)

Le script `core/scripts/security_impact.py` (stage `openspec-proposal`, Step 4, avant le gate de la proposition ; relancé au Step 1b de `design-and-decisions`) appelle le service Laya : il lit `$LAYA_SCRIPTS_DIR` (répertoire `scripts/` de la skill `laya`) ou `--laya-dir`. Les contrats de questions sont dans `core/scripts/securite/` (un fichier par pack, règle `tous_les_oui`). Journal et corpus Laya restent hors du dépôt (`$LAYA_DATA_DIR`). Tests : `python3 -m unittest discover -s core/scripts/tests` (faux scripts de la skill et faux serveur, aucun réseau). `core/scripts/scope_detection.py` (stage `scope-definition`, Step 1) suit le même modèle : contrat `core/scripts/scope/detection-scope.questions.json`, une question par scope hors défaut ; il lit `scope_schema` de `core/common/stage-lint.json` et les fichiers `core/scopes/*.md`. Un scope ajouté ou renommé demande sa question dans le contrat (le test de cohérence échoue sinon). Les overrides d'axes passent par sa sous-commande `ajuster` (relever seulement) ; une valeur ajoutée à `scope_schema.enums.depth` ou `verification` se place à son rang (plus faible d'abord), car le script en déduit l'ordre. `core/scripts/peer_review.py` constate la part « revue pair » de la checklist d'architecture ; il tient la liste des 15 éléments, recoupée par test avec la section 2 de `core/common/protocols/architecture-checklist.md` : un élément ajouté ou renommé demande la mise à jour de `ELEMENTS`. `core/scripts/checklist_score.py` reprend cette liste et lit les colonnes du gabarit d'état de la checklist par leur en-tête exact : un en-tête de colonne ou un titre de section renommé dans le gabarit demande la mise à jour de `CONFORMITY_COLUMN` (le calcul rend sinon `non_evalue`).

### Décisions structurantes

Toute décision d'architecture significative est tracée dans [`decisions/`](decisions/) sous forme d'un enregistrement court et numéroté (`NNNN-titre-court.md`), en cohérence avec les enregistrements existants (`0001`…`0012`). Ne modifiez pas rétroactivement un enregistrement accepté : ajoutez-en un nouveau qui le supersède si besoin.

**Index local** : `decisions/index/NNNN.json` (un fichier par ADR, ignoré par git, jamais dans une PR). À chaque rédaction ou amendement d'ADR, mettez-le à jour : `python3 plugins/architecture-assistant/skills/create-architecture-decision-record/scripts/adr_index.py add <N>` (nouvelle ADR, puis compléter `resume` et `mots_cles`) ou `valider <N>` (amendement), puis `check`. Le hook `pre-commit` bloque un commit touchant `decisions/` si l'index local est incomplet ou périmé ; il est sauté sur un clone sans index (reconstitution : `references/index-adr.md` de la skill `workflow-modification`).

### Documentation

- Rédigez en **français par défaut**, sauf termes techniques non traduits.
- Vérifiez que les **liens relatifs** ne sont pas cassés.
- Ne committez **aucun secret** (mot de passe, jeton, identifiant) — ni dans le code, ni dans la documentation, ni dans les exemples.

## Checklist avant d'ouvrir une PR

- [ ] La branche part de `main` à jour ; la PR cible `main`.
- [ ] Commits au format Conventional Commits.
- [ ] `plugin.json` valide contre le schéma v1.0.0 (si un plugin est touché).
- [ ] Nom de répertoire de plugin = champ `name`.
- [ ] Skills : `SKILL.md` présent avec front-matter `name` + `description` valide.
- [ ] Fiches d'agents modifiées ⇒ agents déployés re-synchronisés (ou état de déploiement déclaré).
- [ ] Diagrammes rendus en code et **syntaxe validée**.
- [ ] Aucun lien relatif cassé ; aucun secret introduit.
- [ ] Modification d'un workflow : `python3 scripts/workflow_check.py <workflow>` sans ⛔ ni `indisponible`, et revues de cohérence et de sécurité rendues.
- [ ] Décision structurante ajoutée dans `decisions/` si le changement en est une ; index local des ADR à jour (`adr_index.py check`).
- [ ] Description de PR : quoi / pourquoi / vérifications effectuées.

## Signaler un bug ou proposer une évolution

Ouvrez une **issue** décrivant le contexte, le comportement observé et le comportement attendu. Pour une faille de sécurité, ne l'exposez pas publiquement : contactez le mainteneur (**Sylvain Goubaud**, [LinkedIn](https://www.linkedin.com/in/sylvain-goubaud-47891b5b)) ou ouvrez une issue confidentielle.

## Licence

En contribuant, vous acceptez que vos contributions soient distribuées sous la licence **MIT** du dépôt (voir [`LICENCE`](LICENCE)).
