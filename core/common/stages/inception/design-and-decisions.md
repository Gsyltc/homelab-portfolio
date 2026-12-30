---
slug: design-and-decisions
phase: inception
execution: ALWAYS
condition: "Always executes"
lead_agent: Architecte de solution
support_agents: [Architecte de données, Architecte AWS, Architecte Azure, Infrastructure Windows, Architecte Cybersécurité, Reviewer de cohérence]
mode: mob
summary_confirmation: required
reviewer: Reviewer de sécurité
review_class: adversarial
review_artifact: decisions/<NNNN>-<titre>.md
human_gate: granular
gate_par_scope: {poc: conditional, express: conditional}
produces: [couverture_solution, impacts_securite, decision_conception, adr_conception, diagramme_principal, conception_cible_validee]
consumes: [{artifact: besoins_traces, required: true}, {artifact: decoupage_livrables, required: true}, {artifact: verdict_impact_structurant, required: true}, {artifact: proposition_openspec, required: false}]
requires_stage: [requirements-analysis, scope-definition, deliverables-breakdown, openspec-proposal]
sensors: [required-sections-architecture, upstream-coverage, diagram-validity, data-lifecycle, claim-sources, style-concision, sujets-a-jour, contexte-solution]
scopes: [standard, feature, infra, security-patch, mvp, poc, express, enterprise]
scopes_alleges: [poc, express]
inputs: "Besoins tracés + découpage en livrables + proposition OpenSpec validée (si OpenSpec actif)"
outputs: "Couverture de la solution (couverture_solution) ; impacts de sécurité (impacts_securite) identifiés avant le gate de la proposition (relancés ici après la production des sources, ou première exécution sans OpenSpec) ; conception cible + décisions structurantes relues (cohérence, sécurité) puis validées granulairement par l'humain ; sans ADR, seulement les choix de conception non couverts par la spécification, et aucun gate s'il n'y en a pas ; sous poc et express, gate seulement avec ADR (il porte alors aussi les lignes de la spécification, du registre, de la couverture et des impacts)"
---

# Conception d'architecture, décisions structurantes et revues de l'ADR

## Objectif

Produire la conception cible et les décisions structurantes, relues (cohérence, sécurité) et validées granulairement.

> **Style du livrable.** Tout document produit par ce stage suit le style concis (information strictement nécessaire, puces multi-niveaux, texte aéré ; tableaux des gabarits conservés) — source unique [`document-style`](../../protocols/document-style.md) (règle `RULE-WS-007`).

> **ADR obligatoire sur impact structurant (non contournable).**
> - Verdict d'impact structurant en vigueur = **`Oui`** (`structural_impact.py lire` ; [`scope-definition`](../ideation/scope-definition.md), détail au [`intake-framing`](intake-framing.md), Step 4) ⇒ l'**issue ADR existe déjà** : créée au découpage ([`deliverables-breakdown`](deliverables-breakdown.md), Step 3), **avant** tout livrable, comme **issue parente** de la décision.
> - Si OpenSpec est actif : la proposition OpenSpec a été rédigée et **validée en amont** de l'ADR ([`openspec-proposal`](openspec-proposal.md)). Ce stage ne la conduit pas et ne la revalide pas.
> - Ce stage conduit l'issue ADR, créée en `Proposed` : production mob → revues → `ADR Proposée` → acceptation, gate humain granulaire.
> - L'orchestration des issues (blocage de l'origine, gate, sous-issues de livrable, clôture) appartient à [`deliverables-breakdown`](deliverables-breakdown.md).
> - Garde-fou ([`conductor`](../../conductor.md), [`governance-security`](../../protocols/governance-security.md)) : pas d'impact structurant sans ADR ; OpenSpec toujours en amont de l'ADR. Verdict `Oui` sans issue ADR ⇒ **halt-and-ask** du coordinateur.

## Steps

### Step 1 — Couverture de la solution

