---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-19"
supersedes: ""
superseded_by: ""
---

# Gates d'Inception sous `poc` et `express`, contrôle final toujours produit

## Status

Accepted

## Date de création

2026-12-19

## Contexte

- **Problème** : les textes se contredisent sur les gates humains d'Inception sous `poc` et `express`. Les fiches de la proposition OpenSpec et de la conception disent « aucun gate d'Inception » et reportent toutes les lignes, ADR comprise, au gate unique de Construction. La fiche du découpage garde le flux ADR « inchangé » : une ADR acceptée avant tout livrable. L'humain a répondu qu'il veut deux interventions en Inception (proposition, puis ADR).
- **Problème** : reporter l'acceptation d'une ADR après la production des livrables viole « ADR d'abord ». Une ADR acceptée est un acte humain, elle ne peut pas être reportée.
- **Problème** : reporter la validation de la proposition après l'ADR viole « spécification validée avant l'ADR ».
- **Problème** : l'étape de consolidation consomme obligatoirement `controle_securite_coherence`, alors que le contrôle final est sauté sous `poc` et `express` sans déploiement. L'entrée obligatoire n'existe pas.
- **Problème** : sans ADR (impact structurant `Non`), le contrôle final produit toujours `adr_a_jour` et `coherence_doc_adr` sans dire que ces artefacts sont sans objet. La frontière `construction-operation` des gates les sonde par fichier.
- **Technique** : la carte du workflow et le lint comptent les gates d'après le seul `human_gate` du front-matter : 4 interventions sous `poc`, 5 sous `express`, alors que les textes en retirent. Aucun champ ne décrit un gate absent ou conditionnel sous certains scopes.
- **Technique** : un seul `human_gate` par fiche ; un stage peut déjà préciser dans son corps une exécution allégée sous certains scopes.
- **Tension** : chemin court sous `poc` et `express` ⇄ invariants « ADR d'abord » et « spécification avant l'ADR ».
- **Tension** : cohérence des gates déclarés ⇄ absence de champ nouveau.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun gate humain ajouté ; aucune validation humaine affaiblie | must |
| CRI-002 | « ADR d'abord » et « spécification validée avant l'ADR » respectés sous tous les scopes | must |
| CRI-003 | Les textes, le front-matter, la carte, le lint et la matrice des scopes disent la même chose | must |
| CRI-004 | Aucune entrée obligatoire sans producteur sous aucun scope | must |
| CRI-005 | Plancher de sécurité du contrôle final inchangé | must |
| CRI-006 | Un chemin court sous `poc` et `express` | should |
| CRI-007 | Autres workflows non affectés | should |

## Décision

Sous `poc` et `express`, le gate de la proposition disparaît ; le gate de l'ADR reste dès que l'impact structurant est `Oui`.

```mermaid
flowchart LR
  subgraph inception
    prop["openspec-proposal<br/>gate=granular → absent sous poc, express<br/>gate_par_scope: poc, express = none"]:::modifie
    design["design-and-decisions<br/>gate=granular → conditionnel sous poc, express (avec ADR)<br/>gate_par_scope: poc, express = conditional"]:::modifie
    gate_adr{{"gate granulaire ADR<br/>porte aussi les lignes de la spécification<br/>et du registre sous poc, express"}}:::modifie
  end
  subgraph construction
    scc["security-consistency-check<br/>CONDITIONAL → ALWAYS<br/>sans objet sous poc, express sans déploiement"]:::modifie
    cons["consolidation-handoff<br/>gate=granular<br/>reçoit les lignes reportées sans ADR"]:::modifie
  end
  req["requirements-analysis"]:::inchange
  req --> prop
  prop -->|lignes de la spécification, sans gate| design
  design --> gate_adr
  gate_adr -->|ADR acceptée| scc
  design -->|sans ADR : lignes reportées| cons
  scc -->|controle_securite_coherence| cons
  linkStyle 1 stroke:#6f42c1
  linkStyle 4 stroke:#28a745
  classDef retire fill:#f8d7da,stroke:#dc3545,color:#000
  classDef ajoute fill:#d4edda,stroke:#28a745,color:#000
  classDef modifie fill:#e2d9f3,stroke:#6f42c1,color:#000
  classDef inchange fill:#fff,stroke:#333,color:#000
```

1. **Gate de la proposition** : sous `poc` et `express`, `openspec-proposal` n'a pas de gate propre. Les autres scopes sont inchangés.
2. **Lignes reportées** : les lignes du registre, des impacts de sécurité, le rapport de la revue ciblée, la spécification et la couverture de la solution sont portées par :
   - **avec ADR** (impact structurant `Oui`) : le gate de l'ADR, en tête, avant les choix de l'ADR. La spécification est ainsi validée avant l'ADR ;
   - **sans ADR** : le gate de `consolidation-handoff`, en tête, avec les choix de conception non couverts par la spécification.
