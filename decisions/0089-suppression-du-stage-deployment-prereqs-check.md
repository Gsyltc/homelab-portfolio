---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Suppression du stage `deployment-prereqs-check`

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `deployment-prereqs-check` rejoue deux contrôles déjà portés ailleurs, puis une troisième fois au gate `phase3-phase4` (`prerequis_40`).
- **Technique** : Step 1 (variable `[répertoire de travail]` définie) répète le sensor `workspace-resolved`, bloquant au gate `phase0-sortie`.
- **Technique** : Step 2 (forme de `vault.secrets` et `vault.variables`, `nom` et `etat` par clé) répète le sensor `required-parameters`, bloquant sur `new-stack` / `infra-terraform` au Cadrage.
- **Technique** : le stage produit `prerequis_deploiement_verifies`, consommé par `review-and-notification` et `file-deposit`. Il n'a aucune autre sortie.
- **Technique** : il est aussi l'unique lien entre Production et Validation : il requiert `central-quality-control` et `security-delegation`, et consomme `controle_qualite_central_go`.
- **Métier** : la Validation ne doit pas bloquer l'humain sur un contrôle déjà passé.
- **Tension** : un contrôle au point d'usage ⇄ un seul propriétaire par contrôle.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un contrôle, un propriétaire : aucun contrôle rejoué sans fait nouveau | must (3) |
| CRI-002 | Le dépôt des fichiers reste protégé contre un répertoire de travail absent | must (3) |
| CRI-003 | Garde-fous SG-1..6 inchangés | must (3) |
| CRI-004 | Peu de stages et de gates à maintenir | should (2) |

## Décision

Supprimer le stage `deployment-prereqs-check`.

1. **Répertoire de travail** : `workspace-resolved` devient sensor de `review-and-notification`, premier stage de la Validation, et de `file-deposit`, le stage qui écrit dans `${WORK_DIRECTORY}`. Un répertoire absent bloque avant la sollicitation humaine ; le second contrôle suit l'attente humaine, de durée indéterminée.
2. **Forme de la liste Vault** : couverte par `required-parameters`, ajouté aux sensors de `file-deposit` : il se rejoue avant l'écriture des clés Vault, après l'attente humaine.
3. **Artefact et dépendances** : `prerequis_deploiement_verifies` supprimé, avec ses `consumes` et `requires_stage` dans `file-deposit`. `review-and-notification` reprend `requires_stage: [central-quality-control, security-delegation]` et les `consumes` de `controle_qualite_central_go` (requis) et `controle_securite_posture` (facultatif).
4. **Gate `phase3-phase4`** : `prerequis_40` retiré, avec la section « Articulation avec les prérequis §4.0 » et son analyse dans `sensor.py`.

Justification : chaque contrôle garde son propriétaire. Les deux rejeux conservés encadrent une attente humaine ; les autres disparaissent.

## Conséquences

### Positives

- **POS-001** : un stage, un artefact et un bloc de gate en moins.
- **POS-002** : le répertoire de travail est contrôlé avant la sollicitation humaine, puis au stage qui écrit.
- **POS-003** : la Validation ne s'ouvre plus par un stage qui ne produit aucun fait nouveau.

### Négatives

- **NEG-001** : la forme de `vault.secrets` / `vault.variables` n'est plus contrôlée à l'entrée de la Validation. *Mitigation* : `required-parameters` se rejoue à `file-deposit` ; `kestra-deployment` Step 2 bloque déjà les valeurs absentes ou provisoires.
- **NEG-002** : `workspace-resolved` est rejoué deux fois en Validation (entrée et dépôt). *Mitigation* : redondance assumée, contrôle en lecture seule encadrant une attente humaine. Si `review-and-notification` est fusionné dans un autre stage, le sensor suit le premier stage restant.
- **NEG-003** : l'ordre des stages de Validation change ; le conducteur, `gates.md`, `sensor.py` et leurs tests sont à reprendre. *Mitigation* : contrôle de fin par recherche d'occurrences (IMP-007), `stage_lint.py` en mode strict, suppression avant toute fusion de `review-and-notification`.

## Alternatives étudiées

### ALT-001 - Garder un stage de contrôle unique en entrée de Validation

Fusionner les deux contrôles dans un stage unique, sans les rejouer ailleurs.

**Raison du rejet** : le stage resterait sans fait nouveau, `workspace-resolved` et `required-parameters` portant déjà les deux contrôles.

## Notes d'implémentation

- **IMP-001** : supprimer `homelab/common/stages/validation/deployment-prereqs-check.md`.
- **IMP-002** : `file-deposit` : ajouter `workspace-resolved` et `required-parameters` à `sensors`, retirer `prerequis_deploiement_verifies` de `consumes`, `deployment-prereqs-check` de `requires_stage`, et le renvoi du bloc « Prérequis ».
- **IMP-003** : `review-and-notification` : remplacer `consumes` et `requires_stage` par ceux de la décision 3, et ajouter `workspace-resolved` à `sensors`.
- **IMP-004** : `homelab/sensors/gates.md` : retirer `prerequis_40` et la section « Articulation avec les prérequis §4.0 ».
- **IMP-005** : `conductor.md` : retirer le stage de la liste de Validation et la mention « prerequis 4.0 » des schémas.
- **IMP-006** : `sensor.py` et `test_sensors.py` : retirer l'analyse du bloc `prerequis_40` et la ligne « prérequis §4.0 » du rapport de gate, avec l'assertion associée.
- **IMP-007** : contrôler `stage_lint.py` en mode strict et les tests. Vérifier qu'aucune occurrence de `deployment-prereqs-check`, `prerequis_deploiement_verifies` ou `prerequis_40` ne reste, hors `CHANGELOG.md` et ADR historiques. Consigner la livraison au `CHANGELOG.md`.

## Références

- **REF-001** : [ADR-0018 - Adaptation du modèle conductor / stages / protocols](0018-adaptation-modele-conductor-stages-protocols-homelab.md)
