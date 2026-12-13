---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Spécialiste Déploiement Kestra
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Parcours de mise à jour de version : gate léger sans lancement, accord de lancement distinct

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : les fiches du parcours `service-version-update` se contredisent. `version-update-approval` et l'[ADR-0044](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md) (décision A1) disent que le gate léger autorise le déploiement Kestra « en une seule étape », sans nouvelle validation. À l'inverse, `kestra-deployment` (Steps 2 à 5) exige un contrôle des valeurs, puis une approbation de lancement postérieure à ce contrôle.
- **Technique** : le gate léger produit `autorisation_ecriture_version` et `intention_deploiement`. `kestra-deployment` traite `intention_deploiement` comme une intention : un « oui » antérieur au contrôle ne vaut ni autorisation ni lancement (Step 1).
- **Technique** : l'[ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md) (point 5) garde un gate `explicit` sur `kestra-deployment`. L'[ADR-0093](0093-parcours-version-approbation-et-application-scindees.md) précise que le lancement reste soumis à son propre contrôle et à son propre accord.
- **Métier** : aucun lancement sans approbation humaine postérieure à un contrôle conforme (RULE-PH-003). Le garde-fou s'applique à tous les scopes.
- **Tension** : parcours version court, un seul accord ⇄ lancement toujours précédé d'un contrôle propre.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun lancement sans approbation postérieure à un contrôle conforme | must (3) |
| CRI-002 | Les fiches et ADR du parcours disent la même chose sur ce que le gate léger autorise | should (2) |
| CRI-003 | Peu de sollicitations humaines sur le parcours version | should (2) |
| CRI-004 | Coût de migration faible | nice-to-have (1) |

## Décision

Le gate léger autorise l'écriture de la clé de version et consigne l'intention de déployer. Il n'autorise pas le lancement : celui-ci exige un accord distinct, recueilli après contrôle.

1. **Gate léger** (`version-update-approval`, `light`) : couvre l'écriture de `VERSION` et l'intention de déployer. Il ne couvre pas le lancement.
2. **Lancement** : approuvé dans `kestra-deployment`, après un contrôle conforme des valeurs. Aucun consentement antérieur au contrôle ne le déclenche.
3. **Vocabulaire** : `intention_deploiement` désigne une intention. Aucune fiche ne la présente comme une autorisation de lancer.
4. **ADR-0044** : la formule de la décision A1 « déploiement Kestra autorisé en une seule étape, sans nouvelle validation » est remplacée par les points 1 et 2. Le gate léger reste unique et non supprimable avant les actions.

Justification : le lancement est la seule action irréversible du parcours. Il garde le contrôle préalable exigé partout ailleurs, et les fiches cessent de se contredire.

Hors périmètre, traité par une décision distincte : forme et nombre des accords de `kestra-deployment` (valeurs et lancement).

## Conséquences

### Positives

- **POS-001** : le gate léger n'annonce plus un lancement qu'il n'autorise pas. Fiches, scope et ADR disent la même chose.
- **POS-002** : le lancement du parcours version suit la même règle que le parcours standard : contrôle puis approbation.
- **POS-003** : `intention_deploiement` garde un seul sens sur tous les parcours.

### Négatives

- **NEG-001** : le parcours version compte deux accords humains (acceptation légère, lancement) au lieu d'un. *Mitigation* : l'accord de lancement est unique, sa forme relève de la décision distincte sur `kestra-deployment`.
- **NEG-002** : l'ADR-0044 (décision A1) reste lisible avec sa formule d'origine. *Mitigation* : amendement par ajout à son historique (IMP-004).

## Alternatives étudiées

### ALT-001 - Gate unique couvrant le lancement

Le gate léger autorise l'écriture et le lancement. `kestra-deployment` ne demande plus d'approbation sur ce parcours.

**Raison du rejet** : le lancement précéderait tout contrôle des valeurs. Le garde-fou « aucun lancement sans approbation postérieure à un contrôle conforme » ne tiendrait plus pour ce scope.

### ALT-002 - Conserver les formulations actuelles

Aucune modification : la contradiction reste, `kestra-deployment` prévalant en pratique.

**Raison du rejet** : un agent qui lit la fiche d'approbation ou l'ADR-0044 conclut que le lancement est déjà autorisé.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 |
| CRI-002 | 2 | 0 | 0 | −2 |
| CRI-003 | 2 | 0 | +2 | 0 |
| CRI-004 | 1 | 0 | −1 | +1 |
| **Total** | | **0** | **−2** | **−1** |

La référence est la décision retenue.

## Notes d'implémentation

À réaliser seulement après acceptation de l'ADR.

- **IMP-001** : `version-update-approval` : Objectif, Step 2 (les « deux actions » deviennent écriture et intention de déployer), mention que l'acceptation ne couvre pas le lancement, renvoi vers `kestra-deployment`.
- **IMP-002** : scope `service-version-update` (narration autour de « tous deux autorisés en une seule étape ») et `version-impact-analysis` (Step « Analyse OK » : « écriture Vault + intention de déployer »).
- **IMP-003** : `kestra-deployment` : aucun changement de fond. Vérifier la cohérence de `outputs` et du Step 0 bis.
- **IMP-004** : amender l'ADR-0044 (décision A1) par ajout à son historique. Consigner la livraison au `CHANGELOG.md`.
- **IMP-005** : `stage_lint.py --workflow homelab --strict` et tests sans écart ; rechercher les formules « sans nouvelle validation » et « autorisés en une seule étape ».

## Références

- **REF-001** : [ADR-0044 - Parcours `service-version-update`, gate léger unique, écriture de `VERSION`](0044-parcours-service-version-update-gate-leger-unique-ecriture-vault-version.md)
- **REF-002** : [ADR-0058 - Blocage du déploiement sur valeurs provisoires](0058-blocage-deploiement-valeurs-provisoires.md)
- **REF-003** : [ADR-0084 - Gate léger unique et conditionnel](0084-gate-leger-unique-et-conditionnel.md)
- **REF-004** : [ADR-0091 - Phase Déploiement distincte de la Validation](0091-phase-deploiement-distincte-de-la-validation.md)
- **REF-005** : [ADR-0093 - Parcours version : approbation et application scindées](0093-parcours-version-approbation-et-application-scindees.md)
