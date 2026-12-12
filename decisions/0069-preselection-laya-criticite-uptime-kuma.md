---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-11"
supersedes: ""
superseded_by: ""
---

# Pré-sélection Laya de la criticité Uptime Kuma (D7)

## Status

Accepted

## Date de création

2026-12-10

## Contexte

- **Problème** : le niveau de criticité `kuma_level` (`FATAL`, `ERROR`, `WARN`, `INFO`) d'une nouvelle stack n'a aucune proposition automatique. Il est découvert après la production des fichiers et coûte un échange supplémentaire avec l'humain.
- **Technique** : les décisions D5 (authentification) et D6 (base de données) combinent un modèle qui répond à des questions factuelles sur la documentation officielle et une règle déterministe en Python. Le niveau découle du type de service, pas d'un fait unique.
- **Métier** : l'humain a fixé la règle par type de service (dépendances, domotique critique, sécurité, réseau, alertes, automatisation, sauvegarde, administration, développement, application). Le niveau reste ajustable.
- **Tension** : une proposition fiable sans valeur par défaut implicite ⇄ des seuils de confiance non calibrés pour ce contrat.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Le modèle ne choisit jamais le niveau : la règle vit dans le contrat | must |
| CRI-002 | Doute ou échec du service : renvoi à l'humain, aucune valeur par défaut | must |
| CRI-003 | Niveau fondé sur le type de service, pas sur l'historique des stacks | should |
| CRI-004 | Mécanisme existant réutilisé (contrat, garde de preuve, journal) | should |
| CRI-005 | Proposition disponible avant la production | must |
| CRI-006 | Précision mesurée sur des étiquettes validées | should |

## Décision

Ajouter la décision Laya D7 : la criticité d'une nouvelle stack est proposée à partir de huit questions sur la documentation officielle, parmi lesquelles le « oui » de plus fort score donne le niveau (à égalité, la criticité la plus haute).

| Question | Niveau |
| --- | --- |
| Plusieurs autres services en dépendent (fichiers, base de données, proxy, authentification) | `FATAL` |
| Système domotique critique (serveur domotique, d'équipements, MQ) | `FATAL` |
| Sécurité, réseau ou alertes | `ERROR` |
| Serveur d'automatisation | `ERROR` |
| Serveur de sauvegarde | `WARN` |
| Serveur d'administration | `WARN` |
| Outil de développement | `INFO` |
| Application d'usage courant | `INFO` |

- Aucun « oui » (une question en doute est écartée tant qu'un « oui » existe), contrat dérivé ou service indisponible : `humain`, sans niveau par défaut.
- Le niveau est une proposition. L'humain la valide ou l'ajuste.
- Les types de service et leurs niveaux sont décrits dans le contrat de la décision. La skill de configuration des applications porte son propre guide de choix, indépendant de ce mécanisme : aucun lien entre les deux.
- Contrat (questions et règle), schéma et tests de contrat dans `homelab/scripts/decisions/kuma-level-preselection/` ; moteur de mesure dans la skill `laya` ([ADR-0071](0071-moteur-de-mesure-laya-generique-dans-la-skill.md)) ; journal des passages commun avec D5 et D6.

## Conséquences

### Positives

- **POS-001** : le niveau est proposé avant la production, avec la question qui l'a déterminé comme source.
- **POS-002** : la règle est lisible, testée sans réseau et modifiable sans toucher au modèle.
- **POS-003** : le journal commun permet de mesurer les corrections humaines et de proposer des seuils.

### Négatives

- **NEG-001** : précision limitée. Mesure du 2026-12-11 sur 37 services dont le niveau attendu a été validé par l'humain : 16 accords, 12 niveaux différents, 9 renvois à l'humain. Sans la garde de preuve, Laya répond « oui » à presque toutes les questions. Le niveau reste une proposition relue par l'humain.
- **NEG-002** : la garde de preuve repose sur des termes lexicaux : un « oui » faux reste possible, et le texte fourni doit présenter le service (une page d'authentification ou de base de données fausse la mesure).
- **NEG-003** : les scores de Laya sont presque tous proches de 1 : le départage entre types voisins reste fragile.
- **NEG-004** : le service `laya-serve` devient un prérequis de l'initialisation pour cette décision ; son indisponibilité renvoie à l'humain.

## Alternatives étudiées

### ALT-001 - Valeur la plus fréquente de la famille

Reprendre le niveau le plus courant parmi les stacks existantes du même domaine.

**Raison du rejet** : reflète l'historique, pas la criticité du service ; égalités fréquentes.

### ALT-002 - Choix humain sans proposition

Laisser l'humain choisir à partir du guide de criticité.

**Raison du rejet** : conserve l'échange supplémentaire que la décision vise à supprimer.

### ALT-003 - Niveau choisi directement par le modèle

Demander au modèle le niveau en une seule question.

**Raison du rejet** : le modèle ne choisit jamais la valeur ; la règle n'est ni testable ni traçable.

### ALT-004 - Premier « oui » dans l'ordre de criticité

Parcourir les questions de la criticité la plus haute à la plus basse et retenir la première réponse positive.

**Raison du rejet** : 11 accords, 16 niveaux différents et 10 renvois, contre 16, 12 et 9 pour le plus fort score (mesure du 2026-12-11).

| Critère | Poids | Retenue (D7) | ALT-001 | ALT-002 | ALT-003 | ALT-004 |
| --- | --- | --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | 0 | 0 | -3 | 0 |
| CRI-002 | 3 | 0 | -3 | 0 | -3 | 0 |
| CRI-003 | 2 | 0 | -2 | 0 | 0 | 0 |
| CRI-004 | 1 | 0 | -1 | 0 | 0 | 0 |
| CRI-005 | 3 | 0 | 0 | -3 | 0 | 0 |
| CRI-006 | 2 | 0 | 0 | 0 | 0 | -2 |
| **Total** | | **0** | **-6** | **-3** | **-6** | **-2** |

## Notes d'implémentation

- **IMP-001** : la pré-sélection s'exécute à l'initialisation, comme celles de l'authentification et de la base de données, et se valide au gate léger. Le Cadrage reprend le niveau sans redemander.
- **IMP-002** : poursuivre la calibration sur un corpus privé validé par l'humain (le scoring ne départage pas les types voisins). Tout changement de contrat suit la même procédure que D5 et D6 : ADR, confirmation humaine, contrôle sécurité.
- **IMP-003** : suivi : part de décisions `auto` corrigées par l'humain, issue du journal (rapport du journal de la skill `laya`).

## Historique des amendements

## Références

- **REF-001** : [ADR-0061 - Pré-sélection Laya de la base de données obligatoire](0061-preselection-laya-base-de-donnees-obligatoire.md)
- **REF-002** : [ADR-0063 - Garde de preuve et boucle de scoring Laya](0063-garde-de-preuve-et-boucle-de-scoring-laya.md)
