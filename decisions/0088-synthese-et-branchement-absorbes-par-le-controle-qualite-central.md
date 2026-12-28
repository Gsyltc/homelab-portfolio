---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Analyste QA, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# Synthèse et branchement par gravité absorbés par `central-quality-control`, scopes `stack` seulement

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : la synthèse unique QA + sécurité et le branchement par gravité sont décrits à trois endroits : `reviewer.md` (parcours de revue unique), `security-delegation` Step 3 et `central-quality-control` Step 0 et Step 2. Un changement doit être répercuté trois fois.
- **Technique** : `central-quality-control` déclare les scopes `n8n` et `home-assistant`. Ces branches autonomes n'ont ni QA ni revue sécurité : le stage n'y a rien à synthétiser.
- **Technique** : ses 9 `consumes` sont tous `required: false`. Le stage peut démarrer sans `rapport_qa` ni `controle_securite_posture`, alors que son contrôle suppose les deux revues closes.
- **Technique** : `central-quality-control` consomme `branchement_gravite_securite`, produit par `security-delegation`, pour rendre une synthèse que `security-delegation` a déjà rendue.
- **Métier** : le contrôle qualité central est le seul contrôle macro avant la validation humaine ; il doit porter la décision de passage.
- **Technique** : l'[ADR-0086](0086-deux-interventions-humaines-en-production.md) fixe deux interventions humaines en Production : arbitrage des impacts significatifs, puis validation finale. Elle porte le premier gate sur `security-delegation` et met `central-quality-control` à `none`. Or l'arbitrage suit la synthèse : si la synthèse est rendue par `central-quality-control`, chaque stage attend l'autre.
- **Tension** : un propriétaire unique de la synthèse ⇄ indépendance du jugement de posture sécurité (plancher SG-3).

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Une seule source pour la synthèse et le branchement par gravité | must (3) |
| CRI-002 | Un stage ne démarre que si ses entrées requises existent ; périmètre cohérent avec les stages producteurs | must (3) |
| CRI-003 | Garde-fous SG-1..6, plancher SG-3 et jugement de posture indépendant inchangés | must (3) |
| CRI-004 | Les deux interventions humaines de l'ADR-0086, déclenchées aux mêmes conditions | must (3) |
| CRI-005 | Branches `n8n` et Home Assistant traitées par leur propre décision | should (2) |

## Décision

Le Tech Lead rend la synthèse et le branchement depuis `central-quality-control`, qui en devient la source unique.

1. **Synthèse et branchement absorbés** : `central-quality-control` reprend de `security-delegation` la synthèse unique QA + sécurité et le branchement par gravité (Step 3). Il produit `branchement_gravite_securite`, qu'il ne consomme plus.
2. **`security-delegation` réduit au jugement de posture** : classification des constats par gravité, rapport remis au Tech Lead, production de `controle_securite_posture`. Plancher SG-3 inchangé. `human_gate: none` : le stage ne sollicite jamais l'humain.
3. **Gate d'arbitrage porté par `central-quality-control`** : `human_gate: granular`, conditionnel. Il s'ouvre uniquement sur constat critique, majeur ou point à décision humaine, après la synthèse unique ; l'humain tranche élément par élément (`Modify` / `Redo`). Sans impact significatif : un lot de correctifs, aucune question. Le gate suit la sollicitation émise, conformément à l'[ADR-0087](0087-human-gate-sollicitation-emise.md).
4. **Scopes `stack` uniquement** : `stack-update`, `new-stack`, `config-change`, `security-patch`, `infra-terraform`. `n8n` et `home-assistant` retirés des scopes, de `requires_stage` et des `consumes`.
5. **Entrées requises** : `rapport_qa` et `controle_securite_posture` passent à `required: true`. `livrable_tfvars`, `livrable_compose`, `coherence_traefik_verifiee` et `verdict_terraform` restent facultatifs : leur présence dépend du type de livrable.

Justification : une règle, un propriétaire. Le stage qui rend la décision de passage rend aussi la synthèse qui la fonde et sollicite l'humain sur ses impacts significatifs. Les deux interventions humaines de l'ADR-0086 sont inchangées ; seul le stage porteur du gate change.

## Conséquences

### Positives

- **POS-001** : la synthèse et le branchement n'existent plus qu'à un seul endroit.
- **POS-002** : `central-quality-control` ne démarre plus sans les deux rapports de revue.
- **POS-003** : un stage sans QA ni sécurité n'est plus rattaché aux branches `n8n` et Home Assistant.
- **POS-004** : `security-delegation` se limite à un jugement de posture, plus court à relire.
- **POS-005** : le gate est porté par le stage qui sollicite l'humain, sans attente circulaire entre stages.

