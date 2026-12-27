# Verification gates & Sensors — fiabilisation déterministe

> Explication pour les humains. Ce README est **hors workflow** : aucun agent ne s'y réfère. Le contrat d'exécution (verdict `indisponible`, codes retour, hook d'écriture, advisory par décision) est dans [`sensors-execution`](../common/protocols/sensors-execution.md) ; les clauses SG-1..6, dans [`governance-security`](../common/protocols/governance-security.md).

Ce répertoire contient les **manifestes déclaratifs** des mécanismes de fiabilisation déterministe décrits dans [`core/common/protocols/governance-security.md`](../common/protocols/governance-security.md) et référencés par [`core/common/conductor.md`](../common/conductor.md).

Deux mécanismes complémentaires, **tous deux advisory** :

- **Verification gates** — contrôle automatique de **traçabilité** aux **frontières de phases**, en amont du gate humain ([`gates.md`](gates.md)).
- **Sensors** — checks **déterministes** déclenchés soit **à l'écriture d'un artefact** (`fire_on: write`), soit **au gate de phase** (`fire_on: gate`) ([`sensors/`](sensors/)).

## Nature : manifeste déclaratif + exécutable Python

Chaque manifeste fixe le **contrat** (périmètre de déclenchement, règles, sortie). Un **dispatcher Python** l'exécute de façon déterministe ([ADR-0046](../../decisions/0046-sensors-executables-python-et-hooks-agnostiques.md)).

Les commandes se lancent depuis le checkout `core` (`$CORE_HOME`), `--root <projet>` pointant le dépôt à vérifier : convention dans [`stage-protocol`](../common/protocols/stage-protocol.md) (temps 4).

| Commande | Rôle |
| --- | --- |
| `python3 "$CORE_HOME/core/scripts/sensor.py" list` | Sensors, script associé et état (`⛔` si script absent ou invalide) |
| `python3 "$CORE_HOME/core/scripts/sensor.py" --root <projet> fire <id> [--path <fichier>...]` | Exécute un sensor. Sans `--path` : balayage de gate sur le périmètre `matches` |
| `python3 "$CORE_HOME/core/scripts/sensor.py" --root <projet> gate <frontière> [--attest a,b]` | Rapport de vérification d'une frontière de [`gates.md`](gates.md) |
| `python3 "$CORE_HOME/core/scripts/sensor.py" report-check --stage <fiche> [--report-file F]` | Contrôle de gate du compte rendu : section `## Sensors` absente alors que la fiche de stage déclare `sensors:` non vide ⇒ `⚠️` écart (advisory) |
| `python3 "$CORE_HOME/core/scripts/sensors/<id avec _>.py" --root <projet> [--path <fichier>...]` | Exécute un sensor seul (ex. `required_sections_adr.py`) : un script par sensor |
| `python3 "$CORE_HOME/core/sensors/hooks/post_write.py"` | Hook d'écriture : lit le JSON du harnais sur stdin, lance les sensors `fire_on: write` |

Python 3.9+, bibliothèque standard uniquement. Tests : `python3 -m unittest discover -s core/scripts/tests`.

Codes retour et clauses de sécurité appliquées par le dispatcher : [`sensors-execution`](../common/protocols/sensors-execution.md).

### Portée des contrôles

Les contrôles sont des **faits de forme**, pas des jugements :

- `diagram-validity` vérifie la structure (type de diagramme, délimiteurs, parenthésage), sans rendu.
- `claim-sources` repose sur des motifs : `ALI-/HOM-/ORIG-<n>`, liens Markdown, ADR cités.
- `traceability` et `contexte-solution` lisent le registre `documentation/03-besoins_affaires_exigences.md` (identifiants `BA-nnn`, `EX-nnn`), la preuve de chargement et la couverture du répertoire de relecture `.a-valider/<issue>/`. Ils échouent fermés (`⛔`) si le registre, la preuve ou la couverture est absent.

### Exemples d'enregistrement du hook

Comportement du hook : [`sensors-execution`](../common/protocols/sensors-execution.md) (§ Hook d'écriture). Exemples propres à chaque harnais :

Claude Code (`.claude/settings.json`) :

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Write|Edit",
        "hooks": [
          { "type": "command", "command": "python3 \"$CLAUDE_PROJECT_DIR/core/sensors/hooks/post_write.py\" --format claude" }
        ]
      }
    ]
  }
}
```

Kiro CLI (agent, `hooks.postToolUse`) — chemin **ancré** sur le checkout `core` (`$CORE_HOME`), afin que le hook se déclenche même quand le répertoire courant est le dépôt du projet vérifié (sinon « script introuvable », origine ORIG-425/ORIG-426) :

```json
{ "matcher": "fs_write", "command": "python3 \"${CORE_HOME:-.}/core/sensors/hooks/post_write.py\"" }
```

> Le repli `${CORE_HOME:-.}` conserve le comportement historique (chemin relatif au cwd) quand `$CORE_HOME` n'est pas défini et que l'agent tourne déjà depuis le checkout `core`.

## Sensors définis

Quatorze sensors, alignés sur le contrat amont « Sensors » (schéma de manifeste `id` / `kind` / `command` / `default_severity` / `description` + `category` / `fire_on` / `matches`). Les `id` sont importés **par id nu** dans le champ `sensors:` des fiches de stage (pull-authoring).

| Sensor | Manifeste | `category` | `fire_on` | `default_severity` | Objet |
| --- | --- | --- | --- | --- | --- |
| `required-sections-adr` | [`sensors/required-sections-adr.md`](sensors/required-sections-adr.md) | document-shape | gate (+ écriture via `write_matches`) | advisory | Rubriques obligatoires et forme des ADR : front matter, statut unique, puces codées, remplacement cohérent, `Critères de décision` (HOM-285) |
| `required-sections-architecture` | [`sensors/required-sections-architecture.md`](sensors/required-sections-architecture.md) | document-shape | gate | advisory | Fichiers/sections **mandatory** de la DAS (`001`, `01`, `02`, `06`, `08`, `10`, `11`) et de l'architecture détaillée (`architecture-securite/` : surfaces, STRIDE, OWASP) présents et non vides (durci ALI-218, [ADR-0025](../../decisions/0025-durcissement-required-sections-das.md)) |
| `data-lifecycle` | [`sensors/data-lifecycle.md`](sensors/data-lifecycle.md) | document-shape | gate | advisory | Document **Cycle de vie des données** (`10-cycle_vie_donnees.md`) présent et renseigné (cycle de vie, gouvernance, classification) **selon les données du projet**. **Advisory** : assiste la revue **Architecte de solution → Architecte de données** et alerte le coordinateur, **sans jamais bloquer** (origine ALI-231) |
| `upstream-coverage` | [`sensors/upstream-coverage.md`](sensors/upstream-coverage.md) | document-shape | gate | advisory | Référence explicite à la demande amont (issue / ADR parent) |
| `diagram-validity` | [`sensors/diagram-validity.md`](sensors/diagram-validity.md) | document-shape | write | advisory | Syntaxe des diagrammes en code (Mermaid / PlantUML / Structurizr) |
| `sujets-a-jour` | [`sensors/sujets-a-jour.md`](sensors/sujets-a-jour.md) | document-shape | write | advisory | Le champ `sujets` du front-matter d'un document d'architecture reflète ses titres `##`/`###` (présence, titres obsolètes, ordre) — sommaire de ciblage pour le lazy loading |
| `detailed-arch-refs` | [`sensors/detailed-arch-refs.md`](sensors/detailed-arch-refs.md) | document-shape | write | advisory | Renvois vers l'architecture détaillée au format d'ancre Structurizr (`documentation/<SS>#<ancre>`, pas de chemin de fichier) et absence de suffixe de nom de système dans les titres du détail (origine ORIG-261) |
| `claim-sources` | [`sensors/claim-sources.md`](sensors/claim-sources.md) | provenance | gate | advisory | Chaque affirmation retenue porte une source résoluble ; hypothèses = confirmation humaine explicite |
| `style-concision` | [`sensors/style-concision.md`](sensors/style-concision.md) | document-shape | write | advisory | Style concis des documents livrables : paragraphes et phrases courts, puces limitées en profondeur, tableaux hors gabarit sobres (`RULE-WS-007`) |
| `traceability` | [`sensors/traceability.md`](sensors/traceability.md) | traceability | gate | advisory | Registre des besoins et exigences (BA-nnn, EX-nnn) et matrice de traçabilité : identifiants uniques, MoSCoW, domaine, besoin ↔ exigence, lignes complètes, renvois qui se résolvent, comptes couverts / total |
| `checklist-progress` | [`sensors/checklist-progress.md`](sensors/checklist-progress.md) | progress | gate | advisory | **Restitue** l'avancement de la checklist d'architecture (`00-checklist-architecture.md`) — % global de la **solution**, du **cadrage**, des **besoins (MoSCoW)** et des **livrables** — lu par l'Architecte de solution intégrateur **avant le gate granulaire unique de la Construction** (`consolidation-handoff`). Il **compare** ces % au calcul de `checklist_score.py` (barème 80/10/10 et gate = source unique du protocole) et signale ⚠️ tout écart ; il n'écrit rien, aucun auto-accept (origine HOM-273) |
| `ea-sujets-relus` | [`sensors/ea-sujets-relus.md`](sensors/ea-sujets-relus.md) | provenance | gate | advisory | Architecture d'entreprise du client relue (empreintes de `.a-valider/<issue>/contexte-charge.yaml` égales au contenu actuel), structure cohérente (objectifs, enfermement et sortie, écarts, obsolescence, dérogations, revue), diagrammes HTML autoportants |
| `contexte-solution` | [`sensors/contexte-solution.md`](sensors/contexte-solution.md) | provenance | gate | advisory | Couverture de la solution : contexte du registre chargé et à jour (entrées touchées et voisines), identifiants existants et chargés, issue de chaque entrée chargée, verdict de chaque `EA-P` et `EA-C` imposable |
| `openspec-valide` | [`sensors/openspec-valide.md`](sensors/openspec-valide.md) | document-shape | gate | advisory | Change OpenSpec actif complet et cohérent : `proposal`, `design`, `tasks`, deltas ; `SHALL` ou `MUST`, `#### Scenario:`, renvoi `BA-…` ; requirements `ADDED` / `MODIFIED` / `REMOVED` / `RENAMED` cohérents avec les specs vivantes. Remplace l'attestation manuelle de l'OpenSpec Expert (origine HOM-509) |

