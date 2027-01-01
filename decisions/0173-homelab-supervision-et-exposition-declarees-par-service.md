---
auteurs: [Sylvain Goubaud]
parties_prenantes: [Responsable de la plateforme Homelab]
accepte_par: Sylvain Goubaud
accepte_le: "2027-01-01"
supersedes: ""
superseded_by: ""
---

# homelab : supervision et exposition déclarées pour chaque service

## Status

Accepted

## Date de création

2027-01-01

## Contexte

- **Problème** : le contrôle des paramètres exige un niveau de criticité Uptime Kuma, même pour un service non supervisé.
- **Technique** : un service sans Authentik passe le contrôle quelle que soit son exposition publique.
- **Technique** : certains services protégés par leur propre authentification sont exposés avec le middleware `securedLocalAuth`.
- **Technique** : le module Terraform des services ne déclare ni `kuma_enabled` ni `authentik_mandatory`.
- **Métier** : les services de gestion, de supervision et les services sensibles ne doivent pas être publics sans choix explicite.
- **Tension** : ne poser aucune question inutile sur la supervision ⇄ ne jamais exposer un service sans choix tracé.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune exposition sans authentification qui ne soit tracée | must |
| CRI-002 | Aucune question quand la valeur par défaut convient | must |
| CRI-003 | Écart détectable par un contrôle automatique | should |

## Décision

Chaque service déclare sa supervision, son exposition et sa dispense d'Authentik.

**Supervision**

- `kuma_enabled = 1` par défaut, sans question ; le niveau `kuma_level` est alors requis.
- `kuma_enabled = 0` sur demande explicite seulement ; aucun autre paramètre `kuma_*` n'est alors écrit.
- `kuma_notification_names = nodered`, sauf indication contraire.

**Exposition (`cloudflare_dns_nb`)**

| Service | Valeur par défaut | Choix humain |
| --- | --- | --- |
| Nouveau, de gestion, de supervision ou sensible (sécurité du Homelab, données) | `0` | Question posée sur l'exposition |
| Autre nouveau service | Nombre d'hôtes publics (`1` en général) | Valeur affichée, abaissable à `0` |
| Existant | Valeur en place | Inchangé |

En cas de doute, le service est traité comme sensible.

**Authentification sans Authentik**

| Cas | Résultat |
| --- | --- |
| `cloudflare_dns_nb = 0` | Conforme |
| Exposé, authentification locale et `authentik_mandatory = 0` | Conforme |
| Exposé sans aucune authentification | Écart |
| Exposé, authentification locale sans `authentik_mandatory = 0` | Écart |

- `authentik_mandatory = 0` est écrit pour tout service à authentification locale, et refusé avec `forwardauth` ou `oidc`.
- Le middleware `securedLocalAuth`, lu sur la route en place, vaut authentification locale.
- Route illisible ou ambiguë : aucune déduction, la valeur est demandée.

## Conséquences

### Positives

- **POS-001** : un service non supervisé est accepté sans niveau de criticité fictif.
- **POS-002** : un service exposé sans authentification est détecté.
- **POS-003** : la dispense d'Authentik reste lisible dans la configuration du service.

### Négatives

- **NEG-001** : le classement d'un service comme sensible reste un jugement.
  - Mitigation : le classement et sa justification sont affichés avant validation.
- **NEG-002** : `authentik_mandatory = 0` repose sur une authentification locale que le contrôle ne vérifie pas.
  - Mitigation : la valeur est validée par l'humain et recoupée avec la route en place.
- **NEG-003** : tant que le module ignore les deux nouvelles clés, Terraform affiche un avertissement et crée les moniteurs déclarés.
  - Mitigation : déclarer les variables dans le module et vérifier qu'aucun `kuma_*` n'accompagne `kuma_enabled = 0`.
- **NEG-004** : les services existants à authentification locale sont en écart tant que la dispense n'est pas déclarée.
  - Mitigation : la proposer à la prochaine modification de chacun.

## Alternatives étudiées

### ALT-001 - Ignorer l'absence des paramètres Kuma

**Raison du rejet** : un niveau oublié ne serait plus détecté.

### ALT-002 - Exiger `cloudflare_dns_nb = 0` pour tout service sans Authentik

**Raison du rejet** : les services à authentification locale ne pourraient plus être exposés.

### ALT-003 - Dérogation par une raison écrite en texte libre

**Raison du rejet** : la dispense ne serait pas contrôlable ni visible dans la configuration.

## Notes d'implémentation

- **IMP-001** : contrôle des paramètres : accepter `kuma_enabled`, `cloudflare_dns_nb` et `authentik_mandatory`, sur Docker Swarm et Proxmox, et appliquer les deux tableaux.
- **IMP-002** : pré-sélection : Kuma sans objet si `kuma_enabled = 0` ; exposition proposée et justifiée.
- **IMP-003** : lecture d'un service existant : reprendre les valeurs en place et le middleware de la route en place.
- **IMP-004** : guides de configuration et de vérification Terraform : écrire les trois clés ; `securedLocalAuth` n'est plus classé « pas d'authentification ».
- **IMP-005** : module Terraform : déclarer `kuma_enabled` et `authentik_mandatory` (défaut `1`) ; `kuma_enabled = 0` désactive les moniteurs.
- **IMP-006** : réussite si les tests couvrent chaque ligne des deux tableaux.

## Historique des amendements

- `2027-01-01` — `kuma_enabled` et `authentik_mandatory` sont des booléens, décision inchangée. Partout dans ce document, `1` se lit `true` et `0` se lit `false` pour ces deux clés ; le défaut est `true`. Un nombre est refusé. `cloudflare_dns_nb` reste un nombre.

## Références

- **REF-001** : [ADR-0069 - Pré-sélection Laya de la criticité Uptime Kuma](0069-preselection-laya-criticite-uptime-kuma.md) — complète
- **REF-002** : [ADR-0083 - Pré-sélections en Cadrage](0083-preselections-en-cadrage.md) — complète
- **REF-003** : [ADR-0145 - Contrôles déterministes du cadrage homelab](0145-controles-deterministes-du-cadrage-homelab.md) — dépend de
- **REF-004** : [ADR-0070 - Pré-sélection Laya du groupe Authentik](0070-preselection-laya-groupe-authentik-et-groupe-secondaire.md) — dépend de
