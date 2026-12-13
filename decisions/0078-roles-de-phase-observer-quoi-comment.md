---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab (revue obligatoire)
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Rôles de phase : observer, décider le QUOI, décider le COMMENT

## Status

Accepted

## Date de création

2026-12-12

## Contexte

- **Problème** : les phases se recouvrent. L'Initialisation choisit (pré-sélections, label selon un scope inconnu) et interroge l'humain. L'Idéation présente des paramètres de COMMENT. Le Cadrage reprend des valeurs déjà décidées. Une fiche peut consommer un artefact produit plus tard (`lien_documentation_officielle` n'a aucun producteur).
- **Technique** : `requires_stage` et `consumes` existent mais ne sont pas contrôlés. Des vérifications déterministes vivent dans `## Steps` au lieu de `## Sensors`.
- **Organisation / humain** : décisions Q11 et Q18 du Responsable de la plateforme : adopter les rôles de phase et placer les labels selon ces rôles.
- **Tension** : un contrat de phase strict ⇄ des fiches existantes à déplacer.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun invariant ni garde-fou abaissé (SG-1..6, SEC-1..5, règle n8n) | must |
| CRI-002 | Règle vérifiable par script, sans agent | must |
| CRI-003 | Une seule sollicitation de l'humain par phase au plus, jamais en Initialisation | should |
| CRI-004 | Pas de renommage de phase | should |

## Décision

Chaque phase a un rôle unique. Détail et règles vérifiables : [`stage-definition.md`](../homelab/common/protocols/stage-definition.md).

1. **Initialisation = observer, verrouiller, journaliser** (Q11).
   - Interdit : choisir, modifier (hors journal, label `Homelab` et verrou), interroger l'humain, remonter une règle liée à un gate.
   - `human_gate: none`. `## Learn` limité au journal. Un prérequis absent bloque l'issue et le motif est consigné ; aucune question.
2. **Idéation = QUOI** : intention, faisabilité, périmètre. Interdit : tout ce qui engage le COMMENT.
3. **Cadrage = COMMENT** : arbitrages, paramètres requis, exigences. Produit le contrat consommé par la Production. Interdit : consommer un artefact produit plus tard.
4. **Cohérence vérifiable par script** (`homelab/scripts/stage_lint.py`) :
   - tout `consumes` obligatoire est produit par un stage de la même phase placé plus tôt, ou d'une phase précédente ;
   - tout `consumes` a son stage dans `requires_stage` ;
   - une vérification déterministe va dans `## Sensors`, pas dans `## Steps` ;
   - un garde-fou ou un prérequis précède l'action qu'il protège.
5. **Labels** (Q18) : `Homelab` en Initialisation (marqueur d'audit, sans condition) ; `Home Assistant` en Idéation (le scope est connu après `scope-detection`).

Inchangé : les cinq phases, leurs noms et la force des gates (`human_gate`).

## Conséquences

### Positives

- **POS-001** : l'humain n'est jamais sollicité avant l'Idéation.
- **POS-002** : les inversions de fiches deviennent détectables par script.
- **POS-003** : le contrat de la Production (`consumes`) a un seul producteur : le Cadrage.

### Négatives

- **NEG-001** : plusieurs fiches changent de phase ou d'ordre. Le travail est porté par des tâches de mise en œuvre ; en attendant, l'état du dépôt contredit cet ADR.
- **NEG-002** : le script ne lit pas l'ordre des steps à l'intérieur d'une fiche ni un `consumes` incomplet ; ces cas restent à la relecture.
- **NEG-003** : un prérequis absent en Initialisation bloque sans question ; l'humain doit lire le motif sur l'issue.

## Alternatives étudiées

### ALT-001 - Conserver les phases actuelles

**Raison du rejet** : les inversions et les sollicitations précoces de l'humain restent.

### ALT-002 - Règle de rôle sans contrôle par script

**Raison du rejet** : la règle dériverait à chaque fiche ajoutée ; c'est la cause de l'état actuel.

## Notes d'implémentation

- **IMP-001** : remplace, dans [ADR-0017](0017-passage-5-phases-et-mode-autonomie-homelab.md), la phrase « la seule sollicitation humaine possible est un garde-fou déterministe » (Initialisation) : un prérequis absent bloque l'issue sans question.
- **IMP-002** : `stage_lint.py` démarre en mode advisory ; le mode bloquant est activé à la recette de la restructuration.
- **IMP-003** : aucun ADR existant n'est modifié.

## Références

- **REF-001** : [ADR-0017 - Passage à 5 phases](0017-passage-5-phases-et-mode-autonomie-homelab.md)
- **REF-002** : [ADR-0020 - Alignement des fiches de stage](0020-alignement-fiches-de-stage-homelab-sur-ai-dlc.md)
