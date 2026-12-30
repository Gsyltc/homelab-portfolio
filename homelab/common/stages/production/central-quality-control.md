---
slug: central-quality-control
phase: production
execution: ALWAYS
condition: "Démarre uniquement après la dernière étape de revue (tâches de production closes, rapports QA et sécurité remis) ; synthèse unique et branchement par gravité (Step 0 bis), puis aiguillage GO / RENVOI du Tech Lead sur chaque livrable une fois aucun point ouvert. Ignoré sous `service-version-update` et les scopes `n8n-*` et `home-assistant-*`"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: Tech Lead Homelab
review_class: advisory
review_artifact: controle-qualite-central.md
human_gate: granular
produces: [controle_qualite_central_go, branchement_gravite_securite]
consumes: [{artifact: rapport_qa, required: true}, {artifact: controle_securite_posture, required: true}, {artifact: coherence_traefik_verifiee, required: false}, {artifact: verdict_terraform, required: false}, {artifact: livrable_tfvars, required: false, required_on: [compose-terraform, terraform]}, {artifact: livrable_compose, required: false, required_on: [compose-terraform, compose]}]
requires_stage: [quality-assurance, security-delegation]
requires_stage_any_of: {compose-terraform: [terraform-configuration, docker-compose-creation], compose: [docker-compose-creation], terraform: [terraform-configuration]}
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Rapports QA et sécurité du lot complet ; livrables vérifiés (.tfvars, compose)"
outputs: "Synthèse unique + branchement par gravité (arbitrage humain sur impact significatif) ; aiguillage GO / RENVOI + décision de passage en Validation"
---

# Contrôle qualité central (Tech Lead — aiguillage GO / RENVOI)

## Objectif

Voie suivie selon le scope : [`scopes-and-axes.md` § Voies de Production](../../protocols/scopes-and-axes.md).

Rendre la synthèse unique QA + sécurité et le branchement par gravité, puis router chaque livrable (GO / RENVOI) au niveau macro, sans analyse technique de fond.

## Steps

### Step 0 — Barrière de stage : ne démarrer qu'après la revue unique

