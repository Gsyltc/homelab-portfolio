---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Analyste QA, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Deux interventions humaines en Production, aucune autre

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : les cinq stages de Production sollicitent l'humain (`human_gate: granular`) pour des livrables que `human-granular-validation` revalide ensuite en entier. Deux messages pour les mêmes fichiers.
- **Technique** : `human_gate: granular` sur `terraform-configuration`, `docker-compose-creation`, `quality-assurance`, `central-quality-control` et `security-delegation`. `mode_execution_choisi` (Cadrage Step 6) est la seule source du mode `gated` / `autonome` ; seul `gated` déclenche la validation granulaire en Production.
- **Technique** : `security-delegation` Step 3 branche déjà par gravité. Constat critique, majeur ou point à décision : issue `blocked` et synthèse unique QA + sécurité à l'humain. Constats mineurs seulement : un lot de correctifs, sans question.
- **Métier** : l'humain veut intervenir sur le travail final et sur les impacts significatifs, pas sur chaque livrable intermédiaire.
- **Organisation / humain** : un mode à choisir au Cadrage, sans effet une fois la validation par livrable retirée.
- **Tension** : moins de sollicitations humaines ⇄ décision humaine explicite sur ce qui compte (impacts significatifs, travail final).

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun livrable appliqué sans validation humaine explicite | must (3) |
| CRI-002 | Aucune sollicitation redondante sur un livrable revalidé en Validation | must (3) |
| CRI-003 | Arbitrage humain explicite sur tout impact significatif relevé par la QA ou la sécurité | must (3) |
| CRI-004 | Une seule source par règle ; pas de mode sans effet | should (2) |

## Décision

Deux interventions humaines dans le parcours de Production, et aucune autre hors halt-and-ask :

1. **Validation du travail final avant dépôt et déploiement** : `human-granular-validation` (`human_gate: explicit`) reste le seul message de validation. Un message, quatre groupes de décisions (livrables, dépôt, clés Vault, intention de déploiement), sur le lot complet.
2. **Arbitrage des impacts significatifs** : `security-delegation` conserve son gate (`human_gate: granular`), ouvert **uniquement** sur constat critique, majeur ou point à décision humaine, après la synthèse unique QA + sécurité. L'humain tranche élément par élément (`Modify` / `Redo`).

Sans impact significatif, aucune question : un seul lot de correctifs par livrable, puis nouvelle revue.

3. **Aucune validation granulaire par livrable en Production** : `human_gate: none` sur `terraform-configuration`, `docker-compose-creation`, `quality-assurance` et `central-quality-control`.
4. **`mode_execution_choisi` supprimé** : Cadrage `required-parameters-collection` Step 6, sensor `required-parameters`, `gates.md` (`phase2-sortie`), `stage-protocol` § 6, `conductor`, `consumes` de `terraform-configuration` et `docker-compose-creation`. Sans validation par stage, le mode ne décrit plus rien.
5. **Halt-and-ask inchangé** : échec d'un livrable, écart bloquant, décision non cadrée. Ce sont des incidents, pas des gates de validation.
6. **Branches `n8n` et Home Assistant hors périmètre** : leur gate porte sur une action à impact, pas sur la validation d'un livrable ; `human_gate: explicit` conservé.

Inchangé : halt-and-ask et ses conditions, arrêt sécurité de `security-delegation`, plancher `renforcé` des scopes `security-patch` et `new-stack`, gate `explicit` de la Validation.

## Conséquences

### Positives

- **POS-001** : une seule validation par livraison, sur le travail final.
- **POS-002** : l'arbitrage sécurité et QA reste une décision humaine explicite, isolée des validations de routine.
- **POS-003** : un paramètre de Cadrage et un mode de comportement en moins.

### Négatives

- **NEG-001** : un défaut de conception n'apparaît qu'à la validation finale ; le correctif repasse par la Production.
- **NEG-002** : l'humain perd le suivi au fil de l'eau ; il lui reste halt-and-ask et le suivi des issues de stage.
- **NEG-003** : la suppression de `mode_execution_choisi` touche quatre fiches, un sensor, `gates.md`, `stage-protocol` et `conductor` : un lot cohérent, à livrer en une fois.
- **NEG-004** : le gate de `security-delegation` doit rester conditionnel. Ouvert sur un constat mineur, il romprait la règle des deux interventions.

## Alternatives étudiées