3. **Gate de la conception** : sous `poc` et `express`, `design-and-decisions` n'a de gate que s'il y a une ADR. Le gate léger d'Ideation, le gate de consolidation et le gate explicite de déploiement sont conservés. Gates humains attendus : `poc` 2, ou 3 avec ADR ; `express` 3, ou 4 avec ADR ; les six autres scopes inchangés (5).
4. **Champ `gate_par_scope`** : `{<scope>: none | conditional}`, facultatif, clés incluses dans `scopes`. `none` : le gate ne s'applique pas sous ce scope. `conditional` : il s'applique seulement si la fiche l'énonce (ici, avec ADR). La carte du workflow et le lint le lisent ; les workflows qui ne le déclarent pas ne changent pas.
5. **Contrôle final toujours exécuté** : `security-consistency-check` passe en `execution: ALWAYS` et produit toujours `controle_securite_coherence`. Sous `poc` et `express` sans déploiement ni action à impact, il consigne « sans objet : plancher OWASP / STRIDE actif » et ne lance aucune revue. Voies `complet` et `allege` inchangées.
6. **Sans ADR** : `adr_a_jour` et `coherence_doc_adr` sont consignés « sans objet : aucune ADR ». Seule la correspondance documentation ↔ registre est vérifiée.
7. **Frontière `construction-operation`** : l'attestation du coordinateur prime sur la sonde de fichier pour `adr_a_jour`, `coherence_doc_adr` et `livrables_detailles`, afin de ne pas lever d'écart sur un artefact sans objet.

Invariants inchangés : validation humaine choix par choix ; « ADR d'abord » ; spécification validée avant l'ADR ; plancher de sécurité du contrôle final non substituable ; gate unique de Construction ; aucun gate ajouté.

## Conséquences

### Positives

- **POS-001** : l'acceptation de l'ADR précède tout livrable sous tous les scopes.
- **POS-002** : la spécification est validée avant l'ADR sous tous les scopes.
- **POS-003** : la carte et le lint donnent le bon nombre d'interventions humaines par scope.
- **POS-004** : `consolidation-handoff` ne consomme plus d'artefact pouvant manquer ; un écart de graphe connu est levé.
- **POS-005** : chemin court conservé sans ADR : un seul gate d'Inception en moins sous `poc` et `express`.

### Négatives

- **NEG-001** : sans ADR, la spécification n'est validée qu'au gate de consolidation, après la production du lot ; une correction demandée oblige à reprendre le lot.
  - Mitigation : scopes jetables ou à faible risque, une seule unité de travail, lignes de la spécification placées en tête du gate.
- **NEG-002** : le gate de l'ADR est plus long sous `poc` et `express` (lignes de la spécification en plus).
  - Mitigation : lignes déjà distinctes, Keep / Modify / Redo par ligne ; aucun gate ajouté.
- **NEG-003** : un champ de front-matter de plus à maintenir.
  - Mitigation : une règle de validation, documentée dans la définition des stages ; sans effet sur les autres workflows.
- **NEG-004** : le contrôle final s'ouvre sans rien contrôler sous `poc` et `express` sans déploiement.
  - Mitigation : consignation « sans objet » obligatoire et tracée sur l'issue ; plancher OWASP / STRIDE actif ; test des deux cas.
- **NEG-005** : l'attestation prime sur la sonde pour trois artefacts : un coordinateur pourrait attester à tort.
  - Mitigation : l'attestation est tracée dans le rapport de gate ; elle ne vaut que pour les deux cas « sans objet » énoncés.

## Alternatives étudiées

### ALT-001 - Proposition et ADR conservées sous tous les scopes

**Raison du rejet** : `poc` 4 gates, `express` 5 ; le chemin court l'est peu.

### ALT-002 - Aucun gate d'Inception sous `poc` et `express`, ADR comprise

**Raison du rejet** : viole « ADR d'abord » sur impact structurant.

### ALT-003 - Lignes de la spécification au gate de consolidation même avec ADR

**Raison du rejet** : l'ADR serait acceptée avant la validation de la spécification.

### ALT-004 - Gate de la proposition conditionné par exception dans la configuration du lint

**Raison du rejet** : la carte du workflow ne lit que le front-matter ; l'information serait absente de la fiche.

### ALT-005 - Contrôle final facultatif dans la consolidation

**Raison du rejet** : l'artefact `controle_securite_coherence` resterait sans trace sous `poc` et `express` sans déploiement ; la consignation « sans objet » rend le saut explicite.

## Notes d'implémentation

