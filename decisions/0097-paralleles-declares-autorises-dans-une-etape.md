---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Spécialiste Docker, Spécialiste Terraform, Analyste QA, Reviewer de sécurité
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Parallèles déclarés autorisés dans une étape

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `RULE-PH-001` interdit tout lancement parallèle en Production. Les fiches prescrivent pourtant deux parallèles : Docker ∥ Terraform (`docker-compose-creation`, `terraform-configuration`, deux sous-issues `--stage 1`) et QA ∥ sécurité (`quality-assurance`, `security-delegation`). La règle et les fiches se contredisent.
- **Technique** : la règle vient d'une erreur de lancement simultané, non déclaré, en début de phase. Le verrou de concurrence par artefact protège déjà le traitement concurrent d'un même artefact ([`governance-security.md`](../homelab/common/protocols/governance-security.md)).
- **Technique** : les deux parallèles portent sur des artefacts distincts (`.tfvars` et compose ; rapport QA et contrôle de posture). Aucun ne lit le résultat de l'autre avant la jointure.
- **Métier** : délai de revue court, sans perdre la cohérence croisée `.tfvars` ↔ compose, vérifiée par l'Analyste QA en aval.
- **Tension** : parallélisme des délégations ⇄ lancements ordonnés et contrôlables.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | La règle ne contredit aucune fiche de stage | must (3) |
| CRI-002 | Aucun lancement simultané non déclaré | must (3) |
| CRI-003 | Délai de phase conservé | should (2) |
| CRI-004 | Coût de migration faible | nice-to-have (1) |

## Décision

Les étapes sont sérialisées. Un parallèle n'est autorisé qu'à l'intérieur d'une étape, quand une fiche de stage le déclare.

1. **Règle** : `RULE-PH-001` est reformulée. Les agents sont appelés un après l'autre, dans l'ordre du workflow. Le Tech Lead n'enchaîne l'étape suivante qu'après le retour contrôlé de tous les agents de l'étape courante.
2. **Parallèle déclaré** : seul un parallèle nommé dans les fiches des stages concernés est autorisé. Parallèles actuels : Docker ∥ Terraform ; QA ∥ sécurité.
3. **Garde-fou** : tout lancement simultané absent des fiches reste interdit. Le verrou par artefact s'applique à chaque branche du parallèle.

Justification : la règle garde sa protection contre les lancements non déclarés et cesse de contredire les fiches. Les deux parallèles portent sur des artefacts distincts.

## Conséquences

### Positives

- **POS-001** : la règle et les fiches disent la même chose.
- **POS-002** : le délai de phase est conservé sur les deux parallèles.
- **POS-003** : un nouveau parallèle exige une déclaration écrite dans une fiche, donc un point de revue.

### Négatives

- **NEG-001** : la liste des parallèles vit dans les fiches, pas dans la règle. Une fiche modifiée peut ouvrir un parallèle sans revue de la règle. *Mitigation* : la règle énumère les deux parallèles actuels ; tout ajout passe par une modification de la règle.
- **NEG-002** : le parallèle expose à deux retours simultanés. Le Tech Lead attend les deux avant l'étape suivante.

## Alternatives étudiées

### ALT-001 - Sérialiser Docker/Terraform et QA/sécurité

Le Tech Lead enchaîne les quatre délégations l'une après l'autre ; les fiches sont réécrites en séquence.

**Raison du rejet** : allonge le délai de phase sans gain de cohérence, les artefacts étant indépendants.

### ALT-002 - Lever la règle de sérialisation

La règle est supprimée ; le verrou par artefact seul encadre la concurrence.

**Raison du rejet** : retire la protection contre les lancements simultanés non déclarés, origine de la règle.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | 0 | −3 |
| CRI-003 | 2 | 0 | −2 | 0 |
| CRI-004 | 1 | 0 | −1 | +1 |
| **Total** | | **0** | **−3** | **−2** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `homelab/rules/phases/production.md` : reformuler `RULE-PH-001` (étapes sérialisées, parallèles déclarés autorisés, énumération des deux parallèles). Conserver l'origine et ajouter la date de reformulation.
- **IMP-002** : aligner les fiches qui déclarent un parallèle : `docker-compose-creation`, `terraform-configuration`, `quality-assurance`, `security-delegation`, et la ligne de phase du `conductor` (mention « ∥ »).
- **IMP-003** : `stage-protocol.md` : l'avertissement sur les stages de Production en parallèle renvoie à `RULE-PH-001`.
- **IMP-004** : consigner la livraison au `CHANGELOG.md`. Rechercher « jamais lancés en parallèle » après correction.
- **IMP-005** : `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Historique des amendements

- `2026-12-13` : les fiches `docker-compose-creation`, `terraform-configuration`, `quality-assurance` et `security-delegation` déclaraient déjà les deux parallèles. IMP-002 se réduit à marquer Docker ∥ Terraform dans le `conductor`.

## Références

- **REF-001** : [ADR-0091 - Phase Déploiement distincte de la Validation](0091-phase-deploiement-distincte-de-la-validation.md)
- **REF-002** : [ADR-0086 - Deux interventions humaines en Production](0086-deux-interventions-humaines-en-production.md)
