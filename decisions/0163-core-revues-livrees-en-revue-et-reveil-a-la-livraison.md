---
auteurs: Sylvain Goubaud
parties_prenantes: Architecture Solution & Intégration, Reviewer de cohérence, Reviewer de sécurité
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-29"
supersedes: "0117, 0129"
superseded_by: ""
---

# core : revues livrées en revue et réveil du coordinateur à la livraison

## Status

Accepted

## Date de création

2026-12-29

## Contexte

- **Problème** : le contrôle final et la revue ciblée de la proposition ne réveillent le coordinateur que si chaque reviewer clôt sa tâche.
- **Technique** : la plateforme d'exécution (Multica 0.18.0 et suivantes) sait réveiller le responsable quand toutes les sous-tâches sont livrées, une tâche en revue comptant comme livrée.
- **Technique** : ce mode est un réglage de l'espace de travail, inactif par défaut sur un espace existant et modifiable seulement dans l'interface.
- **Technique** : une étape ne démarre toujours qu'à la clôture de la précédente.
- **Métier** : ne plus voir un flux arrêté faute de réveil.
- **Tension** : un statut qui montre ce qui reste à exploiter ⇄ une dépendance à un réglage.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun flux arrêté faute de réveil | 3 |
| CRI-002 | Un statut de tâche qui dit si le rapport est exploité | 2 |
| CRI-003 | Indépendance vis-à-vis d'un réglage de la plateforme | 1 |

## Décision

Le réveil du coordinateur vient de la livraison des revues. La règle vaut pour le contrôle final et la revue ciblée de la proposition.

- **Fin de revue** : le reviewer joint son rapport et passe sa tâche en revue, sans mention ni commentaire.
- **Réveil** : la plateforme réveille le coordinateur une fois, quand plus personne ne travaille sur une sous-tâche.
- **Clôture** : le coordinateur clôt les tâches de revue après avoir lu les rapports. La nouvelle revue après correctifs rouvre les mêmes tâches.
- **Revue arrêtée sans rapport** : elle est relancée une fois, puis l'humain est interrogé.
- **Prérequis** : avant d'ouvrir des revues, le coordinateur vérifie le réglage de l'espace de travail et s'arrête s'il manque.
- **Productions** : elles sont closes avant l'ouverture des revues ; le coordinateur clôt celles remises en revue.

Restent inchangés : les deux revues indépendantes, la synthèse unique, la revue de sécurité systématique et les revues d'ADR, retournées à leur auteur.

## Conséquences

### Positives

- **POS-001** : Une revue reste visible tant que son rapport n'est pas exploité.
- **POS-002** : Le reviewer suit le statut que la plateforme lui propose par défaut.

### Négatives

- **NEG-001** : Sans le réglage, une revue livrée ne réveille personne.
  - Mitigation : Vérification du réglage avant l'ouverture des revues.
- **NEG-002** : Un réglage propre à une tâche parente prime sur celui de l'espace de travail et échappe à la vérification.
  - Mitigation : Aucun réglage de réveil n'est posé sur une tâche parente.
- **NEG-003** : Le réglage vaut pour tout l'espace de travail : une autre tâche remise en revue avec mention peut réveiller une fois de plus.
  - Mitigation : Aucun commentaire sans nouvelle action.

## Alternatives étudiées

### ALT-001 - Clôture de la tâche par le reviewer

La tâche de revue est close à la remise et la clôture déclenche la jointure.

**Raison du rejet** : Une revue close peut avoir un rapport pas encore lu, et le reviewer doit écarter le statut proposé par la plateforme.

### ALT-002 - Règle de réveil posée par le coordinateur

Le coordinateur crée à chaque ouverture une règle qui attend le statut en revue de chaque tâche.

**Raison du rejet** : Règles à créer et retirer à chaque passe, avec un réveil par tâche.

| Critère | Poids | Référence (ALT-001) | ALT-002 | Décision |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 |
| CRI-002 | 2 | 0 | +2 | +2 |
| CRI-003 | 1 | 0 | 0 | -1 |
| **Total** | | **0** | **+2** | **+1** |

## Notes d'implémentation

- **IMP-001** : protocole de plateforme : jointure d'étape, clôture, réveil, vérification de `settings.system_wakeup_child_done_timing = delivered`.
- **IMP-002** : protocoles de revue et de cycle de livrable, conducteur, et déroulés du contrôle final et de la revue ciblée.
- **IMP-003** : définitions des deux reviewers, puis resynchronisation.
- **IMP-004** : entrées datées dans l'historique des amendements d'ADR-0117 et d'ADR-0129 nommant les parties remplacées ; entrée CHANGELOG.
- **IMP-005** : ne livrer qu'avec la plateforme en 0.18.0 ou plus et le réglage « Une fois toutes livrées » actif.

## Historique des amendements

- 2026-12-29 : « Revue arrêtée sans rapport » couvre toute revue sans rapport joint, qu'elle soit arrêtée ou passée en revue. Elle n'est pas rendue : relance une fois, puis l'humain est interrogé.

## Références

- **REF-001** : [ADR-0117 - Contrôle final unique](0117-controle-final-unique-et-revue-securite-adaptee-des-adr.md) — remplace (clôture par le reviewer et jointure à la clôture)
- **REF-002** : [ADR-0129 - Revues de sécurité sur impact critique](0129-revues-de-securite-fondees-sur-limpact-critique-et-impacts-avant-la-proposition.md) — remplace (tâche de la revue ciblée close à la remise)
- **REF-003** : [Versions de Multica](https://github.com/multica-ai/multica/releases)
