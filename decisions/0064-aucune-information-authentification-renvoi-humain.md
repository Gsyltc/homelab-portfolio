---
auteurs: Sylvain Goubaud
parties_prenantes: Tech Lead Homelab, Architecte de sécurité Homelab
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-10"
supersedes: ""
superseded_by: "0066-aucune-information-authentification-forwardauth.md"
---

# Extrait sans information d'authentification : renvoi à l'humain

## Status

Superseded par [ADR-0066](0066-aucune-information-authentification-forwardauth.md)

## Date de création

2026-12-10

## Contexte

- **Problème** : la règle d'authentification retient `forwardauth` quand aucun mode n'est trouvé. Avec la garde de preuve, un extrait sans aucun terme d'authentification (texte hors sujet, section mal choisie) tombe sur ce défaut et est décidé automatiquement. Mesuré : un texte sans rapport donne `forwardauth` en décision automatique.
- **Technique** : le défaut a été prévu pour « Laya a lu de l'authentification et n'a trouvé aucun mode », pas pour « Laya n'a rien lu d'utile ».
- **Organisation / humain** : une décision automatique doit reposer sur une documentation qui traite le sujet.
- **Tension** : décider automatiquement le plus de cas possible ⇄ ne rien décider sans information.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune décision automatique sur un extrait sans information | must |
| CRI-002 | Les extraits qui parlent d'authentification suivent la règle inchangée | must |
| CRI-003 | Pas d'appel inutile au service | nice-to-have |

## Décision

Un extrait qui ne contient aucun terme d'authentification est renvoyé à l'humain, sans appel à Laya ni application du défaut.

- Le contrat porte un champ `information_minimale` : termes d'authentification (`oidc|openid|saml|ldap|password|login|username|mot de passe|sign.?in|authenticat|authentif`).
- Aucun terme dans l'extrait : décision `humain` / `review`, motif `aucune_information_authentification`.
- Au moins un terme : la chaîne de priorité et le défaut `forwardauth` s'appliquent comme avant.
- Contrat sans le champ : comportement inchangé.

## Conséquences

### Positives

- **POS-001** : plus de décision automatique sur un texte sans information (témoin hors sujet et document vide : `humain`).
- **POS-002** : aucun appel au service pour ces extraits.
- **POS-003** : sur les 29 stacks évaluées, aucune décision automatique ne change ; trois stacks restent à l'humain avec un autre motif.

### Négatives

- **NEG-001** : le motif est lexical ; un extrait qui cite « login » sans parler d'authentification passe.
- **NEG-002** : un extrait trop court ou mal choisi renvoie à l'humain là où le défaut aurait donné `forwardauth` ; l'humain tranche, jamais un choix implicite.
- **NEG-003** : la règle d'authentification est un invariant de sélection ; la revue de l'Architecte de sécurité Homelab, non faite à l'acceptation, reste à planifier.

## Alternatives étudiées

### ALT-001 - Conserver le défaut `forwardauth` sans condition

Statu quo.

**Raison du rejet** : décision automatique sans aucune information (texte sans rapport).

### ALT-002 - Défaut `forwardauth` avec avertissement

Décision automatique conservée, mention « extrait sans information » dans la justification.

**Raison du rejet** : la décision reste automatique ; l'humain valide au gate léger sans signal bloquant.

| Critère | Poids | Référence : statu quo | Décision | ALT-002 |
| --- | --- | --- | --- | --- |
| CRI-001 | 3 | 0 | +3 | +1 |
| CRI-002 | 3 | 0 | 0 | 0 |
| CRI-003 | 1 | 0 | +1 | 0 |
| **Total** | | **0** | **+4** | **+1** |

## Notes d'implémentation

- **IMP-001** : la version du contrat n'est pas modifiée par cette décision.
- **IMP-002** : sans effet sur la pré-sélection de la base de données (`aucun_mode_determine` renvoie déjà à l'humain).

## Références

- **REF-001** : [ADR-0060 - Pré-sélection Laya de l'authentification](0060-preselection-laya-authentification-obligatoire.md)
- **REF-002** : [ADR-0063 - Garde de preuve et boucle d'amélioration du scoring](0063-garde-de-preuve-et-boucle-de-scoring-laya.md)
