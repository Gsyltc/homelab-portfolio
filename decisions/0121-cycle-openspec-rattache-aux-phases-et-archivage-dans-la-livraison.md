---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-17"
supersedes: ""
superseded_by: ""
---

# Cycle OpenSpec rattaché aux phases, spec validée avant l'ADR, archivage dans la livraison

## Status

Accepted

## Date de création

2026-12-17

## Contexte

- **Problème** : les temps du cycle OpenSpec (détecter, charger le contexte, proposer, appliquer, valider, archiver) sont dispersés. La proposition est le Step 3.0 du stage le plus long de l'Inception ; la passation de la Construction refait après coup ce que `tasks.md` donne dès l'Inception ; sans déploiement, l'archivage n'a jamais lieu et les specs vivantes ne sont pas mises à jour.
- **Technique** : l'intention OpenSpec est aujourd'hui la ligne 1 du gate de l'ADR ; le flux sans ADR valide la spec au gate de Construction, donc après la production des livrables. Sous `express` et `poc`, aucun stage actif n'héberge la proposition.
- **Technique** : la règle d'activation lit la description du projet puis le `README.md` du projet ; les agents ne lisent pas le README.
- **Technique** : le verdict d'impact structurant (ADR nécessaire) est posé en Inception, après le gate léger, alors que l'humain doit connaître l'intention dès la demande.
- **Métier** : l'humain veut que chaque temps OpenSpec ait un lieu unique, que la spec soit validée avant toute production, que les tâches portent les travaux, et que tout ce qui touche OpenSpec soit fait par l'agent OpenSpec.
- **Organisation / humain** : le workflow doit rester neutre vis-à-vis de la plateforme d'exécution.
- **Tension** : moins d'interventions humaines ⇄ une spec validée avant l'ADR qui en dépend.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Chaque temps OpenSpec dans une seule phase, sans doublon | must |
| CRI-002 | Spec validée ligne par ligne avant toute production et avant l'ADR | must |
| CRI-003 | Tout ce qui touche OpenSpec est fait par l'agent OpenSpec | must |
| CRI-004 | Specs vivantes à jour sans déploiement | should |
| CRI-005 | Peu d'interventions humaines | should |
| CRI-006 | Texte neutre vis-à-vis de la plateforme | should |

## Décision

Chaque temps OpenSpec est rattaché à la phase dont c'est le rôle. La spec est validée avant l'ADR ; les tâches de la spec portent les travaux.

1. **Rattachement par phase**
   - Détecter : Initialization. Contexte : Ideation. Proposer et valider : Inception. Appliquer : Construction. Contrôler : contrôle final. Archiver : livraison, ou Operation avec déploiement.
