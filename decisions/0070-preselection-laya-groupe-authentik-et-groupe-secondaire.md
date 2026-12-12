---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-11"
supersedes: ""
superseded_by: ""
---

# Pré-sélection Laya du groupe Authentik principal et propositions de groupe additionnel (D8)

## Status

Accepted

## Date de création

2026-12-11

## Contexte

- **Problème** : le groupe Authentik principal (`main_group`) d'une nouvelle stack est demandé à l'humain sans proposition, et le groupe additionnel d'une application OIDC (`oauth_additionnal_mapping`) n'a aucun cadre de choix.
- **Technique** : les décisions D5 à D7 combinent un modèle qui répond à des questions factuelles sur la documentation officielle et une règle déterministe en Python. Trois groupes existent : `Canada` (utilisateurs standard), `Développeurs` (applications de développement), `Gestion Gaston` (applications administratives ou techniques).
- **Sécurité** : un groupe plus large que nécessaire élargit l'accès à l'application.
- **Tension** : une proposition automatique utile ⇄ un risque d'accès trop large si la proposition est mauvaise.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Le modèle ne choisit jamais le groupe : la règle vit dans le contrat | must |
| CRI-002 | Doute ou échec du service : renvoi à l'humain, aucun groupe par défaut | must |
| CRI-003 | En cas d'hésitation, le groupe le plus restreint (moindre privilège) | must |
| CRI-004 | Mécanisme existant réutilisé (contrat, garde de preuve, journal) | should |

## Décision

Ajouter la décision Laya D8 : le groupe principal est proposé à partir de trois questions sur la documentation officielle.

| Question | Groupe |
| --- | --- |
| Application administrative ou technique | `Gestion Gaston` |
| Application de développement | `Développeurs` |
| Application pour les utilisateurs standard | `Canada` |

- Le « oui » de plus fort score donne le groupe. Moindre privilège : le groupe le plus restreint dont le score est à moins de 0,05 du meilleur l'emporte.
- Aucun « oui », contrat dérivé ou service indisponible : `humain`, sans groupe par défaut.
- Le groupe additionnel d'une application OIDC est facultatif et différent du groupe principal. Laya le propose en mode choix, à partir des mêmes trois questions : les autres groupes en « oui », du meilleur score au plus faible. L'humain retient un groupe proposé ou aucun ; la proposition par défaut est « aucun », car un groupe additionnel élargit l'accès.
- Les groupes et leurs usages sont décrits dans le contrat de la décision. La skill de configuration des applications porte sa propre référence des groupes, indépendante de ce mécanisme : aucun lien entre les deux.
- La proposition est toujours présentée avec sa source et jamais validée implicitement.

## Conséquences

### Positives

- **POS-001** : une proposition de groupe avant la production, avec la question retenue comme source.
- **POS-002** : les erreurs mesurées vont vers un groupe plus restreint, jamais vers un accès plus large.
- **POS-003** : règle testée sans réseau, journal commun avec D5 à D7.

### Négatives

- **NEG-001** : précision limitée. Mesure du 2026-12-11 sur 9 stacks dont le groupe est déployé : 4 accords, 4 groupes différents (tous plus restreints), 1 renvoi à l'humain. Le groupe déployé de référence n'est pas lui-même cohérent (un outil d'administration de conteneurs déployé dans `Canada`).
- **NEG-002** : les scores de Laya sont presque tous proches de 1 : le départage repose sur la marge et la garde de preuve lexicale.
- **NEG-003** : le service `laya-serve` devient un prérequis de l'initialisation pour cette décision ; son indisponibilité renvoie à l'humain.
- **NEG-004** : les stacks existantes portent `Gestion gaston` (casse différente) : le nom exact attendu par Authentik est à confirmer.
- **NEG-005** : les propositions de groupe additionnel sont fréquentes. Mesure du 2026-12-11 sur 49 stacks : au moins une proposition pour 30 d'entre elles (22 avec une, 8 avec deux). Le défaut reste « aucun » : l'humain doit retenir explicitement un groupe, jamais par défaut.

## Alternatives étudiées

### ALT-001 - Valeur la plus fréquente des stacks existantes

Reprendre le groupe le plus courant.

**Raison du rejet** : reflète l'historique, pas le type de l'application ; risque d'élargir l'accès.

### ALT-002 - « Oui » de plus fort score sans marge

Retenir strictement le meilleur score.

**Raison du rejet** : 3 accords sur 9, et des erreurs vers `Canada`, le groupe le plus large.

### ALT-003 - Choix humain sans proposition

Laisser l'humain choisir à chaque stack.

**Raison du rejet** : conserve l'échange supplémentaire que la décision vise à supprimer.

## Notes d'implémentation

- **IMP-001** : la pré-sélection s'exécute à l'initialisation, comme celles de l'authentification, de la base de données et de la criticité Kuma, et se valide au gate léger, seulement pour `forwardauth` et `oidc`. Le Cadrage reprend les groupes sans redemander.
- **IMP-002** : le groupe additionnel est enregistré sous le nom de la variable Terraform `oauth_additionnal_mapping`. Cette variable désigne un mapping de scope Authentik : la correspondance entre un groupe et son mapping reste à établir.
- **IMP-003** : suivi par le journal (rapport du journal de la skill `laya`) : part de propositions corrigées par l'humain.

## Historique des amendements

## Références

- **REF-001** : [ADR-0069 - Pré-sélection Laya de la criticité Uptime Kuma](0069-preselection-laya-criticite-uptime-kuma.md)
- **REF-002** : [ADR-0061 - Pré-sélection Laya de la base de données obligatoire](0061-preselection-laya-base-de-donnees-obligatoire.md)
