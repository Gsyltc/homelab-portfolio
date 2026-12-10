---
slug: intent-scope-approval
phase: ideation
execution: ALWAYS
condition: "Always executes — gate humain léger"
lead_agent: Tech Lead Homelab
support_agents: []
mode: inline
summary_confirmation: required
reviewer: null
review_class: none
human_gate: light
produces: [intention_perimetre_approuves, scope_confirme, arbitrage_swarm_proxmox, label_cible_pose, fqdn_valide, auth_type_valide, database_service_valide, traefik_network_valide]
consumes: [{artifact: intention_capturee, required: true}, {artifact: scope_propose, required: true}, {artifact: axes_proposes, required: true}, {artifact: cibles_disponibles, required: true}, {artifact: auth_type_preselectionne, required: true}, {artifact: database_service_preselectionne, required: true}, {artifact: traefik_network_preselectionne, required: true}]
requires_stage: [scope-detection, deployment-target-preselection, auth-preselection-laya, database-preselection-laya, network-preselection]
sensors: [initial-proposal]
scopes: [stack-update, new-stack, config-change, security-patch, infra-terraform]
inputs: "Intention capturée, scope + axes proposés"
outputs: "Intention + périmètre approuvés (gate léger), scope confirmé"
---

# Approbation de l'intention et du périmètre (gate humain léger)

## Objectif

Valider *qu'on part dans la bonne direction* et confirmer le scope, avant d'engager le Cadrage.

## Steps

### Step 1 — Présenter la proposition initiale

C'est la **première sollicitation de l'humain** : tout ce qui précède s'exécute sans question (sauf intention ambiguë, `intent-capture`). Un seul message, au format [`output-format`](../../protocols/output-format.md) §3. Chaque ligne est validée séparément (Keep / Modify / Redo).

Décisions de cette phase, une ligne chacune, et source de leur proposition par défaut :

| # | Décision | Source |
| --- | --- | --- |
| D1 | Intention | reformulation de [`intent-capture`](intent-capture.md) Step 1 |
| D2 | Scope et axes | [`scope-detection`](scope-detection.md) — la confirmation peut monter le contrôle, jamais le descendre sans trace |
| D3 | Cible de déploiement | [`deployment-target-preselection`](../initialisation/deployment-target-preselection.md) |
| D4 | FQDN d'exposition | règle `${fqdn}` de [`required-parameters-collection`](../cadrage/required-parameters-collection.md) |
| D5 | Authentification | [`auth-preselection-laya`](../initialisation/auth-preselection-laya.md) |
| D6 | Base de données | [`database-preselection-laya`](../initialisation/database-preselection-laya.md) |
| D7 | Réseau Traefik | [`network-preselection`](../initialisation/network-preselection.md) |

- **Valeurs Vault** : liste issue de [`intent-capture`](intent-capture.md) Step 3 ; catégories et marqueur.
- **D3 à D7 et Valeurs Vault** : stacks uniquement.

### Step 2 — Gate léger (Keep / Modify / Redo)

L'humain approuve ou ajuste. C'est un gate **léger** : il valide *quoi* et *jusqu'où*, pas *comment* (les paramètres détaillés sont figés en Cadrage). Sur les scopes légers (`config-change`), ce gate reste **resserré** sans être supprimé. Rien n'engage le Cadrage tant que l'intention et le périmètre ne sont pas approuvés et le scope confirmé ; l'auto-détection du contrôle est un plancher ([`scopes-and-axes`](../../protocols/scopes-and-axes.md)).

### Step 3 — Poser le label de cible

Une fois la cible validée à la ligne D3, poser sur l'issue (et sur ses sous-issues de livrable) le label correspondant : **Docker Swarm** → `Docker Swarm` ; **Proxmox** → `Proxmox`. Jamais avant cette validation.

### Step 4 — Arrêter Laya

Une fois le gate léger accepté, arrêter le service Laya (skill `laya`, `laya_ensure.py stop`). Gate non accepté (Modify / Redo) : le laisser actif ; il s'arrête à l'acceptation. Un nouvel appel le redémarre à la demande.

## Sensors

Outputs: intention + périmètre approuvés, scope confirmé, cible (`arbitrage_swarm_proxmox`), `${fqdn}`, `${auth_type}`, `${database_service}` et `${traefik_network}` validés (repris en Cadrage sans redemander). Imports: `initial-proposal` (gate — ✅ requis avant de poster la proposition ; bloquant sur `new-stack` / `infra-terraform`). Frontière **Idéation → Cadrage** : gate `artefacts-presents` (intention, scope confirmé) + approbation périmètre tracée — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : ce stage **porte le gate humain léger** d'Idéation — le Tech Lead **n'y remonte aucun** candidat-règle : ceux capturés depuis `intent-capture` sont consignés (`[candidat-règle]`) et remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)), sans mélange avec la validation de l'intention. Persistance des apprentissages **confirmés** dans `homelab/rules/` (jamais dans le run courant — application au prochain workflow).
