---
slug: consolidation-handoff
phase: construction
execution: ALWAYS
condition: "Always executes"
lead_agent: Architecture Solution & Intégration
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: granular
produces: [livrables_valides, autorisation_livraison]
consumes: [{artifact: controle_securite_coherence, required: true}]
requires_stage: [security-consistency-check]
sensors: [checklist-progress, required-sections-adr, required-sections-architecture, traceability]
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
inputs: "Livrables contrôlés (walking skeleton et livrables détaillés)"
outputs: "Livrables validés granulairement par l'humain, en un seul gate ; autorisation de livraison (`commit_pr` ou `archivage`). La mise à disposition (archivage par dossier / commit + PR) et l'archivage OpenSpec sans déploiement sont portés par le stage suivant delivery-handoff."
---

# Consolidation et validation humaine (gate unique de Construction)

## Objectif

Valider granulairement, en **un seul gate**, tous les livrables de la Construction et recueillir l'accord de livraison ; la mise à disposition est portée par le stage suivant [`delivery-handoff`](delivery-handoff.md).

## Steps

### Step 1 — Gate unique de Construction (validation granulaire humaine)

C'est le **seul** gate humain de la Construction : `walking-skeleton`, `detailed-deliverables` et `delivery-handoff` ne sollicitent pas l'humain. Le coordinateur poste un **message unique** (format : [`output-format.md`](../../protocols/output-format.md)) précédé du rapport de vérification de la frontière, des verdicts de sensors, dont `checklist-progress` (avancement de la checklist), et de la synthèse du contrôle final ([`security-consistency-check`](security-consistency-check.md)) : les écarts résiduels y figurent en `## Points bloquants`. Il porte des **lignes distinctes**, chacune validée par la boucle Keep / Modify / Redo, **choix par choix** (jamais « tout ou rien ») :

1. **Une ligne par livrable et par choix restant à approuver**, walking skeleton compris (choix, justification, alternative). Sous `express` et `poc` (aucun gate d'Inception), la **spécification OpenSpec** ([`openspec-proposal`](../inception/openspec-proposal.md)) est la première ligne.
2. **Les candidats-règles** de la boucle d'apprentissage, un par ligne.
3. **Dernière ligne, distincte et jamais fusionnée avec les précédentes** : « **commit + PR : oui ou non ?** ». La validation des livrables ne vaut jamais accord pour le commit ou la PR. Si le projet n'est pas sous Git (`Git : Non` consigné en Initialization — [`../initialization/project-bootstrap.md`](../initialization/project-bootstrap.md)), la ligne est sans objet et la réponse vaut `archivage`. Quand OpenSpec est actif et que le travail ne comporte pas de déploiement, la ligne annonce que le **dernier commit archive le change** ([`delivery-handoff`](delivery-handoff.md), Step 1b).

Règles :

- **Autorisation de livraison** : réponse « oui » ⇒ `autorisation_livraison = commit_pr` ; réponse « non » ou ligne sans objet ⇒ `autorisation_livraison = archivage`. L'artefact est consigné sur l'issue ; [`delivery-handoff`](delivery-handoff.md) le consomme et ne pose aucune question. Sans réponse, rien n'est présumé : l'issue reste en attente de l'humain.
- **Annulation** : un livrable modifié (`Modify` / `Redo`) après la réponse annule l'autorisation ; la ligne « commit + PR » est reposée avec les lignes rejouées.
- **Acceptation de la checklist** : le +10 % d'acceptation humaine d'un élément ([`architecture-checklist.md`](../../protocols/architecture-checklist.md)) ne se donne qu'à ce gate, sur annonce explicite.
- **Halt-and-ask** inchangé à tout moment : échec d'un livrable, écart ou contrôle de sécurité requis, sensor en écart ou `⛔ indisponible`, décision structurante non cadrée, action à impact.

Aucune revue indépendante n'est déclarée à ce stage (`review_class: none`) : le contrôle final de cohérence et de sécurité a eu lieu au stage précédent. Une fois les livrables validés, la **mise à disposition** (archivage par dossier ou commit + PR) et la **notification de fin de réalisation** sont portées par le stage suivant [`delivery-handoff`](delivery-handoff.md).

## Sensors

Outputs: livrables validés granulairement par l'humain et autorisation de livraison (mise à disposition et archivage OpenSpec portés par le stage suivant [`delivery-handoff`](delivery-handoff.md)). Gate humain granulaire, **unique** en Construction.
Imports: `checklist-progress`, `required-sections-adr`, `required-sections-architecture`, `traceability`.

## Learn

Boucle d'apprentissage maison (voir [`core/rules/`](../../../rules/README.md)) : ce stage **porte le gate humain granulaire unique de la Construction** — le coordinateur y remonte les candidats-règles capturés en Construction, formulés en règles courtes ; l'humain garde ✅ / rejette ❌ / reformule 💬 chaque candidat séparément ; persistance des apprentissages **confirmés** dans `core/rules/` (application au prochain workflow).
