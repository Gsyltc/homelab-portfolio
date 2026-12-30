---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-06"
supersedes: "0054-ecriture-vault-creation-cles-nouvelle-stack.md"
superseded_by: ""
---

# Écriture des clés Vault d'une nouvelle stack, y compris les clés humain

## Status

Accepted

## Date de création

2026-12-06

## Contexte

- **Problème** : une nouvelle stack peut être déployée alors que des clés Vault de valeur inconnue n'existent pas encore ; l'échec survient à l'exécution, loin de sa cause.
- **Technique** : Vault KV v2 fournit le check-and-set ; l'écriture est aujourd'hui limitée à la création de clés d'une stack, et les clés `humain` en sont exclues.
- **Métier** : les valeurs sensibles se génèrent, les valeurs non secrètes détenues par un tiers ne se devinent pas.
- **Organisation / humain** : un seul acteur écrit les clés, sur une liste soumise à validation humaine.
- **Tension** : « les clés doivent exister avant le déploiement » ⇄ « l'humain ne peut pas fournir toutes les valeurs avant la mise en service ».

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Échec sûr : aucune valeur provisoire n'atteint un déploiement | must |
| CRI-002 | Aucune valeur de secret émise, journalisée ou transmise | must |
| CRI-003 | Aucun privilège Vault nouveau au-delà de l'écriture encadrée de l'ADR-0054 | must |
| CRI-004 | Création seule : aucune clé existante écrasée | must |
| CRI-005 | Détection des clés manquantes au plus tôt | should |

## Décision

L'agent écrit les clés Vault d'une nouvelle stack, **y compris les clés `humain`**, en création seule et sous un identifiant d'écriture dédié. Une valeur `generable` est générée et marquée `to_change` ; une clé `humain` sans valeur validée n'est pas écrite ; aucune valeur provisoire n'atteint un déploiement (contrôle en [ADR-0058](0058-blocage-deploiement-valeurs-provisoires.md), lecture en [ADR-0059](0059-controle-valeurs-vault-sans-emission.md)).

- **Supersession** : décisions 1, 2, 4, 5, 6 et 7 de l'ADR-0054 reprises à l'identique ; **seule sa décision 3 est remplacée** par les catégories ci-dessous. Tout ce que l'ADR-0054 énonce sans être repris ici reste en vigueur.
- **Catégories** :
  - `generable` — valeur sensible ou secrète (mot de passe, clé, jeton, secret client) : générée par l'agent, préfixée `to_change-<valeur générée>`.
  - `variable` — valeur non secrète, connue et validée : écrite telle quelle.
  - `humain` — valeur non secrète détenue par l'humain ou par un tiers : écrite telle quelle **si et seulement si** une valeur déduite a été validée par l'humain avant l'écriture ; sinon la clé n'est pas écrite.
  - Doute sur le caractère secret d'une valeur → `generable` (échec sûr) ; catégorie absente → `humain`.
- **Marqueur unique** : seul `to_change` marque une valeur provisoire. `-` et la valeur vide sont des valeurs réservées, refusées comme placeholder. `VERSION` reste hors du périmètre des valeurs provisoires.
- **Écriture encadrée** :
  - déclenchement par un « oui » explicite à la décision « écriture des clés Vault », sur la liste de clés montrée (défaut non, absence de réponse = non) ; une liste modifiée après le « oui » annule l'accord ;
  - **un seul agent d'écriture** ; les identifiants d'écriture sont absents de l'environnement des autres agents ; aucun repli sur l'identité de lecture ;
  - policy nominative `read` + `create` + `update` sur les deux chemins de la stack traitée, sans joker, ni `delete`, ni `destroy`, ni `list` ;
  - limites du rôle : `token_ttl` court et `token_max_ttl` identique, `token_num_uses` borné, `secret_id_ttl` et `secret_id_num_uses` limités, `token_bound_cidrs` restreint à l'hôte d'écriture ;
  - garde-fous techniques : création seule sans écrasement, check-and-set KV v2, injection des valeurs par l'environnement du processus (`env.K`, `env.V`), jamais en argument, `trap` effaçant les variables et révoquant le token, noms de stack et de clés validés par expression régulière.
