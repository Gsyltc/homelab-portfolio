---
slug: deliverables-breakdown
phase: inception
execution: ALWAYS
condition: "Always executes"
lead_agent: Architecture Solution & Intégration
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [decoupage_livrables]
consumes: [{artifact: besoins_traces, required: true}, {artifact: verdict_impact_structurant, required: true}, {artifact: proposition_openspec, required: false}]
requires_stage: [requirements-analysis, scope-definition, openspec-proposal]
sensors: []
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
scopes_alleges: [poc, express]
inputs: "Besoins tracés + verdict d'impact structurant + proposition OpenSpec validée (si OpenSpec actif)"
outputs: "Découpage en livrables (`decoupage_livrables`) : unités de travail désignées, un agent responsable par unité (OpenSpec actif : un groupe de tâches liées de `tasks.md` par unité, un agent par groupe). Impact structurant Oui : issue ADR parente créée en premier, issues de livrable créées en sous-issues de l'ADR après son acceptation (Step 3). Impact structurant Non : issues de livrable directes, au statut en réserve (Step 4). Statuts d'issue et cycle de vie de l'ADR : [`design-and-decisions`](design-and-decisions.md), « Reflet du cycle de vie de l'ADR sur le statut d'issue »."
---

# Planification et découpage en livrables

## Objectif

Découper le travail en livrables et désigner l'agent responsable de chacun.

> **Style du livrable.** Tout document produit par ce stage suit le style concis (information strictement nécessaire, puces multi-niveaux, texte aéré ; tableaux des gabarits conservés) — source unique [`document-style`](../../protocols/document-style.md) (règle `RULE-WS-007`).

## Steps

### Step 1 — Déterminer phases, étapes et profondeur

### Step 2 — Découper et désigner l'agent responsable

Le coordinateur **identifie la nature de chaque travail** (architecture solution / logicielle, infrastructure, sécurité, données, AWS, Azure…) et effectue **une délégation par spécialiste concerné**.

- Un même lot peut relever de plusieurs natures, donc de plusieurs délégations parallèles.
- **OpenSpec actif** : les travaux sont les tâches de `tasks.md`, déjà rangées en groupes de tâches liées par l'OpenSpec Expert et validées au gate de la spécification. Une unité de travail = un groupe ; le coordinateur désigne l'agent de chaque groupe selon sa nature et ne redécoupe pas.
- **OpenSpec désactivé** : découpage par nature, comme ci-dessous.
- **Sous `express` et `poc`** : une seule unité de travail, sans sous-issue par spécialiste. Un impact structurant garde son flux ADR (Step 3), inchangé : l'ADR est acceptée à son gate avant tout livrable, et ce gate porte les lignes de la spécification ([`design-and-decisions`](design-and-decisions.md), Step 5).

Répartition :

- **Architecte de solution** : documentation d'architecture, décisions structurantes, patrons d'architecture, diagrammes.
- **Architecte de données** : modélisation, gouvernance, classification, cycle de vie (`10-cycle_vie_donnees.md`).
  - Délégué par l'Architecte de solution, qui valide le livrable (critère : sensor `data-lifecycle`).
- **Architecte AWS** (si AWS requis) : choix, diagrammes, coûts.
- **Architecte Azure** (si Azure requis) : choix, diagrammes, coûts, livrables d'infrastructure de déploiement (IaC, plans de déploiement / rollback).
- **Infrastructure Windows** (si concerné) : postes, VM, migration Win10→Win11, Intune, Autopilot, SCCM.
  - Périmètre strictement Windows ; le cloud Azure relève de l'Architecte Azure.
- **Architecte Cybersécurité** (si une surface de sécurité est produite ou modifiée) : menaces, conformité (OWASP, STRIDE, ISO 27001, NIST…).
  - Le livrable couvre l'**analyse de sécurité ET la mise à jour de la documentation d'architecture de sécurité** (`documentation/architecture-securite/`).
  - Un impact de sécurité émergent en production n'ouvre pas de sous-tâche : voir [`detailed-deliverables`](../construction/detailed-deliverables.md), Step 2.

> **Pré-requis — méthodologie du projet.** Le coordinateur lit la méthodologie connue ou approuvée au gate léger ([`intent-scope-approval`](../ideation/intent-scope-approval.md)) avant de découper. Il ne pose aucune question à l'humain.

### Step 3 — Flux impact structurant (ADR d'abord, livrables en sous-issues)

