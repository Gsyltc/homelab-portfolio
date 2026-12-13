---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Analyste QA, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Voies de Production : `compose-terraform`, `compose`, `terraform`

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `quality-assurance`, `security-delegation` et `central-quality-control` listent en conjonction `terraform-configuration` et `docker-compose-creation` dans `requires_stage`. Or chacun de ces deux stages est inactif sur un scope : `docker-compose-creation` sous `infra-terraform`, `terraform-configuration` sous `config-change`. C'est le défaut que l'[ADR-0098](0098-voies-exclusives-requires-stage-any-of.md) a corrigé pour `closure`.
- **Technique** : les livrables (`livrable_tfvars`, `livrable_compose`) sont `required: false` dans les trois stages. Le graphe est faux sur deux scopes, et rien n'exprime quel livrable est attendu sur quel scope.
- **Technique** : les `scopes` des trois stages sont `stack-update`, `new-stack`, `config-change`, `security-patch` et `infra-terraform`. Les deux producteurs se partagent ces scopes : les deux sous `stack-update`, `new-stack` et `security-patch` ; compose seul sous `config-change` ; Terraform seul sous `infra-terraform`.
- **Technique** : `stage_lint.py` lit `requires_stage_any_of` et `required_on` (ADR-0098) : aucun changement de lint ni de champ.
- **Métier** : aucun changement de comportement sous `stack-update`, `new-stack` et `security-patch`.
- **Tension** : graphe exact par scope ⇄ tolérance des stages conditionnels déjà documentée dans les fiches.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | La dépendance est exacte sur chaque scope de Production | must (3) |
| CRI-002 | Aucun nouveau champ ni changement de lint | should (2) |
| CRI-003 | Aucun changement de comportement sous les scopes à deux livrables | must (3) |
| CRI-004 | Coût de migration faible | nice-to-have (1) |

## Décision

Les trois stages de revue de la Production déclarent des voies exclusives selon les livrables produits (`requires_stage_any_of`, ADR-0098). L'obligation de chaque livrable est portée par `required_on`.

1. **Voies** :

   | Voie | Scopes | Stages producteurs requis |
   | --- | --- | --- |
   | `compose-terraform` | `stack-update`, `new-stack`, `security-patch` | `terraform-configuration`, `docker-compose-creation` |
   | `compose` | `config-change` | `docker-compose-creation` |
   | `terraform` | `infra-terraform` | `terraform-configuration` |

2. **`quality-assurance` et `security-delegation`** : `requires_stage` vide, les trois voies déclarées.
3. **`central-quality-control`** : `requires_stage: [quality-assurance, security-delegation]`, les trois voies déclarées.
4. **Obligation par voie** : `livrable_tfvars` en `required_on: [compose-terraform, terraform]`, `livrable_compose` en `required_on: [compose-terraform, compose]`, dans les trois stages.
5. **Source unique** : le tableau des voies vit dans `scopes-and-axes.md` ; les trois fiches y renvoient. `stage-definition.md` ne gagne aucun champ : une ligne rappelle que les voies peuvent suivre un jeu de scopes.
6. **Hors périmètre** : `terraform-configuration` et `docker-compose-creation` restent inchangés. Les voies des branches `n8n` et Home Assistant relèvent d'une autre décision. `stage_lint.py` reste inchangé.

Justification : la voie réutilise le mécanisme de l'ADR-0098 sans champ nouveau. Un livrable absent sur sa voie arrête le consommateur au lieu d'être toléré.

## Conséquences

### Positives

- **POS-001** : le graphe de dépendance est exact sous les cinq scopes de Production.
- **POS-002** : un livrable attendu et absent arrête la revue et le contrôle central, au lieu d'être toléré.
- **POS-003** : aucun changement de comportement sous `stack-update`, `new-stack` et `security-patch`.
- **POS-004** : aucun champ ni règle de lint ajoutés.

### Négatives

- **NEG-001** : trois voies à maintenir dans trois fiches. *Mitigation* : tableau unique dans `scopes-and-axes.md`, contrôle `voie-invalide`.
- **NEG-002** : une nouvelle voie de livrable exige de modifier les trois fiches. *Mitigation* : le lint signale tout écart de producteur.

## Alternatives étudiées

### ALT-001 - Statu quo documenté

Conserver la conjonction et tolérer l'inactivité d'un stage conditionnel dans les fiches.

**Raison du rejet** : le graphe reste faux sur deux scopes ; aucun contrôle ne détecte un livrable manquant.

| Critère | Poids | Référence | ALT-001 |
| --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 |
| CRI-002 | 2 | 0 | 0 |
| CRI-003 | 3 | 0 | 0 |
| CRI-004 | 1 | 0 | +1 |
| **Total** | | **0** | **−2** |

La référence est la décision retenue.

## Notes d'implémentation

- **IMP-001** : front-matter de `quality-assurance`, `security-delegation` et `central-quality-control` ; renvoi vers le tableau des voies dans chaque fiche.
- **IMP-002** : `homelab/common/protocols/scopes-and-axes.md` (tableau des voies) et `homelab/common/protocols/stage-definition.md` (une ligne).
- **IMP-003** : consigner au `CHANGELOG.md`. `stage_lint.py --workflow homelab --strict` et tests sans écart.

## Références

- **REF-001** : [ADR-0098](0098-voies-exclusives-requires-stage-any-of.md) - Voies exclusives : `requires_stage_any_of`
- **REF-002** : [ADR-0097](0097-paralleles-declares-autorises-dans-une-etape.md) - Parallèles déclarés autorisés dans une étape
- **REF-003** : [ADR-0101](0101-voies-completes-closure-et-kestra-deployment.md) - Voies complètes de `closure` et `kestra-deployment`
