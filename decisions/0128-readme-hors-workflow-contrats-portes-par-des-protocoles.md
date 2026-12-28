---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: ""
superseded_by: ""
---

# Les README sont hors workflow : contrats portés par des protocoles

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : 27 fichiers de `core` lus par les agents renvoient à un README du workflow : 20 fiches de stage (`## Learn`), le conducteur, deux protocoles, une fiche d'agent, trois docstrings de scripts. Deux README portent des contrats normatifs : `core/rules/README.md` (boucle d'apprentissage, structure de la mémoire de règles) et `core/sensors/README.md` (motifs `indisponible`, hook d'écriture).
- **Technique** : une partie de ces contrats est déjà dans le protocole de gouvernance (invariants, SEC-1..5, SG-1..6), donc en double dans les README.
- **Technique** : les exemples d'enregistrement du hook dépendent du harnais, alors que `core` est agnostique du harnais.
- **Métier** : un README est une explication pour les humains. Un agent ne doit pas dépendre d'un fichier d'explication.
- **Tension** : source normative unique, lue par les agents ⇄ README lisibles par les humains sans perte.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun fichier lu par un agent ne renvoie à un README du workflow | must |
| CRI-002 | Source normative unique, hors README | must |
| CRI-003 | README conservés et lisibles pour les humains | should |
| CRI-004 | Fichiers courts, chargés à la demande | should |
| CRI-005 | Comportement des agents inchangé (contrats déplacés, non réécrits) | should |

## Décision

Les README du workflow sont hors workflow. Ils expliquent, aux humains et à qui modifie le workflow. Aucun fichier lu par un agent ne s'appuie sur eux comme source ou référence. Un README peut renvoyer vers un protocole, jamais l'inverse.

1. **Contrats déplacés** vers deux protocoles de `core/common/protocols/` :
   - `learning-loop.md` : couches et précédence de la mémoire de règles, cycle de vie d'une règle, format `RULE-<COUCHE>-NNN`, contrat du `## Learn` des fiches.
   - `sensors-execution.md` : motifs de `⛔ indisponible`, codes retour du dispatcher, convention du hook d'écriture, garde-fou « advisory par décision », résultats sur l'issue.
2. **Source unique des clauses de sécurité** : les invariants, SEC-1..5 et SG-1..6 restent dans le protocole de gouvernance. Les protocoles nouveaux y renvoient, sans recopie. Les détails propres au README qui n'y figurent pas passent dans `sensors-execution.md`.
3. **Renvois redirigés** : le `## Learn` des 20 fiches, le conducteur, la définition d'un stage, le protocole d'un stage, la fiche de l'Architecte de données et les docstrings des scripts pointent vers les protocoles.
4. **README conservés** : `core/rules/README.md` et `core/sensors/README.md` gardent l'explication humaine (alignement sur le contrat amont, plan du répertoire, table des sensors, format de manifeste, exemples d'enregistrement du hook par harnais) et renvoient vers les protocoles.
5. **README du projet ou du client** : lus comme données (éligibilité CDAE-IA, branche cible de livraison, emplacement de l'architecture d'entreprise), ils sont des fichiers du projet, non du workflow, et restent. Le conducteur le dit en une phrase, et la phrase « le `README.md` du projet n'est pas une source » de l'activation d'OpenSpec est bornée à cette règle.

Justification : un seul emplacement normatif par sujet, lisible par l'agent sans fichier d'explication. Les contrats sont déplacés, pas réécrits.

Invariants inchangés : validation humaine granulaire, contrôle de sécurité systématique, SEC-1..5, SG-1..6, caractère advisory des sensors.

## Conséquences

### Positives

- **POS-001** : plus aucun agent ne dépend d'un fichier d'explication ; chaque contrat a une source unique.
- **POS-002** : les clauses de sécurité n'existent plus qu'à un seul endroit.
- **POS-003** : le contrat du hook reste agnostique du harnais ; les exemples par harnais restent dans le README.
- **POS-004** : la règle est vérifiable par un contrôle automatique, et reprise ensuite par les deux autres workflows.

### Négatives

- **NEG-001** : un contrat déplacé peut perdre du contenu en réduisant le README.
  - Mitigation : tableau de correspondance « section du README → section du protocole », relu avant la suppression des sections du README.
- **NEG-002** : 20 liens relatifs changent d'un coup.
  - Mitigation : un seul motif de chemin (`../../protocols/learning-loop.md`, même profondeur), vérifié par la résolution des liens de `core/`.
- **NEG-003** : la fiche d'agent `data-architect-agent.md` change, via un commentaire YAML.
  - Mitigation : aucune valeur de front-matter modifiée, comportement inchangé.
- **NEG-004** : rien n'empêche encore un renvoi futur vers un README.
  - Mitigation : une règle de lint dédiée est prévue dans une demande séparée.

## Alternatives étudiées

### ALT-001 - Statu quo

