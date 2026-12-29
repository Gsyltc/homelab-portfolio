---
slug: security-consistency-check
phase: construction
execution: ALWAYS
condition: "Always executes"
lead_agent: Architecture Solution & Intégration
support_agents: [Reviewer de cohérence, OpenSpec Expert]
mode: inline
summary_confirmation: required
reviewer: Reviewer de sécurité
review_class: adversarial
review_artifact: controle-securite-coherence.md
human_gate: none
produces: [controle_securite_coherence, adr_a_jour, coherence_doc_adr]
consumes: [{artifact: livrables_detailles, required: false, required_on: [complet]}, {artifact: couverture_solution, required: false, required_on: [allege]}, {artifact: impacts_securite, required: false}]
requires_stage: []
requires_stage_any_of: {complet: [detailed-deliverables, design-and-decisions], allege: [design-and-decisions]}
sensors: [required-sections-architecture, openspec-valide]
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
scopes_alleges: [poc, express]
inputs: "Livrables détaillés (sous express et poc : fichiers modifiés par le travail)"
outputs: "Contrôle final unique : synthèse des revues de cohérence et de sécurité du lot, corrections demandées le cas échéant ; sous poc et express sans déploiement ni action à impact : `controle_securite_coherence` consigné « sans objet », aucune revue"
---

# Contrôle final : cohérence et sécurité

## Objectif

Contrôler, une seule fois et juste avant le gate unique de [`consolidation-handoff`](consolidation-handoff.md), la cohérence et la sécurité du lot complet. Aucune revue par livrable en Construction.

