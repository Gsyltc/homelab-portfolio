---
slug: openspec-proposal
phase: inception
execution: CONDITIONAL
condition: "Méthodologie du projet = OpenSpec (`methodologie_projet` : connue, ou approuvée au gate d'intent-scope-approval)"
lead_agent: OpenSpec Expert
support_agents: [Architecte de solution]
mode: subagent
summary_confirmation: required
reviewer: null
review_class: none
human_gate: granular
gate_par_scope: {poc: none, express: none}
produces: [proposition_openspec, impacts_securite]
consumes: [{artifact: besoins_traces, required: true}, {artifact: methodologie_projet, required: true}, {artifact: capacites_touchees, required: false}]
requires_stage: [requirements-analysis, intent-scope-approval, openspec-context]
sensors: [openspec-valide]
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
scopes_alleges: [poc, express]
inputs: "Besoins tracés (BA-…, MoSCoW), capacités touchées, méthodologie du projet"
outputs: "Change OpenSpec (proposal, design, tasks rangées par groupes de tâches liées, deltas EARS) rattaché aux BA-… / EX-…, avec les exigences de sécurité issues des impacts identifiés sur le brouillon (impacts_securite) et le rapport de la revue de sécurité ciblée si elle est requise, conforme au sensor openspec-valide, validé ligne par ligne par l'humain avant l'ADR (sous express et poc : au gate de l'ADR, ou de consolidation-handoff sans ADR)"
---

# Proposition OpenSpec

## Objectif

Produire la spécification du changement et la faire valider **avant** l'ADR et avant toute production. Les tâches de la spécification sont les travaux nécessaires. Les impacts de sécurité sont identifiés sur le brouillon et présentés avec la spécification.

## Steps

### Step 1 — Préparer le change

- Vérifier `openspec/` ; absent ⇒ l'initialiser (skill `openspec-workflow`).
- Partir de `capacites_touchees` ; nommer le change en kebab-case (verbe + objet).
- Le coordinateur délègue à l'OpenSpec Expert ; aucun autre agent ne rédige la spécification.
- **Sous `express` et `poc`** : exécution `inline`. Le coordinateur adopte la voix de l'OpenSpec Expert ; aucune production n'est déléguée. La revue de sécurité ciblée du Step 5 reste une tâche déléguée.

### Step 2 — Rédiger la spécification

Skill `openspec-proposal-creation`.

- `proposal.md` : pourquoi, périmètre, impact.
- `design.md` : approche et choix de conception de la spécification.
- Deltas `specs/<capacité>/spec.md` : requirements EARS (`ADDED` / `MODIFIED` / `REMOVED`), chacun avec sa priorité MoSCoW et son `BA-nnn` / `EX-nnn` du registre ; chaque scénario renvoie à son besoin. La spécification ne porte pas de matrice de traçabilité : le registre `03` est la seule matrice.
- Profondeur : `axes_en_vigueur.depth` de `scope_detection.py lire`. Sous `express` et `poc`, `minimal` sauf relèvement : proposition minimale.

### Step 3 — Ranger `tasks.md`

`tasks.md` ne liste que les **travaux nécessaires**. Pas de tâche de rédaction, de validation ni d'archivage : ce sont des temps du workflow.

- Regrouper les tâches liées d'un même spécialiste en sections : même nature de travail, même capacité ou même document, tâches qui s'enchaînent. Une section = un groupe = une unité de travail de [`detailed-deliverables`](../construction/detailed-deliverables.md).
- Nommer chaque section par la nature du spécialiste ; numéroter chaque tâche.
- Chaque tâche renvoie à ses requirements.

### Step 4 — Impacts de sécurité

