---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab (revue obligatoire)
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-12"
supersedes: ""
superseded_by: ""
---

# Suppression du stage `autonomy-mode`

## Status

Accepted

## Date de création

2026-12-12

## Contexte

- **Problème** : le mode d'exécution est choisi en Cadrage ([ADR-0053](0053-suppression-walking-skeleton-homelab-mode-execution-au-cadrage.md)). Le stage de Production `autonomy-mode` ne fait qu'appliquer cette réponse et porte la règle d'arrêt. Il ajoute un stage et un artefact (`mode_execution_applique`) sans décision.
- **Technique** : `terraform-configuration` et `docker-compose-creation` attendent ce stage. La règle d'arrêt (halt-and-ask) existe déjà dans `stage-protocol.md`.
- **Organisation / humain** : décision Q17 du Responsable de la plateforme.
- **Tension** : un stage de moins ⇄ aucune règle d'arrêt ne doit se perdre.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Halt-and-ask, réversibilité et validation choix par choix inchangés | must |
| CRI-002 | Plancher `renforcé` des scopes `security-patch` et `new-stack` inchangé | must |
| CRI-003 | Une seule source par règle | should |

## Décision

1. Le stage `autonomy-mode` est **supprimé**.
2. **Le mode d'exécution reste choisi en Cadrage**, dans `required-parameters-collection` : options `gated` (défaut) et autonome jusqu'au prochain point de synchronisation, « pas de réponse ⇒ gated », nouvelle question à chaque lot. Cette fiche devient la source unique.
3. Les stages de Production consomment `mode_execution_choisi` directement.
4. **La règle d'arrêt rejoint `stage-protocol.md`** (halt-and-ask), sans perte. Elle s'applique dans les deux modes :
   - échec ou impossibilité d'un livrable ;
   - écart ou contrôle de sécurité requis, dont l'arrêt sécurité de `security-delegation` ;
   - gate ou sensor en écart, bloquant ou `⛔ indisponible` ;
   - décision structurante nouvelle non cadrée ;
   - action à impact ou destructive (dépôt, Kestra, n8n, Home Assistant) : jamais autonome ;
   - `security-patch` et `new-stack` : plancher `renforcé` et halt-and-ask sécurité pleins ;
   - retour en gated possible à tout point de synchronisation.

Inchangé : la validation humaine granulaire finale, toujours posée, choix par choix ; le sensor `required-parameters` contrôle `mode_execution`.

## Conséquences

### Positives

- **POS-001** : un stage et un artefact de moins ; la Production démarre sans attendre un stage sans décision.
- **POS-002** : la règle d'arrêt a une source unique.

### Négatives

- **NEG-001** : la règle d'arrêt est lue par tous les stages via le protocole, pas par un stage dédié ; une omission lors du déplacement abaisserait un garde-fou. Atténuation : relecture de sécurité et comparaison avant et après.

## Alternatives étudiées

### ALT-001 - Conserver le stage

**Raison du rejet** : il ne décide rien et retarde la Production.

### ALT-002 - Placer la règle d'arrêt dans chaque stage de Production

**Raison du rejet** : duplication ; une seule source suffit.

## Notes d'implémentation

- **IMP-001** : remplace, dans [ADR-0053](0053-suppression-walking-skeleton-homelab-mode-execution-au-cadrage.md), la phrase « restent définies dans `autonomy-mode` (source unique) » (décision 2), la décision 3 (application du mode par `autonomy-mode`, artefact `mode_execution_applique`) et, dans la décision 4, la consommation de `mode_execution_applique`. La suppression du walking skeleton et la question posée au Cadrage restent en vigueur.
- **IMP-002** : remplace, dans [ADR-0017](0017-passage-5-phases-et-mode-autonomie-homelab.md), la place du mode d'autonomie dans un stage de Production ; les règles de ce mode (aucune action à impact en autonomie, réversibilité, plancher sécurité) sont inchangées.
- **IMP-003** : la PR cite une comparaison ligne à ligne, avant et après, du texte d'`autonomy-mode` (Steps 1 et 2) et de `stage-protocol.md`. Aucune règle d'arrêt ne disparaît.
- **IMP-004** : revue de l'Architecte de sécurité Homelab.

## Historique des amendements

- 2026-12-12 : revue de l'Architecte de sécurité Homelab. Premier avis `NEEDS_CHANGES` : la règle d'arrêt ne reprenait pas tout `autonomy-mode`. Liste complète inscrite en décision 4 ; second avis `OK`, sous condition : la comparaison de l'IMP-003 est jointe à la PR et `stage-protocol.md` contient toute la liste.

## Références

- **REF-001** : [ADR-0053 - Suppression du walking skeleton](0053-suppression-walking-skeleton-homelab-mode-execution-au-cadrage.md)
- **REF-002** : [ADR-0017 - Passage à 5 phases](0017-passage-5-phases-et-mode-autonomie-homelab.md)
- **REF-003** : [ADR-0078 - Rôles de phase](0078-roles-de-phase-observer-quoi-comment.md)
