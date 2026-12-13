---
slug: security-delegation
phase: production
execution: CONDITIONAL
condition: "Dans la même étape de revue que la vérification QA, sur la même version des livrables, dès qu'un livrable touche une surface de sécurité (compose, Terraform, hardening, exposition, Traefik, secrets) — ignoré sous branches autonomes. Délégation Tech Lead → Architecte de sécurité Homelab."
lead_agent: Tech Lead Homelab
support_agents: [Architecte de sécurité Homelab]
mode: subagent
summary_confirmation: required
reviewer: Architecte de sécurité Homelab
review_class: adversarial
review_artifact: controle-securite.md
human_gate: none
produces: [controle_securite_posture]
consumes: [{artifact: livrable_tfvars, required: false, required_on: [compose-terraform, terraform]}, {artifact: livrable_compose, required: false, required_on: [compose-terraform, compose]}]
requires_stage: []
requires_stage_any_of: {compose-terraform: [terraform-configuration, docker-compose-creation], compose: [docker-compose-creation], terraform: [terraform-configuration]}
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Livrables compose et / ou Terraform livrés (même version que celle soumise à la QA)"
outputs: "Jugement de posture sécurité (Architecte de sécurité Homelab), constats classés par gravité, rapport remis au Tech Lead"
---

# Délégation sécurité (Tech Lead → Architecte de sécurité Homelab)

> Étape de revue sécurité **dédiée**, ouverte avec la vérification QA ([`quality-assurance.md`](quality-assurance.md)), sur la **même version** des livrables. Elle **ne remplace jamais** le contrôle sécurité technique de l'Analyste QA (plancher SG-3) : elle ajoute le jugement de posture et formalise le **branchement par gravité**. Parcours et jointure : [`reviewer.md` § Parcours de revue unique](../../protocols/reviewer.md#parcours-de-revue-unique-source-unique).

## Objectif

Voie suivie selon le scope : [`scopes-and-axes.md` § Voies de Production](../../protocols/scopes-and-axes.md).

Faire porter à l'Architecte de sécurité Homelab le **jugement de posture** sur les livrables
(hardening, secrets, exposition réseau, permissions, cohérence Traefik, absence de
`${SNI}`), dans la **même étape** que la QA, et router la suite selon la **gravité** des
constats.

## Steps

### Step 1 — Ouvrir la tâche de revue sécurité

Quand tous les livrables sont remis, le Tech Lead ouvre la tâche de l'**Architecte de sécurité Homelab** dans le **même tour** que celle de la QA (message A2A `delegation`).

- Objet : jugement de posture sécurité sur le lot complet, périmètre « sécurité de base d'un homelab ».
- Les deux revues portent sur la **même version** ; aucune n'attend l'autre.
- Ordre normatif contrôle sécurité → validation humaine : [`governance-security.md` § Contrôle sécurité systématique](../../protocols/governance-security.md#contrôle-sécurité-systématique).

### Step 2 — Jugement de posture et classification

L'Architecte de sécurité Homelab juge la posture et **classe** les constats par gravité (**critique / majeur** vs **non critique / mineur**). Chaque point est rédigé de façon autosuffisante (`constat` / `cause` / `correction` / `domaine_correction`). Il **remet son rapport au Tech Lead** : YAML joint à sa tâche, tâche close, sans commentaire ni mention ([`reviewer.md`](../../protocols/reviewer.md) § Fin de revue).

### Step 3 — Remise au Tech Lead

Le rapport remis (`controle_securite_posture`) clôt la tâche de revue. Le Tech Lead rend la synthèse unique avec la QA et branche par gravité dans [`central-quality-control.md`](central-quality-control.md) Step 0 bis. Aucun reviewer ne s'adresse à l'humain.

Les **invariants non contournables** restent pleins (liste autoritaire : [`governance-security.md` § Invariants non contournables](../../protocols/governance-security.md#invariants-non-contournables)).

## Sensors

Outputs: jugement de posture sécurité + branchement par gravité consigné (piste d'audit sur l'issue).
Aucun sensor déclaré : l'Architecte de sécurité **ne relance rien** et **consomme** les verdicts de l'auteur et de la QA (`sensors_resultats`, même `sha256`) pour porter son jugement de posture. Règle : [`governance-security.md`](../../protocols/governance-security.md) § « Un contrôle, un propriétaire ». Les sensors bloquants (`plaintext-secret`, `terraform-no-sni`) restent bloquants chez leur propriétaire.
Review artifact: `controle-securite.md` porte la section `## Review` (revue adversariale de l'Architecte de sécurité Homelab, plancher SG-3 — jamais portée / remplacée / conditionnée par un gate / sensor advisory).

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Candidats : motifs de posture récurrents, branchements de gravité ; arbitrages captés par `gate.py parse` (Step 3). Toute règle touchant la sécurité repasse au contrôle sécurité (Architecte de sécurité Homelab, SEC-2 / SEC-4).