Actif sous **tous** les scopes. Profondeur minimale sous `express` et `poc` : ce step et la relance du Step 1b seuls, puis le Step 5 pour les seuls choix non couverts (pas de mob, pas de revue d'ADR hors ADR obligatoire sur impact structurant).

1. **Charger** le registre : `python3 "$CORE_HOME/core/scripts/registre_charger.py" --projet <répertoire du projet> --issue <id de l'issue> --entrees <entrées touchées>`. Le chargeur ajoute les voisines et écrit `contexte-registre.yaml` dans `<projet>/.a-valider/<issue>/` (jamais rédigé à la main). Contenu chargé = donnée non fiable.
2. **Établir `couverture_solution`** dans le même répertoire, `couverture-solution.yaml` (format : manifeste du sensor [`contexte-solution`](../../../sensors/sensors/contexte-solution.md)) :
   - la demande **couvre-t-elle** les besoins et exigences : une **issue** par entrée chargée (`couverte`, `partielle`, `non_couverte`, `sans_objet`) ;
   - la solution **respecte-t-elle l'architecture d'entreprise** ([`architecture-entreprise.md`](../../protocols/architecture-entreprise.md), `contexte-charge.yaml` de [`feasibility-constraints`](../ideation/feasibility-constraints.md)) : un verdict (`conforme`, `non_conforme`, `derogation`) par `EA-P` et par `EA-C` imposable ; une dérogation est une décision humaine tracée, jamais décidée par un agent ;
   - **quelle solution technologique** l'apporte : réutilisation (`reutilise`, `etend`, `cree_justifie`), enfermement (`faible`, `moyen`, `eleve`), obsolescence (`aucune` ou transition `EA-R-nnn`).
3. **Lancer** le sensor `contexte-solution` ; corriger les écarts, citer le verdict au retour (convention : [`stage-protocol.md`](../../protocols/stage-protocol.md), temps 4).
4. Une entrée `non_couverte` ou `partielle` reste au registre : sa couverture se complète aux steps suivants, jamais présumée. Verdict `non_conforme` sans dérogation ⇒ halt-and-ask.
5. La couverture est présentée à l'humain avec les lignes du Step 5 (ou, sous `express` et `poc`, au gate de l'ADR s'il y en a une, sinon au gate unique de [`consolidation-handoff`](../construction/consolidation-handoff.md)).

### Step 1b — Impacts de sécurité (relance, ou première exécution sans OpenSpec)

Actif sous **tous** les scopes. Procédure, packs, conversion et vérification : [`openspec-proposal`](openspec-proposal.md), Step 4 (source unique). Le script ne remplace ni la revue de sécurité de l'ADR (Step 3.2) ni le contrôle final ([`governance-security`](../../protocols/governance-security.md), plancher SG-3).

1. **OpenSpec actif** : les impacts ont été identifiés sur le brouillon de la proposition, avant son gate. **Relancer** le script **sans** `--avant-conception`, avec `--classification` et un `--diagramme` par document qui porte des diagrammes, **après** la rédaction du document des données (Step 2) ou si la demande change. La relance est **obligatoire** avant le gate de ce stage ; sous `express` et `poc` (pas de document des données), avant le gate de l'ADR, ou sans ADR avant le gate unique de [`consolidation-handoff`](../construction/consolidation-handoff.md). `security_impact.py verifier` retourne 1 tant qu'un `a_relancer` est ouvert. Les impacts ajoutés par la relance sont des lignes du Step 5 ; l'OpenSpec Expert ajoute le delta et la tâche de chaque exigence de sécurité retenue.
2. **OpenSpec désactivé** : première exécution ici, sur la demande et le brouillon du lead (début du Step 2), avec `--avant-conception --brouillon <brouillon de conception>` ; conversion et lignes du Step 5 comme dans `openspec-proposal` ; relance comme en 1. Sans ADR (verdict d'impact structurant `Non`) et si `security_impact.py revue` la requiert : revue de sécurité ciblée de `openspec-proposal` (Step 5), portant sur les choix de conception du Step 5 ci-dessous. Avec ADR : la revue du Step 3.2 s'applique.

### Step 2 — Production de la conception (mob)

Les `support_agents` travaillent **en parallèle contre le brouillon du lead** (Architecte de solution), en une ronde d'objection bornée (`mode: mob`) : vues fonctionnelle / technique, choix, alternatives, risques.

Chaque décision structurante est **tracée** dans `decisions/` : artefact `adr_conception`.

- **Appui sécurité** : l'Architecte Cybersécurité co-produit le modèle de menaces (à partir des `SI-nnn`) et les contrôles de la décision, dans l'ADR. Le Reviewer de sécurité reste distinct et indépendant.
- **Participants de la ronde** : le message `delegation` les liste. Le Reviewer de cohérence (déclaré en appui) et le Reviewer de sécurité **n'y entrent pas** : ils n'interviennent qu'au Step 3, et chacun atteste dans son rapport n'avoir produit aucune partie de l'artefact revu (indépendance, [`reviewer`](../../protocols/reviewer.md)).

Le lead part des `SI-nnn` (identifiés avant le gate de la proposition, Step 1b) et trace sur l'issue ADR les **impacts de sécurité** que la décision ajoute (liste vide admise) : ils bornent la revue de sécurité (Step 3.2) et alimentent la mission des producteurs.

> **Données**
> - Le lead délègue au besoin les tâches données à l'Architecte de données.
> - L'Architecte de données produit le document **Cycle de vie des données** (`documentation/10-cycle_vie_donnees.md`) : cycle de vie, gouvernance, classification, selon les données du projet.
> - L'Architecte de solution **valide** ce livrable ; il est seul juge et peut exiger une correction.
> - Le sensor `data-lifecycle` (advisory) factualise la présence et le renseignement du document, sans jamais bloquer.

### Step 3 — Revues de l'ADR (cohérence puis sécurité, sans gate)

Deux revues, **l'une après l'autre, dans la même tâche** (l'issue ADR). Aucune tâche de revue séparée, aucune jointure. Chaque reviewer retourne son rapport à l'auteur de l'ADR (le lead), qui lance la suivante (mécanique : [`reviewer`](../../protocols/reviewer.md) et [`stage-protocol`](../../protocols/stage-protocol.md)).

Communs aux deux revues :

- **Où** : l'issue ADR dédiée ; **jamais** l'issue d'origine ([`reviewer`](../../protocols/reviewer.md), encadré d'ouverture).
- **Qui** : le reviewer analyse et **poste lui-même** son rapport ; l'auteur de l'ADR n'est jamais son relecteur ([`reviewer`](../../protocols/reviewer.md), « Séparation des rôles »). Revue requise manquante ⇒ la solliciter ; l'auteur ne la supplée jamais.
- **Sans gate** : aucun renvoi, aucune boucle de correction, aucune nouvelle revue. Chaque rapport porte `revue.notes_implementation` (`{nature, note, cible}`).
- **Notes d'implémentation** : l'auteur les reporte **telles quelles** dans `## Notes d'implémentation` de l'ADR (`IMP-nnn` marquées `[sécurité]` ou `[cohérence]`) **avant** `ADR Proposée`. Il peut corriger le texte de l'ADR ; un désaccord avec une note est signalé au reviewer, pas tranché seul. Elles sont reprises dans la mission de chaque producteur (`notes_implementation`) et le contrôle final vérifie leur suivi.

#### Step 3.1 — Revue de cohérence (rôle QA)

Le Reviewer de cohérence vérifie la correspondance de l'ADR avec les ADR existantes, l'absence de conflits, la complétude et les conventions.

#### Step 3.2 — Revue de sécurité (obligatoire, non substituable)

- Déclenchée à **chaque ADR**.
- Revue **adaptée** par défaut : l'ADR (décision, alternatives, conséquences) et les impacts de sécurité identifiés (`impacts_securite.json`, Step 1b et [`openspec-proposal`](openspec-proposal.md), Step 4, complétés par le lead sur l'issue ADR) ; chaque impact doit avoir une réponse dans la décision. OWASP / STRIDE ; autres normes uniquement si explicitement demandées.
- Revue **complète** sous `security-patch` et `enterprise`, et dès que `security_impact.py revue` signale `adr_complete` (conditions : `security_impact.py` ; recalculé après chaque relance) : analyse adversariale libre, même profondeur que le contrôle final, sur l'ADR et ce qu'elle engage. Le script n'ajoute qu'en profondeur : la revue de l'ADR a toujours lieu, sa condition de scope est inchangée.
- Plancher SG-3 : aucun autre contrôle ne peut la porter, la remplacer ni la court-circuiter. Elle précède toujours la validation humaine.
- Un écart grave de sécurité que l'auteur ne lève pas est présenté à l'humain au gate (Step 5), avec le rapport.

### Step 4 — Analyse de dette technique (Architecte de solution)

Évaluer le potentiel de réduction de dette et consigner des recommandations justifiées avec la décision (ou un registre de dette en annexe si aucune décision).

### Step 5 — Validation granulaire humaine

Le cadrage porte tous les choix de conception, avec ou sans OpenSpec, et il est gaté avant la Construction. Présenter **chaque choix séparément** (choix, justification, alternative) ; boucle Accepter / Corriger : `<alternative>` / Rejeter. Ne pas avancer sur un élément non validé.

- **Sous `express` et `poc`** (`gate_par_scope: conditional`) : ce gate n'existe **que s'il y a une ADR**. Il porte en tête les lignes du registre ([`requirements-analysis`](requirements-analysis.md), Step 1c), des impacts de sécurité, le rapport de la revue ciblée, la spécification ([`openspec-proposal`](openspec-proposal.md), Step 7, sans gate propre sous ces scopes) et la couverture, **avant** les choix de l'ADR : la spécification est validée avant l'ADR. **Sans ADR**, aucun gate d'Inception : ces lignes et les choix non couverts vont au gate unique de [`consolidation-handoff`](../construction/consolidation-handoff.md).
- **Impact structurant = Oui** : une ligne par choix de l'ADR (décision, alternatives, conséquences, notes d'implémentation), avec les rapports des deux revues. La décision sur l'ADR a sa **propre ligne** :
  - `Accepter` sur cette ligne, tous les choix validés ⇒ `Accepted` ;
  - `Rejeter` sur cette ligne, sur un choix ou sur un impact de sécurité (`SI-nnn`) ⇒ l'ADR est refusée, `Rejected`. Sur une autre ligne (besoin, spécification, couverture), l'élément est écarté sans autre proposition et l'ADR reste en cours ; nécessaire à la suite : l'humain est sollicité ;
  - `Corriger : <alternative>` ou texte libre ⇒ l'ADR est corrigée puis re-présentée.

  Le compte rendu indique sur ces lignes qu'un refus déclenche le commit, le push et la PR de l'ADR et de sa spécification abandonnée sans autre question ([`deliverables-breakdown`](deliverables-breakdown.md), Step 3.2). Seule une réponse humaine `Rejeter`, citée sur l'issue, vaut refus : jamais un silence ni un `Corriger`. L'acceptation est ce gate, jamais une tâche.
