---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Analyste QA, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# `summary_confirmation` défini et règle `reviewer` amendée

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `summary_confirmation: required` figure sur 10 stages à `human_gate: none` dont le corps n'émet aucune sollicitation. `stage-definition.md` cite le champ sans le définir : on ne sait pas qui confirme le résumé (revue HOM-435, F-22).
- **Problème** : la règle « `reviewer: Analyste QA` obligatoire dès que le stage produit une surface de sécurité » est contredite par `docker-compose-creation` et `terraform-configuration` (`reviewer: null`). La revue est portée par `quality-assurance` et `security-delegation` (F-24).
- **Technique** : `security-delegation` est `CONDITIONAL` sur « un livrable touche une surface de sécurité ». Tout compose ou Terraform en est une : la condition est toujours vraie, donc non testable. La condition de `quality-assurance` dit « jamais sautée ».
- **Technique** : les deux stages ont les mêmes cinq `scopes`, qui suffisent à les filtrer ; les voies ([ADR-0104](0104-voies-de-production-compose-et-terraform.md)) précisent les livrables attendus.
- **Technique** : le gate `phase3-phase4` traite `controle_securite_posture` comme advisory sous `config-change`, avec un cas « sans objet » qui ne peut plus se produire.
- **Tension** : champ hérité de l'amont, jamais défini ⇄ contrat de front-matter lisible sans ambiguïté.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque champ de front-matter a une définition | must (3) |
| CRI-002 | Une règle de cohérence n'est contredite par aucune fiche | must (3) |
| CRI-003 | Une condition d'exécution est testable | should (2) |
| CRI-004 | Aucun changement du plancher de sécurité (SG-3) | must (3) |
| CRI-005 | Coût de migration faible | nice-to-have (1) |

## Décision

1. **`summary_confirmation`** : le Tech Lead confirme le résumé du stage (artefacts produits, verdicts de sensors, écarts) avant d'avancer. L'humain n'est jamais sollicité : la sollicitation relève de `human_gate`. Valeurs : `required`, `optional`, `none` (stage sans résumé). `stage_lint.py` refuse toute autre valeur (règle `frontmatter`). Les fiches existantes gardent leur valeur.
2. **Règle `reviewer`** : `reviewer: Analyste QA` reste obligatoire pour un stage qui produit une surface de sécurité, sauf quand un stage de revue dédié couvre ce livrable. Les stages producteurs de la Production valent alors `reviewer: null` ; `quality-assurance` et `security-delegation` portent la revue.
3. **`quality-assurance` et `security-delegation`** : `execution: ALWAYS`, filtrés par leurs cinq `scopes`. Leur `condition` devient « Always executes » suivie du contexte.
4. **Gate `phase3-phase4`** : `controle_securite_posture` est bloquant sous les cinq scopes de Production, `config-change` compris. Le cas advisory et le cas « sans objet » disparaissent.

Justification : une définition unique évite deux lectures du champ. Le plancher de sécurité reste porté par les deux stages de revue, désormais toujours exécutés sous leurs scopes.

## Conséquences

### Positives

- **POS-001** : tout champ de front-matter est défini, la valeur est contrôlée par le lint.
- **POS-002** : la règle `reviewer` ne contredit plus les fiches de production.
- **POS-003** : conditions de `quality-assurance` et `security-delegation` sans ambiguïté.
- **POS-004** : sous `config-change`, la revue sécurité manquante arrête l'avancée au lieu d'être tolérée.

### Négatives

- **NEG-001** : `config-change` perd la tolérance advisory sur `controle_securite_posture`. *Mitigation* : la revue est déjà exécutée sous ce scope ; seule son absence est désormais bloquante.
- **NEG-002** : la règle `reviewer` reste une convention sans contrôle de lint. *Mitigation* : revue de PR ; un contrôle de lint peut être ajouté plus tard.

## Alternatives étudiées

### ALT-001 - Supprimer `summary_confirmation`

Retirer le champ des fiches et du schéma.

**Raison du rejet** : le champ est hérité de l'amont ; sa définition coûte une section, sa suppression modifie 27 fiches.

### ALT-002 - Ajouter `reviewer` aux fiches de production

`docker-compose-creation` et `terraform-configuration` portent `reviewer: Analyste QA`.

**Raison du rejet** : la revue unique est déjà portée par `quality-assurance` en fin de Production ([ADR-0068](0068-revue-unique-qa-securite-en-fin-de-production.md)). Le producteur n'a aucune revue propre, un `reviewer` y serait faux.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | 0 | −3 |
| CRI-003 | 2 | 0 | 0 | −2 |
| CRI-004 | 3 | 0 | 0 | −3 |
| CRI-005 | 1 | 0 | −1 | 0 |
| **Total** | | **0** | **−1** | **−8** |

La référence est la décision retenue.

## Notes d'implémentation

- **IMP-001** : `stage-definition.md` (section `summary_confirmation`, règle `reviewer`), `stage-protocol.md` (temps 3), `stage_lint.py` (valeurs) et son test.
- **IMP-002** : `quality-assurance.md` et `security-delegation.md` : `execution: ALWAYS`, `condition` reformulée.
- **IMP-003** : `gates.md` (`phase3-phase4`) et test du gate sous `config-change`.
- **IMP-004** : consigner au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Références

- **REF-001** : [ADR-0087](0087-human-gate-sollicitation-emise.md) - `human_gate` décrit la sollicitation émise par le stage
- **REF-002** : [ADR-0068](0068-revue-unique-qa-securite-en-fin-de-production.md) - Revue unique QA et sécurité en fin de Production
- **REF-003** : [ADR-0104](0104-voies-de-production-compose-et-terraform.md) - Voies de Production
