---
auteurs: Sylvain Goubaud
parties_prenantes: Responsable de la plateforme Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-10"
supersedes: "0064-aucune-information-authentification-renvoi-humain.md"
superseded_by: ""
---

# Extrait sans information d'authentification : forwardauth

## Status

Accepted

## Date de création

2026-12-10

## Contexte

- **Problème** : l'[ADR-0064](0064-aucune-information-authentification-renvoi-humain.md) renvoie à l'humain un extrait sans aucun terme d'authentification. Le responsable de la plateforme préfère le défaut `forwardauth`, déjà appliqué quand l'extrait parle d'authentification sans mode trouvé.
- **Technique** : `forwardauth` place le fournisseur d'identité devant l'application ; l'accès est refusé tant que l'utilisateur n'est pas authentifié.
- **Organisation / humain** : le type reste présenté à l'humain pour validation avant toute production.
- **Tension** : ne rien décider sans information ⇄ un défaut sûr, uniforme et sans question supplémentaire.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Le défaut n'ouvre aucun accès non authentifié | must |
| CRI-002 | Le cas « sans information » reste visible pour l'humain | must |
| CRI-003 | Pas d'appel inutile au service | nice-to-have |

## Décision

Un extrait sans aucun terme d'authentification reçoit `forwardauth` en décision automatique, sans appel à Laya.

- Motif : `defaut_forwardauth_sans_information`.
- La proposition est marquée « déduite » et sa justification signale l'absence d'information ; l'humain la valide ou la corrige.
- Le champ `information_minimale` du contrat reste le critère de détection.
- Remplace la décision de l'[ADR-0064](0064-aucune-information-authentification-renvoi-humain.md) (renvoi à l'humain, motif `aucune_information_authentification`).

## Conséquences

### Positives

- **POS-001** : un seul défaut, que l'extrait parle d'authentification ou non.
- **POS-002** : moins de renvois à l'humain ; aucun appel au service pour ces extraits.
- **POS-003** : `forwardauth` refuse l'accès non authentifié (CRI-001).

### Négatives

- **NEG-001** : une décision automatique repose sur une documentation muette ; une page mal choisie donne `forwardauth` sans que l'humain le remarque si la mention « déduite » est ignorée.
- **NEG-002** : `forwardauth` sur une application qui ne peut pas désactiver son authentification locale impose une double connexion.
- **NEG-003** : la règle d'authentification est un invariant de sélection ; la revue de l'Architecte de sécurité Homelab n'est pas faite à l'acceptation.

## Alternatives étudiées

### ALT-001 - Renvoyer à l'humain

Statu quo de l'[ADR-0064](0064-aucune-information-authentification-renvoi-humain.md).

**Raison du rejet** : un renvoi pour un cas où le défaut est déjà sûr ; le responsable de la plateforme retient `forwardauth`.

### ALT-002 - Interroger Laya malgré l'absence d'information

Appel au service sur un extrait vide.

**Raison du rejet** : sans information, Laya répond un thème, pas un fait ; coût sans valeur.

## Notes d'implémentation

- **IMP-001** : le contrat reste en version 6 ; seul le comportement du script change.
- **IMP-002** : [ADR-0064](0064-aucune-information-authentification-renvoi-humain.md) est `Superseded` (`superseded_by` renseigné).

## Références

- **REF-001** : [ADR-0064 - Extrait sans information d'authentification](0064-aucune-information-authentification-renvoi-humain.md)
- **REF-002** : [ADR-0065 - Règle d'authentification de la pré-sélection Laya (contrat v6)](0065-regle-authentification-laya-v6.md)

## Historique des amendements

- 2026-12-10 : décision acceptée sans la revue de l'Architecte de sécurité Homelab mentionnée en NEG-003, à la demande du responsable de la plateforme. La revue reste à planifier.
