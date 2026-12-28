---
auteurs: Mika (agent), sur demande de Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab, Tech Lead Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-11"
supersedes: ""
superseded_by: ""
---

# Pré-sélection Laya de l'activation de Valkey

## Status

Accepted

## Date de création

2026-12-11

## Contexte

- **Problème** : `valkey_enabled` (`required-parameters-collection`) est proposé par le Tech Lead après lecture de la documentation. Le Homelab possède un Valkey mutualisé : la question est de savoir si l'application l'utilise.
- **Contrat** : `valkey-need-preselection` v4 (`homelab/scripts/decisions/valkey-need-preselection/`), règle `etapes`, une question `valkey_requis` : la documentation cite-t-elle Redis ou Valkey dans une section, ou annonce-t-elle des variables `REDIS_*` ou `VALKEY_*` ? Redis et Valkey donnent le même résultat : l'application utilise le Valkey du Homelab. « Oui » : `true`. Aucune mention : `false` (défaut explicite du contrat, motif `aucune_mention_valkey_redis`). Historique : v1 défaut `false`, v2 jamais de `false`, v3 question de négation `valkey_non_utilise` ; v4 revient au défaut `false` sur décision du Responsable de la plateforme (précision sur HOM-369), sans question de négation.
- **Mesure** (49 stacks, pages d'authentification et de base de données du corpus) : 10 `true`, 39 `false` par défaut. Sur 47 références (compose déployé) : 38 d'accord, 9 écarts : 8 stacks qui utilisent Redis ou Valkey, proposées `false` faute de mention dans les pages lues ; 1 faux « oui » (outil de sauvegarde dont le sujet est Redis).
- Ces pages parlent rarement de Redis. En production, le manifeste doit fournir une page de prérequis, d'architecture, d'installation ou de configuration ; sinon le défaut `false` est faux. L'humain valide la ligne au gate léger (alternative `true`).

## Critères de décision

Non consigné à la rédaction.

## Décision

Promouvoir `valkey-need-preselection` v4 en décision D9 du stage `laya-preselection`, sur accord du Responsable de la plateforme.

- Section `valkey` de `preselection.json`, exécutée par `laya_preselection.py` avec les autres contrats. Applicable aux stacks Docker Swarm **et** Proxmox.
- Pages : prérequis, architecture, installation ou configuration (décision `valkey` du manifeste). Sans page : `options` (`true`, `false`).
- `true` si Redis ou Valkey est cité (section ou variables `REDIS_*`, `VALKEY_*`), sinon `false` avec alternative `true`. Doute, abstention ou échec : `options`.
- Sensor `initial-proposal` : section `valkey` requise (`true`, `false`). Sensor `required-parameters` : `valkey_enabled` booléen requis pour `swarm` et `proxmox`.
- Verdict humain consigné comme les autres décisions (`valkey`) ; `false` est une valeur du contrat, donc valide pour `modify`.
- **Réserve** : étiquettes de référence indicatives (déduites du compose). Revue des seuils à 20 verdicts (ADR-0063).

## Conséquences

### Positives

- **POS-001** : proposition tracée (motif, alternative) ; le Cadrage ne pose plus la question à l'humain.

### Négatives

- **NEG-001** : sans page utile, une application qui utilise Redis ou Valkey est proposée `false` (8 stacks sur 15 dans la mesure). Atténuation : pages choisies, validation humaine.
- **NEG-002** : un outil dont le sujet est Redis donne un faux « oui » (liste `outils_de_cache` du corpus privé) ; corrigé par l'humain au gate léger.

## Alternatives étudiées

### ALT-001 - Jamais de `false` implicite (v2, v3)

**Raison du rejet** : décision du Responsable de la plateforme : sans mention, la réponse est « non ». La négation explicite est inutile.

### ALT-002 - Détection déterministe dans le compose

**Raison du rejet** : le compose n'existe pas pour une nouvelle stack.

## Notes d'implémentation

- **IMP-001** : [`preselection`](../homelab/common/stages/cadrage/preselection.md) (ex-`laya-preselection`), `homelab/scripts/laya_preselection.py` (décision `VALKEY`), sensor `initial_proposal.py`, [`intent-scope-approval`](../homelab/common/stages/ideation/intent-scope-approval.md), [`required-parameters-collection`](../homelab/common/stages/cadrage/required-parameters-collection.md).
- **IMP-002** : tests `test_contracts.py` (D9), `test_laya_preselection.py`, `test_sensors.py`.

## Historique des amendements

- 2026-12-16 : le lien d'IMP-001 vise la fiche `preselection` (Cadrage, [ADR-0083](0083-preselections-en-cadrage.md)). Sans changement de décision (HOM-508).
- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : rubrique « Critères de décision » ajoutée avec la mention « Non consigné à la rédaction ».

## Références

- **REF-001** : HOM-369, analyse HOM-348
- **REF-002** : [ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md), [ADR-0072](0072-stage-unique-de-preselection-laya.md)
- **REF-003** : Évaluation : `python3 scripts/laya-evaluation/evaluate_laya.py candidats --decision valkey` ([README](../scripts/laya-evaluation/README.md)), corpus et références privés, résultats hors dépôt. Références déduites du déploiement ou de lectures de l'agent : indicatives, non validées par un humain.
