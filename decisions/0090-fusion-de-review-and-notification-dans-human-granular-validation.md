---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Fusion de `review-and-notification` dans `human-granular-validation`

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : `review-and-notification` passe l'issue en `in_review` et demande une notification, puis `human-granular-validation` porte seul le gate. Les deux stages s'enchaînent sans autre événement entre eux.
- **Technique** : `review-and-notification` est `human_gate: none` et produit `issue_in_review` et `notification_revue_prete`. Ces deux artefacts n'ont qu'un consommateur : `human-granular-validation`.
- **Technique** : `review-and-notification` est le premier stage de la Validation. Il porte le lien avec la Production (`requires_stage`, `consumes` du contrôle central et de la revue sécurité) et le sensor `workspace-resolved`, depuis la suppression de `deployment-prereqs-check`.
- **Technique** : `human-granular-validation` est le gate décisionnel explicite et l'unique gate contraignant. Il est référencé par `file-deposit`, `kestra-deployment` et `closure`.
- **Métier** : l'humain doit être notifié et l'issue en `in_review` avant toute sollicitation.
- **Tension** : un stage par responsabilité ⇄ pas de stage sans fait nouveau.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Un stage porte un gate ou produit un fait consommé hors de lui | must (3) |
| CRI-002 | `in_review` posé et notification émise avant la sollicitation humaine | must (3) |
| CRI-003 | Garde-fous SG-1..6 et gate explicite unique inchangés | must (3) |
| CRI-004 | Peu de fiches, d'artefacts et de renvois à maintenir | should (2) |

## Décision

Fusionner `review-and-notification` dans `human-granular-validation`, qui devient le premier stage de la Validation. La fiche `review-and-notification` est supprimée.

1. **Steps** : Step 1 passe l'issue en `in_review`. Step 2 fait demander par le Tech Lead la notification « revue prête ». La soumission, la lecture des réponses, le retour en Production et le dépôt suivent, renumérotés.
2. **Dépendances** : `human-granular-validation` reprend `requires_stage: [central-quality-control, security-delegation]`, les `consumes` `controle_qualite_central_go` (requis) et `controle_securite_posture` (facultatif), et le sensor `workspace-resolved`. `Agent de notifications` rejoint `support_agents`.
3. **Artefacts** : `issue_in_review` et `notification_revue_prete` sont supprimés. `human-granular-validation` produit toujours `validation_humaine_explicite`.
4. **Gate** : `human_gate: explicit` inchangé. Le sensor `workspace-resolved` s'exécute avant la sollicitation humaine ; la notification n'est pas un gate.
5. **Retour en Production** : sur modification demandée, le stage repasse par Steps 1 et 2 (`in_review`, puis nouvelle notification) avant de soumettre la nouvelle version.

Justification : le stage supprimé ne porte aucun gate et ses deux artefacts n'ont qu'un consommateur. L'ordre reste garanti : `in_review` et notification précèdent la soumission dans le même stage.

## Conséquences

### Positives

- **POS-001** : une fiche, deux artefacts et deux dépendances de `requires_stage` en moins.
- **POS-002** : les prérequis de la Validation (contrôle central, revue sécurité, répertoire de travail) sont portés par le stage qui sollicite l'humain.
- **POS-003** : le cycle `in_review` → `in_progress` → `in_review` du retour en Production est décrit dans un seul stage, notification comprise.

### Négatives

- **NEG-001** : la fiche cumule statut, notification et gate, et s'allonge. *Mitigation* : les Steps 1 et 2 restent courts ; la fiche reste sous 500 lignes.
- **NEG-002** : `file-deposit` et `closure` référencent déjà `human-granular-validation` ; le conducteur et `stage_lint.py` sont à reprendre. *Mitigation* : `stage_lint.py` en mode strict détecte les `requires_stage` et `consumes` orphelins ; recherche d'occurrences en fin de mise en œuvre (IMP-005).
- **NEG-003** : chaque retour en Production renotifie l'humain, soit un message de plus par itération. *Mitigation* : la notification reste unique par soumission et limitée à « revue prête ».

## Alternatives étudiées

### ALT-001 - Garder deux stages

Conserver `review-and-notification` et `human-granular-validation` séparés.

**Raison du rejet** : le premier stage ne porte aucun gate et ne produit aucun fait consommé hors du second.

### ALT-002 - Fusionner dans `review-and-notification`

Absorber le gate dans `review-and-notification` et supprimer `human-granular-validation`.

**Raison du rejet** : le gate et ses quatre groupes de décisions sont référencés par `file-deposit`, `kestra-deployment`, `closure`, `output-format` et le conducteur. Le renommage ou la redirection de ces renvois coûte plus cher.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | 0 | 0 |
| CRI-003 | 3 | 0 | 0 | 0 |
| CRI-004 | 2 | 0 | −2 | −2 |
| **Total** | | **0** | **−5** | **−2** |

La référence est la décision retenue.

## Notes d'implémentation

- **IMP-001** : préalable : la suppression de `deployment-prereqs-check` (ADR-0089) est appliquée. Elle fournit les `requires_stage`, `consumes` et le sensor à reprendre.
- **IMP-002** : `human-granular-validation` : intégrer les Steps 1 et 2 de `review-and-notification`, mettre à jour `requires_stage`, `consumes`, `sensors`, `support_agents` et `produces`, retirer `issue_in_review` et `notification_revue_prete` de `consumes`, renuméroter les Steps et leurs renvois internes.
- **IMP-003** : supprimer `homelab/common/stages/validation/review-and-notification.md`.
- **IMP-004** : `conductor.md` : retirer le stage de la liste de Validation et mettre à jour le diagramme de séquence ; `output-format` : vérifier les renvois à la notification « revue prête ».
- **IMP-005** : contrôler `stage_lint.py` en mode strict et les tests. Vérifier qu'aucune occurrence de `review-and-notification`, `issue_in_review` ou `notification_revue_prete` ne reste, hors `CHANGELOG.md` et ADR historiques. Consigner la livraison au `CHANGELOG.md`.

## Références

- **REF-001** : [ADR-0018 - Adaptation du modèle conductor / stages / protocols](0018-adaptation-modele-conductor-stages-protocols-homelab.md)
