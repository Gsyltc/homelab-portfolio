---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-17"
supersedes: ""
superseded_by: ""
---

# Séparation de l'acquisition et de la production des CV : stage `export-cv` et scope dédié

## Status

Accepted

## Date de création

2026-12-17

## Contexte

- **Problème** : un export de CV (PDF ou DOCX) doit pouvoir se faire sans lire de CV source ni passer par un matching. Aujourd'hui l'export est la moitié du stage `mise-a-jour-cv`.
- **Technique** : `mise-a-jour-cv` modifie les données du CV et produit le livrable. Hors scope `format-cv`, il dépend de `livraison`.
- **Technique** : la skill `cv-generation` porte la production (gabarits, remplissage) et la mise à jour des données (compétences, expériences, études, certifications, nouveau YAML, archivage).
- **Technique** : le scope `format-cv` regroupe chargement, extraction et production dans un seul parcours.
- **Technique** : `stage_lint.py` signale 15 écarts préexistants sur `matching-cv-ao` (2026-12-17) ; un scope mal construit en ajoute (prérequis sans producteur actif).
- **Métier** : l'acquisition (lecture d'un PDF ou d'un Word) et la production (DOCX ou PDF) sont deux activités distinctes.
- **Tension** : séparation nette ⇄ nombre minimal de changements dans le graphe des stages.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un export s'exécute sans acquisition ni matching | must |
| CRI-002 | Acquisition et production ont des responsabilités distinctes, une source de vérité par donnée | must |
| CRI-003 | Aucun écart nouveau signalé par `stage_lint.py` | should |
| CRI-004 | Changement minimal du graphe existant | should |

## Décision

Séparer le flux en deux : l'**acquisition** garde les données du CV, un **nouveau stage `export-cv`** produit les livrables.

