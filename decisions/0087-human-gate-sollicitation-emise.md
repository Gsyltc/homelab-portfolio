---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-13"
supersedes: ""
superseded_by: ""
---

# `human_gate` décrit la sollicitation émise par le stage

## Status

Accepted

## Date de création

2026-12-13

## Contexte

- **Problème** : des stages d'exécution portent `human_gate: explicit` alors que l'accord a déjà été donné en amont. Ils n'émettent aucune sollicitation, mais gonflent le nombre de messages humains.
- **Technique** : la convention [`stage-definition`](../homelab/common/protocols/stage-definition.md) définit `human_gate` comme « gate humain applicable au stage » et le rattache à la phase. Elle ne distingue pas un gate posé par le stage d'un gate acquis en amont.
- **Technique** : `file-deposit` déclare `explicit` alors que la confirmation des chemins est donnée dans le message de `human-granular-validation`, « sans second message ». Il consomme déjà `validation_humaine_explicite` (requis).
- **Métier** : le nombre de gates humains du parcours doit refléter les messages réellement envoyés à l'humain.
- **Tension** : traçabilité du garde-fou sur les actions à impact ⇄ lecture fidèle du nombre de sollicitations.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Le nombre de gates humains égale le nombre de sollicitations émises | must (3) |
| CRI-002 | Toute action à impact reste rattachée à une autorisation humaine tracée | must (3) |
| CRI-003 | Un seul champ, une seule lecture | should (2) |
| CRI-004 | Coût de migration des fiches | nice-to-have (1) |

## Décision

`human_gate` décrit la **sollicitation que le stage émet lui-même** vers l'humain, et elle seule.

1. **Stage qui sollicite l'humain** : `human_gate` vaut `light`, `granular` ou `explicit` selon la nature de la décision demandée.
2. **Stage qui exécute une action déjà autorisée en amont** : `human_gate: none`. L'artefact d'autorisation figure dans `consumes` avec `required: true`.
3. **Plafond de phase** : la correspondance phase → gate de `stage-definition` devient un maximum. Un stage peut valoir moins que sa phase, jamais plus.
4. **Garde-fou inchangé** : une action à impact n'est exécutée que si l'artefact d'autorisation existe. L'absence de gate sur le stage ne retire pas l'autorisation, elle en déplace la trace vers `consumes`.

## Conséquences

### Positives

- **POS-001** : le nombre de gates humains lu sur les fiches correspond aux messages réellement envoyés.
- **POS-002** : la sollicitation et l'autorisation se lisent séparément : le gate dit qui est interrogé, `consumes` dit ce qui autorise.
- **POS-003** : aucun nouveau champ ni nouveau mécanisme, la règle se limite à une définition.

### Négatives

- **NEG-001** : un stage à `none` sur une action à impact ne dépend plus que de `consumes` requis. Un artefact d'autorisation mal produit laisserait l'action partir sans sollicitation.
- **NEG-002** : la force du gate ne signale plus qu'un stage agit sur un état à impact. Le lecteur doit consulter `consumes`.
- **NEG-003** : les fiches à `explicit` ou `granular` doivent être réexaminées une à une. Chaque réexamen est tranché par la décision propre au stage, pas par la présente règle.

## Alternatives étudiées

### ALT-001 - Conserver `explicit` sur les stages d'exécution

`explicit` signale que le stage agit sur un état à impact, même sans question posée.

**Raison du rejet** : le champ mesure alors une sensibilité, pas une sollicitation. Le nombre de gates humains est surévalué.

### ALT-002 - Ajouter un champ d'origine du gate (`émis` / `hérité`)

`explicit` est conservé, un second champ distingue le gate posé du gate hérité.

**Raison du rejet** : le champ répète ce que `consumes` requis exprime déjà. Deux champs à tenir cohérents pour un seul fait.

| Critère | Poids | Référence | ALT-001 | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | −3 | 0 |
| CRI-002 | 3 | 0 | 0 | 0 |
| CRI-003 | 2 | 0 | 0 | −2 |
| CRI-004 | 1 | 0 | +1 | −1 |
| **Total** | | **0** | **−2** | **−3** |

## Notes d'implémentation

- **IMP-001** : reformuler la ligne `human_gate` du tableau des champs et la règle de cohérence avec la phase dans `stage-definition` : définition « sollicitation émise », plafond de phase, cas `none` + `consumes` requis.
- **IMP-002** : aligner la ligne `human_gate` de `stage-protocol` § 6 sur la même définition.
- **IMP-003** : appliquer la convention fiche par fiche en suivant la décision propre à chaque stage. `file-deposit` est le premier cas direct : confirmation donnée en amont, `consumes` requis déjà présent.
- **IMP-004** : vérifier `stage_lint.py` en mode strict après chaque fiche modifiée ; consigner la livraison au CHANGELOG.

## Historique des amendements

- 2026-12-13 : plafond `granular` admis en Déploiement pour `rules-capitalization` ([ADR-0106](0106-capitalisation-des-regles-stage-dedie.md)).
- 2026-12-13 : plafond de phase complété par l'[ADR-0091](0091-phase-deploiement-distincte-de-la-validation.md) : la phase Déploiement vaut `none` par défaut, plafond `explicit` pour `kestra-deployment`.

## Références

- **REF-001** : [Convention `stage-definition`](../homelab/common/protocols/stage-definition.md)
- **REF-002** : [ADR-0084 - Un seul gate léger par parcours](0084-gate-leger-unique-et-conditionnel.md)
