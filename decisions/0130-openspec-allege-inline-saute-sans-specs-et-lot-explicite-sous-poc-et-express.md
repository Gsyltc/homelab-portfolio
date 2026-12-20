---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: ""
superseded_by: ""
---

# OpenSpec allégé (inline, sauté sans specs) et lot explicite sous `poc` et `express`

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : le stage de lecture du contexte OpenSpec et le stage de proposition s'exécutent en `subagent` sous tous les scopes, même pour un petit changement ou un projet sans specs. Sous `poc` et `express`, aucune fiche ne dit qui produit le lot que contrôle la voie allégée du contrôle final, ni où il se consigne avant le gate unique de Construction.
- **Technique** : le front-matter d'une fiche ne porte qu'un `mode`. Un stage peut déjà préciser dans son corps une exécution allégée sous certains scopes (la conception n'y ouvre pas de mob).
- **Technique** : les fiches en aval du contexte OpenSpec consomment `capacites_touchees` en facultatif et ne requièrent le stage que pour l'ordre. Un stage sauté ne casse donc aucun contrat.
- **Technique** : sous `poc` et `express`, `walking-skeleton` et `detailed-deliverables` sont inactifs ; une seule unité de travail est découpée.
- **Tension** : moins de runs délégués ⇄ production OpenSpec confiée à l'agent spécialiste.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun gate humain ajouté ou retiré, graphe inchangé | must |
| CRI-002 | Aucune information perdue quand le stage de contexte est sauté | must |
| CRI-003 | Le lot sous `poc` et `express` a un producteur et un lieu de consignation avant le gate unique | must |
| CRI-004 | Voie allégée du contrôle final inchangée | must |
| CRI-005 | Moins de runs délégués pour les petits changements | should |
| CRI-006 | Mécanisme existant, sans champ ni règle de lint nouveau | should |

## Décision

Alléger les deux stages OpenSpec et expliciter le lot. Les deux gates d'Inception (proposition, puis ADR) sont conservés.

1. **Contexte OpenSpec** : `mode: inline` sous tous les scopes. Condition : OpenSpec actif **et** au moins une capacité sous `openspec/specs/`. Sinon le stage est **sauté** : rien n'est lu, `capacites_touchees` n'est pas produit (toutes les capacités sont nouvelles), le saut est tracé sur l'issue.
2. **Proposition OpenSpec** : front-matter inchangé (`subagent`). Sous `poc` et `express`, elle s'exécute `inline` : le coordinateur adopte la voix de l'agent OpenSpec et, pour les impacts de sécurité, celle de l'Architecte de solution ; aucune production n'est déléguée. La revue de sécurité ciblée reste une tâche déléguée.
3. **Lot sous `poc` et `express`** : produit par l'unique unité de travail du découpage (Architecte de solution, ou le spécialiste désigné selon la nature du travail), consigné sur l'issue par la liste des fichiers modifiés **avant** l'ouverture du contrôle final, puis présenté au gate unique. La voie allégée du contrôle final ne change pas.

Justification : un stage sauté ne perd rien, car l'absence de specs équivaut à « toutes les capacités sont nouvelles » et le sensor `openspec-valide` contrôle les deltas contre les specs vivantes au contrôle final. Le mode `inline` limité aux scopes allégés garde l'isolation de la production sur les six autres.

Invariants inchangés : validation humaine choix par choix ; ordre OpenSpec puis ADR ; deux gates d'Inception ; gate unique de Construction ; plancher de sécurité du contrôle final ; archivage après approbation seulement.

## Conséquences

### Positives

- **POS-001** : moins de runs délégués pour un projet sans specs et pour les petits changements.
- **POS-002** : le lot du contrôle final allégé a un producteur et un lieu de consignation.
- **POS-003** : aucun gate, stage, artefact ni arête ajouté ou retiré ; la carte du workflow ne change que d'une ligne.
- **POS-004** : aucun champ ni règle de lint nouveau.

### Négatives

- **NEG-001** : l'exécution `inline` de la proposition sous `poc` et `express` n'est lisible ni dans la carte du workflow ni dans le lint (un seul `mode` par fiche).
  - Mitigation : phrase explicite dans le corps de la fiche et test statique dédié.
- **NEG-002** : le coordinateur porte la voix de l'agent OpenSpec sous `poc` et `express`, ce qui déroge à la règle « tout ce qui touche OpenSpec est fait par l'agent OpenSpec ».
  - Mitigation : dérogation limitée à la proposition sous ces deux scopes, en profondeur minimale ; le sensor `openspec-valide` et la revue ciblée restent indépendants de la production.
- **NEG-003** : un saut à tort du contexte (specs présentes mal détectées) fait traiter une capacité existante comme nouvelle.
  - Mitigation : condition testable (au moins un `spec.md` sous `openspec/specs/`) et saut tracé sur l'issue ; le contrôle des deltas `MODIFIED` et `REMOVED` signale l'écart.
- **NEG-004** : la phrase du lot figure dans deux fichiers.
  - Mitigation : la matrice des scopes reste la source, l'autre fichier la reprend en une phrase.

## Alternatives étudiées

### ALT-001 - Statu quo : les deux stages restent `subagent`

**Raison du rejet** : un run délégué subsiste pour un projet sans specs ; le lot reste sans producteur.

### ALT-002 - `inline` pour la proposition sous tous les scopes

**Raison du rejet** : charge le contexte du coordinateur avec des propositions complètes sous les six scopes non allégés.

### ALT-003 - `subagent` conservé pour la proposition partout, seul le contexte passe en `inline`

**Raison du rejet** : un run délégué subsiste pour une proposition minimale sous `poc` et `express`.

### ALT-004 - Lot produit toujours par le coordinateur

**Raison du rejet** : le coordinateur n'est pas le spécialiste de la nature du travail ; une unité de travail unique est déjà désignée par le découpage.

## Notes d'implémentation

- **IMP-001** : `core/common/stages/ideation/openspec-context.md` : `mode: inline` ; condition complétée (au moins une capacité sous `openspec/specs/`) ; Step 1 : stage sauté si `openspec/specs/` est absent ou sans capacité, saut tracé sur l'issue ; objectif et sorties ajustés.
- **IMP-002** : `core/common/stages/inception/openspec-proposal.md` : au Step 1 et au Step 4, une phrase : sous `express` et `poc`, exécution `inline`, voix adoptées, revue ciblée du Step 5 inchangée.
- **IMP-003** : `core/common/stages/construction/consolidation-handoff.md` (Step 1) et `core/common/protocols/scopes-and-axes.md` (voies du contrôle final, lignes de la matrice des deux stages OpenSpec) : phrase du lot sous `poc` et `express`.
- **IMP-004** : `core/common/conductor.md` et `core/agents/openspec-agent.md` : alignement des mentions du contexte (« et specs présentes ») et de l'exécution `inline` de la proposition.
- **IMP-005** : `scripts/tests/test_core_openspec_allege.py` : mode et condition du contexte, mention `inline` de la proposition, phrase du lot dans les deux fichiers, gates humains inchangés.
- **IMP-006** : à l'acceptation, ajouter un amendement daté dans l'ADR-0121 (décisions 4 et 5 : contexte `inline` et sauté sans specs ; proposition `inline` sous `poc` et `express`) et dans l'ADR-0127 (lot de la voie allégée : producteur et consignation).
- **IMP-007** : contrôles avant livraison : `stage_lint.py` strict sur les trois workflows, `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, carte `workflow_map.py core` avant et après avec ses différences, entrée `CHANGELOG`.

## Historique des amendements

- 2026-12-19 : « deux gates d'Inception conservés » : sous `express` et `poc`, le gate de la proposition est absent ; le gate de l'ADR est conservé (conditionnel, avec ADR). Les deux autres décisions sont inchangées. Voir [ADR-0131](0131-gates-dinception-sous-poc-et-express-et-controle-final-toujours-produit.md).

## Références

- **REF-001** : [ADR-0121 - Cycle OpenSpec rattaché aux phases, spec validée avant l'ADR, archivage dans la livraison](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md)
- **REF-002** : [ADR-0127 - Contrôle final : voies `complet` et `allege` sous `poc` et `express`](0127-controle-final-voies-complet-et-allege-sous-poc-et-express.md)
- **REF-003** : [ADR-0129 - Revues de sécurité fondées sur l'impact critique et impacts avant la proposition](0129-revues-de-securite-fondees-sur-limpact-critique-et-impacts-avant-la-proposition.md)
