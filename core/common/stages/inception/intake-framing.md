---
slug: intake-framing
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
produces: [cadrage_confirme]
consumes: [{artifact: intention_perimetre_approuves, required: true}, {artifact: verdict_impact_structurant, required: true}]
requires_stage: [intent-scope-approval, scope-definition]
sensors: []
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
inputs: "Intention et périmètre approuvés, verdict d'impact structurant (Oui / Non), contexte projet initialisé"
outputs: "Demande cadrée, répertoire confirmé, détail et justification du verdict d'impact structurant (déclencheur ADR obligatoire) tracés"
---

# Réception et cadrage

## Objectif

Reprendre la demande approuvée et clarifier le besoin d'affaires sans deviner.

## Steps

### Step 1 — Passer l'issue au statut en cours

### Step 2 — Confirmer le répertoire du projet

Confirmer le répertoire du projet (détecté en Initialization).

### Step 3 — Clarifier le besoin d'affaires

Objectifs, exigences fonctionnelles et non fonctionnelles, contraintes. **Ne poser que les questions qui changent réellement la conception.** Ne jamais deviner une information manquante.

### Step 4 — Détailler l'impact structurant (déclencheur ADR obligatoire)

Le verdict **Oui / Non** (ADR nécessaire) a été calculé en Ideation par [`scope-definition`](../ideation/scope-definition.md) et approuvé au gate léger. Ce step le **relance** sur la demande cadrée, puis en porte le **détail**.

- Déposer la demande cadrée dans `.a-valider/<issue>/cadrage.md`, puis lancer `python3 "$CORE_HOME/core/scripts/structural_impact.py" evaluer --projet <répertoire du projet> --issue <id de l'issue> --demande .a-valider/<issue>/intention.md --cadrage .a-valider/<issue>/cadrage.md --laya-dir <scripts/ de la skill laya>`, puis arrêter le service (`laya_ensure.py stop`). La relance est **monotone** : elle ne fait que relever ; après un abaissement humain, seule une catégorie non écartée remonte le verdict.
- Le lead peut **relever** le verdict (`relever --categorie <catégorie> --motif <motif>`) ; l'**abaisser** (Oui vers Non) exige l'arbitrage de l'humain (`abaisser --reference <id du commentaire>`). Tout relèvement est signalé à l'humain.
- **Détail tracé sur l'issue** (piste d'audit) : les catégories retenues par le script, et pour chacune la décision d'architecture concernée et sa justification.
- **Verdict en vigueur** : celui du fichier `verdict_impact_structurant.json`, rendu par `structural_impact.py lire` (fichier absent, refusé ou modifié à la main, ou code non nul : `Oui` à confirmer).
- **Impact structurant = Oui** ⇒ le **flux ADR est obligatoire (ADR d'abord)** : après la validation de la spécification ([`openspec-proposal`](openspec-proposal.md), si OpenSpec est actif), le découpage ([`deliverables-breakdown`](deliverables-breakdown.md), Step 3) crée l'**issue ADR en premier**, comme **issue parente** (déléguée à l'Architecte de solution), **avant tout livrable** ; le stage [`design-and-decisions`](design-and-decisions.md) la conduit. Les livrables ne sont créés qu'**après acceptation**, en **sous-issues** de l'ADR. **Garde-fou non contournable** (voir [`../../conductor.md`](../../conductor.md), « Garde-fous ») : un impact structurant **ne peut jamais être traité sans ADR**.
- **Impact structurant = Non** ⇒ pas d'ADR imposée ; le flux `design-and-decisions` reste disponible si une décision structurante émerge en cours de conception.
- **`a_confirmer`** (le gate léger n'a pas tranché, ou la relance a ajouté un doute) ⇒ ne jamais deviner : demander l'arbitrage de l'humain (halt-and-ask), puis `confirmer` ou `abaisser` sur son commentaire ; le verdict reste `Oui` tant que l'humain ne l'abaisse pas.

## Sensors

Outputs: cadrage confirmé + détail et justification du verdict d'impact structurant tracés sur l'issue.
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : tracer sur l'issue les candidats-règles (questions de cadrage récurrentes, relèvements du verdict d'impact structurant) ; les remonter au **gate humain granulaire** d'Inception ; persistance des apprentissages **confirmés** dans `core/rules/` via le cycle capture → confirmation humaine → contrôle de conflit.
