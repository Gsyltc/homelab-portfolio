---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: 2026-09-02
supersedes: ""
superseded_by: ""
---

# Scopes et axes Depth / vérification des livrables

## Status

Accepted

## Date de création

2026-09-02

## Contexte

Le principe fondateur de `docs/core-workflow.md` — « le workflow s'adapte au travail » — était énoncé mais **non outillé** : l'adaptativité reposait sur le jugement subjectif du coordinateur et des agents, sans routage déterministe ni traçabilité. L'analyse comparative avec AI-DLC 2.0 (issue parente ALI-184, cadrage ALI-185, [ADR-0001](0001-alignement-core-workflow-sur-ai-dlc-2-0.md)) a identifié deux écarts à combler au Stage 2 :

- **B** — AI-DLC formalise des scopes nommés + auto-détection par mots-clés + matrice stage × scope ; chez nous ce mécanisme était absent.
- **C** — AI-DLC sépare **Depth** (détail des artefacts) et **Test strategy** (volume de tests) en deux axes indépendants ; chez nous ils étaient mélangés (ancienne section « profondeur adaptative »).

Le dépôt de référence `awslabs/aidlc-workflows/core/scopes` définit 11 scopes (`bugfix, classic, enterprise, express, feature, infra, mvp, poc, refactor, security-patch, workshop`). Le workspace produit **majoritairement de la documentation d'architecture** (DAS, ADR, diagrammes) plutôt que du code applicatif, ce qui rend l'axe « test strategy » d'AI-DLC peu pertinent tel quel.

Les arbitrages ont été soumis à l'humain (Q-A à Q-F) et tranchés sur l'issue ALI-186.

## Critères de décision

Non consigné à la rédaction.

## Décision

**Formaliser un mécanisme de scopes et deux axes d'exécution indépendants** dans `core-workflow.md`, dans le respect des invariants de gouvernance A2A du workspace.

**Table de scopes** (arbitrage Q-A = noms anglais, `mvp` réintégré) — 8 scopes : `standard` (défaut), `feature`, `infra`, `security-patch`, `mvp`, `poc`, `express`, `enterprise`. Les scopes `bugfix`, `refactor`, `classic` et `workshop` d'AI-DLC sont écartés (peu pertinents pour un workspace d'architecture documentaire, couverts par `feature` / `express` / `standard`).

**Scope par défaut** (arbitrage Q-B) : `standard`, en l'absence de mot-clé détecté — parcours d'architecture actuel, aucune régression, compatibilité ascendante ([ADR-0002](0002-strategie-compatibilite-et-terminologie.md)).

**Matrice stage × scope** (arbitrage Q-C = matrice validée) : chaque scope active, allège, ignore ou renforce les étapes du workflow. **Affectation des agents corrigée** pour référencer les rôles plutôt que les prénoms : contrôle sécurité par l'**Architecte cybersécurité** (`security-patch` : pilote), mise à disposition des livrables par le **Gestionnaire de document**. OpenSpec (Fabien) reste conditionnel.

**Auto-détection** (arbitrage Q-D = table validée + ligne `mvp` ajoutée) : détection par mots-clés FR / EN, confirmation explicite avant démarrage, et règle de désambiguïsation par ordre de priorité : `security-patch` > `enterprise` > `infra` > `feature` > `mvp` > `poc` > `express` > `standard`.

**Deux axes indépendants** (arbitrage Q-E = validé) :

- **Depth** (détail des artefacts) : `minimal` / `standard` / `comprehensive`.
- **Niveau de vérification des livrables** (rigueur du contrôle) : `advisory` / `standard` / `renforcé`. Cet axe **remplace** l'axe « test strategy » d'AI-DLC pour la documentation d'architecture, avec **repli sur une stratégie de tests dès qu'un livrable comporte du code ou de l'IaC**.

Les deux axes sont indépendants du scope et l'un de l'autre ; chaque scope porte des **valeurs par défaut** overridables.

**Points d'override** (arbitrage Q-F = validé) : à l'invocation, à la confirmation de scope, et à un gate. **Garde-fou sécurité** : tout niveau lié à la sécurité ne peut jamais être abaissé par un override — le contrôle sécurité minimal (OWASP / STRIDE) et, pour `security-patch` / `enterprise`, le niveau de vérification `renforcé`, constituent un plancher.

**Invariants non négociables** préservés quel que soit le scope : validation humaine granulaire, ADR sur décision structurante, piste d'audit sur l'issue, contrôle sécurité minimal.

**Renforcements issus du contrôle sécurité (Architecte cybersécurité, contrôle réalisé sur commit `c542f18`)** — intégrés à la section « Scopes et axes d'exécution » avant validation finale :

