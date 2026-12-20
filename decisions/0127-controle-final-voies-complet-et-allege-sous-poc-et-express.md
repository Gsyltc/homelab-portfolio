---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: ""
superseded_by: ""
---

# Contrôle final : voies `complet` et `allege` sous `poc` et `express`

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : le contrôle final (`security-consistency-check`) exige `detailed-deliverables` et l'artefact `livrables_detailles`, alors que `detailed-deliverables` est inactif sous `poc` et `express`. Le contrôle final est pourtant actif sous ces deux scopes dès qu'il y a déploiement ou action à impact, et porte alors sur les fichiers modifiés.
- **Technique** : `stage_lint` signale deux écarts `scope-prerequis`, maintenus dans une entrée `tolerated` de `core/common/stage-lint.json`. Le contrôle est en mode `strict`.
- **Technique** : les voies exclusives (`requires_stage_any_of`, `required_on`) existent déjà et sont lues par `stage_lint`. Le workflow `core` ne les utilise pas encore ; leur contrat n'est documenté que dans un autre workflow.
- **Technique** : le parseur de fiches ne lit que la forme en ligne du mapping de voies.
- **Tension** : un graphe exact par scope ⇄ une fiche de stage unique, sans duplication.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune entrée `tolerated` pour ce stage, `strict` conservé | must |
| CRI-002 | Contrôle final actif sous les huit scopes (plancher de sécurité inchangé) | must |
| CRI-003 | Ordre et obligation de `livrables_detailles` conservés sur les six autres scopes | should |
| CRI-004 | Mécanisme existant, sans champ ni règle de lint nouveau | should |
| CRI-005 | Une seule fiche de stage, sans duplication | should |

## Décision

Le contrôle final déclare deux voies exclusives. Le choix suit le scope, sans nouveau champ.

1. **Voies** :

   | Voie | Scopes | Stages requis |
   | --- | --- | --- |
   | `complet` | `standard`, `feature`, `infra`, `security-patch`, `mvp`, `enterprise` | `detailed-deliverables`, `design-and-decisions` |
   | `allege` | `poc`, `express` | `design-and-decisions` |

2. **Artefacts** : `livrables_detailles` est obligatoire sur `complet` seulement (`required_on`). `couverture_solution`, produit par `design-and-decisions` sous tous les scopes, est obligatoire sur `allege` seulement. `impacts_securite` reste facultatif.
3. **Lot contrôlé** : sur `allege`, les fichiers modifiés par le travail (inchangé) ; sur `complet`, les livrables détaillés.
4. **Contrôle** : `route_scopes` (`complet`, `allege`) dans `stage-lint.json` ; l'entrée `tolerated` du stage est retirée.
5. **Contrat** : le contrat des voies est documenté dans le protocole de définition d'un stage et le tableau des voies dans la matrice des scopes de `core`.

Justification : le mécanisme déjà éprouvé rend le graphe exact par scope, supprime la tolérance et garde l'ordre et l'obligation sur les six autres scopes.

Invariants inchangés : contrôle final unique, actif sous les huit scopes, dès déploiement ou action à impact sous `poc` et `express` ; plancher de sécurité (aucun script ni sensor ne le remplace).

## Conséquences

### Positives

- **POS-001** : plus aucune tolérance pour ce stage ; le lint strict garde le graphe exact.
- **POS-002** : sur les six scopes complets, l'ordre et l'obligation de `livrables_detailles` sont inchangés.
- **POS-003** : aucun champ ni règle de lint nouveau ; une seule fiche de stage.
- **POS-004** : la carte du workflow affiche les voies du contrôle final.

### Négatives

- **NEG-001** : le workflow `core` adopte deux champs de front-matter, jusque-là absents de son contrat.
  - Mitigation : documenter le contrat dans le protocole de définition d'un stage.
- **NEG-002** : sur `allege`, rien ne garantit l'ordre avec `detailed-deliverables`.
  - Mitigation : sans objet, ce stage est inactif sous `poc` et `express`.
- **NEG-003** : le parseur ne lit que la forme en ligne du mapping de voies ; la forme sur plusieurs lignes produit des écarts de fiche.
  - Mitigation : fiche en forme en ligne, comme les fiches existantes qui portent des voies.
- **NEG-004** : deux écarts connus restent hors périmètre : l'étape de consolidation exige `controle_securite_coherence` alors que le contrôle final est sauté sous `express` sans déploiement, et la frontière `construction-operation` exige `livrables_detailles` sans producteur actif sous `poc` et `express`.

## Alternatives étudiées

