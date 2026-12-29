---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab, Analyste QA, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-29"
supersedes: "0068, 0160"
superseded_by: ""
---

# homelab : revues livrées en revue et réveil du coordinateur à la livraison

## Status

Accepted

## Date de création

2026-12-29

## Contexte

- **Problème** : une revue doit être close par son reviewer pour réveiller le coordinateur, et des mentions de rappel compensent les cas où la clôture ne réveille personne.
- **Technique** : la plateforme d'exécution (Multica 0.18.0 et suivantes) sait réveiller le responsable quand toutes les sous-tâches sont livrées, une tâche en revue comptant comme livrée.
- **Technique** : ce mode est un réglage de l'espace de travail, inactif par défaut sur un espace existant et modifiable seulement dans l'interface.
- **Technique** : une étape ne démarre toujours qu'à la clôture de la précédente.
- **Métier** : ne plus voir un flux arrêté faute de réveil.
- **Tension** : un statut qui montre ce qui reste à exploiter ⇄ une dépendance à un réglage.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun flux arrêté faute de réveil | 3 |
| CRI-002 | Peu de mécanismes à appliquer par les reviewers | 2 |
| CRI-003 | Indépendance vis-à-vis d'un réglage de la plateforme | 1 |

## Décision

Le réveil du coordinateur vient de la livraison des revues. La règle vaut pour les revues des livrables et les revues d'ADR de service.

- **Fin de revue** : le reviewer joint son rapport, puis passe sa tâche en revue, ou en bloqué sur écart critique ou majeur. Il ne mentionne ni ne commente.
- **Revue d'ADR de service** : toujours en revue, jamais bloquée.
- **Réveil** : la plateforme réveille le coordinateur une fois, quand plus personne ne travaille sur une sous-tâche.
- **Clôture** : le coordinateur clôt chaque tâche de revue après avoir lu son rapport. Une tâche bloquée est close par lui quand l'écart est levé.
- **Revue arrêtée sans rapport** : elle est relancée une fois, puis l'humain est interrogé.
- **Prérequis** : avant d'ouvrir des revues, le coordinateur vérifie le réglage de l'espace de travail et s'arrête s'il manque.
- **Production** : les tâches restent closes à la remise, avec rappel du coordinateur, sinon l'étape de revue ne démarre pas.

Restent inchangés : les gravités, l'arrêt avec question à l'humain sur écart grave, les corrections dans les tâches existantes, la passe de revue unique et la synthèse unique.

## Conséquences

### Positives

- **POS-001** : Un seul réveil, sans mention de rappel ni ordre d'écriture à respecter par les reviewers.
- **POS-002** : Une revue reste visible tant que son rapport n'est pas exploité.
- **POS-003** : Le reviewer suit le statut que la plateforme lui propose par défaut.

### Négatives

- **NEG-001** : Sans le réglage, une revue livrée ne réveille personne.
  - Mitigation : Vérification du réglage avant l'ouverture des revues.
- **NEG-002** : Un réglage propre à une tâche parente prime sur celui de l'espace de travail et échappe à la vérification.
  - Mitigation : Aucun réglage de réveil n'est posé sur une tâche parente.
- **NEG-003** : Le réglage vaut pour tout l'espace de travail : une autre tâche remise en revue avec mention peut réveiller une fois de plus.
  - Mitigation : Aucun commentaire sans nouvelle action.
- **NEG-004** : La clôture d'une tâche auparavant bloquée peut déclencher un réveil sans objet.

## Alternatives étudiées

### ALT-001 - Clôture par le reviewer, complétée par des mentions

La tâche de revue est close à la remise et les reviewers rappellent le coordinateur sur écart grave.

**Raison du rejet** : Le réveil dépend d'un ordre d'opérations que chaque reviewer doit respecter.

### ALT-002 - Règle de réveil posée par le coordinateur

Le coordinateur crée à chaque ouverture une règle qui attend le statut en revue de chaque tâche.

**Raison du rejet** : Règles à créer et retirer à chaque passe, avec un réveil par tâche.

| Critère | Poids | Référence (ALT-001) | ALT-002 | Décision |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | +3 |
| CRI-002 | 2 | 0 | 0 | +2 |
| CRI-003 | 1 | 0 | 0 | -1 |
| **Total** | | **0** | **0** | **+4** |

## Notes d'implémentation

- **IMP-001** : protocole de plateforme : statut en revue (travail remis, à relire avant clôture), jointure d'étape, clôture, réveil, vérification de `settings.system_wakeup_child_done_timing = delivered`.
- **IMP-002** : protocole de revue : fin de revue, retrait des mentions de rappel, de la règle de la revue voisine et de l'ordre imposé, relance d'une revue sans rapport.
- **IMP-003** : protocoles de cycle de statut, de sécurité et de format de rapport, conducteur, et déroulés des revues, de leur synthèse et de la revue d'ADR de service.
- **IMP-004** : retirer des définitions des deux reviewers la priorité sur la consigne de statut de la plateforme, puis les resynchroniser.
- **IMP-005** : entrées datées dans l'historique des amendements d'ADR-0068 et d'ADR-0160 nommant les parties remplacées ; entrée CHANGELOG.
- **IMP-006** : ne livrer qu'avec la plateforme en 0.18.0 ou plus et le réglage « Une fois toutes livrées » actif.

## Références

- **REF-001** : [ADR-0068 - Revue unique QA et sécurité](0068-revue-unique-qa-securite-en-fin-de-production.md) — remplace (clôture par le reviewer, réveil à la clôture, statut de remise des revues)
- **REF-002** : [ADR-0160 - Arrêt sur écart grave](0160-ecarts-graves-rappels-et-corrections-dans-les-taches-existantes.md) — remplace (statut de fin de revue et rappels des reviewers)
- **REF-003** : [Versions de Multica](https://github.com/multica-ai/multica/releases)
