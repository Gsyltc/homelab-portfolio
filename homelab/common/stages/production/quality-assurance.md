---
slug: quality-assurance
phase: production
execution: ALWAYS
condition: "Always executes — vérification de chaque livrable produit, compose et / ou Terraform selon la voie suivie ; sous infra-terraform, livrable Terraform seul"
lead_agent: Analyste QA
support_agents: []
mode: subagent
summary_confirmation: required
reviewer: Analyste QA
review_class: adversarial
review_artifact: rapport-qa.md
human_gate: none
produces: [rapport_qa, coherence_traefik_verifiee, verdict_terraform]
consumes: [{artifact: livrable_tfvars, required: false, required_on: [compose-terraform, terraform]}, {artifact: livrable_compose, required: false, required_on: [compose-terraform, compose]}]
requires_stage: []
requires_stage_any_of: {compose-terraform: [terraform-configuration, docker-compose-creation], compose: [docker-compose-creation], terraform: [terraform-configuration]}
sensors: [swarm-deploy-section, plaintext-secret, traefik-coherence, terraform-no-sni]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Livrables produits : docker-compose et / ou configuration Terraform (.tfvars)"
outputs: "Rapport QA YAML par livrable (compose : syntaxe, Swarm, hardening, Traefik ; Terraform : structure HCL, template, variables, absence de ${SNI}/secret) — verdict OK / RENVOI / BLOQUE + classification (critical / major / warning / info) ; sur défaut, RENVOI remis au Tech Lead, qui synthétise avec la revue sécurité avant tout renvoi au spécialiste créateur"
---

# Vérification qualité des livrables (Analyste QA)

## Objectif

Vérifier et durcir (par le contrôle) chaque livrable de la [voie suivie](../../protocols/scopes-and-axes.md) (docker-compose, configuration Terraform ou les deux) avant toute suite : vérification obligatoire. **L'Analyste QA ne modifie jamais le livrable** : sur défaut, il émet un RENVOI dans son rapport YAML, adressé au Tech Lead (Step 5).

> **Périmètre par scope.** Sur `new-stack` / `stack-update` / `security-patch` : l'Analyste QA vérifie le Terraform **et** le compose, et — ces deux livrables étant produits **en parallèle** — porte explicitement la **réconciliation de leur cohérence croisée** (domaine / FQDN, auth, réseau Traefik) ; tout désaccord est rapporté au Tech Lead (synthèse unique, cf. Step 5). Sous `infra-terraform` : il vérifie **uniquement le Terraform** (aucun compose n'est produit). Sous `config-change` : au juste nécessaire selon les livrables présents.

> Voie suivie selon le scope : [`scopes-and-axes.md` § Voies de Production](../../protocols/scopes-and-axes.md).

## Steps

### Step 1 — Prendre la tâche de revue (étape 2)

Le Tech Lead ouvre la tâche de l'Analyste QA en même temps que celle de la revue sécurité ([`security-delegation`](security-delegation.md)), quand tous les livrables sont remis. Parcours, version unique et jointure : [`reviewer.md` § Parcours de revue unique](../../protocols/reviewer.md#parcours-de-revue-unique-source-unique).

- Aucune revue pendant la Production : la QA n'intervient qu'à cette étape.
- Une seule passe sur le lot complet (compose et `.tfvars`), tous les points d'un coup, numérotation `P1…` stable.
- Après un lot de correctifs, la même tâche est rouverte et ne revoit que les `points_corriges` et leurs effets directs.

### Step 2 — Vérifier le Terraform (volet `.tfvars`, skill `terraform-qa`)

Sur les scopes produisant du Terraform, analyser le livrable `.tfvars` (skill `terraform-qa`) :

- Structure HCL.
- Conformité au template de configuration de stack.
- Cohérence des variables (dont `cloudflare_dns_nb`).
- **Absence de `${SNI}`** (domaines / URLs en clair) : sensor `terraform-no-sni`, écart = critique.
- **Absence de secret en clair** : sensor `plaintext-secret`, écart = critique.
- Absence de toute exécution Terraform.