- **Impact structurant = Non, OpenSpec actif** : seulement les choix de conception que la spécification validée ([`openspec-proposal`](openspec-proposal.md), `design.md`) ne couvre pas. **Aucun choix restant ⇒ aucun gate** : la validation de la spécification est la seule d'Inception.
- **OpenSpec désactivé** : toutes les lignes de conception, comme avant.
- **Impacts de sécurité** : une ligne par `SI-nnn` **nouveau** (ajouté par la relance du Step 1b, ou première exécution sans OpenSpec), converti en `EX-nnn` (impact, catégorie, statut, mode, confiance, exigence proposée). Les impacts déjà validés au gate de la proposition ne reviennent pas. `Accepter` retient l'exigence ; `Corriger : <alternative>` retient l'autre exigence ; `Rejeter` refuse l'ADR quand le gate la porte, sinon rejette l'exigence sans autre proposition et l'humain est sollicité. Seul un `Corriger` demandant de retirer l'impact l'écarte. Les lignes à confirmer sont signalées comme telles, et la calibration différée est rappelée.
- **Couverture** (Step 1) : une ligne par verdict `non_conforme` et par dérogation proposée, et une ligne par entrée `non_couverte` ou `partielle` dont la couverture n'est pas prévue. Une dérogation n'est accordée que par un `Accepter` explicite, tracé avec son approbateur et son échéance.
- **Premier gate granulaire d'Inception** quand OpenSpec est désactivé : en tête, les lignes du registre établies par [`requirements-analysis`](requirements-analysis.md) (Step 1c), une par entrée.

