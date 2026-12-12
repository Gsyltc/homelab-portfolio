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
produces: [intention_perimetre_approuves, scope_confirme, arbitrage_swarm_proxmox, label_cible_pose, fqdn_valide, auth_type_valide, database_service_valide, traefik_network_valide, kuma_level_valide, main_group_valide, valkey_enabled_valide]
consumes: [{artifact: intention_capturee, required: true}, {artifact: scope_propose, required: true}, {artifact: axes_proposes, required: true}, {artifact: cibles_disponibles, required: true}, {artifact: auth_type_preselectionne, required: true}, {artifact: database_service_preselectionne, required: true}, {artifact: traefik_network_preselectionne, required: true}, {artifact: kuma_level_preselectionne, required: true}, {artifact: main_group_preselectionne, required: false}, {artifact: groupe_additionnel_propose, required: false}, {artifact: valkey_enabled_preselectionne, required: false}, {artifact: domaine_a_arbitrer, required: false}, {artifact: intention_a_arbitrer, required: false}]
requires_stage: [intent-capture, scope-detection, domain-triage, deployment-target-preselection, laya-preselection, network-preselection]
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

C'est la **première sollicitation de l'humain** : tout ce qui précède s'exécute sans question. Un seul message, au format [`output-format`](../../protocols/output-format.md) §3. Chaque ligne de décision est validée séparément (Keep / Modify / Redo).

Règles de ligne (une ligne sans alternative est un paramètre déduit), de numérotation (registre, aucun identifiant fixe) et de réponse : [`output-format`](../../protocols/output-format.md) §2.

| Élément | Source | Présenté comme |
| --- | --- | --- |
| Intention | reformulation de [`intent-capture`](intent-capture.md) Step 1 | paramètre déduit ; décision si `intention_a_arbitrer` (lectures possibles de [`intent-capture`](intent-capture.md) Step 2) |
| Scope et axes | [`scope-detection`](scope-detection.md) : la confirmation peut monter le contrôle, jamais le descendre sans trace | décision |
| Cible de déploiement | [`deployment-target-preselection`](../initialisation/deployment-target-preselection.md) | décision si Docker et Proxmox sont disponibles, sinon paramètre déduit |
| FQDN d'exposition | règle `${fqdn}` de [`required-parameters-collection`](../cadrage/required-parameters-collection.md) | paramètre déduit |
| Authentification | [`laya-preselection`](../initialisation/laya-preselection.md) | selon `preselection.json` (ci-dessous) |
| Base de données | [`laya-preselection`](../initialisation/laya-preselection.md) | selon `preselection.json` |
| Réseau Traefik | [`network-preselection`](../initialisation/network-preselection.md) | selon `preselection.json` |
| Criticité Uptime Kuma | [`laya-preselection`](../initialisation/laya-preselection.md) | selon `preselection.json` |
| Groupe Authentik principal | [`laya-preselection`](../initialisation/laya-preselection.md) | selon `preselection.json` (`forwardauth` ou `oidc` seulement) |
| Valkey | [`laya-preselection`](../initialisation/laya-preselection.md) | selon `preselection.json` (Docker Swarm et Proxmox) |
| Groupe additionnel OIDC | [`laya-preselection`](../initialisation/laya-preselection.md) | décision en mode choix : propositions Laya (`groupe_additionnel`), défaut `aucun`, l'humain retient un groupe ou aucun (`oidc` seulement) |

- **Selon `preselection.json`** : `options` ou `alternatives` → décision ; `deduit: true` → paramètre déduit ; ni l'un ni l'autre → décision sans alternative, signalée par un avertissement (format : sensor [`initial-proposal`](../../../sensors/sensors/initial-proposal.md)).
- **Cible, FQDN, authentification, base de données, réseau, criticité Kuma, groupes Authentik, Valkey et valeurs Vault** : stacks uniquement.

### Step 1 bis — Gate d'ouverture fusionné (option)

Le gate d'ouverture réunit ce message et la demande de paramètres du Cadrage ([`required-parameters-collection`](../cadrage/required-parameters-collection.md) Step 1 et 3) en **un seul message**. Il s'applique seulement si **toutes** les conditions sont réunies :

