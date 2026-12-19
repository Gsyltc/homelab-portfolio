---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: ""
superseded_by: ""
---

# matching-cv-ao : graphe des stages sans écart, voies pour `format-cv` et contrôle strict

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : `stage_lint.py --workflow matching-cv-ao` signale 15 écarts sur 11 stages : un artefact obligatoire sans producteur, 5 `consumes` sans `requires_stage` sur leur producteur, 1 prérequis sans artefact consommé, 3 artefacts produits sans consommateur, 5 prérequis inactifs sous le scope `format-cv`.
- **Technique** : le graphe déclaré (`requires_stage`, `consumes`, `produces`) ne reflète pas le flux réel. Sous `format-cv`, seuls `chargement-cv`, `extraction-cv` et `mise-a-jour-cv` sont actifs ([ADR-0118](0118-separation-acquisition-et-production-des-cv-stage-export-cv.md)). Leurs prérequis `reception-ao`, `parse-ao` et `livraison` sont inactifs sous ce scope. La prose de `mise-a-jour-cv` et de `scopes/format-cv.md` décrit déjà deux voies de dépendance.
- **Technique** : `core` et `homelab` portent un `stage-lint.json` en mode `strict`. `matching-cv-ao` n'en a pas : le contrôle reste informatif.
- **Technique** : `parse-ao` lit le référentiel `clients/*.yaml` laissé par un run antérieur d'`extraction-cv`, et `extraction-cv` requiert `parse-ao`. Un `requires_stage` dans l'autre sens crée un cycle.
- **Métier** : aucun comportement d'exécution ne doit changer ; les stages actifs par scope restent ceux de la matrice stage × scope.
- **Tension** : graphe fidèle sous chaque scope ⇄ scopes des stages inchangés (hors périmètre de la correction).

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Graphe déclaré conforme au flux réel, sous chaque scope | must (3) |
| CRI-002 | Scopes des stages et matrice stage × scope inchangés | must (3) |
| CRI-003 | Une régression du graphe est détectée automatiquement | should (2) |
| CRI-004 | Peu de fiches modifiées, sans changement de comportement | nice-to-have (1) |

## Décision

Corriger les front-matters pour que `stage_lint.py` ne signale plus aucun écart sur `matching-cv-ao`, exprimer les deux chemins `format-cv` par des voies, et activer le contrôle strict.