Verdict d'impact structurant en vigueur = **`Oui`** (`structural_impact.py lire` ; [`scope-definition`](../ideation/scope-definition.md), détail au [`intake-framing`](intake-framing.md), Step 4) ⇒ l'ordre est **inversé** : **rien n'est créé avant l'ADR**.

- L'**issue ADR** est créée en premier ; elle devient l'**issue parente** de la décision.
- Les livrables n'existent qu'**après acceptation humaine**, en **sous-issues (enfants)** de l'ADR.
- Plusieurs décisions structurantes ⇒ ce flux s'applique **une fois par ADR**.
- Verdict encore `a_confirmer` ou illisible (`lire` en code non nul) ⇒ halt-and-ask ; il vaut `Oui` tant que l'humain ne l'abaisse pas.

> **Ordre invariant : OpenSpec (le cas échéant) → ADR, jamais l'inverse.**
> - La proposition est rédigée et validée ligne par ligne **avant** la création de l'ADR ([`openspec-proposal`](openspec-proposal.md)).
> - Elle ne remplace jamais l'ADR ni son gate granulaire (Step 3.2).

```mermaid
flowchart TD
    Start([Impact structurant = Oui]) --> OSOK["Proposition OpenSpec validée<br/>(openspec-proposal, si OpenSpec actif)"]
    OSOK --> A1
    A1["1 · Création de l'issue ADR<br/>par l'Architecte de solution — issue parente, ADR Proposed<br/>issue d'origine → bloquée"] --> A2
    A2["2 · Revue de cohérence<br/>(sans gate, notes)"] --> A3
    A3["3 · Revue de sécurité<br/>adaptée ou complète (sans gate, notes)"] --> Prop["ADR Proposée"]
    Prop --> Gate{"4 · Gate humaine granulaire<br/>acceptation de l'ADR"}
    Gate -->|Rejeter| KO["ADR Rejected (rejete_par, rejete_le)<br/>specs abandonnées archivées sans fusion<br/>PR de l'ADR et des specs (Experte d'archivage)<br/>autres fichiers écrits : rollback oui/non ?<br/>issue ADR puis issue d'origine → annulées<br/>flux clôturé — aucun livrable"]
    Gate -->|Accepter| Issues["Décision inscrite par l'Architecte de solution (issue ADR en cours)<br/>puis création des sous-issues de livrables<br/>enfants de l'ADR · 1 spécialiste / architecte par issue<br/>en réserve · agent assigné · puis lancées<br/>ADR (parente) → bloquée"]
    Issues --> Run["Sous-issues : cycle de livrable (production, finalisation)<br/>(statut à faire → en cours → terminé)"]
    Run --> Check{"Toutes les sous-issues terminées ?"}
    Check -->|Non| Run
    Check -->|Oui| DH["consolidation-handoff : gate unique, ligne « commit + PR : oui/non ? »<br/>puis delivery-handoff : mise à disposition (Experte d'archivage)<br/>notification de fin de réalisation (Agent de notifications)"]
    DH --> Done["ADR → ADR Acceptée, puis issue d'origine → terminée (dérivé)"]
```


#### Step 3.1 — Créer l'issue ADR (parente), déléguée à l'Architecte de solution

Le coordinateur crée l'issue ADR, en `Proposed`, déléguée à l'**Architecte de solution**. Son acceptation est le gate humain de [`design-and-decisions`](design-and-decisions.md), jamais une tâche. L'Architecte de solution la conduit au stage [`design-and-decisions`](design-and-decisions.md) (production, revues cohérence puis sécurité sans gate, `ADR Proposée`, décision humaine).

Garde-fou non contournable ([`conductor`](../../conductor.md), « Garde-fous ») : un impact structurant ne peut jamais être traité sans issue ADR.

> **L'issue d'origine est bloquée dès la création de l'issue ADR.**
> - L'issue ADR est une sous-issue de l'issue d'origine (celle que l'humain a ajoutée).
> - Dès qu'il crée et lance l'issue ADR, le coordinateur passe l'**issue d'origine au statut bloqué**.
> - Son déblocage est **dérivé** : refus (Step 3.2) ou clôture (Step 3.4).
> - Garde-fou « Issue parente bloquée tant que ses sous-issues ne sont pas terminées » ([`conductor`](../../conductor.md)).

> **Tout le cycle de revue se déroule sur l'issue ADR**, jamais sur l'issue d'origine ([`design-and-decisions`](design-and-decisions.md), « Flux ADR » ; [`reviewer`](../../protocols/reviewer.md)).