### ALT-001 - Aucun gate humain en Production, arbitrage rendu au seul halt-and-ask

**Raison du rejet** : un constat critique ne serait plus qu'un incident générique. L'arbitrage élément par élément et la trace de la décision humaine se perdraient.

### ALT-002 - Statu quo : `granular` sur les cinq stages et choix `gated` / `autonome`

**Raison du rejet** : deux sollicitations pour les mêmes livrables. Le mode `autonome` ne faisait que regrouper des validations que la présente décision supprime.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 |
| CRI-002 | 3 | 0 | 0 | −3 |
| CRI-003 | 3 | 0 | −3 | 0 |
| CRI-004 | 2 | 0 | +2 | −2 |
| **Total** | | **0** | **−1** | **−5** |

## Notes d'implémentation

- **IMP-001** : fiches à passer à `human_gate: none` : `terraform-configuration`, `docker-compose-creation`, `quality-assurance`, `central-quality-control`. Retirer de leur section `Sensors` la mention du gate « selon le mode d'exécution ».
- **IMP-002** : `security-delegation` conserve `human_gate: granular` et son Step 3. Reformuler `reviewer.md` § 7 : deux points d'intervention, arbitrage des impacts significatifs puis validation finale.
- **IMP-003** : à supprimer : `required-parameters-collection` Step 6 ; clé `mode_execution` du sensor `required-parameters` ; `mode_execution_choisi` de `gates.md` (`phase2-sortie`) ; mentions `gated` / `autonome` de `stage-protocol` § 6 et du `conductor`.
- **IMP-004** : remplace, dans [ADR-0082](0082-suppression-du-stage-autonomy-mode.md), la décision 2 (« le mode d'exécution reste choisi en Cadrage ») et la décision 3 (consommation de `mode_execution_choisi`), ainsi que la phrase correspondante d'[ADR-0053](0053-suppression-walking-skeleton-homelab-mode-execution-au-cadrage.md). La suppression du stage `autonomy-mode` et le halt-and-ask restent en vigueur.
- **IMP-005** : contrôler `stage_lint.py` en mode strict et consigner la livraison au CHANGELOG.

## Historique des amendements

- 2026-12-13 : décision 6 (branches `n8n` et Home Assistant hors périmètre, `explicit` conservé) précisée par l'[ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md) : les appels MCP relèvent de la phase Déploiement, après la validation granulaire. Le périmètre des branches est tranché par une décision distincte.
- 2026-12-13 : décisions 2 et 3 remplacées sur le stage porteur du gate par l'[ADR-0088](0088-synthese-et-branchement-absorbes-par-le-controle-qualite-central.md) : l'arbitrage des impacts significatifs est porté par `central-quality-control` (`granular` conditionnel), `security-delegation` passe à `none`. Les deux interventions humaines sont inchangées.
- 2026-12-13 : arbitrage resserré. La version initiale supprimait tout gate en Production. Deux interventions sont retenues : validation finale et arbitrage des impacts significatifs. Le gate de `security-delegation` est conservé, conditionnel.
- 2026-12-13 : décision 6 (branche `n8n` hors périmètre, `explicit` conservé) remplacée pour n8n par l'[ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md) : proposition en Production à `human_gate: none`, validation granulaire, application en Déploiement. La branche Home Assistant reste hors périmètre.
- 2026-12-13 : décision 6 (branche Home Assistant hors périmètre, `explicit` conservé) remplacée pour Home Assistant par l'[ADR-0109](0109-home-assistant-flux-standard-cadrage-production-validation-application.md) : proposition en Production à `human_gate: none`, validation granulaire, application en Déploiement.
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `superseded_by` vidé, le remplacement étant partiel et l'ADR restant `Accepted` (valeur retirée : ADR-0108, ADR-0109).

## Références

- **REF-001** : [ADR-0082 - Suppression du stage `autonomy-mode`](0082-suppression-du-stage-autonomy-mode.md)
- **REF-002** : [ADR-0053 - Suppression du walking skeleton et mode d'exécution au Cadrage](0053-suppression-walking-skeleton-homelab-mode-execution-au-cadrage.md)
- **REF-003** : [ADR-0068 - Revue unique QA + sécurité en fin de Production](0068-revue-unique-qa-securite-en-fin-de-production.md)
- **REF-004** : [ADR-0084 - Un seul gate léger par parcours](0084-gate-leger-unique-et-conditionnel.md)