1. **Déclarations manquantes** : `classement-profils` et `livraison` requièrent `extraction-cv` (`cv-eligibilite`). `parse-ao` requiert `reception-ao`, dont il consomme `ao-pdf-received`, à la place de `chargement-cv`.
2. **Entrées sans producteur ou inutilisées** : `grille-evaluation` (fournie par l'humain) sort de `consumes` de `remplissage-grille`. `chargement-cv` ne requiert plus `reception-ao` et ne consomme plus `ao-pdf-received` : aucun de ses Steps ne les lit, et `reception-ao` est inactif sous `format-cv`.
3. **Voies** : deux voies, déclarées dans `route_scopes` : `ao` (`standard`, `complex`, `express`) et `cv` (`format-cv`).
   - `extraction-cv` : `ao: [chargement-cv, parse-ao]`, `cv: [chargement-cv]`. `ao-profils-recherches` est facultatif, obligatoire sur la voie `ao`.
   - `mise-a-jour-cv` : `ao: [livraison]`, `cv: [extraction-cv]`. `livraison-finale` est obligatoire sur `ao`, `cv-profils` sur `cv`.
   - Le filtre d'éligibilité d'`extraction-cv` ne s'applique que sur la voie `ao`.
4. **Consommateur réel** : `livraison` consomme `grille-remplie` (facultatif, déjà exploité) et requiert `remplissage-grille`.
5. **Écarts tolérés avec motif** (`stage-lint.json`) :
   - `ao-expertise-firme` (signalé à la gate légère d'Analyse) et `cv-mis-a-jour` (validé à la gate explicite de Clôture), sans consommateur en aval ;
   - `clients-contextes` consommé par `parse-ao` : état persistant d'un run antérieur, un `requires_stage` inverse créerait un cycle.
6. **Contrôle strict** : `"strict": true` dans `matching-cv-ao/common/stage-lint.json`, sans règle facultative ni plafond de gate.

## Conséquences

### Positives

- **POS-001** : le graphe déclaré correspond au flux sous chaque scope, y compris `format-cv`.
- **POS-002** : le contrôle échoue au premier nouvel écart (hook, CI), comme pour `core` et `homelab`.
- **POS-003** : `grille-remplie` est déclaré consommé par `livraison`, qui l'utilisait sans le dire.
- **POS-004** : aucun `scopes` de stage ne change ; la matrice de `scopes-and-axes.md` reste exacte.

### Négatives

- **NEG-001** : `chargement-cv` n'est plus ordonné après `reception-ao`, et `parse-ao` plus après `chargement-cv`.
  - Mitigation : aucune donnée ne circule entre eux ; l'ordre des phases et le tableau du conducteur restent inchangés.
- **NEG-002** : `livraison` requiert `remplissage-grille`, stage conditionnel : le protocole d'entrée dit « prérequis manquant ⇒ halt-and-ask ».
  - Mitigation : usage déjà établi dans `core` et `homelab` (stages qui requièrent un stage conditionnel).
- **NEG-003** : trois écarts tolérés restent à entretenir.
  - Mitigation : le contrôle `tolerance` signale une entrée devenue sans objet.
- **NEG-004** : sous `format-cv`, `extraction-cv` garde un Step de filtrage et une gate qui supposent un AO ; seule la déclaration est clarifiée, le comportement ne change pas.

## Alternatives étudiées

### ALT-001 - Tolérer tous les écarts

Déclarer les 15 écarts en `tolerated`, sans modifier de fiche.

**Raison du rejet** : le graphe reste faux et le contrôle perd sa valeur.

### ALT-002 - Élargir les scopes des producteurs à `format-cv`

Ajouter `format-cv` aux `scopes` de `reception-ao`, `parse-ao` et `livraison`.

**Raison du rejet** : active sous `format-cv` des stages d'AO exclus par définition du scope.

### ALT-003 - Corriger sans mode strict

Corriger les écarts, laisser le contrôle informatif.

**Raison du rejet** : une régression passe sans blocage.

| Critère | Poids | Retenue (référence) | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | -3 | -3 | 0 |
| CRI-002 | 3 | 0 | 0 | -3 | 0 |
| CRI-003 | 2 | 0 | -2 | 0 | -2 |
| CRI-004 | 1 | 0 | 1 | 0 | 1 |
| **Total** | | **0** | **-4** | **-6** | **-1** |

## Notes d'implémentation

- **IMP-001** : créer `matching-cv-ao/common/stage-lint.json` : `strict`, `route_scopes` (`ao`, `cv`), `tolerated` (3 entrées motivées).
- **IMP-002** : `chargement-cv` (`consumes` et `requires_stage` vides, `inputs` reformulé), `parse-ao` (`requires_stage: [reception-ao]`), `remplissage-grille` (`grille-evaluation` retiré).
- **IMP-003** : `extraction-cv` et `mise-a-jour-cv` en voies, `required_on` ; phrase dans `extraction-cv` limitant le filtre d'éligibilité à la voie `ao` ; section « Prérequis selon le scope » de `mise-a-jour-cv` alignée.
- **IMP-004** : `classement-profils` et `livraison` : `requires_stage` complétés ; `livraison` : `grille-remplie` en `consumes`.
- **IMP-005** : test `scripts/tests` : `matching-cv-ao` conforme et strict ; `core` et `homelab` inchangés.
- **IMP-006** : succès : `stage_lint.py` sans écart sur `matching-cv-ao` (3 tolérances motivées), aucun nouvel écart sur `core` et `homelab`, `validate_skills.sh`, `validate_agents.py` et `unittest` passent, carte `workflow_map.py matching-cv-ao` avant et après comparée, entrée `CHANGELOG`.
- **IMP-007** : `python3 scripts/adr_index.py add 0126`, compléter `resume`, `mots_cles`, `portee`, `composants` ; `adr_index.py check`.

## Historique des amendements

## Références

- **REF-001** : [ADR-0118 - Séparation de l'acquisition et de la production des CV](0118-separation-acquisition-et-production-des-cv-stage-export-cv.md)