- **Portée** : stacks créées après l'acceptation ; aucune stack existante n'est reprise.

## Conséquences

### Positives

- **POS-001** : les clés de la stack sont complètes dès la validation ; une clé manquante se voit tôt.
- **POS-002** : échec sûr — aucune valeur provisoire ne peut atteindre un déploiement.
- **POS-003** : aucune valeur émise ; seuls des noms de clés sont affichés.

### Négatives

- **NEG-001** : l'ADR-0054 est superseded ; son contenu n'est plus la source de vérité.
- **NEG-002** : un secret écrit en placeholder est inutilisable tant que l'humain ne l'a pas remplacé ; c'est l'effet voulu.
- **NEG-003** : un identifiant d'écriture supplémentaire est à provisionner et à maintenir, avec des limites de durée et de CIDR.
- **NEG-004** : une clé `humain` dont la valeur n'est pas validée bloque la stack jusqu'à la saisie humaine.

## Alternatives étudiées

### ALT-001 - Conserver l'ADR-0054 et la valeur provisoire `-`

L'écriture reste limitée aux clés `generable` et `variable` ; `-` sert de placeholder.

**Raison du rejet** : conflit d'ADR non résolu, et `-` est une valeur plausible pour une application, donc un échec silencieux.

### ALT-002 - Aucune écriture des clés `humain`

Les clés `humain` restent à créer par l'humain dans l'interface Vault.

**Raison du rejet** : la stack reste bloquée sur une saisie manuelle complète, sans visibilité sur les clés manquantes.

## Notes d'implémentation

- **IMP-001** : gabarit `homelab-vault-access` Étape 4, règle absolue 7 (trois exceptions d'écriture) et description.
- **IMP-002** : `parametres.json` porte nom, catégorie et état par clé ; les sentinelles `-`, vide et `to_change` y sont réservées.
- **IMP-003** : gabarit `docker-composer` si son environnement d'exemple porte encore `-` par défaut.
- **IMP-004** : `plugins/homelab-assistant/README.md`, `CHANGELOG.md` et version mineure du plugin.

## Historique des amendements

2026-12-06 — Mise en conformité au gabarit : découpage en trois ADR (0057, 0058, 0059), retrait des références de pilotage, alternatives reformatées.

2026-12-14 — Exception : la clé de version est écrite sans « oui » à la décision d'écriture des clés Vault, sur la version validée au Cadrage ([ADR-0111](0111-version-image-placeholder-et-ecriture-cle-version.md)). Les garde-fous de cette décision restent en vigueur pour toute autre clé.

- 2026-12-27 : correction de forme ([ADR-0150](0150-forme-des-adr-verifiee-par-la-skill-sans-sensor-de-workflow.md)), décision inchangée : `Status` réduit à sa valeur, note d'origine déplacée ci-dessous.

  > Statut **Accepted** : acceptation du 2026-12-06 (`accepte_par`). Remplace l'[ADR-0054](0054-ecriture-vault-creation-cles-nouvelle-stack.md) : ses décisions 1, 2, 4, 5, 6 et 7 sont reprises telles quelles, sa décision 3 est remplacée.

- **2026-12-30** : remplacement partiel par [ADR-0166](0166-homelab-options-de-validation-nommees.md). Est remplacée : la proposition par défaut « non » de la décision « écriture des clés Vault ». La proposition est « oui », `Rejeter` vaut « non ». L'absence de réponse vaut toujours « non ».

## Références

- **REF-001** : [ADR-0054](0054-ecriture-vault-creation-cles-nouvelle-stack.md) — écriture Vault limitée à la création de clés.
- **REF-002** : [ADR-0058](0058-blocage-deploiement-valeurs-provisoires.md) — blocage du déploiement des valeurs provisoires.
- **REF-003** : [ADR-0059](0059-controle-valeurs-vault-sans-emission.md) — contrôle des valeurs sans émission.
