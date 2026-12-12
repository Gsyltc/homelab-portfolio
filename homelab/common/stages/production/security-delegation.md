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
human_gate: granular
produces: [controle_securite_posture, branchement_gravite_securite]
consumes: [{artifact: livrable_tfvars, required: false}, {artifact: livrable_compose, required: false}]
requires_stage: [terraform-configuration, docker-compose-creation]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Livrables compose et / ou Terraform livrés (même version que celle soumise à la QA)"
outputs: "Jugement de posture sécurité (Architecte de sécurité Homelab) + branchement par gravité : critique/majeur → rapport remis au Tech Lead, qui seul interroge l'humain après synthèse avec la QA ; non critique → rapport remis au Tech Lead, un seul lot de correctifs"
---

# Délégation sécurité (Tech Lead → Architecte de sécurité Homelab)

> Étape de revue sécurité **dédiée**, ouverte avec la vérification QA ([`quality-assurance.md`](quality-assurance.md)), sur la **même version** des livrables. Elle **ne remplace jamais** le contrôle sécurité technique de l'Analyste QA (plancher SG-3) : elle ajoute le jugement de posture et formalise le **branchement par gravité**. Parcours et jointure : [`reviewer.md` § Parcours de revue unique](../../protocols/reviewer.md#parcours-de-revue-unique-source-unique).

## Objectif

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

### Step 3 — Synthèse avec la QA, puis branchement par gravité

**Seul le Tech Lead parle à l'humain.** L'Architecte de sécurité et l'Analyste QA ne sollicitent jamais l'humain, même sur un constat critique, bloquant ou à décision. Sur un rapport bloquant (`verdict = BLOQUE`, constat critique / majeur, `arbitrage_requis: true`), le Tech Lead passe l'issue `blocked` et s'adresse à l'humain, après avoir lu les deux rapports.

Au réveil unique, le Tech Lead rend la **synthèse unique** ([`reviewer.md`](../../protocols/reviewer.md) § Parcours de revue unique, étape 4). Aucun correctif n'est délégué avant elle.

- **Au moins un constat critique / majeur, ou un point à décision humaine.** Issue `blocked`. Le Tech Lead présente **toute la synthèse en un message** ([`output-format`](../../protocols/output-format.md), proposition par défaut par décision) ; l'humain tranche élément par élément :
  - **Modify** → un seul lot de correctifs par livrable (Docker / Terraform), puis nouvelle étape de revue sur les éléments corrigés (étape 6 du parcours).
  - **Redo** → retour en Production sur le livrable concerné, même boucle.

  Lecture de la réponse : `gate.py parse`, chaque ligne `candidats` consignée sur l'issue ; signature `securite-<domaine_correction>`, `stage: security-delegation` ([`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles »).

  La revue sécurité n'est **close** (`controle_securite_posture`) que lorsqu'il ne reste aucun constat critique / majeur. La [validation humaine granulaire](../validation/human-granular-validation.md) ne reçoit que des livrables dont la revue sécurité est close.

- **Constats non critiques seulement, sans décision humaine.** Le Tech Lead délègue un seul lot de correctifs par livrable, puis nouvelle étape de revue sur les éléments corrigés. Les constats mineurs restants sont listés dans la validation humaine granulaire.

Quel que soit le branchement, les **invariants non contournables** restent pleins (liste
autoritaire : [`governance-security.md` § Invariants non contournables](../../protocols/governance-security.md#invariants-non-contournables)).

## Sensors

Outputs: jugement de posture sécurité + branchement par gravité consigné (piste d'audit sur l'issue).
Aucun sensor déclaré : l'Architecte de sécurité **ne relance rien** et **consomme** les verdicts de l'auteur et de la QA (`sensors_resultats`, même `sha256`) pour porter son jugement de posture. Règle : [`governance-security.md`](../../protocols/governance-security.md) § « Un contrôle, un propriétaire ». Les sensors bloquants (`plaintext-secret`, `terraform-no-sni`) restent bloquants chez leur propriétaire.
Review artifact: `controle-securite.md` porte la section `## Review` (revue adversariale de l'Architecte de sécurité Homelab, plancher SG-3 — jamais portée / remplacée / conditionnée par un gate / sensor advisory).

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : candidats-règles (motifs de posture récurrents, branchements de gravité) : arbitrages captés par `gate.py parse` (Step 3), remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)); toute règle touchant la sécurité repasse au contrôle sécurité (Architecte de sécurité Homelab, SEC-2 / SEC-4).