- **IMP-001** : `core/common/stages/inception/openspec-proposal.md` : `gate_par_scope: {poc: none, express: none}` ; Step 4.6 et Step 7 : lignes portées par le gate de l'ADR (avec ADR) ou de `consolidation-handoff` (sans ADR) ; `outputs` aligné.
- **IMP-002** : `core/common/stages/inception/design-and-decisions.md` : `gate_par_scope: {poc: conditional, express: conditional}` ; Step 1.5, Step 1b.1 et Step 5 : gate seulement avec ADR sous `poc` et `express`, lignes de la spécification, du registre, de la couverture et des impacts en tête du gate de l'ADR.
- **IMP-003** : `core/common/stages/inception/deliverables-breakdown.md` (ligne 41) : l'ADR est acceptée à son gate avant tout livrable, sous `poc` et `express` comme ailleurs.
- **IMP-004** : `core/common/stages/construction/consolidation-handoff.md` (Steps 1 et 2) : lignes en tête sous `poc` et `express` sans ADR seulement.
- **IMP-005** : `core/common/stages/construction/security-consistency-check.md` : `execution: ALWAYS`, condition, Step 0 « sans objet », Step 5 (artefacts sans ADR).
- **IMP-006** : `core/common/protocols/scopes-and-axes.md` (matrice, note `ctrl-final`, nouvelle section « Gates d'Inception sous `poc` et `express` »), `stage-definition.md` (champ), `conductor.md` (diagramme et tableau des phases), `governance-security.md` et `stage-protocol.md` (phrases alignées).
- **IMP-007** : `core/agents/architecture-solution-integration-agent.md` : retirer le chemin du conducteur d'un autre workflow, garder l'interdiction et le routage vers l'humain.
- **IMP-008** : `scripts/stage_lint.py` (validation de `gate_par_scope` dans la règle `frontmatter`), `scripts/workflow_map.py` (décompte), `CONTRIBUTING.md`, tests (`test_workflow_map.py`, `test_stage_lint_core.py`, nouveau `test_core_gates_poc_express.py`).
- **IMP-009** : `core/sensors/gates.md` et `core/scripts/sensor.py` : l'attestation prime sur la sonde pour `adr_a_jour`, `coherence_doc_adr`, `livrables_detailles` ; test.
- **IMP-010** : à l'acceptation, amendements datés dans les ADR-0115 (point 6), 0117 (décision 8), 0121 (point 6), 0127 (NEG-004), 0129 (affichage du rapport de la revue ciblée) et 0130 (« deux gates d'Inception conservés » : gate de la proposition absent sous `poc` et `express`).
- **IMP-011** : `python3 scripts/adr_index.py add 0131`, compléter `resume`, `mots_cles`, `portee`, `composants` ; `valider` des ADR amendées ; `check` ; entrée `CHANGELOG`.
- **IMP-012** : contrôles avant livraison : `stage_lint.py` strict sur les trois workflows, `validate_skills.sh`, `validate_agents.py`, `unittest` (`scripts/tests` et `core/scripts/tests`), `adr_index.py check`, carte `workflow_map.py core` avant et après avec ses différences.

## Historique des amendements

- 2026-12-19 : décision 7 et IMP-009, l'attestation du coordinateur prime aussi sur la sonde de fichier pour `adr_conception` à la frontière `inception-construction` (aucune ADR quand l'impact structurant est `Non`). Les trois autres artefacts sont inchangés.

## Références

- **REF-001** : [ADR-0121 - Cycle OpenSpec rattaché aux phases, spec validée avant l'ADR, archivage dans la livraison](0121-cycle-openspec-rattache-aux-phases-et-archivage-dans-la-livraison.md)
- **REF-002** : [ADR-0130 - OpenSpec allégé (inline, sauté sans specs) et lot explicite sous `poc` et `express`](0130-openspec-allege-inline-saute-sans-specs-et-lot-explicite-sous-poc-et-express.md)
- **REF-003** : [ADR-0117 - Contrôle final unique et revues d'ADR sans gate, porteuses de notes d'implémentation](0117-controle-final-unique-et-revue-securite-adaptee-des-adr.md)
- **REF-004** : [ADR-0127 - Contrôle final : voies `complet` et `allege` sous `poc` et `express`](0127-controle-final-voies-complet-et-allege-sous-poc-et-express.md)
- **REF-005** : [ADR-0129 - Revues de sécurité fondées sur l'impact critique et impacts avant la proposition](0129-revues-de-securite-fondees-sur-limpact-critique-et-impacts-avant-la-proposition.md)
- **REF-006** : [ADR-0115 - OpenSpec actif par défaut, intention validée au gate granulaire d'Inception](0115-openspec-actif-par-defaut-et-intention-validee-au-gate-granulaire.md)
- **REF-007** : [ADR-0114 - Gate granulaire unique en Construction, Initialization en un stage](0114-gate-granulaire-unique-en-construction-et-initialization-en-un-stage.md)