### Négatives

- **NEG-001** : l'[ADR-0086](0086-deux-interventions-humaines-en-production.md) est remplacée sur deux points ; les fiches livrées à ce titre sont à reprendre.
- **NEG-002** : `central-quality-control` cumule synthèse, arbitrage et contrôle macro, alors que son Step 0 exige aujourd'hui une synthèse déjà close. Le Step 0 est à reformuler.
- **NEG-003** : le Tech Lead concentre la synthèse et le branchement ; l'indépendance du jugement de posture ne repose plus que sur le rapport de l'Architecte de sécurité.
- **NEG-004** : le gate de `central-quality-control` doit rester conditionnel. Ouvert sur un constat mineur, il romprait la règle des deux interventions.
- **NEG-005** : les branches `n8n` et Home Assistant perdent leur contrôle qualité central ; leur contrôle relève de la décision qui les concerne.

## Alternatives étudiées

### ALT-001 - Laisser la synthèse et le branchement dans `security-delegation`

Statu quo : `security-delegation` Step 3 reste la source, `central-quality-control` la lit.

**Raison du rejet** : la triple description subsiste et `central-quality-control` consomme un branchement qu'il n'a pas rendu.

### ALT-002 - Conserver les scopes `n8n` / `home-assistant` et les `consumes` facultatifs

Seule la synthèse est déplacée ; le périmètre et les entrées du stage ne changent pas.

**Raison du rejet** : un stage sans entrée requise démarre sans rapport de revue, et les branches autonomes n'en produisent aucun.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | 0 | −3 |
| CRI-003 | 3 | 0 | 0 | 0 |
| CRI-004 | 3 | 0 | 0 | 0 |
| CRI-005 | 2 | 0 | 0 | −2 |
| **Total** | | **0** | **−3** | **−5** |

## Notes d'implémentation

- **IMP-001** : remplace, dans l'[ADR-0086](0086-deux-interventions-humaines-en-production.md), la décision 2 (gate conditionnel porté par `security-delegation`) et la décision 3 (`central-quality-control` à `none`). Le reste de l'ADR-0086 reste en vigueur : deux interventions humaines, mêmes conditions d'ouverture, `mode_execution_choisi` supprimé. Reformuler `reviewer.md` § 7 en conséquence.
- **IMP-002** : `central-quality-control` : `human_gate: granular` conditionnel, produire `branchement_gravite_securite`, passer `rapport_qa` et `controle_securite_posture` à `required: true`, retirer `n8n-branch`, `home-assistant-branch` et leurs artefacts de `requires_stage` et `consumes`, restreindre `scopes`.
- **IMP-003** : `security-delegation` : `human_gate: none`, retirer le branchement et la synthèse du Step 3 ; ne produire que `controle_securite_posture`.
- **IMP-004** : aligner `reviewer.md` (parcours de revue unique) et `output-format` sur le nouveau propriétaire de la synthèse.
- **IMP-005** : rebrancher les consommateurs devenus orphelins : `human-granular-validation` consomme `branchement_gravite_securite` (constats mineurs listés à la validation) ; `deployment-prereqs-check` requiert `n8n-branch` et `home-assistant-branch` et consomme leurs artefacts, en attendant leur déplacement en Validation.
- **IMP-006** : contrôler `stage_lint.py` en mode strict et consigner la livraison au CHANGELOG.

## Historique des amendements

- 2026-12-13 : NEG-005 précisée par l'[ADR-0108](0108-n8n-flux-standard-cadrage-production-validation-application.md) : la branche `n8n` suit le flux standard (scopes `n8n-ecriture` et `n8n-lecture`). `central-quality-control` reste hors scopes n8n ; le contrôle repose sur le Cadrage et la validation humaine.
- 2026-12-13 : NEG-005 précisée par l'[ADR-0109](0109-home-assistant-flux-standard-cadrage-production-validation-application.md) : la branche Home Assistant suit le flux standard (scopes `home-assistant-ecriture` et `home-assistant-lecture`). `central-quality-control` reste hors scopes Home Assistant ; le contrôle repose sur le Cadrage et la validation humaine.
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `superseded_by` vidé, le remplacement étant partiel et l'ADR restant `Accepted` (valeur retirée : ADR-0108, ADR-0109).

## Références

- **REF-001** : [ADR-0068 - Revue unique QA + sécurité en fin de Production](0068-revue-unique-qa-securite-en-fin-de-production.md)
- **REF-002** : [ADR-0086 - Deux interventions humaines en Production, aucune autre](0086-deux-interventions-humaines-en-production.md)
- **REF-003** : [ADR-0087 - `human_gate` décrit la sollicitation émise par le stage](0087-human-gate-sollicitation-emise.md)
