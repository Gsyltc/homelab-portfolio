# Changelog — general-purpose-assistant

Format basé sur [Keep a Changelog](https://keepachangelog.com/) ; versionnage
[SemVer](https://semver.org/).

## [Non publié]

### Changed
- **Skills `agent-secrets` et `ntfy-notifications`** (HOM-859, ADR-0172, 0.3.0) : lecture juste après les instructions de l'agent, segment `common` pour les agents partagés, arrêt seulement si un secret nécessaire manque ; les variables `NTFY_*` viennent du secret d'agent. **Rupture** : `send.py --fichier notification.json` remplace les arguments positionnels, pour que le texte d'un appelant ne soit jamais interprété par le shell.
- **Skill `guide-utilisation-workflow-generation` : sources HTML des trois guides versionnées** (HOM-830). Ajout des sources `homelab` (v2.4) et `matching-cv-ao` (v2.1) dans `assets/` ; le gabarit `core` `gabarit-guide-workflow.html` est renommé `guide-utilisation-workflow-core.html`. Chaque guide se met à jour directement dans sa source.
- **Skill `workflow-modification`** (HOM-743) : une tâche et une PR par ADR dès deux nouvelles ADR ; lots en parallèle si leurs fichiers sont disjoints, sinon en vagues successives ; les changements sans ADR rejoignent un lot.
- **Skill `laya` : verdicts `accepter`, `corriger`, `rejeter`** (HOM-709, ADR-0155). `laya_journal.py verdict` n'accepte plus `keep`, `modify`, `redo` ; ceux déjà consignés restent lus.

### Added
- **Skill `agent-secrets`** (HOM-833, ADR-0171, `general-purpose-assistant` 0.2.0) : chaque agent charge ses secrets `agents_secrets/<workflow>/agent-<nom>` pour une commande, avec son identité OIDC Authentik (`vault-run.sh`), et s'arrête si son identité Vault est absente. Montage `agent-jwt` et rôle `agents` par défaut (surchargeables), cinq variables obligatoires (l'une absente : halt-and-ask), application Authentik `vault` existante. Actions humaines Authentik et Vault en `references/`.
- **Skill `laya` : évaluateur `tous_les_oui`** (HOM-497). Règle multi-étiquettes du contrat : `decision.<cle>` liste tous les « oui » confiants (ordre du contrat, sans doublon), `decision.doutes` les questions en doute ; route `auto` sans doute, `review` sinon, liste vide et `auto` si aucun « oui » (`motif_aucun`). Garde de preuve, seuil sur `answer_confidence`, échec fermé, artefact et empreinte inchangés ; contrat refusé avec `sans_information`, `information_minimale`, `secondaires`, `marge`, `defaut`, `etapes` ou une `cle` réservée. `laya_journal.py report` compte à part (`multi_etiquettes`) les passages à valeur liste, sans seuil ni garde (plantage évité). Tests : évaluateur, contrat, artefact sur faux serveur, journal (139 → 171).
- **Skill `workflow-modification`** (HOM-475) : flux de modification d'un workflow (décisions ciblées par `adr_index.py`, carte `workflow_map.py`, fiche de changement, ADR si structurant, deux accords humains), mise à jour de l'index local des ADR, règles de rédaction des fichiers de workflow et protocole Multica en `references/`.
- **Skill `laya`** (HOM-378), déplacée depuis `architecture-assistant` : démarrage et arrêt de `laya-serve`, appel de `/v1/systemone` et **moteur de mesure générique** (`laya_measure.py` : extrait ciblé déplacé de `homelab`, garde de preuve, échec fermé, artefact ; `laya_rules.py` : évaluateurs `premier_oui`, `plus_fort_score` et `etapes` paramétrés par le bloc `regle` du contrat de l'appelant). `laya_journal.py` (passages, verdicts, rapport de scoring) et `laya_private.py` (données privées hors git), déplacés depuis `homelab`, sans décision codée en dur. Tests sur réponses simulées, sans réseau.
- **`README.md`** documentant le plugin : structure Agent Plugins v1.0.0, mapping
  des skills transverses par **fonction** (notifications, génération de guides,
  création de skills), statut MCP et règles de sécurité (HOM-278).
- **`mcp.json`** avec `mcpServers: {}` (aucun serveur MCP transverse requis —
  valide selon la spec v1.0.0 §7.2.1) (HOM-278).
- **`CHANGELOG.md`** (ce fichier) pour tracer les modifications du plugin
  (HOM-278).

### Changed
- **Skill `workflow-modification`** (HOM-601) : contrôle des liens d'ADR et indice de conformité, relation non typée en erreur, revues bornées, aucune suite de tests exécutée au contrôle.
- **`skill-authoring` : checklist de progression + critères de complétion** (HOM-518). Deux niveaux (`## Workflow` courte, `## Critères de complétion` observables), validation par outil plutôt que par relecture, boucle valider-corriger-revalider. Appliqué aux 44 skills rattrapées ; redondances checklist/prose retirées sans perte de consigne.
- **`skill-authoring` : règle lazy loading** (HOM-518). Une étape de Workflow qui lit de la documentation d'architecture lit d'abord le front-matter et ne charge que le pertinent ; étapes concernées d'`architecture-solution-gabarits`, `architecture-securite-gabarits` et `create-architecture-decision-record` alignées.
- **Skills : section `## Workflow` ajoutée** (HOM-518). Les 4 skills du plugin reçoivent une checklist `- Step N: …` (règle HOM-512, skill `skill-authoring`). Aucun changement de comportement ; `scripts/validate_skill_workflow.py --strict` passe.
- **Skill `skill-authoring`** (HOM-512) : toute skill doit contenir une section `## Workflow` (checklist `- Step N: …`, une étape par action, modèle des skills OpenSpec). Règle de rédaction, exemple et point de la checklist de livraison ajoutés ; la skill applique elle-même sa propre checklist. Contrôle automatique `scripts/validate_skill_workflow.py` (hook `pre-commit` et CI `validate-skills` bloquants sur les skills créées ou modifiées, liste informative des autres) ; rattrapage des skills existantes : HOM-518.
- **Skill `workflow-modification`** (HOM-516) : la fiche de changement contient une **carte de changement** : un seul graphe Mermaid en couleurs (rouge supprimé, vert nouveau, violet modifié, blanc inchangé) des seuls éléments touchés, avec phases, stages et gates ; conventions dans `references/carte-de-changement.md`.
- **`README.md`** (HOM-505) : l'Agent de notifications est défini dans `common/agents/`, non plus `core/`.
- Skill `ntfy-notifications` : envoi en **un seul appel** (`scripts/send.py`, API JSON, sortie `OK <code>` ou
  `ERREUR <cause>` sans secret) ; `SKILL.md` réduit, configuration des identifiants déplacée dans
  `references/configuration.md`. `allowed-tools` : `Bash(python3 *)` (HOM-351).
- Skill `ntfy-notifications` : `allowed-tools` passé en **espaces**
  (`Bash(curl) Bash(multica *)`) au lieu de virgules, conformément au format
  Agent Skills (AUQU-153).
- Skill `skill-authoring` : mise à jour de `README.md` et `CHANGELOG.md` rendue
  **obligatoire** à chaque ajout, modification ou retrait d'une skill (section
  « Traçabilité obligatoire » + checklist) (HOM-280).
- Alignement du plugin sur le standard du dépôt (modèle `homelab-assistant`) :
  `plugin.json` + `mcp.json` + `README.md` + `CHANGELOG.md` à la racine, skills
  conformes **Agent Skills** vérifiées par `scripts/validate_skills.sh`
  (3 skills, 0 échec) (HOM-278).

## [0.1.0]

### Added
- Manifeste `plugin.json` conforme Agent Plugins v1.0.0 (schéma fermé :
  `$schema` + `name` + métadonnées autorisées uniquement).
- Skills transverses sous `skills/`, chacune avec un `SKILL.md` conforme Agent
  Skills :
  - `ntfy-notifications` — skill de notifications **mutualisée** (porteur : Agent
    de notifications, partagé `core/`).
  - `guide-utilisation-workflow-generation` (+ `assets/`) — génération des guides
    d'utilisation des workflows au format PDF.
  - `skill-authoring` — création et validation d'Agent Skills conformes
    agentskills.io.

### Security
- Aucun secret committé : les accès ntfy sont référencés via variables
  d'environnement (`NTFY_URL`, `NTFY_CHANNEL`, `NTFY_USER`, `NTFY_PASSWORD`),
  jamais leurs valeurs.