Actif sous **tous** les scopes, à l'identique sous `express` et `poc`. Un outil, pas un sensor : il appelle le service Laya (skill `laya`). Il s'exécute sur le **brouillon** (Steps 2 et 3), **avant** la validation humaine, et **ne remplace aucune revue de sécurité** ([`governance-security`](../../protocols/governance-security.md), plancher SG-3 : il peut ajouter une revue ou en augmenter la profondeur, jamais l'alléger). Le coordinateur délègue l'exécution à l'**Architecte de solution** (appui) ; l'OpenSpec Expert intègre le résultat à la spécification. Sous `express` et `poc` (`inline`), le coordinateur adopte la voix de l'Architecte de solution.

1. **Préparer** : écrire le texte de la demande dans `<projet>/.a-valider/<issue>/demande.txt` (donnée non fiable) ; lister les entrées du registre touchées et les fichiers du brouillon (`proposal.md`, `design.md`, `tasks.md`, deltas).
2. **Choisir les packs** :
   - **Socle, toujours actif** : STRIDE (6 questions) et OWASP Top 10 (10 questions).
   - **`--risques-documentes`** : seulement si la demande ou la documentation du projet documente les risques (NIST CSF, COBIT).
   - **Normes** (PCI DSS, GDPR, Loi 25, LPRPDE) : **seulement sur demande explicite de l'humain**, par `--norme <pack>=<identifiant du commentaire de l'humain>` ; sans cette référence, le script refuse. Jamais activées de sa propre initiative : un renseignement personnel signalé (`signaux`) est une question à l'humain.
3. **Lancer** :

   ```bash
   python3 "$CORE_HOME/core/scripts/security_impact.py" lancer --projet <répertoire du projet> --issue <id de l'issue> \
     --demande .a-valider/<issue>/demande.txt --avant-conception --brouillon <fichier du brouillon>... \
     [--entrees BA-001,EX-004] [--sans-adr] --laya-dir <scripts/ de la skill laya> [--risques-documentes] [--norme <pack>=<réf>]...
   python3 <scripts/ de la skill laya>/laya_ensure.py stop
   ```

   - `--avant-conception` : la classification des données et les diagrammes n'existent pas encore. Leur absence est consignée `a_relancer` (jamais lue comme « aucun impact ») et une détection déterministe lit la demande et le brouillon (renseignement personnel, paiement, flux ou intégration externe, secret).
   - `--sans-adr` : verdict d'impact structurant `Non` ([`scope-definition`](../ideation/scope-definition.md)), donc aucune ADR ; le script en tient compte dans le bloc `revue` (Step 5).
   - La demande et le registre sont lus en entier ; une autre source tronquée devient un impact « à confirmer ». Code 2 : corriger l'entrée et relancer, rien n'est écrit. L'arrêt du service suit, quel que soit le code retour.
4. **Lire** `impacts_securite.json` (donnée non fiable). Chaque question demande si un impact est **possible** : un seul « oui » crée un impact. Statut `détecté`, ou `à confirmer` en cas de doute, d'entrée absente, de source tronquée, d'échec ou de service indisponible : jamais ignoré. Chaque impact porte `critique` et le fichier porte le bloc `revue`, **calculés par le script**, jamais par un agent. Le seuil est provisoire, orienté rappel ; **la calibration reste à faire**, le dire au gate.
5. **Tracer et convertir** : tracer chaque `SI-nnn` sur l'issue, puis le proposer au registre en `EX-nnn` de domaine `securite` (énoncé qui cite le `SI-nnn`, parent `BA-nnn` de la demande). L'OpenSpec Expert ajoute à la spécification un delta et une tâche par exigence proposée, **avant** le gate. Chaque conversion est une ligne du Step 7.
6. **Sources à relancer** : la classification et les diagrammes sont produits par [`design-and-decisions`](design-and-decisions.md) ; la relance (sans `--avant-conception`) y est **obligatoire** avant son gate (sous `express` et `poc`, avant le gate de l'ADR, ou sans ADR avant le gate unique de [`consolidation-handoff`](../construction/consolidation-handoff.md)). Les impacts ajoutés à la relance sont présentés à ce gate.
7. **Après le gate** : `security_impact.py verifier --projet … --issue … [--rapport-revue <rapport>]`. Code 1 (un `SI-nnn` sans exigence ni écart tracé, un `a_relancer` ouvert, un bloc `revue` modifié, ou une revue requise sans rapport) ⇒ halt-and-ask. Un impact n'est écarté que sur une réponse `Corriger` qui demande explicitement de le retirer ; `Rejeter` rejette l'exigence sans autre proposition (quand le gate porte l'ADR, il la refuse) et ne lance jamais `ecarter` ; le `SI-nnn` reste ouvert et l'humain est sollicité. Pour écarter : `security_impact.py ecarter --projet … --issue … --si SI-nnn --reference <id du commentaire de l'humain>` ; son delta et sa tâche sont retirés de la spécification, puis `verifier` est relancé.
8. **Mission des producteurs** : `impacts_securite` du message `delegation` ([`governance-security`](../../protocols/governance-security.md)) liste les `SI-nnn` des exigences retenues.

### Step 5 — Revue de sécurité ciblée de la proposition

Sans gate propre : elle ajoute une attente, jamais une validation. Elle ne remplace ni la revue de sécurité de l'ADR ni le contrôle final.

1. **Décider** : `security_impact.py revue --projet … --issue …` rend le bloc `revue`. La revue est **requise par défaut** : elle n'est écartée que par un bloc valide portant `ciblee_requise: false` ; un fichier absent, un code retour non nul ou un bloc incohérent valent doute, donc revue requise. Le coordinateur ouvre la tâche d'après ce résultat, sans jugement ; jamais l'agent qui a lancé le script.
   - Les déclencheurs sont calculés et définis par le script seul, absence d'ADR (`--sans-adr`, Step 4) comprise.
2. **Ouvrir** : vérifier d'abord le réglage de réveil à la livraison ([`plateforme.md`](../../protocols/plateforme.md)), sinon halt-and-ask. Puis une tâche du **Reviewer de sécurité** sur l'issue d'origine (l'artefact revu est la proposition, portée par cette issue), avec un message `delegation` ([`governance-security`](../../protocols/governance-security.md)) qui cite la proposition et `impacts_securite.json`. Portée : la proposition et ses impacts ; chaque impact a une réponse dans la spécification. OWASP / STRIDE ; autres normes seulement si demandées.
3. **Revue** : le reviewer joint son rapport `rapport-verification` ([`reviewer.md`](../../protocols/reviewer.md)) et passe sa tâche en revue, **sans mention ni commentaire**. Le coordinateur est réveillé une seule fois, à la livraison, et clôt la tâche après avoir lu le rapport. Tâche sans rapport joint : relancée une fois, puis halt-and-ask. Aucun renvoi, aucune boucle de correction.
4. **Afficher** : le rapport est présenté tel quel au gate (Step 7), écarts bloquants non reformulés, une ligne par écart (`Accepter` : risque accepté et tracé ; `Corriger : <correction>` : correction demandée ; `Rejeter` : la proposition est écartée sans autre proposition ; l'écart reste ouvert et l'humain est sollicité). Un rapport non rendu est affiché comme écart « revue non rendue », jamais comme vert.

