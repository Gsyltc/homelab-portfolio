---
slug: intent-scope-approval
phase: ideation
execution: ALWAYS
condition: "Always executes — le gate n'est posté que si une décision de QUOI reste (Step 1) ; sinon les éléments déduits sont consignés (Step 4)"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: light
produces: [routage_domaine_decide, intention_perimetre_approuves, scope_confirme, arbitrage_swarm_proxmox, label_cible_pose, elements_deduits_ideation, decision_quoi_tracee, cible_retenue]
consumes: [{artifact: intention_capturee, required: true}, {artifact: scope_propose, required: true}, {artifact: axes_proposes, required: true}, {artifact: detection_stack_existante_vs_nouvelle, required: false, required_on: [standard]}, {artifact: cibles_disponibles, required: false, required_on: [standard]}, {artifact: documentation_flux_n8n, required: false, required_on: [n8n]}, {artifact: documentation_home_assistant, required: false, required_on: [home-assistant]}, {artifact: intention_a_arbitrer, required: false}, {artifact: scope_a_arbitrer, required: false}, {artifact: domaine_a_arbitrer, required: false}, {artifact: flux_a_arbitrer, required: false}, {artifact: element_home_assistant_a_arbitrer, required: false}]
requires_stage: [stack-detection, intent-capture, scope-detection, domain-triage]
requires_stage_any_of: {standard: [deployment-target-preselection], n8n: [n8n-documentation], home-assistant: [home-assistant-documentation]}
sensors: []
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform, n8n-ecriture, n8n-lecture, home-assistant-ecriture, home-assistant-lecture]
inputs: "Intention, scope, axes, domaine et cibles constatés ; documentation du flux n8n ou de l'élément Home Assistant ; lignes à arbitrer"
outputs: "Gate léger de QUOI posté seulement s'il reste une décision ; sinon éléments déduits consignés pour le Cadrage"
---

# Gate léger de QUOI (posté si nécessaire)

## Objectif

Faire arbitrer les seules décisions d'intention (scope et axes, cible, domaine, flux n8n, élément Home Assistant) qui restent après la détection.

Trois voies : `standard` (stacks, avec constat des cibles), `n8n` (scopes `n8n-ecriture` et `n8n-lecture`, avec la documentation du flux) et `home-assistant` (scopes `home-assistant-ecriture` et `home-assistant-lecture`, avec la documentation de l'élément).

## Steps

### Step 1 — Évaluer l'activation

Le stage s'exécute toujours, après `intent-capture`, `scope-detection`, `domain-triage` et, selon la voie, `deployment-target-preselection` (`standard`), `n8n-documentation` (`n8n`) ou `home-assistant-documentation` (`home-assistant`). Le gate est posté si **au moins une** ligne ci-dessous est une décision. **Défaut fermé** : un artefact absent, illisible ou en échec rend la ligne décision, jamais déduite.

| Ligne | Décision si | Sinon : paramètre déduit |
| --- | --- | --- |
| Intention | `intention_a_arbitrer` présent, ou `intention_capturee` absent | `intention_capturee` |
| Scope et axes | `scope_a_arbitrer` présent, ou `scope_propose` ou `axes_proposes` absent | `scope_propose` et `axes_proposes` |
| Cible de déploiement | Stack nouvelle (`detection_stack_existante_vs_nouvelle`) et : Docker et Proxmox tous deux disponibles, ou `cibles_disponibles` absent, illisible, vide ou indisponible d'un côté | Stack existante : sa cible actuelle. Sinon la seule cible disponible |
| Domaine | `domaine_a_arbitrer` présent | Aucune ligne (domaine déjà tranché) |
| Flux n8n | `flux_a_arbitrer` présent (flux introuvable, plusieurs correspondances, incohérence avec le scope), ou `documentation_flux_n8n` absent ou illisible | `documentation_flux_n8n` |
| Élément Home Assistant | `element_home_assistant_a_arbitrer` présent (élément introuvable, plusieurs correspondances, incohérence avec le scope), ou `documentation_home_assistant` absent ou illisible | `documentation_home_assistant` |

- Cible : stacks uniquement (`domaine_detecte` = stack). Aucune ligne de cible sous les scopes n8n.
- Flux n8n : scopes n8n uniquement.
- Élément Home Assistant : scopes Home Assistant uniquement.
- Domaine à arbitrer (`domaine_a_arbitrer` présent) : seule la ligne de domaine est évaluée. Les autres lignes dépendent d'entrées pas encore produites (scope, documentation du flux ou de l'élément) : elles sont évaluées après la réponse, à la seconde présentation (Step 2).
- Scope `service-version-update` : hors de ce stage (un seul gate léger par parcours). Son scope proposé et son intention déduite sont confirmés au gate de [`version-update-approval`](../validation/version-update-approval.md) Step 2.
- Aucune ligne décision : aller au Step 4. Sinon : Step 2.
- Un seul gate léger par parcours : une ligne `a_representer` est re-présentée dans le même gate, sans nouveau gate. `Rejeter` sur la ligne `intention` annule la demande ([`conductor`](../../conductor.md), « La boucle aux gates »).