#### Step 3.2 — Gate humaine : accepter ou refuser

**Passage de main**, après la décision humaine (`Accepter` ou `Rejeter`, [`design-and-decisions`](design-and-decisions.md), Step 5) : le coordinateur passe l'issue ADR au statut en cours et sollicite l'**Architecte de solution** par mention active. Celui-ci inscrit la décision, rejoue le contrôle de forme et rend la main au coordinateur (mention active).

- **ADR acceptée (`Accepter`)** :
  - l'Architecte de solution inscrit `## Status` : `Accepted`, `accepte_par`, `accepte_le`, et met à jour l'ADR remplacée s'il y en a une ([`stage-protocol`](../../protocols/stage-protocol.md), « Remplacement d'une ADR ») ;
  - le coordinateur vérifie le statut, puis crée et lance les sous-issues de livrable (Step 3.3).
- **ADR refusée (`Rejeter`)** : aucun livrable n'est créé. Dans l'ordre :
  1. L'Architecte de solution inscrit `## Status` : `Rejected`. Les clés `rejete_par` (personne qui a refusé) et `rejete_le` (date) remplacent `accepte_par` et `accepte_le`.
  2. **Spécification abandonnée** (OpenSpec actif) : le coordinateur sollicite l'**OpenSpec Expert**, qui archive le change vers `openspec/changes/archive/AAAA-MM-JJ-<nom>/`, **sans fusion des deltas** dans les specs vivantes (rien n'est déployé). Elle est conservée avec l'ADR.
  3. **PR sans question** : le refus vaut accord pour le commit, le push et la PR du **fichier de l'ADR et du change archivé**, rien d'autre ([`governance-security`](../../protocols/governance-security.md), invariant 5). Avant le push, le coordinateur balaye ces fichiers (secrets, données personnelles, comme avant une publication : [`governance-security`](../../protocols/governance-security.md)) ; résultat en écart, indisponible ou douteux : halt-and-ask. Il les confie à l'**Experte d'archivage** en citant la réponse humaine de refus, qui vaut l'accord explicite, branche et cible comme au [`delivery-handoff`](../construction/delivery-handoff.md), Step 2. Le merge reste soumis à l'accord humain. Projet sans Git : archivage de ces fichiers par dossier (Step 3 du même stage).
  4. **Autres fichiers écrits** par ce travail et non commités : le coordinateur les relève dans les comptes rendus des agents et dans l'état du dépôt, puis les présente à l'humain en distinguant les fichiers créés des fichiers modifiés : « rollback : oui ou non ? », issue ADR au statut bloqué, avec mention et notification. Question posée en texte, hors question à choix. Seul un « oui » explicite autorise un retrait ; `Rejeter` vaut « non ». `Accepter`, un silence ou toute réponse ambiguë ne retire rien, et la question est reposée.
     - **Oui** : le coordinateur confie à l'**Experte d'archivage** la liste validée et la procédure : sauvegarder d'abord dans le répertoire de relecture un patch de ces changements, fichiers créés compris (ou leur copie) ; supprimer les seuls fichiers créés par ce travail ; dans un fichier modifié, annuler les seuls blocs de modification de ce travail, jamais restaurer le fichier entier. Bloc dont l'origine est douteuse : ne rien retirer, le signaler.
     - **Non** : ils restent, non commités.
     - Projet sans Git : seuls les fichiers créés par ce travail sont supprimables, après copie ; les fichiers modifiés sont listés à l'humain, qui les reprend.
     - Aucun autre fichier écrit : pas de question.
  5. L'issue ADR puis l'**issue d'origine** passent au statut annulé (cascade) : un refus ne la laisse jamais ouverte ni bloquée.
  - Commit ou PR en échec : issue ADR au statut bloqué et mention humaine, sans annulation.
  - Si l'humain reformule la décision : **nouvelle** issue d'origine et nouvelle issue ADR.

#### Step 3.3 — Sous-issues de livrable, créées seulement après acceptation (enfants de l'ADR)

**Préalable bloquant** : `python3 "$CORE_HOME/core/scripts/adr_status.py" --root "<projet>" --adr "<chemin de l'ADR>" --base decisions` en code 0 ([`stage-protocol`](../../protocols/stage-protocol.md), « ADR non acceptée »). Autre code : aucune sous-issue n'est créée ni lancée.

Pour chaque délégation, le coordinateur :