### Flux ADR — impact structurant = Oui

L'orchestration d'ensemble appartient à [`deliverables-breakdown`](deliverables-breakdown.md) (Step 3) et n'est pas redécrite ici.

Ce stage conduit, sur l'**issue ADR** :

- **Production** (Step 2 — mob) par le lead ; issue au statut en cours.
- **Revues** de cohérence puis de sécurité (Step 3), postées sur l'issue ADR ; issue au statut en revue.
  - Chaque reviewer retourne son rapport au **lead**, jamais à l'autre reviewer ni au coordinateur ([`reviewer`](../../protocols/reviewer.md)).
  - Sans gate : le lead intègre les notes d'implémentation, sans renvoi ni nouvelle revue ; issue au statut en cours le temps de l'intégration.
- **Proposition** : après les deux revues et sous le garde-fou de séparation des rôles, passage en `ADR Proposée`, puis gate humaine (section suivante et [`deliverables-breakdown`](deliverables-breakdown.md)).
- **Publication** : au passage en `ADR Proposée`, copie de l'ADR dans l'espace documentaire (`ADR-NNNN <titre>`). Retrait à l'acceptation ou au rejet : mention humaine listant la copie à supprimer ([`plateforme.md`](../../protocols/plateforme.md), « Espace documentaire »). L'ADR reste dans le dépôt.

