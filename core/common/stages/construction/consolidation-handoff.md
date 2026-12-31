---
slug: consolidation-handoff
phase: construction
execution: ALWAYS
condition: "Always executes"
lead_agent: Architecture Solution & Intégration
support_agents: [Architecte de solution]
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: granular
produces: [livrables_valides, autorisation_livraison]
consumes: [{artifact: controle_securite_coherence, required: true}]
requires_stage: [security-consistency-check]
sensors: [checklist-progress, required-sections-architecture, traceability]
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
inputs: "Livrables contrôlés (walking skeleton et livrables détaillés), registre et matrice de traçabilité"
outputs: "Livrables validés granulairement par l'humain, en un seul gate ; autorisation de livraison (`commit_pr` ou `archivage`). La mise à disposition (archivage par dossier / commit + PR) et l'archivage OpenSpec sans déploiement sont portés par le stage suivant delivery-handoff."
---

# Consolidation et validation humaine (gate unique de Construction)

## Objectif

Valider granulairement, en **un seul gate**, tous les livrables de la Construction et recueillir l'accord de livraison ; la mise à disposition est portée par le stage suivant [`delivery-handoff`](delivery-handoff.md).

## Steps

### Step 1 — Matrice minimale sous `express` et `poc`

Sous `express` et `poc`, [`detailed-deliverables`](detailed-deliverables.md) n'est pas actif : l'Architecte de solution (voix adoptée, `inline`) complète la matrice de traçabilité du registre pour les seules entrées touchées (colonnes et règle « couvert à 100 % » : [`detailed-deliverables`](detailed-deliverables.md), Step 4) avant le gate. Autres scopes : ce step est sans objet.

**Lot sous `express` et `poc`** : produit par l'unique unité de travail de [`deliverables-breakdown`](../inception/deliverables-breakdown.md) (Architecte de solution, ou le spécialiste désigné selon la nature du travail), il est consigné sur l'issue par la liste des fichiers modifiés (`### Liste des fichiers modifiés`, [`output-format.md`](../../protocols/output-format.md)) **avant** l'ouverture du contrôle final, puis présenté à ce gate.

### Step 2 — Gate unique de Construction (validation granulaire humaine)

C'est le **seul** gate humain de la Construction : `walking-skeleton`, `detailed-deliverables` et `delivery-handoff` ne sollicitent pas l'humain. Le coordinateur poste un **message unique** (format : [`output-format.md`](../../protocols/output-format.md)) précédé du rapport de vérification de la frontière, des verdicts de sensors, dont `checklist-progress` (avancement de la checklist, % calculés et verdict du gate rendus par `checklist_score.py` ; tout écart porté / calculé figure en `## Points bloquants`), et de la synthèse du contrôle final ([`security-consistency-check`](security-consistency-check.md)) : les écarts résiduels y figurent en `## Points bloquants`. Il porte des **lignes distinctes**, chacune validée par la boucle Accepter / Corriger / Rejeter, **choix par choix** (jamais « tout ou rien ») :