2. **Détecter** : `project-bootstrap` lit l'activation (Step 3b, à côté de Git) dans la description du projet seule ; le `README.md` sort de la règle. Les autres sources reconnues restent : étiquette de l'issue, demande explicite. `project-bootstrap` produit `verdict_methodologie` ; `intake-framing` ne le lit plus.
3. **Verdict d'ADR dès la demande** : `scope-definition` pose le verdict d'impact structurant (ADR nécessaire) avec les capacités touchées. C'est un simple Oui / Non, sans détail ; le gate léger l'affiche avec l'intention et le périmètre. Le cadrage (`intake-framing`) en porte le détail (décisions concernées, justification) et peut relever le verdict ; l'abaisser exige l'humain.
4. **Contexte (Ideation)** : nouveau stage `openspec-context`, conditionnel (OpenSpec actif), mené par l'OpenSpec Expert, sans gate. Lecture seule : l'index des capacités, puis les seules specs recoupées par l'intention. Sortie `capacites_touchees` (nouvelle ou modifiée, « à confirmer » en cas de doute). Sous `express` et `poc` : index seul.
5. **Proposer (Inception)** : nouveau stage `openspec-proposal`, après `requirements-analysis`, actif sous les huit scopes, mené par l'OpenSpec Expert : `proposal`, `design`, `tasks`, deltas EARS, chacun rattaché à ses `BA-…` / `EX-…`. `tasks.md` liste les travaux nécessaires, rangés par groupes de tâches liées. Sous `express` et `poc` : minimal.
6. **Valider la spec** : `openspec-proposal` porte un gate granulaire, ligne par ligne (Keep / Modify / Redo), avant l'ADR. Sous `express` et `poc`, sans gate d'Inception, la spec est la première ligne du gate unique de Construction.
7. **Avec ADR** : après la validation de la spec, l'ADR est créée en `Proposed` ; sa rédaction et ses revues se font sur l'ADR elle-même. Son acceptation est un gate humain (celui de `design-and-decisions`), pas une tâche. Les livrables ne sont produits qu'après l'acceptation. ADR refusée : la spec est archivée sans fusion des deltas.
8. **Choix de conception** : le cadrage porte tous les choix de conception, avec ou sans OpenSpec, et il est gaté avant la Construction. Ceux de la spec sont validés au gate de la spec (`design.md`). `design-and-decisions` présente à son gate les choix non couverts par la spec ; sans ADR, aucun choix restant ⇒ pas de gate. OpenSpec désactivé : gate de `design-and-decisions` inchangé.
9. **Appliquer (Construction)** : une unité de travail, et une issue, par groupe de tâches liées d'un même spécialiste. L'OpenSpec Expert range les tâches de `tasks.md` en sections par groupe (même spécialiste, même capacité ou même document, tâches qui s'enchaînent) ; le gate de la spec valide ce rangement. Chaque issue cite les identifiants des tâches qu'elle porte ; le spécialiste coche les tâches du groupe. Production selon les notes d'implémentation de l'ADR quand il y en a une. Le découpage ne repose plus sur le Step 3.0 de `deliverables-breakdown`, retiré.
10. **Contrôler** : le sensor `openspec-valide` (advisory, parsing statique) remplace l'attestation manuelle. Il vérifie les fichiers du change, `SHALL` ou `MUST`, `#### Scenario:`, un renvoi `BA-…` par requirement, et la cohérence des requirements `MODIFIED` / `REMOVED` / `ADDED` avec les specs vivantes. L'OpenSpec Expert le lance en fin de proposition et au contrôle final, et corrige le change. Pas de hook d'écriture. `consolidation-handoff` perd ses Steps 2 à 5 et redevient une validation.
11. **Archiver** : avec déploiement, règle inchangée (après déploiement validé). Sans déploiement : l'OpenSpec Expert fusionne les deltas et déplace le change ; ce changement est le dernier commit de la livraison (hors Git : inclus dans l'archive livrée), annoncé au gate unique. Approbation ≠ archivage.
12. **Rôles** : tout ce qui touche OpenSpec est fait par l'OpenSpec Expert (contexte, proposition, sensor et correctifs, archivage). Il quitte les appuis de `design-and-decisions`, `walking-skeleton`, `detailed-deliverables` et `consolidation-handoff`. Le coordinateur lit le verdict d'activation et présente les gates.
13. **Plateforme** : l'étiquette `OpenSpec` devient la primitive « Étiquette » de `plateforme.md`. Les textes écrits ou réécrits ici sont neutres.

Invariants inchangés : validation humaine choix par choix ; ordre OpenSpec puis ADR ; ADR obligatoire sur impact structurant ; contrôle de sécurité final non substituable ; archivage après approbation seulement.

## Conséquences

### Positives

- **POS-001** : un temps OpenSpec, un lieu ; plus de doublon dans `deliverables-breakdown` ni `consolidation-handoff`.
- **POS-002** : la spec est validée avant l'ADR et avant la production, y compris sans ADR.
- **POS-003** : l'humain connaît dès le gate léger les capacités touchées et le besoin d'ADR.
- **POS-004** : les specs vivantes sont à jour au merge, même sans déploiement.
- **POS-005** : l'attestation manuelle devient un contrôle déterministe et testé.
- **POS-006** : la règle d'activation ne dépend plus d'un fichier que les agents ne lisent pas.