- **R1** — `express` : l'allègement est réservé aux changements sans impact runtime / production ; dès qu'un `express` déploie ou effectue une action à impact (`3.x` ≠ ❌), l'étape `2.2` repasse à `✅` et la vérification à `standard` minimum.
- **R2** — `security-patch` : l'étape `1.3` couvre l'analyse d'impact / non-régression du correctif (activée, non allégée).
- **R3** — garde-fou étendu au **re-scoping** : tout changement de scope abaissant le contrôle d'un travail détecté comme sécuritaire exige une validation humaine explicite tracée.
- **R4** — `enterprise` : point de contrôle obligatoire « applicabilité des normes » (PCI DSS / GDPR / Loi 25 / LPRPDE), décision tracée en ADR y compris « aucune norme requise ».
- **R5** — `enterprise` : classification des données traitées en `1.3`, pré-requis d'activation des normes.
- **R6** — `poc` : non promouvable directement ; toute reprise re-déclenche le contrôle sécurité complet du scope cible.
- **R7** — Depth non abaissable sous `standard` sur `security-patch` / `enterprise`.
- **R8** — auto-détection = plancher : la confirmation peut monter, jamais descendre le contrôle sans validation tracée.

## Conséquences

### Positives

- **POS-001** : Adaptativité réellement outillée — routage déterministe et auditable par scope, à la place d'un principe non appliqué.
- **POS-002** : Depth et vérification pilotables séparément, sans qu'un axe ne contraigne l'autre.
- **POS-003** : Axe de vérification adapté à un workspace documentaire, tout en restant compatible avec le sens AI-DLC (stratégie de tests) dès qu'il y a du code / de l'IaC.
- **POS-004** : Garde-fou explicite empêchant l'abaissement des niveaux de sécurité par override.
- **POS-005** : Base pour les Verification gates et Sensors du stage suivant (le niveau `renforcé` les préfigure).

### Négatives

- **NEG-001** : Table de scopes, matrice et mots-clés à maintenir à jour à mesure que le workflow évolue.
- **NEG-002** : Effort de cadrage supplémentaire au démarrage (détection + confirmation du scope, choix des axes).

## Alternatives étudiées

### ALT-001 - Reprise littérale des 11 scopes AI-DLC

Adopter tels quels les 11 scopes du dépôt de référence.

**Raison du rejet** : plusieurs scopes (`bugfix`, `refactor`, `classic`, `workshop`) sont orientés développement logiciel et peu pertinents pour un workspace d'architecture documentaire ; ils alourdissent la détection sans valeur ajoutée. Sélection de 8 scopes adaptés (arbitrage Q-A).

### ALT-002 - Conserver l'axe « test strategy » d'AI-DLC tel quel

Garder un axe centré sur le volume de tests unitaires / intégration / e2e.

**Raison du rejet** : le workspace produit majoritairement de la documentation, pas du code ; l'axe « niveau de vérification des livrables » couvre le cas documentaire et se replie sur une stratégie de tests quand du code existe (arbitrage Q-E).

### ALT-003 - Overrides libres sans garde-fou sécurité

Permettre l'ajustement des deux axes dans les deux sens sans restriction.

**Raison du rejet** : un abaissement du niveau de vérification sur un scope sécuritaire (`security-patch`, `enterprise`) affaiblirait la posture de sécurité. Un plancher non abaissable est imposé (arbitrage Q-F).

## Notes d'implémentation

- **IMP-001** : Le mécanisme est documenté dans la section « Scopes et axes d'exécution » de `docs/core-workflow.md`.
- **IMP-002** : Les Verification gates et Sensors déterministes (mécanismes E / F d'AI-DLC) sont introduits à un stage ultérieur ; le niveau de vérification `renforcé` en pose le cadre advisory.
- **IMP-003** : Le passage structurel aux 5 phases AI-DLC est traité à un stage ultérieur ; la matrice s'adossera alors à la nouvelle ossature de phases.
- **IMP-004** : Contrôle sécurité (Architecte cybersécurité) réalisé sur les scopes touchant la sécurité (`security-patch`, `enterprise`, `poc`, `express`) — section validée sous réserve de R1→R3 (haute priorité) et R4→R8 (recommandés), tous intégrés. Analyse conduite sous OWASP / STRIDE (aucune norme spécifique demandée pour ce contrôle).

## Historique des amendements

- 2026-12-27 : partie « Auto-détection » remplacée par [ADR-0140](0140-scope-propose-par-classification-laya-avec-plancher.md) : le scope proposé est calculé par un script sur contrat Laya (une question par scope hors défaut), les mots-clés des fichiers de scope ne sont plus qu'un signal (seul, un doute) ; l'ordre de priorité et le défaut sont conservés ; un doute ne fait que monter le contrôle et `poc` / `express` ne sont proposés que sur un résultat sûr ; le scope retenu au gate est tracé avec la référence du commentaire de l'humain. Confirmation explicite avant démarrage, R3 et R8 inchangés (R8 est désormais porté par le script).
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : lien vers l'ADR-0001 mis à jour (fichier renommé) ; rubrique « Date de création » ajoutée (date du premier commit du fichier, 2026-09-02) ; rubrique « Critères de décision » ajoutée avec la mention « Non consigné à la rédaction ».

## Références

- **REF-001** : [ADR-0001 - Alignement de core-workflow.md sur AI-DLC 2.0](0001-alignement-core-workflow-sur-ai-dlc-2-0.md)
- **REF-002** : [ADR-0002 - Stratégie de compatibilité et terminologie](0002-strategie-compatibilite-et-terminologie.md)
- **REF-003** : [AI-DLC workflows (awslabs) — core/scopes](https://github.com/awslabs/aidlc-workflows/tree/main/core/scopes)