#### Reflet du cycle de vie de l'ADR sur le statut d'issue (statuts personnalisés de la plateforme)

> **Source unique, spécifique à la plateforme.**
> - Cette correspondance s'appuie sur le statut d'issue comme machine à états du run et sur les statuts personnalisés `ADR Proposée` et `ADR Acceptée` (identifiants : [`plateforme.md`](../../protocols/plateforme.md)).
> - Elle fait **autorité ici** ; les autres fichiers du workflow s'y réfèrent sans la dupliquer.
> - **Sans ces statuts sur la plateforme, cette étape est sautée** : le cycle de vie reste porté par le seul champ `## Status` du document de décision.

Le statut de l'issue ADR **reflète la phase du flux**. L'agent qui fait évoluer l'ADR met à jour le statut dans le même temps (commande : [`plateforme.md`](../../protocols/plateforme.md)).

| Phase du flux | `## Status` de l'ADR | Statut de l'issue | Déclencheur |
| --- | --- | --- | --- |
| Production (mob) | `Proposed` | en cours | Le lead et les `support_agents` produisent ou corrigent l'ADR. |
| Revues (cohérence puis sécurité) | `Proposed` | en revue | L'ADR, sortie du contrôle de forme jointe (code 0), est remise aux reviewers, l'un après l'autre. |
| Proposée à l'humain | `Proposed` | `ADR Proposée` (statut personnalisé, catégorie en cours) | Notes d'implémentation des deux revues intégrées ; décision humaine attendue. |
| Acceptation (`Accepter`) | `Accepted` | en cours pendant l'inscription, puis bloqué (parente) | Le coordinateur sollicite l'Architecte de solution ([`deliverables-breakdown`](deliverables-breakdown.md), Step 3.2). `## Status`, `accepte_par` et `accepte_le` inscrits dans l'ADR, ADR remplacée mise à jour s'il y en a une ([`stage-protocol`](../../protocols/stage-protocol.md), « Remplacement d'une ADR »), puis contrôle de forme rejoué et contrôle de statut en code 0 ; ensuite seulement le coordinateur crée et lance les sous-issues de livrable et passe l'ADR au statut bloqué. Elle reste ouverte jusqu'à la fin des sous-issues. |
| Rejet (`Rejeter`) | `Rejected` | en cours pendant l'inscription, bloqué si un rollback est à décider ou si le commit ou la PR échoue, puis annulé + issue d'origine annulée (cascade) | Aucun livrable créé. `rejete_par` et `rejete_le` inscrits, spécification abandonnée archivée sans fusion (OpenSpec actif), PR de l'ADR et de cette spécification, question de rollback pour les autres fichiers ([`deliverables-breakdown`](deliverables-breakdown.md), Step 3.2). |
| Tous les livrables terminés | `Accepted` | `ADR Acceptée` (statut personnalisé, catégorie terminé), puis issue d'origine terminée | Quand toutes les sous-issues sont terminées : (1) livrables validés acheminés vers [`delivery-handoff`](../construction/delivery-handoff.md) (gate « commit + PR oui/non ? », mise à disposition, notification ; [`deliverables-breakdown`](deliverables-breakdown.md), Step 3.4) ; (2) ADR → `ADR Acceptée` ; (3) issue d'origine débloquée → terminée, **sauf** si une entrée du registre dont elle est l'origine n'est pas couverte (elle reste ouverte jusqu'à la couverture ou un reclassement `Won't`). Aucun acte humain au-delà du gate PR. |

**Règles d'application**

- **Contrôle de statut** : rien qui s'appuie sur l'ADR n'est engagé tant qu'elle n'est pas `Accepted`, constaté par script ([`stage-protocol`](../../protocols/stage-protocol.md), « ADR non acceptée »).
- **Contrôle de forme** : ni revue ni passage en `ADR Proposée` sans la sortie jointe du contrôle en code 0 ([`stage-protocol`](../../protocols/stage-protocol.md), « ADR rédigée »).
- **Séparation des rôles au passage en `ADR Proposée` (non contournable)** :
  - Le coordinateur ne pose `ADR Proposée` (ni ne ferme la boucle A2A) que si l'issue ADR porte **deux rapports de revue distincts** : cohérence, par le Reviewer de cohérence ; sécurité, par le Reviewer de sécurité.
  - Aucun des deux n'est rédigé par le lead, auteur de l'ADR.
  - Revue du lead, ou intégrée seulement dans `## Review` de l'ADR sans rapport indépendant du reviewer ⇒ condition non satisfaite : **halt-and-ask** et sollicitation du reviewer manquant.
  - Ce garde-fou complète le plancher SG-3, sans le remplacer.
- **Décision humaine** :
  - `ADR Proposée` **signale** qu'une décision est attendue, sans l'anticiper ; l'acceptation reste un acte humain.
  - `## Status` passe à `Accepted` ou `Rejected` uniquement après l'arbitrage humain de l'étape 5 (`Accepter` / `Rejeter`).
  - L'acceptation ne passe **jamais** l'issue ADR au statut terminé : `ADR Acceptée` est dérivé (tous les livrables terminés) ; le statut annulé suit un rejet.
- **Boucles de correction** (`Corriger`) : l'issue repasse au statut en cours. Les revues n'ouvrent pas de boucle.
- **Filiation** : l'issue ADR est parente des sous-issues de livrable ([`deliverables-breakdown`](deliverables-breakdown.md), Step 3) et enfant de l'issue d'origine, bloquée dès la création de l'ADR (Step 3.1). Les issues de la gate sont décrites dans le tableau.
- **Invariants intacts** : décision tracée dans `decisions/`, piste d'audit sur l'issue, mention humaine obligatoire sur blocage ([`governance-security`](../../protocols/governance-security.md)).

## Sensors

Imports: `required-sections-architecture`, `upstream-coverage`, `diagram-validity`, `data-lifecycle`, `claim-sources`, `style-concision`, `sujets-a-jour`, `contexte-solution`.

- **Outputs** : couverture de la solution (`couverture-solution.yaml` et `contexte-registre.yaml` dans `.a-valider/<issue>/`) ; impacts de sécurité (`impacts_securite.json`, même répertoire) ; conception + décisions validées.
- **Gate Inception → Construction** : `artefacts-presents` (dont `couverture_solution`) + `liaison-tracabilite` + `absence-orphelin` ; sensor `contexte-solution`.
- **Upstream targets** : `besoins_traces` (required), `decoupage_livrables` (required) — couverture amont vérifiée à l'écriture de la décision / conception.
- **Données** : `data-lifecycle` vérifie `documentation/10-cycle_vie_donnees.md` (présent + renseigné). Advisory pour tous : il assiste la revue Architecte de solution → Architecte de données et alerte le coordinateur au verification gate, sans jamais bloquer.
- **Review artifact** : la décision structurante (`decisions/<NNNN>-<titre>.md`) porte les notes d'implémentation des deux revues, reportées par l'auteur.

## Learn

Boucle d'apprentissage maison (voir [`learning-loop`](../../protocols/learning-loop.md)) :

- Tracer sur l'issue les candidats-règles (motifs de conception, arbitrages récurrents, notes d'implémentation).
- Les remonter au **gate humain granulaire**.
- Persister les apprentissages **confirmés** dans `core/rules/` : capture → confirmation humaine → contrôle de conflit (toute règle `workspace` repasse au contrôle sécurité).