### Step 2 — Présenter le gate

Première sollicitation de l'humain : tout ce qui précède s'exécute sans question. Un seul message, au format [`output-format`](../../protocols/output-format.md) §2 et §3, gate `proposition-initiale`, type `light`. Chaque ligne est validée séparément (Accepter / Corriger / Rejeter).

- Lignes décision (Step 1) : décisions du tableau. Lectures possibles de l'intention : [`intent-capture`](intent-capture.md) Step 2 ; cas de domaine : [`domain-triage`](domain-triage.md) ; cas de flux : [`n8n-documentation`](n8n-documentation.md) Step 4 ; cas d'élément : [`home-assistant-documentation`](home-assistant-documentation.md) Step 4. Le Tech Lead relaie ces cas sans analyser le contenu du flux ni de l'élément.
- Lignes non décision : bloc « Paramètres déduits » ([`output-format`](../../protocols/output-format.md) §3), validées par l'accord global.
- Aucune ligne de COMMENT, aucune valeur Vault : `gate.py render` les refuse. Gate sans décision : `render` refuse aussi la notification.
- Le scope n'est jamais engagé en silence. La confirmation peut monter le contrôle, jamais le descendre sans trace ([`scopes-and-axes`](../../protocols/scopes-and-axes.md)). Sur `config-change`, le gate reste resserré.
- Rien n'engage le Cadrage tant que les lignes ne sont pas validées.

**Domaine à arbitrer : deux présentations, un seul gate**

1. Première présentation : la ligne de domaine seule, avec les plateformes possibles de `domaine_a_arbitrer`.
2. Réponse (Step 3) : le domaine tranché est consigné (`routage_domaine_decide`), l'étiquette de domaine posée ([`domain-triage`](domain-triage.md) Step 4).
3. Après la réponse, dans cet ordre : [`scope-detection`](scope-detection.md) Step 2 sous le domaine tranché, puis [`n8n-documentation`](n8n-documentation.md) ou [`home-assistant-documentation`](home-assistant-documentation.md).
4. Seconde présentation, même gate `proposition-initiale`, sans nouveau gate : Step 1 réévalué sur les artefacts produits. Lignes décision (intention, scope et axes, flux ou élément) validées séparément ; lignes non décision en « Paramètres déduits ».
5. Aucune ligne décision à la seconde présentation : Step 4. Une nouvelle réponse sur la ligne de domaine reprend à l'étape 1.
6. Exception de graphe : le front-matter déclare l'ordre nominal (documentation du flux ou de l'élément avant le gate). Pour un domaine à arbitrer, la première présentation précède ces stages : c'est la seule exception. Dans ce cas seulement, ce stage produit `routage_domaine_decide` ; dans les autres cas, `domain-triage` le produit.

### Step 3 — Capter les candidats

À la lecture de la réponse (`gate.py parse`), consigner chaque ligne `candidats` sur l'issue. Règle : [`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles ».

- `stage: intent-scope-approval`.
- Signatures : `intention`, `scope-axes`, `cible-deploiement`, `domaine`, `flux-n8n`, `element-home-assistant`.

### Step 4 — Consigner les éléments déduits (gate non posté)

Aucun message à l'humain, aucune notification. Consigner sur l'issue, sans mention humaine, une ligne par élément déduit (intention, scope, axes, cible) avec sa valeur et sa source : artefact `elements_deduits_ideation`.

- Ces lignes sont reprises en tête du premier message du Cadrage, validées une à une par son gate (`granular`) : aucun accord implicite. Sous `n8n-ecriture`, le Cadrage est `n8n-proposal` ; sous `home-assistant-ecriture`, `home-assistant-proposal`.
- Sous `n8n-lecture` et `home-assistant-lecture`, aucun Cadrage : les éléments déduits restent consignés sur l'issue, sans effet d'écriture.
- Aucun artefact de COMMENT n'est produit avant ce message.

### Step 5 — Poser l'étiquette de cible

Stacks uniquement. Une fois la cible validée, poser l'étiquette correspondante (Docker Swarm ou Proxmox) sur l'issue et ses sous-issues de livrable : [`plateforme`](../../protocols/plateforme.md) § Étiquettes. Jamais avant cette validation.

- Gate posté : après son acceptation.
- Gate non posté : à l'acceptation du premier message du Cadrage, qui reprend la cible déduite.

## Sensors

Outputs: gate posté : intention, scope, axes et cible validés, étiquette de cible posée. Gate non posté : `elements_deduits_ideation` consigné ; scope, intention et cible déduits sont validés au Cadrage. Sortie de l'Idéation : gate `phase1-sortie` (`cible_retenue` bloquante sur `new-stack` / `infra-terraform`, `lien_documentation_officielle` et `cibles_disponibles` sous les scopes de stack, `documentation_flux_n8n` sous les scopes n8n, `documentation_home_assistant` sous les scopes Home Assistant) — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: none.

## Learn

Voir [`stage-protocol`](../../protocols/stage-protocol.md#learn). Corrections Corriger et Rejeter captées au Step 3. Gate non posté : rien à capter.
