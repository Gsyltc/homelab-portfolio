---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Expert n8n, Expert Home Assistant
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: ""
superseded_by: ""
---

# Domaine à arbitrer : deux présentations dans un seul gate léger

## Status

Accepted

## Date de création

2026-12-14

## Contexte

- **Problème** : une demande ambiguë (aucune plateforme nommée) laisse le domaine `n8n` ou `home-assistant` à trancher par l'humain au gate léger. La documentation du flux ou de l'élément et la détection du scope s'exécutent alors après ce gate, alors que `intent-scope-approval` les requiert pour ses lignes de flux, d'élément et de scope.
- **Technique** : le gate léger est unique par parcours. Une ligne dépend d'entrées produites avant sa présentation. Sans domaine, `scope-detection` ne produit ni scope ni axes.
- **Technique** : [ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md) et [ADR-0109](0109-home-assistant-flux-standard-cadrage-production-validation-application.md) écrivent « le stage s'exécute après ce gate, sans ligne de flux (ou d'élément) ». Les lignes de flux, d'élément et de scope ne peuvent donc pas être présentées dans ce cas.
- **Métier** : aucune question hors gate, aucune supposition sur le domaine, aucune lecture MCP par le Tech Lead.
- **Tension** : un seul gate léger ⇄ des lignes qui dépendent de la réponse à la ligne de domaine.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque ligne du gate a ses entrées produites avant sa présentation, sur tous les chemins | must (3) |
| CRI-002 | Un seul gate léger par parcours, aucune question hors gate | must (3) |
| CRI-003 | La demande ambiguë est traitée, pas abandonnée | should (2) |
| CRI-004 | Coût de modification faible | nice-to-have (1) |

## Décision

Le gate léger de la demande ambiguë est présenté en deux temps, dans le même gate.

1. Première présentation : la ligne de domaine seule.
2. Réponse : le domaine tranché est consigné (`routage_domaine_decide`) et l'étiquette de domaine posée.
3. Après la réponse, dans cet ordre : détection du scope sous le domaine tranché, puis documentation du flux ou de l'élément. `scope-detection` ne produit ni scope ni axes tant que le domaine est à arbitrer.
4. Seconde présentation, même gate, sans nouveau gate : les lignes d'intention, de scope et axes, de flux ou d'élément sont réévaluées sur les artefacts produits. Les lignes décision sont validées séparément (Keep / Modify / Redo), les autres sont des paramètres déduits. Sans ligne décision restante, les éléments déduits sont consignés pour le Cadrage.
5. Un Modify ou Redo de la ligne de domaine reprend à la première présentation.
6. Exception de graphe : le front-matter de `intent-scope-approval` déclare l'ordre nominal (documentation avant le gate). La première présentation d'un domaine à arbitrer précède les stages de documentation : exception unique, écrite dans la fiche. `intent-scope-approval` produit `routage_domaine_decide` dans ce cas seulement ; `domain-triage` le produit dans les autres.

Justification : chaque ligne est présentée avec ses entrées, le gate reste unique et la demande n'est pas abandonnée.

## Conséquences

### Positives

- **POS-001** : sur tous les chemins (domaine détecté, tranché par le triage, tranché par l'humain), chaque ligne a ses entrées avant sa présentation.
- **POS-002** : aucune question hors gate, aucun domaine supposé.
- **POS-003** : la documentation lit le MCP du seul domaine tranché.

### Négatives

- **NEG-001** : l'humain répond deux fois dans ce cas. *Mitigation* : la première présentation ne porte qu'une ligne ; le cas reste rare (aucune plateforme nommée).
- **NEG-002** : la documentation du flux ou de l'élément est lue avant la validation du scope et de l'intention. *Mitigation* : lecture seule, sans effet sur la plateforme.
- **NEG-003** : `intent-scope-approval` décrit deux présentations, donc un chemin de plus à relire. *Mitigation* : un test fige l'ordre.
- **NEG-004** : le graphe déclaré (`requires_stage_any_of`) ne décrit pas l'ordre réel du cas à arbitrer ; `routage_domaine_decide` a deux producteurs. *Mitigation* : l'exception est écrite dans la fiche et figée par un test ; le lint ne la contrôle pas.

## Alternatives étudiées

### ALT-001 - Second passage du stage limité aux lignes restantes

Un second passage de `intent-scope-approval` porte les lignes restantes après la documentation.

**Raison du rejet** : deux gates par parcours, contre la règle du gate léger unique.

### ALT-002 - Refuser le cas non tranché

Arrêt de la demande ; l'humain précise le domaine sur l'issue.

**Raison du rejet** : la question est posée hors gate et la demande est abandonnée au lieu d'être traitée.

### ALT-003 - Scinder `intent-scope-approval` en deux stages

Un stage porte la ligne de domaine, un second les lignes restantes, chacun avec ses `requires_stage`.

**Raison du rejet** : deux gates par parcours (règle du gate léger unique), un stage et un artefact de plus, et la scission ne sert que le cas rare du domaine à arbitrer.

| Critère | Poids | Référence | ALT-001 | ALT-002 | ALT-003 |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | −3 | −3 | −3 |
| CRI-003 | 2 | 0 | 0 | −2 | 0 |
| CRI-004 | 1 | 0 | −1 | +1 | −1 |
| **Total** | | **0** | **−4** | **−4** | **−4** |

La référence est la décision retenue.

## Notes d'implémentation

- **IMP-001** : `intent-scope-approval` (Steps 1 à 3, production de `routage_domaine_decide`), `scope-detection` (Step 1), `n8n-documentation` et `home-assistant-documentation` (condition, Step 1), `domain-triage` (Steps 3 et 4).
- **IMP-002** : amender par ajout à l'historique l'ADR-0108 et l'ADR-0109 (domaine tranché au gate léger).
- **IMP-003** : `stage_lint.py --strict` et tests sans écart ; test de non-régression sur l'ordre des deux présentations.

## Références

- **REF-001** : [ADR-0079 - Domaine détecté en Initialisation, routé en Idéation](0079-domaine-detecte-en-initialisation-route-en-ideation.md)
- **REF-002** : [ADR-0108 - n8n : flux standard, du triage au déploiement](0108-n8n-flux-standard-cadrage-production-validation-application.md)
- **REF-003** : [ADR-0109 - Home Assistant : flux standard, du triage au déploiement](0109-home-assistant-flux-standard-cadrage-production-validation-application.md)