### ALT-001 - Statu quo : écarts tolérés

L'entrée `tolerated` reste.

**Raison du rejet** : le graphe reste inexact sous deux scopes ; la tolérance devait être décidée.

### ALT-002 - `livrables_detailles` facultatif, `detailed-deliverables` retiré de `requires_stage`

Le contrôle s'appuie sur les fichiers modifiés sans dépendance déclarée.

**Raison du rejet** : perte de l'ordre et de l'obligation sur les six scopes complets ; le lint ne contrôle plus le producteur.

### ALT-003 - Retirer `poc` et `express` des scopes du contrôle final

Le stage devient inactif sous ces deux scopes.

**Raison du rejet** : supprime le contrôle de sécurité sous ces scopes, contraire à l'invariant d'un contrôle actif sous les huit scopes.

### ALT-004 - Deux fiches de stage, une par parcours

Un stage dédié à `poc` et `express`, dupliquant les steps.

**Raison du rejet** : duplication des steps et d'un contrôle de sécurité, dérive entre deux fiches.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | ALT-004 | Retenue |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +3 | +3 |
| CRI-002 | 3 | 0 | 0 | −3 | 0 | 0 |
| CRI-003 | 2 | 0 | −2 | 0 | 0 | 0 |
| CRI-004 | 2 | 0 | 0 | 0 | 0 | 0 |
| CRI-005 | 1 | 0 | 0 | 0 | −1 | 0 |
| **Total** | | **0** | **+1** | **0** | **+2** | **+3** |

## Notes d'implémentation

- **IMP-001** : `core/common/stages/construction/security-consistency-check.md` : `requires_stage: []`, `requires_stage_any_of: {complet: [detailed-deliverables, design-and-decisions], allege: [design-and-decisions]}` en forme en ligne ; `consumes` : `livrables_detailles` (`required: false`, `required_on: [complet]`), `couverture_solution` (`required: false`, `required_on: [allege]`), `impacts_securite` inchangé ; une phrase d'objectif nomme les deux voies.
- **IMP-002** : `core/common/stage-lint.json` : `route_scopes` (`complet` : `standard`, `feature`, `infra`, `security-patch`, `mvp`, `enterprise` ; `allege` : `poc`, `express`) ; retrait de l'entrée `tolerated` `scope-prerequis` ; `strict` conservé.
- **IMP-003** : `core/common/protocols/stage-definition.md` : `requires_stage_any_of` et `required_on` au gabarit, au tableau des champs et aux règles de cohérence. `core/common/protocols/scopes-and-axes.md` : tableau des voies du contrôle final, note de bas de page du contrôle final en renvoi.
- **IMP-004** : `scripts/tests/test_stage_lint_core.py` : `core` sans écart, aucune tolérance `scope-prerequis`, voies couvrant les huit scopes.
- **IMP-005** : à l'acceptation, ajouter un amendement daté dans l'ADR-0117 (décision 8 : le contrôle final suit deux voies selon le scope).
- **IMP-006** : contrôles avant livraison : `stage_lint.py` strict sans écart, `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, carte `workflow_map.py core` jointe avec ses différences, entrée `CHANGELOG`.

## Historique des amendements

- 2026-12-19 : décision 3, sous `allege`, le lot est produit par l'unité de travail unique du découpage et consigné sur l'issue par la liste des fichiers modifiés avant l'ouverture du contrôle final. La voie est inchangée. Voir [ADR-0130](0130-openspec-allege-inline-saute-sans-specs-et-lot-explicite-sous-poc-et-express.md).
- 2026-12-19 : NEG-004, l'écart de l'entrée obligatoire `controle_securite_coherence` de la consolidation est traité (contrôle final toujours produit, « sans objet » sans déploiement). L'attestation du coordinateur prime sur la sonde de fichier pour `livrables_detailles` à la frontière `construction-operation`. Voies inchangées. Voir [ADR-0131](0131-gates-dinception-sous-poc-et-express-et-controle-final-toujours-produit.md).

## Références

- **REF-001** : [ADR-0117 - Contrôle final unique et revues d'ADR sans gate, porteuses de notes d'implémentation](0117-controle-final-unique-et-revue-securite-adaptee-des-adr.md)
- **REF-002** : [ADR-0098 - Voies exclusives : `requires_stage_any_of`](0098-voies-exclusives-requires-stage-any-of.md)
- **REF-003** : [ADR-0104 - Voies de Production : `compose-terraform`, `compose`, `terraform`](0104-voies-de-production-compose-et-terraform.md)
