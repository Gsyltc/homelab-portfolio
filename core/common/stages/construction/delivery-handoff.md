---
slug: delivery-handoff
phase: construction
execution: ALWAYS
condition: "Always executes"
lead_agent: Architecture Solution & Intégration
support_agents: [Experte d'archivage, Agent de notifications, OpenSpec Expert]
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: none
produces: [livrables_valides_mis_a_disposition]
consumes: [{artifact: livrables_valides, required: true}, {artifact: autorisation_livraison, required: true}]
requires_stage: [consolidation-handoff]
sensors: [required-sections-architecture, traceability]
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
inputs: "Livrables validés granulairement et autorisation de livraison (gate unique de consolidation-handoff)"
outputs: "Livrables mis à disposition : commit + PR si accord humain explicite, sinon archivage par dossier ; OpenSpec actif sans déploiement : change archivé (dernier commit, ou inclus dans l'archive livrée) ; notification de fin de réalisation (fichiers / PR en attente) envoyée dès la mise à disposition"
---

# Mise à disposition et notification de fin de réalisation

## Objectif

Mettre à disposition les livrables validés — par archivage ou par Git (commit + PR) — puis notifier dès cette mise à disposition.

> **« Archivage par dossier » ≠ « archivage OpenSpec ».** L'archivage par dossier (Step 3) est le **repli de mise à disposition** des livrables (zip + téléversement) quand il n'y a pas de commit/PR. L'archivage OpenSpec (fusion des deltas dans les specs vivantes + déplacement vers `openspec/changes/archive/`) est un autre acte : **sans déploiement**, il a lieu ici, Step 1b ; **avec déploiement**, en Operation ([`../operation/deployment-under-validation.md`](../operation/deployment-under-validation.md), Step 5). Il ne précède jamais la validation du gate unique.

## Steps

> **La logique de ce stage est portée par le workflow** : le **coordinateur** lit l'autorisation de livraison, résout la branche cible et déclenche la notification. L'**Experte d'archivage** ne porte **aucune** de ces décisions — elle **exécute** la tâche technique confiée (archivage par dossier, ou commit + PR). L'**Agent de notifications** porte seulement le canal, sur sollicitation du coordinateur.

> **Précondition de séquencement — mettre à disposition seulement après la réalisation ET le contrôle.** La mise à disposition n'intervient **jamais** avant que les livrables aient été **réalisés** (`detailed-deliverables`) **et contrôlés** — contrôle final de cohérence et de sécurité ([`security-consistency-check`](security-consistency-check.md)) — **et validés par l'humain** (gate unique de [`consolidation-handoff`](consolidation-handoff.md)). C'est un **acte de fin de cycle** : il ne porte que sur des livrables produits, contrôlés et validés — pas sur un travail en cours ni non contrôlé.

### Step 1 — Lire l'autorisation de livraison (aucune question)

Aucune sollicitation humaine à ce stage. La question « **commit + PR : oui ou non ?** » a été posée au gate unique de [`consolidation-handoff`](consolidation-handoff.md), sur une ligne distincte de la validation des livrables. Le coordinateur lit l'artefact `autorisation_livraison` :

- `commit_pr` ⇒ Step 1b (si applicable) puis Step 2 ;
- `archivage` ⇒ Step 1b (si applicable) puis Step 3 (ligne sans objet incluse : si le projet n'est pas sous Git, `Git : Non` consigné en Initialization — [`../initialization/project-bootstrap.md`](../initialization/project-bootstrap.md) —, seul le repli archivage s'applique).

Artefact absent, ou annulé par une modification de livrable après la réponse : **halt-and-ask** (mention humaine active, issue au statut bloqué) ; ne rien présumer, ne jamais commiter sans autorisation `commit_pr`. Seule exception, hors de ce stage : le fichier d'une ADR refusée et sa spécification abandonnée ([`deliverables-breakdown`](../inception/deliverables-breakdown.md), Step 3.2).

### Step 1b — Archivage OpenSpec (OpenSpec actif, sans déploiement)

Exécuté seulement si OpenSpec est actif **et** que le travail ne comporte ni déploiement ni administration (condition inverse de [`deployment-under-validation`](../operation/deployment-under-validation.md)). Sinon sauté : avec déploiement, l'archivage suit le déploiement validé.

Le coordinateur délègue à l'**OpenSpec Expert**, qui :

- vérifie les préconditions : tâches du change cochées, contrôle final passé, gate unique validé ;
- **archive le change** (skill `openspec-archiving`) : fusion des deltas dans `openspec/specs/<capacité>/spec.md`, déplacement vers `openspec/changes/archive/AAAA-MM-JJ-<nom>/` ;
- remonte le résultat sur l'issue.

L'archivage est annoncé au gate unique, sur la ligne « commit + PR ». Il est mis à disposition avec les livrables : en **dernier commit** (Step 2) ou **dans l'archive livrée** (Step 3).

### Step 2 — Si `commit_pr` : mise à disposition par Git (commit + PR)

Le coordinateur confie à l'**Experte d'archivage** la tâche technique suivante, dont il a résolu lui-même les paramètres :

- **Commiter tous les changements liés à la tâche et à l'ensemble de ses sous-tâches** — pas seulement le dernier livrable validé, mais l'intégralité des changements produits par la tâche et ses sous-tâches. **Périmètre au niveau changement** : si un fichier est partagé avec une autre issue dans le répertoire de travail, le commit ne retient que les **hunks** de cette tâche et de ses sous-tâches (stage par hunk — `git add -p` / `git apply --cached`), jamais le travail d'une autre issue présent dans le même fichier.
- **Créer la branche de mise à disposition** (`feature/<id-issue>-<slug-court>`) puis **ouvrir une Pull Request** depuis cette branche vers la **branche cible**.
- **Résolution de la branche cible par le coordinateur**, dans cet ordre de priorité :
  1. `branche GIT: <nom>` présent dans la **description du projet** (prioritaire) ;
  2. sinon `branche GIT: <nom>` présent dans le **README du projet** ;
  3. sinon **`integration`** par défaut.

Le coordinateur transmet à l'Experte d'archivage la branche cible déjà résolue ; l'Experte crée la branche de mise à disposition, exécute le commit + la PR via sa capacité Git et remonte le **lien de PR** et un récapitulatif sur l'issue.

L'archivage OpenSpec du Step 1b fait l'objet d'un **commit distinct, le dernier de la branche**, après les commits des livrables : il reste annulable seul.

### Step 3 — Si `archivage` : fallback archivage par dossier

Pas de commit ni de PR. Le coordinateur confie à l'**Experte d'archivage** le téléversement, la visualisation, le téléchargement et l'archivage des documents validés dans le répertoire du projet (zip ; téléversement par la pièce jointe de la plateforme) ; y inclure le change OpenSpec archivé du Step 1b ; fournir à l'humain un récapitulatif accessible.

### Step 4 — Notification de fin de réalisation (dès la mise à disposition)

**Dès que la mise à disposition est effectuée** (Step 2 ou Step 3), le coordinateur sollicite l'**Agent de notifications** (il **ne notifie pas lui-même** — le workflow porte le déclenchement, l'Agent porte le canal). Le message informe que **l'issue a été réalisée** et que des **fichiers (archive) ou une PR sont en attente** :

- **l'issue a été réalisée et contrôlée** ;
- **ce qui est en attente** : une **PR** (fournir le lien si disponible) ou des **fichiers / une archive** mis à disposition ;
- identifiant de l'issue et lien si possible ; **aucun secret** dans la notification.

Cette notification est **avancée au moment de la mise à disposition** (fin de Construction), avant tout déploiement : elle est distincte de la notification post-déploiement d'Operation ([`../operation/completion-notification.md`](../operation/completion-notification.md)), qui reste conditionnelle au déploiement.

## Sensors

Outputs: livrables mis à disposition (archive par dossier ou commit + PR) + notification de fin de réalisation envoyée. Frontière **Construction → Operation** : gate `artefacts-presents` + `liaison-tracabilite` + `absence-orphelin`.
Imports: `required-sections-architecture`, `traceability`.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : ce stage **ne porte aucun gate humain**. Tracer sur l'issue les candidats-règles capturés sur la mise à disposition (résolution de branche cible, format de notification) ; les remonter au **gate explicite** d'Operation ([`deployment-under-validation`](../operation/deployment-under-validation.md)) s'il a lieu, sinon les laisser non qualifiés : rien n'est écrit dans `core/rules/` sans confirmation humaine et contrôle de conflit.