Classement et rapport :

1. Classer les problèmes (critical / major / warning / info).
2. Rédiger chaque point de façon **autosuffisante** (`constat` / `cause` / `correction` / `domaine_correction`) dans le rapport YAML (`report-format.schema.yaml`).
3. Au moins un défaut `critical` / `major` / `warning` : `verdict = RENVOI`, rapporté au **Tech Lead** (qui renvoie au Spécialiste Terraform après synthèse).
4. Sinon : `verdict = OK`.

### Step 3 — Analyser et classer le compose (revue adversariale — plancher SG-3)

Sur les scopes produisant un compose, analyser :

- Syntaxe.
- Compatibilité Swarm : sensor `swarm-deploy-section`.
- Absence de secret en clair : sensor `plaintext-secret`.
- Réseaux, volumes, secrets.
- Hardening (skill `docker-composer`).

Classement et rapport :

1. Classer les problèmes (critical / major / warning / info).
2. Rédiger chaque point de façon **autosuffisante** dans le rapport YAML.
3. Au moins un défaut : `verdict = RENVOI`, rapport rendu au **Tech Lead** (qui renvoie au Spécialiste Docker après synthèse).
4. Sans défaut : `verdict = OK`.

Règles propres au volet Docker :

- La skill `dockerfile-validator` s'applique **uniquement aux stacks *build-from-source*** (`Dockerfile` construit localement, `build:` dans le compose) : elle valide alors le `Dockerfile`.
- Stack tirant des **images publiées** : `dockerfile-validator` ne s'applique pas.
- L'Analyste QA porte le **contrôle sécurité technique** (revue adversariale) sur chaque livrable de la voie suivie.
- Sur `security-patch` / `new-stack` : vérification `renforcé`, non abaissable.

### Step 4 — Cohérence Traefik

Lancer le sensor `traefik-coherence`, puis vérifier via **`traefik-manager-read`** que services, middlewares et entrypoints sont cohérents (aucune `configErrors`). Présenter la conformité et, le cas échéant, le verdict `RENVOI` avec les `id` des points à corriger.

### Step 5 — Rapport au Tech Lead (aucune correction directe)

**La QA remet son rapport au Tech Lead et à lui seul** : elle joint le YAML à sa tâche, puis la clôt, ou la bloque sur un écart critique ou majeur ; mention du Tech Lead selon [`reviewer.md`](../../protocols/reviewer.md) § Fin de revue.

- Elle ne mentionne **jamais** le spécialiste créateur et ne déclenche aucune correction.
- Elle ne s'adresse **jamais** à l'humain : sur un rapport bloquant, le Tech Lead présente le point.
- Elle ne produit qu'un rapport, jamais un livrable modifié.
- Synthèse, correctifs et suite : [`reviewer.md`](../../protocols/reviewer.md) § Parcours de revue unique.

## Sensors

Outputs: rapport(s) QA (compose et / ou Terraform) + cohérence Traefik + verdict Terraform. Aucun gate humain propre : le travail final est validé en [`human-granular-validation`](../validation/human-granular-validation.md).
Imports: `swarm-deploy-section` (gate) et `traefik-coherence` (gate), **lancés par la QA** (propriétaire). `plaintext-secret` (write — **bloquant sur `security-patch` / `new-stack`**) et `terraform-no-sni` (write — **bloquant sur `security-patch` / `new-stack`**) sont **repris** du retour de l'auteur (`origine: repris`) si le `sha256` du livrable est identique, relancés sinon. Règle : [`governance-security.md`](../../protocols/governance-security.md) § « Un contrôle, un propriétaire ».
Review artifact: `rapport-qa.md` porte la section `## Review` (revue adversariale de l'Analyste QA, plancher SG-3).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : motifs de non-conformité récurrents compose ou Terraform, patterns de hardening, corrections QA répétées. Toute règle touchant la sécurité repasse au contrôle sécurité (Architecte de sécurité Homelab, SEC-2 / SEC-4).
