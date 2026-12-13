---
slug: intent-scope-approval
phase: ideation
execution: CONDITIONAL
condition: "Au moins une décision de QUOI reste après `intent-capture`, `scope-detection`, `domain-triage` et `deployment-target-preselection` (Step 1, liste fermée ; détection absente, en échec ou en doute = décision)"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: light
produces: [intention_perimetre_approuves, scope_confirme, arbitrage_swarm_proxmox, label_cible_pose, elements_deduits_ideation]
consumes: [{artifact: intention_capturee, required: true}, {artifact: scope_propose, required: true}, {artifact: axes_proposes, required: true}, {artifact: detection_stack_existante_vs_nouvelle, required: true}, {artifact: cibles_disponibles, required: false}, {artifact: intention_a_arbitrer, required: false}, {artifact: scope_a_arbitrer, required: false}, {artifact: domaine_a_arbitrer, required: false}]
requires_stage: [stack-detection, intent-capture, scope-detection, domain-triage, deployment-target-preselection]
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Intention, scope, axes, domaine et cibles constatés ; lignes à arbitrer"
outputs: "Gate léger de QUOI posté seulement s'il reste une décision ; sinon éléments déduits consignés pour le Cadrage"
---

# Gate léger de QUOI (activé si nécessaire)

## Objectif

Faire arbitrer les seules décisions d'intention (scope et axes, cible, domaine) qui restent après la détection.

## Steps

### Step 1 — Évaluer l'activation

Le gate est posté si **au moins une** ligne ci-dessous est une décision. **Défaut fermé** : un artefact absent, illisible ou en échec rend la ligne décision, jamais déduite.

| Ligne | Décision si | Sinon : paramètre déduit |
| --- | --- | --- |
| Intention | `intention_a_arbitrer` présent, ou `intention_capturee` absent | `intention_capturee` |
| Scope et axes | `scope_a_arbitrer` présent, ou `scope_propose` ou `axes_proposes` absent | `scope_propose` et `axes_proposes` |
| Cible de déploiement | Stack nouvelle (`detection_stack_existante_vs_nouvelle`) et : Docker et Proxmox tous deux disponibles, ou `cibles_disponibles` absent, illisible, vide ou indisponible d'un côté | Stack existante : sa cible actuelle. Sinon la seule cible disponible |
| Domaine | `domaine_a_arbitrer` présent | Aucune ligne (domaine déjà tranché) |

- Cible : stacks uniquement (`domaine_detecte` = stack).
- Scope `service-version-update` : hors de ce stage (un seul gate léger par parcours). Son scope proposé et son intention déduite sont confirmés au gate de [`version-update-application`](../validation/version-update-application.md) Step 2.
- Aucune ligne décision : aller au Step 4. Sinon : Step 2.
- Un seul gate léger par parcours : un Modify ou Redo re-présente la ligne dans le même gate, sans nouveau gate.

### Step 2 — Présenter le gate

Première sollicitation de l'humain : tout ce qui précède s'exécute sans question. Un seul message, au format [`output-format`](../../protocols/output-format.md) §2 et §3, gate `proposition-initiale`, type `light`. Chaque ligne est validée séparément (Keep / Modify / Redo).

- Lignes décision (Step 1) : décisions du tableau. Lectures possibles de l'intention : [`intent-capture`](intent-capture.md) Step 2 ; cas de domaine : [`domain-triage`](domain-triage.md).
- Lignes non décision : bloc « Paramètres déduits » ([`output-format`](../../protocols/output-format.md) §3), validées par le Keep global.
- Aucune ligne de COMMENT, aucune valeur Vault : `gate.py render` les refuse. Gate sans décision : `render` refuse aussi la notification.
- Le scope n'est jamais engagé en silence. La confirmation peut monter le contrôle, jamais le descendre sans trace ([`scopes-and-axes`](../../protocols/scopes-and-axes.md)). Sur `config-change`, le gate reste resserré.
- Rien n'engage le Cadrage tant que les lignes ne sont pas validées.

### Step 3 — Capter les candidats

À la lecture de la réponse (`gate.py parse`), consigner chaque ligne `candidats` sur l'issue. Règle : [`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles ».

- `stage: intent-scope-approval`.
- Signatures : `intention`, `scope-axes`, `cible-deploiement`, `domaine`.

### Step 4 — Consigner les éléments déduits (gate non posté)

Aucun message à l'humain, aucune notification. Consigner sur l'issue, sans mention humaine, une ligne par élément déduit (intention, scope, axes, cible) avec sa valeur et sa source : artefact `elements_deduits_ideation`.

- Ces lignes sont reprises en tête du premier message du Cadrage, validées une à une par son gate (`granular`) : aucun Keep implicite.
- Aucun artefact de COMMENT n'est produit avant ce message.

### Step 5 — Poser l'étiquette de cible

Une fois la cible validée, poser l'étiquette correspondante (Docker Swarm ou Proxmox) sur l'issue et ses sous-issues de livrable : [`plateforme`](../../protocols/plateforme.md) § Étiquettes. Jamais avant cette validation.

- Gate posté : après son acceptation.
- Gate non posté : à l'acceptation du premier message du Cadrage, qui reprend la cible déduite.

## Sensors

Outputs: gate posté : intention, scope, axes et cible validés, étiquette de cible posée. Gate non posté : `elements_deduits_ideation` consigné ; scope, intention et cible déduits sont validés au Cadrage. Sortie de l'Idéation : gate `phase1-sortie` (`cible_retenue` bloquante sur `new-stack` / `infra-terraform`) — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : les corrections de l'humain (Modify, Redo) sont captées au Step 3, à la lecture des réponses. Qualification et remontée : en fin de workflow, dans un message séparé ([`closure`](../validation/closure.md)). Gate non posté : rien à capter. Persistance des apprentissages **confirmés** dans `homelab/rules/` (jamais dans le run courant).