- crée une **sous-issue** rattachée à l'ADR, au statut en réserve, avec son **agent délégataire assigné** (identifiant résolu, jamais deviné) ;
- la **lance** (statut à faire, ce qui démarre l'agent) avec mention A2A ;
- une fois **toutes** les sous-issues créées et lancées, passe l'**issue ADR au statut bloqué** : elle le reste tant qu'elles ne sont pas toutes terminées (déblocage dérivé : Step 3.4).

Règle « une sous-issue par agent » : voir plus bas.

> **Directives complètes, dérivées de l'ADR acceptée.**
> - L'agent délégataire démarre « à froid » : il ne voit ni le fil de l'ADR ni le contexte du coordinateur.
> - Chaque sous-issue est donc **autosuffisante** et reporte les décisions de l'ADR qui conditionnent le livrable (`decisions/<NNNN>-<titre>.md`).
> - Contenu requis : [« Mission déléguée — contenu obligatoire »](#mission-déléguée--contenu-obligatoire).
> - Information manquante dans l'ADR ⇒ halt-and-ask, jamais deviner.

> **Cycle de livrable.**
> - Toute sous-issue lancée suit le cycle d'un livrable de spécialiste : Production (spécialiste) → Finalisation (compte rendu, clôture). Aucune revue par livrable : le lot est contrôlé une seule fois par [`security-consistency-check`](../construction/security-consistency-check.md).
> - Source unique : [`stage-protocol`](../../protocols/stage-protocol.md), « Cycle de livrable d'un spécialiste ».
> - À faire → en cours → terminé n'est que le reflet de statut de ce cycle, jamais un raccourci.

#### Step 3.4 — Mise à disposition puis clôture de l'ADR quand tous les livrables sont terminés

L'issue ADR reste au statut bloqué (parente) tant que ses sous-issues tournent.

Toutes les sous-issues terminées ⇒ livrables réalisés, revus et validés. Le coordinateur **ne clôt pas directement l'ADR** : il les achemine d'abord vers [`consolidation-handoff`](../construction/consolidation-handoff.md) (gate unique, dont la ligne distincte « commit + PR : oui ou non ? ») puis vers [`delivery-handoff`](../construction/delivery-handoff.md), source unique de la mise à disposition :

- lecture de l'autorisation de livraison recueillie au gate unique (Step 1) ;
- mise à disposition par l'Experte d'archivage (commit + PR si accord explicite, sinon archivage par dossier — Steps 2-3) ;
- notification de fin de réalisation par l'Agent de notifications (Step 4).

Une fois `delivery-handoff` effectué (mise à disposition faite, notification envoyée) :

- Le coordinateur passe l'issue ADR à **`ADR Acceptée`** (statut personnalisé, catégorie terminé).
  - Clôture dérivée, sans acte humain au-delà du gate unique.
  - Le statut marque une ADR acceptée et menée à terme.
- La clôture **débloque l'issue d'origine** (restée au statut bloqué depuis le Step 3.1) : le coordinateur la passe au statut terminé, sauf si une entrée du registre dont elle est l'origine n'est pas couverte (voir « Clôture et couverture » ci-dessous).
  - Le flux ne reprend sur l'issue d'origine qu'après la fin complète du flux ADR et de ses livrables.

### Step 4 — Sans décision structurante (`verdict Non`) : livrables directs au statut en réserve

Pas d'ADR. Le coordinateur :

- crée directement les **issues de livrable** (une par spécialiste / architecte), au statut en réserve, agent assigné (identifiant résolu), **sans parent ADR** ;
- les promeut selon le séquencement du stage ;

Comme sur le flux ADR, chaque issue de livrable suit le **cycle de livrable** ([`stage-protocol`](../../protocols/stage-protocol.md), « Cycle de livrable d'un spécialiste »).

> **Issue d'origine bloquée tant que ses livrables tournent.**
> - Livrables créés comme sous-issues de l'issue d'origine ⇒ elle passe au statut bloqué une fois les livrables lancés.
> - Elle repasse au statut terminé seulement quand **tous** le sont et qu'aucune entrée du registre dont elle est l'origine n'est non couverte (déblocage dérivé, sans acte humain).
> - Même garde-fou que sur le flux ADR ([`conductor`](../../conductor.md), « Garde-fous »).

#### Une issue par spécialiste / architecte (hors revues) — règle de délégation

Chaque délégation de livrable donne **une issue dédiée par agent** (Architecte de solution, Architecte de données, Architecte AWS, Architecte Azure, Infrastructure Windows), jamais une issue fourre-tout partagée. OpenSpec actif : une issue par groupe de tâches liées de `tasks.md`, citant les identifiants des tâches qu'elle porte.

Chaque issue porte un périmètre, des critères d'acceptation et l'agent de retour (le coordinateur, en texte clair) propres à son délégataire.

**Les revues ne sont pas des issues**, sauf au contrôle final.
- Les Reviewers de cohérence et de sécurité sont des fonctions *review-only*, sollicitées en place.
- Revue d'ADR : sur l'issue ADR dédiée (jamais l'issue d'origine), l'une après l'autre ([`reviewer`](../../protocols/reviewer.md)). Elles y postent leurs rapports, sans issue dédiée.
- Exception : le contrôle final ([`security-consistency-check`](../construction/security-consistency-check.md)) ouvre deux tâches de revue d'une même étape, pour la jointure ([`plateforme`](../../protocols/plateforme.md)).
- La règle « une issue par agent » ne vaut donc que pour la production de livrable.

> **Parent d'une sous-issue de livrable = l'ADR (ou l'issue d'origine), jamais une autre sous-issue de livrable.**
> - Parent : l'issue ADR sur impact structurant, sinon l'issue d'origine.
> - Les sous-issues de livrable sont **sœurs**, au même niveau.
> - Risque d'un mauvais parent : hiérarchie incorrecte et réouverture indue via le garde-fou « issue parente bloquée » ([`conductor`](../../conductor.md)).

#### Mission déléguée — contenu obligatoire

Chaque mission déléguée inclut **obligatoirement** :

- **Contexte de décision issu de l'ADR** (sur impact structurant), reporté depuis l'ADR acceptée (`decisions/<NNNN>-<titre>.md`) :
  - option retenue et justification ;
  - contraintes et exigences imposées (technologie, frontières de système, modèle de données, intégration, sécurité, infrastructure, patterns transverses) ;
  - périmètre précis confié à l'agent, et ce qui en est exclu ;
  - critères d'acceptation ;
  - dépendances vers d'autres livrables ;
  - référence à l'ADR parente (lien / numéro).
  - Objectif : l'agent exécute sans redemander ni deviner.
  - Hors impact structurant (Step 4) : reporter de même les décisions de cadrage pertinentes.
- **Impacts et notes de sécurité** : `impacts_securite` (impacts à intégrer, vide admise) et `notes_implementation` (`IMP-nnn` de sécurité et de cohérence de l'ADR), champs du message `delegation` ([`governance-security`](../../protocols/governance-security.md)).
- **Nom de l'agent de retour en texte clair** (le coordinateur), **sans lien de mention actif vers lui-même** :
  - La pose du lien de retour actif et le passage au statut en revue reviennent au délégataire en fin de tâche.
  - Source unique de l'obligation de retour A2A : « Checklist de sortie de stage » de [`stage-protocol`](../../protocols/stage-protocol.md) (voir aussi [`governance-security`](../../protocols/governance-security.md), « Règle A2A »).
- **Tâches du groupe** (OpenSpec actif) : identifiants des tâches de `tasks.md` portées par l'issue, à cocher à la fin.
- **Étiquette de méthodologie** sur l'issue déléguée à l'OpenSpec Expert : primitive « Étiquette » de [`plateforme.md`](../../protocols/plateforme.md), facultative.

### Clôture et couverture

Une entrée non couverte du registre (`BA-nnn` / `EX-nnn` dont l'issue d'origine est cette issue, statut actif, hors `Won't`) bloque **seulement la clôture de l'issue d'origine** : elle reste ouverte, jamais fermée au statut terminé. Elle ne bloque ni le gate unique de Construction ni la livraison.

- Sorties : la couverture de l'entrée (matrice complète, [`detailed-deliverables`](../construction/detailed-deliverables.md)), ou son reclassement `Won't` par une décision séparée, validée et tracée (ligne distincte du gate unique de [`consolidation-handoff`](../construction/consolidation-handoff.md)).
- Aucun statut « reporté ». Le sensor [`traceability`](../../../sensors/sensors/traceability.md) restitue les non-couverts et les comptes `couverts / total`.

## Sensors

Outputs: voir le front-matter (`outputs`) ; impact structurant `Non` ⇒ issues de livrable directes au statut en réserve.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) :

- Tracer sur l'issue les candidats-règles (motifs de découpage, affectation d'agents récurrente).
- Les remonter au **gate humain granulaire** d'Inception.
- Persister les apprentissages **confirmés** dans `core/rules/` : capture → confirmation humaine → contrôle de conflit.