Le contrôle qualité central **ne démarre que lorsque** les tâches de production de la voie suivie (Docker, Terraform ou les deux) sont closes et les deux revues (QA **et** sécurité) ont remis leur rapport (tâche en revue, ou bloquée sur écart critique ou majeur). Tâche rouverte pour correctifs : barrière non franchie. Cycle de statut et jointure : [`protocols/stage-protocol.md` § Cycle de statut des sous-issues & barrière de stage](../../protocols/stage-protocol.md#cycle-de-statut-des-sous-issues--barrière-de-stage).

### Step 0 bis — Synthèse unique et branchement par gravité

**Seul le Tech Lead parle à l'humain.** L'Analyste QA et l'Architecte de sécurité ne sollicitent jamais l'humain, même sur un constat critique, bloquant ou à décision. Aucun correctif n'est délégué avant la synthèse.

Les deux rapports remis, le Tech Lead les lit et rend la **synthèse unique** ([`reviewer.md`](../../protocols/reviewer.md) § Parcours de revue unique, étape 4). Il clôt les tâches de revue en revue dont il a lu le rapport ; une tâche bloquée est close quand l'écart est levé ; une revue sans rapport est relancée ([`reviewer.md`](../../protocols/reviewer.md) § Fin de revue). Puis il branche par gravité :

- **Au moins un constat critique / majeur, ou un point à décision humaine** (`verdict = BLOQUE`, `arbitrage_requis: true`). Halt-and-ask : issue bloquée et humain **notifié** ([`output-format`](../../protocols/output-format.md) § 5). Le Tech Lead présente **toute la synthèse en un message** ([`output-format`](../../protocols/output-format.md), proposition par défaut par décision) ; l'humain tranche élément par élément :
  - **Corriger** → un seul lot de correctifs par livrable (Docker / Terraform), puis re-revue des éléments corrigés (étape 6 du parcours), dans les tâches existantes rouvertes.
  - **Rejeter** → le correctif proposé n'est pas appliqué, sans autre proposition. L'écart reste ouvert ; `critical` / `major` : l'issue reste bloquée, pas de passage à la validation, solliciter l'humain sur la suite.

  Lecture de la réponse : `gate.py parse`, chaque ligne `candidats` consignée sur l'issue ; signature `securite-<domaine_correction>`, `stage: central-quality-control` ([`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles »). Le gate ne s'ouvre que dans ce cas.
- **Constats non critiques seulement, sans décision humaine.** Aucune question : un seul lot de correctifs par livrable, puis re-revue des éléments corrigés, dans les tâches existantes rouvertes. Les constats mineurs restants sont listés dans la [validation humaine granulaire](../validation/human-granular-validation.md).
- **Aucun point ouvert.** Passage au Step 1.

La revue sécurité n'est acquise que lorsqu'il ne reste aucun constat critique / majeur : la validation humaine granulaire ne reçoit que des livrables dans ce cas. Le branchement est consigné (`branchement_gravite_securite`). Quel que soit le branchement, les **invariants non contournables** restent pleins ([`governance-security.md` § Invariants non contournables](../../protocols/governance-security.md#invariants-non-contournables)).

### Step 1 — Contrôle macro unique (jamais technique)

**C'est le seul contrôle macro du workflow** : le Tech Lead n'en fait aucun à la livraison d'un spécialiste (il lit le YAML `retour` et vérifie seulement le `sha256`, sans relancer de sensor ni rouvrir le fichier). Le contrôle macro porte sur la version finale, après la revue unique QA + sécurité.

Le Tech Lead vérifie uniquement : (a) le livrable répond-il à la demande et aux paramètres collectés ? (b) est-il du bon type et présent (`.tfvars` / compose avec les sections attendues, pas un rapport vide) — **jamais** la validité syntaxique, la compatibilité applicative ou les conventions, qui relèvent de l'Analyste QA ; (c) un secret en clair saute-t-il aux yeux ? (d) le compte-rendu du spécialiste signale-t-il un blocage ?

### Step 2 — Ordre imposé et renvoi

**Tout livrable** de la [voie suivie](../../protocols/scopes-and-axes.md) (compose, Terraform ou les deux) passe par l'Analyste QA ([`quality-assurance.md`](quality-assurance.md)) **avant** cet aiguillage.

Le Tech Lead ne réalise **jamais** lui-même :

- l'analyse de compatibilité ;
- l'audit sécurité / hardening ;
- la cohérence Traefik ;
- la vérification du `.tfvars` ;
- un correctif.

Cadre du contrôle :

- Les `RENVOI` de la QA et de la revue sécurité sont déjà synthétisés (Step 0 bis) avant tout renvoi au spécialiste.
- Ce contrôle porte sur le **travail finalisé** (QA et sécurité `OK`, aucun point ouvert).
- Doute macro : renvoyer au spécialiste en décrivant le **symptôme** (« l'authentification risque d'échouer »), **sans** diagnostic ni solution.
- Livrable incomplet ou hors-sujet : renvoyer avec la liste des manques.

### Step 3 — Enchaînement vers la validation humaine

La revue sécurité ([`security-delegation.md`](security-delegation.md)) est **déjà acquise** : elle a eu lieu dans la même étape que la QA et sa synthèse (Step 0 bis) a précédé ce contrôle. Sur `GO`, le Tech Lead enchaîne sur la validation humaine granulaire. Ce contrôle est un **contrôle macro de cohérence** sur le lot final ; il ne rejoue ni la QA ni la revue sécurité.

## Sensors

Outputs: synthèse, branchement par gravité et aiguillage GO / RENVOI consignés. Gate humain `granular` **conditionnel** (Step 0 bis, impact significatif seulement) ; la validation du travail final se fait en [`human-granular-validation`](../validation/human-granular-validation.md). Frontière **Production → Validation** : gate `artefacts-presents` + `liaison-tracabilite` + `absence-orphelin` (voir [`homelab/sensors/gates.md`](../../../sensors/gates.md)).
Imports: none.
`traefik-coherence` est lancé par la QA (propriétaire) et le Tech Lead lit son verdict. Règle : [`governance-security.md`](../../protocols/governance-security.md) § « Un contrôle, un propriétaire ».
Review artifact: `controle-qualite-central.md` porte la section `## Review` (advisory — revue portée par le **Tech Lead** lui-même ; le contrôle qualité central ne remplace jamais le contrôle sécurité ni la validation humaine, plancher SG-3).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : motifs de renvoi récurrents, branchements de gravité ; arbitrages captés par `gate.py parse` (Step 0 bis). Toute règle touchant la sécurité repasse au contrôle sécurité (Architecte de sécurité Homelab, SEC-2 / SEC-4).
