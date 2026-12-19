---
slug: detailed-deliverables
phase: construction
execution: ALWAYS
condition: "Always executes"
lead_agent: Architecte de solution
support_agents: [Architecte AWS, Architecte Azure, Infrastructure Windows, Architecte Cybersécurité]
mode: mob
for_each: unit-of-work
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [livrables_detailles]
consumes: [{artifact: walking_skeleton_valide, required: true}, {artifact: couverture_solution, required: true}, {artifact: proposition_openspec, required: false}]
requires_stage: [walking-skeleton, design-and-decisions, openspec-proposal]
sensors: [required-sections-adr, required-sections-architecture, upstream-coverage, diagram-validity, claim-sources, style-concision, sujets-a-jour, traceability]
scopes: [standard, feature, infra, security-patch, mvp, enterprise]
inputs: "Walking skeleton produit + couverture de la solution + proposition OpenSpec validée (si OpenSpec actif)"
outputs: "Livrables détaillés (documentation, diagrammes définitifs, coûts AWS / Azure, config infra), un par groupe de tâches de `tasks.md` quand OpenSpec est actif ; matrice de traçabilité du registre complétée"
---

# Production des livrables détaillés

## Objectif

Produire les livrables du lot cadré — **une exécution par unité de travail** (`for_each: unit-of-work`). Aucune sollicitation humaine à ce stage : les livrables sont validés, choix par choix, au **gate unique** de [`consolidation-handoff`](consolidation-handoff.md).

> **Style du livrable.** Tout document produit par ce stage suit le style concis (information strictement nécessaire, puces multi-niveaux, texte aéré ; tableaux des gabarits conservés) — source unique [`document-style`](../../protocols/document-style.md) (règle `RULE-WS-007`).

## Steps

### Step 1 — Produire par livrable / agent (une fois par unité)

Le stage s'exécute **une fois par unité de travail** (`for_each: unit-of-work`). OpenSpec actif : une unité = un groupe de tâches liées de `tasks.md` (une issue, désignée au découpage) ; le spécialiste suit les notes d'implémentation de l'ADR quand il y en a une et **coche les tâches du groupe** en fin de travail. OpenSpec désactivé : une unité = un élément de `decoupage_livrables`. Chaque agent exécute son livrable (les `support_agents` travaillent en `mob` contre le brouillon du lead) ; en fin de travail, mentionne le coordinateur (retour A2A). Documenter sur l'issue. L'agrégation des unités se déduit du graphe.

### Step 2 — Impacts de sécurité et notes d'implémentation

La mission du producteur (message `delegation`, [`governance-security.md`](../../protocols/governance-security.md)) porte `impacts_securite` (impacts à intégrer, vide admise) et `notes_implementation` (`IMP-nnn` de sécurité et de cohérence de l'ADR, quand il y en a une). Le producteur les suit dès l'écriture.

Aucune sous-tâche dynamique. Un impact de sécurité **émergent** (surface, contrôle, posture, classification de données, frontière de délégation, instruction exécutable) est tracé par le lead sur l'issue et listé dans `impacts_securite` de son retour. Il est revu au contrôle final. Aucun impact ⇒ le lead trace le constat sur l'issue.

L'Architecte Cybersécurité reste en appui (`mob`) pour la mise à jour de la documentation d'architecture de sécurité (`documentation/architecture-securite/`) quand la mission la demande.

Aucune revue à ce stage : le lot est contrôlé une seule fois, avant le gate unique, par [`security-consistency-check`](security-consistency-check.md). Invariants : [`governance-security.md`](../../protocols/governance-security.md), [`reviewer.md`](../../protocols/reviewer.md).

### Step 3 — Halt-and-ask systématique sur échec

S'arrêter et interroger l'humain sur : échec / impossibilité d'un livrable ; écart ou contrôle de sécurité requis ; gate / sensor en écart ou `⛔ indisponible` ; décision structurante nouvelle non cadrée ; action à impact / destructive (jamais sans validation explicite). L'absence de gate à ce stage ne court-circuite jamais le contrôle sécurité ni les actions à impact.

### Step 4 — Matrice de traçabilité (une fois, après la dernière unité)

Tenue par l'**Architecte de solution**. Elle complète la section « Matrice de traçabilité » de `documentation/03-besoins_affaires_exigences.md` : **une ligne par exigence** touchée par la demande (les lignes inchangées et couvertes ne sont pas rouvertes).

| Colonne | Contenu |
| --- | --- |
| Besoin / exigence | `BA-nnn` / `EX-nnn` du registre |
| Spécifications liées | chemins `openspec/specs/…` et change de la proposition ; `Sans objet` si OpenSpec est désactivé |
| Solution et ADR liés | résumé en une ligne, ADR `Accepted` liés |
| Chapitres et paragraphes | liens vers les sections de la documentation qui traitent l'exigence (fichier et section, ancre Structurizr pour le détaillé, composants `SYS-xxx`, vues) |
| Architecture d'entreprise | `EA-…` applicables ; vide si sans objet |
| Couvert | `oui` seulement si la ligne est complète |

**Couvert à 100 %** : ligne complète : besoin ↔ exigence, solution reliée à un ADR `Accepted` ou à une section validée de la documentation, spécification liée, `EA-…` si applicable. Une entrée non couverte n'est pas terminée ; la décision de la clore (couverture ou reclassement `Won't`) appartient à l'humain ([`deliverables-breakdown`](../inception/deliverables-breakdown.md), « Clôture et couverture »).

Lancer le sensor [`traceability`](../../../sensors/sensors/traceability.md) ; corriger les écarts, citer le verdict et les comptes couverts / total au retour. La matrice est présentée au gate unique de [`consolidation-handoff`](consolidation-handoff.md). Sous `express` et `poc`, ce stage n'est pas actif : la matrice minimale est établie par `consolidation-handoff` (Step 1).

## Sensors

Outputs: livrables détaillés (une fois par unité) ; matrice de traçabilité du registre complétée.
Imports: `required-sections-adr`, `required-sections-architecture`, `upstream-coverage`, `diagram-validity`, `claim-sources`, `style-concision`, `sujets-a-jour`, `traceability`.
Upstream targets: `walking_skeleton_valide` (required) — couverture amont vérifiée à l'écriture de chaque livrable.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : tracer sur l'issue les candidats-règles (motifs de production, corrections récurrentes par type de livrable) ; les remonter au **gate unique** de `consolidation-handoff` ; persistance des apprentissages **confirmés** dans `core/rules/` via le cycle capture → confirmation humaine → contrôle de conflit.