### Négatives

- **NEG-001** : une intervention humaine de plus en Inception quand l'ADR est nécessaire (spec, puis ADR). Cela remplace la fusion décidée par l'ADR-0115.
  - Mitigation : la spec validée évite d'écrire une ADR sur une spec encore modifiable ; sans ADR, une seule validation.
- **NEG-002** : deux stages de plus (`openspec-context`, `openspec-proposal`), tous deux conditionnels.
  - Mitigation : sous `express` et `poc`, contexte réduit à l'index et proposition minimale.
- **NEG-003** : l'archivage sans déploiement modifie les specs vivantes au merge de la livraison.
  - Mitigation : commit distinct et dernier, annoncé au gate unique, jamais avant sa validation ; annulable par `revert`.
- **NEG-004** : sous `express` et `poc`, la spec n'est validée qu'au gate de Construction, et `tasks.md` n'a pas de stage de production consommateur (`detailed-deliverables` inactif).
  - Mitigation : repli explicite ; écart de graphe déjà connu, résolu avec le registre des exigences et la validation des fiches de stage.
- **NEG-005** : le verdict d'ADR posé en Ideation repose sur moins d'information qu'au cadrage.
  - Mitigation : verdict réduit à Oui / Non, détail porté par le cadrage ; le cadrage peut le relever, l'abaisser exige l'humain (plancher : jamais plafond).
- **NEG-006** : sans ADR, deux validations d'Inception sont possibles : la spec, puis les choix de conception que la spec ne couvre pas.
  - Mitigation : sans choix hors spec, `design-and-decisions` ne pose aucun gate ; `design.md` porte la conception de la spec.
- **NEG-007** : la règle d'activation perd le `README.md` ; un projet qui y déclarait `OpenSpec: Non` redevient actif.
  - Mitigation : la déclaration se lit dans la description du projet ; le changement est consigné au journal des modifications.
- **NEG-008** : le guide d'utilisation PDF de `core` devient obsolète.
  - Mitigation : régénération planifiée après les changements de structure.

## Alternatives étudiées

### ALT-001 - Statu quo

Proposition au Step 3.0 de `deliverables-breakdown`, intention en ligne 1 du gate de l'ADR, flux sans ADR validé au gate de Construction, attestation et passation en Construction, archivage après déploiement seulement. Référence de la comparaison.

**Raison du rejet** : trois défauts : archivage jamais exécuté sans déploiement, proposition cachée dans le stage le plus long, passation redondante.

### ALT-002 - Stage de proposition, validation fusionnée dans le gate de l'ADR

`openspec-proposal` sans gate propre ; la spec reste la ligne 1 du gate de l'ADR ; sans ADR, validation au gate de Construction.

**Raison du rejet** : l'ADR est écrite et relue sur une spec non validée ; sans ADR, les livrables sont produits avant la validation de la spec.

### ALT-003 - Lecture du contexte par le coordinateur, dans `feasibility-constraints`

Étape de lecture des specs vivantes dans le stage de faisabilité.

**Raison du rejet** : une tâche OpenSpec serait faite par un autre agent que l'agent OpenSpec ; le stage `inline` ne délègue pas.

### ALT-004 - Chargeur scripté avec preuve de chargement

Script de lecture des specs avec empreinte, sur le modèle du chargeur d'architecture d'entreprise.

**Raison du rejet** : une spec vivante n'est pas une contrainte imposable ; la preuve de lecture apporte peu pour un script et des tests supplémentaires.

### ALT-005 - Archivage séparé après merge, ou aucun archivage sans déploiement

Action distincte après la livraison, ou specs vivantes inchangées sans déploiement.

**Raison du rejet** : une action de plus à déclencher et à oublier ; les specs vivantes resteraient obsolètes.