Deux voies exclusives selon le scope ([`scopes-and-axes.md`](../../protocols/scopes-and-axes.md), « Voies du contrôle final ») : `complet` (le lot = les livrables détaillés de [`detailed-deliverables`](detailed-deliverables.md)) et `allege` sous `poc` et `express` (le lot = les fichiers modifiés par le travail ; [`detailed-deliverables`](detailed-deliverables.md) n'est pas actif).

## Steps

### Step 0 — Sans objet sous `poc` et `express` sans déploiement

Le stage est exécuté sous tous les scopes et produit toujours `controle_securite_coherence` (l'entrée obligatoire de [`consolidation-handoff`](consolidation-handoff.md) n'est jamais absente).

Sous `poc` et `express`, si le travail ne comporte **ni déploiement ni action à impact** : consigner sur l'issue « sans objet : plancher OWASP / STRIDE actif » comme `controle_securite_coherence`, consigner `adr_a_jour` et `coherence_doc_adr` « sans objet : aucune revue lancée », **ne lancer aucune revue**, puis sortir du stage. Le sensor `openspec-valide` reste lancé à la frontière `construction-operation` ([`gates.md`](../../../sensors/gates.md)). Le plancher OWASP / STRIDE reste actif ([`governance-security`](../../protocols/governance-security.md), plancher SG-3) ; la revue de sécurité ciblée de la proposition et la revue de sécurité de l'ADR ont eu lieu en amont quand elles étaient requises.

Tout autre cas : Steps 1 à 5.

### Step 1 — Ouverture des deux revues

Toutes les productions du lot sont closes (celles remises en revue : le coordinateur les clôt) et le réglage de réveil à la livraison est vérifié ([`plateforme.md`](../../protocols/plateforme.md)) ; réglage absent : halt-and-ask. Le coordinateur ouvre, **dans le même tour**, deux tâches de revue sur le même lot (mêmes artefacts), une par reviewer. Jointure d'étape et correspondance de plateforme : [`plateforme.md`](../../protocols/plateforme.md). Chaque tâche porte :

- la liste des artefacts du lot (sous `express` et `poc` : les fichiers modifiés par le travail) ; OpenSpec actif : le change (`openspec/changes/<change>/`) ;
- les impacts de sécurité du lot et les notes d'implémentation (`IMP-nnn` de sécurité et de cohérence) de l'ADR, quand il y en a une ;
- le message `delegation` ([`governance-security.md`](../../protocols/governance-security.md)).

### Step 1b — Sensor OpenSpec (OpenSpec actif)

Avant les revues, l'**OpenSpec Expert** lance `openspec-valide` sur le change et joint le verdict aux deux tâches de revue. Les écarts entrent dans le lot de correctifs unique du Step 5, corrigés par lui.

### Step 2 — Revue de cohérence (rôle QA)

Le **Reviewer de cohérence** vérifie structure, complétude, correspondance documentation ↔ ADR, conflits, artefacts orphelins, conventions, prose. Il contrôle aussi le suivi des notes d'implémentation de cohérence. OpenSpec actif : il vérifie que les livrables couvrent les deltas et les tâches du change, et que les tâches sont cochées.

### Step 3 — Revue de sécurité (adversariale)

Le **Reviewer de sécurité** analyse le lot (OWASP / STRIDE ; autres normes sur demande explicite de l'humain seulement) et :

- vérifie que chaque impact de sécurité du lot est couvert (`impacts_securite.json` : chaque `SI-nnn` a son exigence `EX-nnn` et son suivi dans les livrables) ;
- vérifie le suivi des notes d'implémentation de sécurité de l'ADR ;
- cherche activement ce qui n'a pas été vu en amont.

Plancher SG-3 : aucun script, sensor ou gate advisory, ni la revue de cohérence, ne remplace ce contrôle.

### Step 4 — Retour et jointure

Chaque reviewer joint son rapport (`rapport-verification`, [`reviewer.md`](../../protocols/reviewer.md)) à sa tâche et la passe en revue, **sans mention ni commentaire**. Un retour partiel ne déclenche rien. Le coordinateur est réveillé **une seule fois**, quand les deux tâches sont livrées ou arrêtées. Il contrôle l'état des deux tâches à chaque réveil ; sans rapport joint : relancée une fois, puis halt-and-ask.

### Step 5 — Synthèse et suite

Le coordinateur rédige `controle-securite-coherence.md` : synthèse unique, écarts dédoublonnés et classés, points à décision humaine isolés. Les rapports lus, il clôt les deux tâches de revue.

- **Aucun écart** : produire `controle_securite_coherence`, `adr_a_jour` (ADR à jour des livrables) et `coherence_doc_adr` (correspondance documentation ↔ ADR vérifiée par le Reviewer de cohérence).
- **Sans ADR** (impact structurant `Non`) : `adr_a_jour` et `coherence_doc_adr` sont consignés « sans objet : aucune ADR » ; le Reviewer de cohérence ne vérifie que la correspondance documentation ↔ registre.
- **Écarts** : un seul lot de correctifs par spécialiste (délégation A2A avec la liste des points). Après correctifs, une **seule** re-revue, mêmes deux tâches rouvertes, limitée aux éléments listés et à leurs effets directs ; tout effet de bord nouveau ou toute modification hors liste est signalé comme nouveau point.
- **Faille de conception sur une ADR acceptée** : ADR amendée ou remplacée, arrêt (halt-and-ask) avec mention de l'humain.
- Écart de sécurité non levé : présenté à l'humain au gate de [`consolidation-handoff`](consolidation-handoff.md).

## Sensors

Outputs: synthèse du contrôle final consignée.
Imports: `required-sections-architecture`, `openspec-valide`.
Review artifact: `controle-securite-coherence.md` est la synthèse du coordinateur ; les verdicts des reviewers sont dans leurs rapports joints, qu'il ne modifie pas.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : tracer sur l'issue les candidats-règles (motifs de non-conformité sécurité / cohérence récurrents) ; les remonter au **gate humain** de Construction ; persistance des apprentissages **confirmés** dans `core/rules/` via le cycle capture → confirmation humaine → contrôle de conflit (toute règle touchant la sécurité repasse au contrôle sécurité).