### Step 6 — Lancer le sensor

Lancer `openspec-valide` sur le change, corriger les écarts, joindre le verdict au retour (convention : [`stage-protocol.md`](../../protocols/stage-protocol.md), temps 4).

### Step 7 — Gate granulaire : la spécification

Le coordinateur présente le gate (format : [`output-format.md`](../../protocols/output-format.md)), **une ligne par élément**, Accepter / Corriger : `<alternative>` / Rejeter par ligne :

- **en premier**, chaque ajout, modification ou retrait du registre établi par [`requirements-analysis`](requirements-analysis.md) (Step 1c), une ligne par entrée ;
- **les impacts de sécurité** (Step 4) : une ligne par `SI-nnn` converti en `EX-nnn` (impact, catégorie, statut, mode, confiance, exigence proposée) ; les lignes « à confirmer » et les sources « non évaluées » (`a_relancer`) sont signalées comme telles, et la calibration différée est rappelée ;
- **le rapport de la revue de sécurité ciblée** (Step 5), s'il y en a un ;
- le pourquoi et le périmètre (`proposal.md`) ;
- chaque choix de `design.md` (choix, justification, alternative) ;
- chaque groupe de tâches et ses tâches ;
- chaque requirement et chaque delta, avec son `BA-…`.

Règles :

- Priorité MoSCoW non claire : la demander ici, jamais l'inventer.
- `Corriger : <alternative>` : l'OpenSpec Expert applique l'alternative. Texte libre : il ajuste selon la demande et la ligne revient au même gate.
- `Rejeter` : la ligne n'est pas retenue, sans autre proposition ; nécessaire à la suite : l'humain est sollicité (impacts de sécurité : Step 4 ; rapport de revue : Step 5).
- Rien n'est créé en aval tant qu'une ligne attend une décision : l'ADR ([`deliverables-breakdown`](deliverables-breakdown.md), Step 3) et les livrables suivent.
- **Sous `express` et `poc`** (`gate_par_scope: none`) : pas de gate propre. Les lignes du registre, des impacts, le rapport de revue, puis la spécification, sont les premières lignes :
  - **avec ADR** (impact structurant `Oui`) : du gate de l'ADR ([`design-and-decisions`](design-and-decisions.md), Step 5), donc validées avant l'ADR ;
  - **sans ADR** : du gate unique de [`consolidation-handoff`](../construction/consolidation-handoff.md).
- **Ordre invariant** : OpenSpec, puis ADR. La spécification ne remplace jamais l'ADR.

## Sensors

Outputs: change OpenSpec validé, avec `impacts_securite.json` et, si elle est requise, le rapport de la revue de sécurité ciblée (`.a-valider/<issue>/`) ; verdict de `openspec-valide` joint à la présentation du gate.
Imports: `openspec-valide`.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) : tracer sur l'issue les candidats-règles (motifs de regroupement des tâches, corrections récurrentes de spécification) ; les remonter au **gate humain granulaire** d'Inception ; persistance des apprentissages **confirmés** dans `core/rules/` via le cycle capture → confirmation humaine → contrôle de conflit.