| Critère | Poids | Référence (ALT-001) | ALT-002 | ALT-003 | Retenue |
| --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +3 | +3 |
| CRI-002 | 3 | 0 | 0 | 0 | +3 |
| CRI-003 | 3 | 0 | +3 | −3 | +3 |
| CRI-004 | 2 | 0 | +2 | +2 | +2 |
| CRI-005 | 2 | 0 | 0 | 0 | −2 |
| CRI-006 | 1 | 0 | +1 | +1 | +1 |
| **Total** | | **0** | **+9** | **+3** | **+10** |

## Notes d'implémentation

- **IMP-001** : créer `core/common/stages/ideation/openspec-context.md` (conditionnel, subagent, OpenSpec Expert, produit `capacites_touchees`) et `core/common/stages/inception/openspec-proposal.md` (conditionnel, subagent, gate granulaire, produit `proposition_openspec`, sensor `openspec-valide`). Sous `express` et `poc`, le gate du second se reporte au gate unique de Construction.
- **IMP-002** : `project-bootstrap` : Step 3b et `verdict_methodologie` en sortie ; `intake-framing` : Step 3 supprimé, Step 5 consomme le verdict d'impact structurant. `scope-definition` : produit `verdict_impact_structurant` (Oui / Non), consomme `capacites_touchees`. `intent-scope-approval` : affiche capacités et verdict. `intake-framing` Step 5 : détail et justification du verdict.
- **IMP-003** : `deliverables-breakdown` : retirer le Step 3.0, l'encadré et le nœud de diagramme ; unités = groupes de tâches de `tasks.md`, agent désigné par groupe ; retirer l'issue de cycle spec-driven et la règle de passation ; ADR créée en `Proposed`, acceptée au gate de `design-and-decisions`. `design-and-decisions` : retirer l'OpenSpec Expert des appuis et la ligne d'intention ; Step 4 présente les choix de conception non couverts par la spec, sans ADR et sans choix restant : pas de gate.
- **IMP-004** : `walking-skeleton`, `detailed-deliverables` : retirer l'OpenSpec Expert, une exécution par groupe de tâches de `tasks.md`, tâches cochées en fin de groupe. `security-consistency-check` : sensor `openspec-valide`, OpenSpec Expert en appui, cohérence livrables ↔ change. `consolidation-handoff` : supprimer les Steps 2 à 5, ligne de spec sous `express` et `poc`, archivage annoncé sur la ligne « commit + PR ». `delivery-handoff` : Step 1b d'archivage sans déploiement. `deployment-under-validation` : Step 5, renvois.
- **IMP-005** : sensor `openspec-valide` : manifeste `core/sensors/sensors/`, script `core/scripts/sensors/openspec_valide.py`, tests `core/scripts/tests/test_openspec_valide.py`, `core/sensors/README.md`, `core/sensors/gates.md` (frontières `inception-construction` et `construction-operation`).
- **IMP-006** : `conductor.md` (phases, activation, verdict d'ADR, garde-fou « ADR d'abord », séquence), `stage-protocol.md`, `governance-security.md`, `scopes-and-axes.md` (deux lignes de matrice), `plateforme.md` (primitive « Étiquette »), `core/agents/openspec-agent.md` (réécrit par intervention), `core/agents/README.md`.
- **IMP-007** : skills `openspec-workflow`, `openspec-proposal-creation`, `openspec-archiving`, `openspec-implementation`, `openspec-context-loading` : gabarit `tasks.md` limité aux travaux, procédures d'application et d'archivage ; `scripts/validate_skills.sh`.
- **IMP-008** : amendements datés dans l'[ADR-0115](0115-openspec-actif-par-defaut-et-intention-validee-au-gate-granulaire.md) (points 2, 5 et 6 ; NEG-003 et NEG-005 traités) et l'[ADR-0117](0117-controle-final-unique-et-revue-securite-adaptee-des-adr.md) (sensor et appui au contrôle final).
- **IMP-009** : `python3 scripts/adr_index.py add 0121`, compléter `resume`, `mots_cles`, `portee`, `composants` ; `valider 0115` et `valider 0117` ; `check` ; entrée `CHANGELOG`.
- **IMP-010** : contrôles avant livraison : `stage_lint.py` sans écart nouveau sur `core` (21 de référence), `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), carte `workflow_map.py core` après le changement et ses différences.
- **IMP-011** : hors périmètre, à traiter ailleurs : registre des exigences et matrice (colonne « Spécifications liées »), `stage_lint` adapté à `core`, conformité des skills et agents, guide PDF, lecture du `README.md` pour `branche GIT` dans `delivery-handoff`.

## Historique des amendements

- 2026-12-19 : décisions 4 et 5, le contexte OpenSpec passe en `inline` et est sauté quand `openspec/specs/` est absent ou sans capacité ; la proposition OpenSpec s'exécute `inline` sous `poc` et `express` (le mode du front-matter reste `subagent`). Aucun gate ajouté ou retiré. Voir [ADR-0130](0130-openspec-allege-inline-saute-sans-specs-et-lot-explicite-sous-poc-et-express.md).
- 2026-12-19 : point 6, sous `express` et `poc`, le gate de la spécification est absent : ses lignes sont portées par le gate de l'ADR quand il y a une ADR (la spécification reste validée avant l'ADR), sinon par le gate unique de Construction. Le gate de l'ADR est conservé sous ces scopes. Voir [ADR-0131](0131-gates-dinception-sous-poc-et-express-et-controle-final-toujours-produit.md).
- 2026-12-26 : décision 2, détection remplacée par [ADR-0138](0138-methodologie-de-projet-decouverte-proposee-puis-tracee.md) : `project-bootstrap` découvre la méthodologie par un script (sources : description de projet ou README, puis ADR du projet), sans l'étiquette ni la demande explicite ; la méthodologie inconnue est proposée au gate léger d'Ideation, puis écrite dans le projet (ADR, README, description), ce qui remplace la règle « verdict non inscrit dans la description ». Le rattachement du cycle OpenSpec aux phases est inchangé.
- 2026-12-27 : décision 3, le verdict d'impact structurant est calculé par un script sur contrat Laya ([ADR-0139](0139-verdict-d-impact-structurant-calcule-par-contrat-laya.md)) : posé par `scope-definition`, relancé de façon monotone par `intake-framing`, abaissé seulement par l'humain avec une référence de commentaire. Oui / Non, relèvement libre et abaissement humain inchangés.
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : lien vers l'ADR-0001 mis à jour (fichier renommé).

## Références

- **REF-001** : [ADR-0001 - Alignement de core-workflow.md sur AI-DLC 2.0](0001-alignement-core-workflow-sur-ai-dlc-2-0.md)
- **REF-002** : [ADR-0107 - Neutralité de plateforme : mécanismes concrets dans `plateforme.md` seulement](0107-neutralite-de-plateforme-hors-plateforme-md.md)
- **REF-003** : [ADR-0114 - Gate granulaire unique en Construction, Initialization en un stage](0114-gate-granulaire-unique-en-construction-et-initialization-en-un-stage.md)
- **REF-004** : [ADR-0115 - OpenSpec actif par défaut, intention validée au gate granulaire d'Inception](0115-openspec-actif-par-defaut-et-intention-validee-au-gate-granulaire.md)
- **REF-005** : [ADR-0116 - Architecture d'entreprise TOGAF légère par client, chargée à la demande](0116-architecture-entreprise-togaf-legere-par-client-chargee-a-la-demande.md)
- **REF-006** : [ADR-0117 - Contrôle final unique et revues d'ADR sans gate, porteuses de notes d'implémentation](0117-controle-final-unique-et-revue-securite-adaptee-des-adr.md)
