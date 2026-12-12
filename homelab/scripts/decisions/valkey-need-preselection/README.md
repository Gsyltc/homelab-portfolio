# Valkey : pré-sélection de `valkey_enabled`

Règles communes : [`README.md`](../README.md). Moteur : skill `laya`. Stage : [`laya-preselection`](../../../common/stages/initialisation/laya-preselection.md). Sortie : `valkey_enabled_preselectionne_laya`, section `valkey` de `preselection.json` (Docker Swarm et Proxmox). Cadre : [ADR-0073](../../../../decisions/0073-laya-activation-valkey.md).

## Contrat v4

`valkey-need-preselection.questions.json` : règle `etapes`, une question `noul` sur un fait.

| Question (fait observé) | Résultat |
|---|---|
| La documentation cite-t-elle Redis ou Valkey dans une section, ou annonce-t-elle des variables d'environnement `REDIS` ou `VALKEY` ? | « oui » : `true` |
| Aucune mention | `false`, motif `aucune_mention_valkey_redis` |

- Redis ou Valkey : même résultat. Dans les deux cas, l'application utilise le Valkey du Homelab.
- Garde de preuve : terme `redis` ou `valkey` dans l'extrait (les variables `REDIS_*` et `VALKEY_*` le contiennent).
- Abstention sur la question : `humain` / `review` (`options`).
- Le `false` est une valeur du contrat, validée par l'humain au gate léger.
- Pages à fournir : prérequis, architecture, installation ou configuration. Les pages d'authentification ou de base de données citent rarement Redis : sans page utile, le défaut `false` est faux.
- Limite mesurée : un outil dont le sujet est Redis (sauvegarde, supervision) donne un faux « oui ».

Tests : [`test_contracts.py`](../test_contracts.py). `laya.schema.json` décrit l'artefact.