Les agents continuent de lire `core/rules/README.md` et `core/sensors/README.md`.

**Raison du rejet** : contredit la règle « README hors workflow ».

### ALT-002 - Contrats ajoutés à des protocoles existants

Sections ajoutées à `stage-protocol.md` et à `governance-security.md`.

**Raison du rejet** : alourdit des fichiers lus à chaque stage ; perd le chargement à la demande.

### ALT-003 - README intacts, protocoles ajoutés

Les contrats sont recopiés dans des protocoles, les README restent complets.

**Raison du rejet** : duplication, deux sources normatives qui dérivent.

### ALT-004 - Suppression des README

Les README sont retirés, leur contenu va dans les protocoles.

**Raison du rejet** : perte de l'explication humaine (alignement amont, exemples par harnais, table des sensors).

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +3 | +3 |
| CRI-002 | 3 | 0 | +3 | 0 | +3 | +3 |
| CRI-003 | 2 | 0 | 0 | 0 | −2 | 0 |
| CRI-004 | 2 | 0 | −2 | 0 | 0 | 0 |
| CRI-005 | 1 | 0 | 0 | 0 | 0 | 0 |
| **Total** | | **0** | **+4** | **+3** | **+4** | **+6** |

## Notes d'implémentation

- **IMP-001** : créer `core/common/protocols/learning-loop.md` à partir de `core/rules/README.md` (couches, précédence, chargement, cycle de vie, format et rubriques d'une règle, contrat du `## Learn`) ; renvoyer vers le protocole de gouvernance pour les invariants et SEC-1..5.
- **IMP-002** : créer `core/common/protocols/sensors-execution.md` à partir de `core/sensors/README.md` (motifs `indisponible`, surcharge `SENSORS_SOURCE_COMMIT`, codes retour, hook d'écriture agnostique, advisory par décision, résultats sur l'issue).
- **IMP-003** : dans les 20 fiches de stage, remplacer le lien `core/rules/README.md` du `## Learn` par `learning-loop.md`. Mettre à jour le conducteur (ligne « Détail », liste des protocoles, phrase de distinction des README du projet ou du client, activation d'OpenSpec), `project-bootstrap.md` (même phrase d'activation), `stage-definition.md`, `stage-protocol.md`, le commentaire de `data-architect-agent.md` et les docstrings de `sensor.py`, `sensorlib/__init__.py`, `post_write.py`.
- **IMP-004** : réduire `core/rules/README.md` et `core/sensors/README.md` à l'explication humaine avec renvoi en tête vers le protocole ; rediriger les liens de `core/agents/README.md` vers `sensors-execution.md`.
- **IMP-005** : à l'acceptation, ajouter un amendement daté dans ADR-0004 (contrat de la boucle dans `learning-loop.md`), ADR-0011 (note d'alignement dans `learning-loop.md`) et ADR-0046 (enregistrement du hook décrit dans `sensors-execution.md`).
- **IMP-006** : contrôles avant livraison : `grep` sans renvoi à un README du workflow (`core/common/`, `core/agents/`, `core/rules/`, `core/scopes/`, `core/sensors/sensors/`, scripts), `stage_lint.py` strict sans écart, `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check` pour cette ADR, carte `workflow_map.py core` avant et après sans différence, entrée `CHANGELOG`.

## Historique des amendements

- 2026-12-27 : la décision s'applique aussi au workflow `homelab`. Ses contrats passent dans `homelab/common/protocols/learning-loop.md`, `sensors-execution.md` et `governance-security.md` ; les README `homelab/rules/` et `homelab/sensors/` gardent l'explication humaine ; la règle `readme-reference` est activée (HOM-602).
- 2026-12-28 : la décision s'applique aussi au workflow `matching-cv-ao`. La procédure de lancement des sensors passe dans `matching-cv-ao/common/protocols/sensors-execution.md`, la déclaration d'un scope dans `scopes-and-axes.md` ; les README `matching-cv-ao/sensors/` et `matching-cv-ao/scopes/` gardent l'explication humaine ; la règle `readme-reference` est activée (HOM-524).
- 2026-12-28 : le contrôle `readme-reference` couvre aussi les chemins avec dossier écrits sans lien, quand ils désignent un README existant, et les agents de `common/agents/` (HOM-755).

## Références

- **REF-001** : [ADR-0004 - Boucle d'apprentissage et règles persistantes multi-couches](0004-boucle-apprentissage-et-regles-persistantes.md)
- **REF-002** : [ADR-0011 - Alignement de la mémoire de règles sur le contrat « Rules and the Learning Loop »](0011-alignement-memoire-de-regles-sur-ai-dlc.md)
- **REF-003** : [ADR-0046 - Sensors exécutables, hooks d'écriture et gate agnostiques du harnais](0046-sensors-executables-python-et-hooks-agnostiques.md)
- **REF-004** : [ADR-0038 - Workflow `core` agnostique du harnais](0038-workflow-core-agnostique-du-harnais.md)