1. **Une ligne par livrable et par choix restant à approuver**, walking skeleton compris (choix, justification, alternative). Sous `express` et `poc` **sans ADR** (aucun gate d'Inception), viennent en tête les lignes du registre ([`requirements-analysis`](../inception/requirements-analysis.md), Step 1c), la **spécification OpenSpec** ([`openspec-proposal`](../inception/openspec-proposal.md)), la couverture de la solution ([`design-and-decisions`](../inception/design-and-decisions.md), Step 1) et les **impacts de sécurité** convertis en exigences (Step 1b, une ligne par `SI-nnn`), les choix de conception non couverts par la spécification, avec le rapport de la revue de sécurité ciblée s'il y en a un. **Avec ADR**, ces lignes ont déjà été validées au gate de l'ADR ([`design-and-decisions`](../inception/design-and-decisions.md), Step 5) : elles ne reviennent pas ici.
2. **Matrice de traçabilité** : une ligne par exigence nouvelle ou modifiée, avec le verdict de [`traceability`](../../../sensors/sensors/traceability.md) et les comptes couverts / total par domaine. Les lignes inchangées et couvertes ne sont pas re-présentées.
3. **Entrées non couvertes** : listées avec leur motif. Elles ne bloquent pas la livraison, seulement la clôture de l'issue d'origine ([`deliverables-breakdown`](../inception/deliverables-breakdown.md), « Clôture et couverture »). Pour chacune, **une ligne distincte « reclasser en `Won't` ? »** (défaut : non), décision séparée, validée et tracée.
4. **Les candidats-règles** de la boucle d'apprentissage, un par ligne.
5. **Dernière ligne, distincte et jamais fusionnée avec les précédentes** : « **commit + PR : oui ou non ?** ». La validation des livrables ne vaut jamais accord pour le commit ou la PR. Si le projet n'est pas sous Git (`Git : Non` consigné en Initialization — [`../initialization/project-bootstrap.md`](../initialization/project-bootstrap.md)), la ligne est sans objet et la réponse vaut `archivage`. Quand OpenSpec est actif et que le travail ne comporte pas de déploiement, la ligne annonce que le **dernier commit archive le change** ([`delivery-handoff`](delivery-handoff.md), Step 1b).

Règles :

- **Autorisation de livraison** : réponse « oui » ⇒ `autorisation_livraison = commit_pr` ; réponse « non » ou ligne sans objet ⇒ `autorisation_livraison = archivage`. L'artefact est consigné sur l'issue ; [`delivery-handoff`](delivery-handoff.md) le consomme et ne pose aucune question. Sans réponse, rien n'est présumé : l'issue reste en attente de l'humain.
- **`Rejeter` sur un livrable** : le livrable est rejeté, sans autre proposition, et n'est pas mis à disposition ; nécessaire à la suite : l'humain est sollicité, et rien n'est mis à disposition avant sa réponse.
- **`Rejeter` sur une ligne de sécurité** (`SI-nnn`, exigence, écart) : toujours nécessaire à la suite. Aucun `ecarter`, l'humain est sollicité, et rien n'est mis à disposition avant sa réponse.
- **Annulation** : un livrable modifié (`Corriger`, texte libre) ou rejeté après la réponse annule l'autorisation ; la ligne « commit + PR » est reposée avec les lignes rejouées.
- **Acceptation de la checklist** : le +10 % d'acceptation humaine d'un élément ([`architecture-checklist.md`](../../protocols/architecture-checklist.md)) ne se donne qu'à ce gate, sur annonce explicite. Chaque acceptation est enregistrée par `python3 core/scripts/peer_review.py accepter`, sur l'enregistrement du commentaire de l'humain : si l'acceptant est le pair, le script remet la part revue pair à `0`. Un élément Besoins (MoSCoW) dont des entrées ne sont pas couvertes n'est pas terminé : l'acceptation ne remplace pas la couverture. Après chaque acceptation, les % reportés dans le fichier d'état sont ceux que rend `python3 core/scripts/checklist_score.py calculer`.
- **Halt-and-ask** inchangé à tout moment : échec d'un livrable, écart ou contrôle de sécurité requis, sensor en écart ou `⛔ indisponible`, décision structurante non cadrée, action à impact.

Aucune revue indépendante n'est déclarée à ce stage (`review_class: none`) : le contrôle final de cohérence et de sécurité a eu lieu au stage précédent. Une fois les livrables validés, la **mise à disposition** (archivage par dossier ou commit + PR) et la **notification de fin de réalisation** sont portées par le stage suivant [`delivery-handoff`](delivery-handoff.md).

## Sensors

Outputs: livrables validés granulairement par l'humain et autorisation de livraison (mise à disposition et archivage OpenSpec portés par le stage suivant [`delivery-handoff`](delivery-handoff.md)). Gate humain granulaire, **unique** en Construction.
Imports: `checklist-progress`, `required-sections-architecture`, `traceability`.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : ce stage **porte le gate humain granulaire unique de la Construction** — le coordinateur y remonte les candidats-règles capturés en Construction, formulés en règles courtes ; l'humain garde ✅ / rejette ❌ / reformule en texte libre 💬 chaque candidat séparément ; persistance des apprentissages **confirmés** dans `core/rules/` (application au prochain workflow).