1. **Acquisition** : `chargement-cv`, `extraction-cv` et `mise-a-jour-cv`.
   - `mise-a-jour-cv` est conservé pour la seule mise à jour des données : écriture d'un nouveau YAML daté, archivage de l'ancien, recalcul des durées et des mois dans le YAML. Il ne produit plus de livrable.
   - Sa gate humaine explicite et sa condition (« Mise à jour de CV demandée par l'humain ») sont conservées.
   - La mise à jour des données passe de la skill `cv-generation` à la skill `cv-analyse`.
2. **Production** : stage `export-cv` en phase Clôture.
   - Condition : export de CV (PDF ou DOCX) demandé par l'humain. Agent : Gestionnaire CV, skill `cv-generation`, réduite à la production.
   - `human_gate: none`.
   - Il lit seulement le dernier YAML du collaborateur (`cv-profils`, `required: false`). Il ne lit jamais un CV source et n'écrit jamais dans le YAML ni dans la fiche d'analyse.
   - Aucun YAML existant : arrêt avec demande d'acquisition (halt-and-ask).
   - Il ne dépend ni de `livraison` ni d'`extraction-cv`.
3. **Scope dédié `export-cv`** : seul `export-cv` y est actif. Les scopes `standard`, `complex`, `express` et `format-cv` ne changent pas.
4. **Règles de production** (réutilisation, formats, gabarits, contrôle ATS, rédaction) : portées par d'autres décisions, [ADR-0119](0119-reutilisation-et-renouvellement-du-cv-livrable-pdf-docx.md) et [ADR-0120](0120-conformite-ats-et-redaction-du-cv-livrable.md).

## Conséquences

### Positives

- **POS-001** : un export ne déclenche ni extraction ni matching ; il s'exécute sur le dernier YAML.
- **POS-002** : une seule skill par responsabilité : `cv-analyse` pour les données, `cv-generation` pour les livrables.
- **POS-003** : `mise-a-jour-cv` garde sa gate : toute modification des données reste validée par l'humain.
- **POS-004** : les scopes existants ne changent pas.

### Négatives

- **NEG-001** : un stage et un scope s'ajoutent au workflow ; la carte, le README et le conducteur changent.
  - Mitigation : un seul stage, un seul scope ; `workflow_map.py` avant et après, différences consignées.
- **NEG-002** : `export-cv` s'exécute sans validation sur un YAML éventuellement ancien.
  - Mitigation : la règle de réutilisation est décidée dans [ADR-0119](0119-reutilisation-et-renouvellement-du-cv-livrable-pdf-docx.md) ; la fraîcheur de l'analyse reste signalée par `cv-analyse`.
- **NEG-003** : le scope `export-cv` peut créer un écart `stage_lint.py` (prérequis sans producteur actif).
  - Mitigation : `cv-profils` consommé en `required: false`, scope réduit à ce stage ; zéro écart nouveau exigé avant livraison.
- **NEG-004** : le déplacement de la mise à jour des données entre deux skills peut laisser des renvois obsolètes.
  - Mitigation : recherche des renvois à `cv-generation` dans les fiches de stage, agents, README et skills avant livraison.

## Alternatives étudiées

### ALT-001 - Statu quo : `mise-a-jour-cv` produit les données et le livrable

Référence de la comparaison.

**Raison du rejet** : l'export reste lié à une mise à jour de données et, hors `format-cv`, à `livraison`.

### ALT-002 - Ajouter `export-cv` au scope `format-cv`

Un stage de plus dans le scope du traitement des CV.

**Raison du rejet** : un export rejouerait chargement et extraction, ce qui contredit la lecture seule du YAML.

### ALT-003 - Garder un seul stage avec un paramètre « données » ou « livrable »

`mise-a-jour-cv` accepte deux modes d'exécution.

**Raison du rejet** : un stage, deux responsabilités et deux niveaux de gate (explicite pour les données, aucune pour l'export).

<!-- Notes par rapport à ALT-001 (référence, 0 partout), multipliées par le poids. -->

| Critère | Poids | ALT-002 | ALT-003 | Retenue |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | +3 |
| CRI-002 | 3 | +3 | 0 | +3 |
| CRI-003 | 2 | 0 | 0 | 0 |
| CRI-004 | 2 | −2 | +2 | −2 |
| **Total** | | **+1** | **+2** | **+4** |

## Notes d'implémentation

- **IMP-001** : nouvelle fiche `matching-cv-ao/common/stages/cloture/export-cv.md` (Clôture, `CONDITIONAL`, Gestionnaire CV, `human_gate: none`, `consumes: [{artifact: cv-profils, required: false}]`, `requires_stage: []`, scope `export-cv`) ; mode et agents d'appui conformes à `stage_lint.py`.
- **IMP-002** : nouveau scope `matching-cv-ao/scopes/export-cv.md` ; `scopes/README.md` et `scopes-and-axes.md` alignés.
- **IMP-003** : `mise-a-jour-cv.md` : mission réduite à la mise à jour des données, sortie `cv-mis-a-jour` sans livrable.
- **IMP-004** : skill `cv-generation` réduite à la production ; opérations 1, 2 et 4 (données) déplacées dans `cv-analyse`, sans changement de règle.
- **IMP-005** : `README.md`, `conductor.md`, `agents/gestionnaire-cv-agent.md`, `scopes/format-cv.md` alignés.
- **IMP-006** : contrôles avant livraison : `stage_lint.py --workflow matching-cv-ao` sans écart nouveau (état avant : 15 écarts sur 10 stages), `validate_agents.py`, `validate_skills.sh`, `unittest` de `scripts/tests`, carte `workflow_map.py matching-cv-ao` avant et après.
- **IMP-007** : `python3 scripts/adr_index.py add 0118`, compléter `resume`, `mots_cles`, `portee`, `composants` ; `adr_index.py check` ; entrée `CHANGELOG`.

## Historique des amendements

2026-12-17 : IMP-001 précisée à l'implémentation. `export-cv` déclare `consumes: []` et `produces: []`. Le dernier YAML est lu sur disque dans `cv/`, il n'est pas un artefact de stage : consommer `cv-profils` sans `requires_stage` sur `extraction-cv` ajoute un écart `stage_lint.py`, et `requires_stage` y serait inactif sous le scope `export-cv`. Le livrable est décrit dans `outputs`.

## Références

- **REF-001** : [ADR-0035 - Nommage daté unifié et archivage de la dernière analyse CV](0035-nommage-date-unifie-archivage-derniere-analyse-cv.md)
- **REF-002** : [ADR-0119 - Réutilisation et renouvellement du CV livrable](0119-reutilisation-et-renouvellement-du-cv-livrable-pdf-docx.md)
- **REF-003** : [ADR-0120 - Conformité ATS et rédaction du CV livrable](0120-conformite-ats-et-redaction-du-cv-livrable.md)
