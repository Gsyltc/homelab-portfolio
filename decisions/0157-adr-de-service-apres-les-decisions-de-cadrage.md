---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-28"
supersedes: "0135, 0145"
superseded_by: ""
---

# homelab : ADR de service rédigée après les décisions de cadrage

## Status

Accepted

## Date de création

2026-12-28

## Contexte

- **Problème** : l'ADR d'un service est acceptée avant que ses paramètres soient choisis, puis doit être amendée quand une valeur la contredit.
- **Technique** : seuls l'ajout et le retrait produisent une ADR ; un changement d'authentification ou d'exposition n'en produit aucune.
- **Métier** : l'ADR doit montrer les valeurs réellement retenues.
- **Tension** : connaître les valeurs ⇄ refuser un service avant tout travail de paramétrage.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | L'ADR porte les valeurs retenues | must |
| CRI-002 | Rien n'est produit sans ADR acceptée | must |
| CRI-003 | Aucun secret dans l'ADR | must |

## Décision

L'ADR d'un service ou d'une stack est rédigée et validée **après la validation des paramètres de cadrage** et avant toute production.

- **Demandes concernées** : ajout, suppression, remplacement, et modification qui change une décision de cadrage (authentification, base de données, exposition, stockage, cible, etc.). Une montée de version n'en produit pas.
- **Valeurs retenues** : la section `Décision` porte un tableau `Paramètre | Valeur retenue | Source`. Les clés de coffre y figurent par leur nom seul.
- **Modification** : nouvelle ADR qui `complète` ou `remplace` l'ADR acceptée du service, laquelle reste immuable.
- **Refus** : l'ADR est conservée en `Rejected` et la demande s'arrête avant la production.

Les revues, la validation ligne par ligne et la conservation de l'ADR restent inchangées.

## Conséquences

### Positives

- **POS-001** : L'ADR enregistre ce qui sera réellement produit.
- **POS-002** : Un changement de décision de cadrage est tracé.

### Négatives

- **NEG-001** : Un refus arrive après le paramétrage.
  - Mitigation : L'intention et le périmètre restent confirmés avant le cadrage.
- **NEG-002** : Davantage d'ADR à valider.
  - Mitigation : Les montées de version et les changements sans décision de cadrage sont exclus.

## Alternatives étudiées

### ALT-001 - Garder l'ADR avant le cadrage et l'amender

**Raison du rejet** : L'ADR acceptée ne porterait pas les valeurs et les amendements s'accumuleraient.

### ALT-002 - Produire une ADR pour toute modification

**Raison du rejet** : Des correctifs sans décision créeraient des ADR sans contenu.

## Notes d'implémentation

- **IMP-001** : déplacer la rédaction de l'ADR après la validation des paramètres et avant la production.
- **IMP-002** : contrôler le statut `Accepted` à l'entrée de la production et non plus pendant le cadrage.
- **IMP-003** : réussite si toute ADR de service créée ensuite porte le tableau des valeurs.

## Historique des amendements

- `2026-12-28` — Précision : une modification de l'authentification, du FQDN ou de l'exposition, du réseau, des ports, des volumes hôte, des clés Vault ou des privilèges produit toujours une ADR. L'ADR est analysée par le sensor `plaintext-secret` avant ses revues, en mode bloquant.

## Références

- **REF-001** : [ADR-0135 - ADR de suivi des services](0135-adr-de-suivi-des-services-et-stacks-homelab.md) — remplace
- **REF-002** : [ADR-0145 - Contrôles déterministes du Cadrage](0145-controles-deterministes-du-cadrage-homelab.md) — remplace
- **REF-003** : [ADR-0151 - ADR non acceptée, rien n'est engagé](0151-adr-non-acceptee-rien-n-est-engage-dans-les-trois-workflows.md) — dépend de
- **REF-004** : [ADR-0155 - Accepter, Corriger, Rejeter](0155-reponses-de-validation-homelab-accepter-corriger-rejeter.md) — dépend de