> `linter` et `type-check` (sensors AI-DLC de qualité de code) restent **N/A** tant que le dépôt ne produit ni code ni IaC ; ils seront ajoutés le jour où un livrable exécutable apparaît (repli « stratégie de tests » de l'axe de vérification.

## Format d'un manifeste de sensor (contrat amont)

Le front-matter est un **descripteur de capacité pur** (ce qu'est le check et comment il s'invoque) ; il ne cite jamais de stage. La liaison stage ↔ sensor vit côté stage (`sensors:`), c'est le **pull-authoring**.

```yaml
id: <identifiant>            # kebab-case, = stem du fichier (obligatoire)
kind: deterministic          # seule valeur acceptée aujourd'hui (obligatoire)
command: <commande d'invocation>  # (obligatoire) — python3 core/scripts/sensor.py fire <id>
default_severity: advisory   # advisory | blocking (obligatoire) — blocking = ADR + contrôle sécurité
description: <une ligne>     # description humaine (obligatoire)
category: <label libre>      # (optionnel) — document-shape | provenance | traceability
fire_on: gate                # (optionnel) write | gate — défaut : write
write_matches: <glob>        # (optionnel, sensor gate) déclenché aussi à l'écriture, par le hook, sur ce glob
matches: <glob>              # (optionnel) filtre de chemin ; au gate, glob absent ⇒ tout livrable
origine: ALI-<n>             # (maison, SG-1) provenance traçable — obligatoire côté gouvernance
```

Le corps (après le front-matter) porte le **contrat de vérification** (`checks`), la forme de la **sortie** advisory et les **garde-fous** — lisible et déterministe ; son exécution est assurée par `core/scripts/sensor.py`.