1. Stack (nouvelle stack Docker ou Proxmox).
2. Aucune section de `preselection.json` en `options` (aucun doute, aucune erreur Laya).
3. Aucun paramètre du Cadrage ne dépend d'une valeur que seul l'humain détient ([`conductor`](../../conductor.md), « Élément dépendant d'une valeur manquante »).
4. Si `oidc` : callback et scopes déterminés par la documentation officielle.

Sinon : deux gates, comme avant.

- Le Tech Lead prépare les paramètres du Cadrage avant de poster : il écrit `parametres.json` ([`required-parameters-collection`](../cadrage/required-parameters-collection.md) Step 4) et lance le sensor `required-parameters`, dont le verdict figure dans `## Sensors`. Rien n'est validé tant que le gate n'est pas accepté.
- Type de gate : `granular` (`--gate-type granular`), la fiche étant `light` seulement hors fusion.
- Gate `ouverture` ([`output-format`](../../protocols/output-format.md) §5), mêmes règles de ligne que ci-dessus.
- Un `Modify` ou `Redo` sur une ligne re-présente les lignes qui en dépendent (FQDN → redirect URI, authentification → paramètres OIDC), avec `parametres.json` mis à jour et le sensor relancé ; le gate n'est pas accepté tant qu'une ligne reste en attente.
- Gate accepté : le Cadrage reprend les paramètres sans redemander.

### Step 2 — Gate léger (Keep / Modify / Redo)

L'humain approuve ou ajuste (forme des réponses : [`output-format`](../../protocols/output-format.md) §2). C'est un gate **léger** : il valide *quoi* et *jusqu'où*, pas *comment* (les paramètres détaillés sont figés en Cadrage, ou ici si le gate est fusionné). Sur les scopes légers (`config-change`), ce gate reste **resserré** sans être supprimé. Rien n'engage le Cadrage tant que l'intention et le périmètre ne sont pas approuvés et le scope confirmé ; l'auto-détection du contrôle est un plancher ([`scopes-and-axes`](../../protocols/scopes-and-axes.md)).

### Step 2 bis — Verdict Laya

Pour chaque ligne pré-sélectionnée par Laya (décisions `auth`, `database`, `kuma`, `groupe`, `valkey`), skill `laya`, journal : consigner le verdict de l'humain (`keep`, `modify` ou `redo`) une fois le gate répondu, avec la tâche, la stack, la décision et, pour `modify`, la valeur retenue.

`modify` exige la valeur retenue. Un nouveau verdict remplace le précédent. Aucune ligne Laya : rien à consigner.

### Step 2 ter — Capter les candidats

Lire la réponse par `gate.py parse` et consigner chaque ligne `candidats` sur l'issue. Signature de chaque ligne `decision` : nom du paramètre en minuscules et tirets (`auth-type`, `fqdn`, `kuma-level`…), sinon `intention`, `scope-axes`, `cible-deploiement` ; `stage: intent-scope-approval`. Règle : [`output-format`](../../protocols/output-format.md) § « Capture des candidats-règles ».

### Step 3 — Poser le label de cible

Une fois la cible validée (décision ou paramètre déduit accepté), poser sur l'issue (et sur ses sous-issues de livrable) le label correspondant : **Docker Swarm** → `Docker Swarm` ; **Proxmox** → `Proxmox`. Jamais avant cette validation.

### Step 4 — Arrêter Laya

Une fois le gate léger accepté, arrêter le service Laya (skill `laya`, `laya_ensure.py stop`). Gate non accepté (Modify / Redo) : le laisser actif ; il s'arrête à l'acceptation. Un nouvel appel le redémarre à la demande.

## Sensors

Outputs: intention + périmètre approuvés, scope confirmé, cible (`arbitrage_swarm_proxmox`), `${fqdn}`, `${auth_type}`, `${database_service}`, `${traefik_network}`, `kuma_level`, `main_group`, le groupe additionnel et `valkey_enabled` validés (repris en Cadrage sans redemander). Imports: `initial-proposal` (gate — ✅ requis avant de poster la proposition ; bloquant sur `new-stack` / `infra-terraform`). Frontière **Idéation → Cadrage** : gate `artefacts-presents` (intention, scope confirmé) + approbation périmètre tracée — voir [`homelab/sensors/gates.md`](../../../sensors/gates.md).
Imports: none.

## Learn

Boucle d'apprentissage maison (voir [`homelab/rules/`](../../../rules/README.md)) : ce stage **porte le gate humain léger** d'Idéation — le Tech Lead **n'y remonte aucun** candidat-règle : ceux capturés depuis `intent-capture` sont consignés (`[candidat-règle]`) et remontés **en fin de workflow**, dans un message séparé ([`closure`](../validation/closure.md)), sans mélange avec la validation de l'intention. Persistance des apprentissages **confirmés** dans `homelab/rules/` (jamais dans le run courant — application au prochain workflow).
