---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: "0133"
superseded_by: ""
---

# Revues du contrôle final bornées en durée et en nombre de tours

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : une modification a demandé plusieurs tours de revue, chaque tour trouvant de nouveaux écarts mineurs.
- **Technique** : une commande de revue sur des entrées de 100 000 caractères tournait encore après 11 minutes et a dû être arrêtée par l'humain.
- **Sécurité** : un écart qui affaiblit un garde-fou ne doit jamais être livré.
- **Tension** : revue sans écart ⇄ nombre de tours sans limite.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucun écart bloquant livré | must |
| CRI-002 | Durée d'une revue bornée | must |
| CRI-003 | Choix humain explicite sur ce qui reste ouvert | must |

## Décision

- Chaque commande d'une revue est limitée à **30 s** ; un dépassement est un constat.
- Chaque écart est classé **bloquant** ou **mineur**. Est bloquant : un garde-fou affaibli, une décision active ou la demande humaine contredite, une action prévue non réalisée. En cas de doute, bloquant.
- **Deux tours** de revue au plus sur les écarts mineurs : les restants sont listés à l'humain, qui tranche.
- Un écart bloquant empêche la livraison, quel que soit le nombre de tours.

Cette règle remplace, dans l'ADR-0133, le blocage de la livraison par tout écart de revue.

## Conséquences

### Positives

- **POS-001** : la durée d'une modification devient prévisible.
- **POS-002** : les écarts livrés sont acceptés explicitement et listés.

### Négatives

- **NEG-001** : des écarts mineurs peuvent être livrés.
  - Mitigation : les lister dans la demande de fusion.
- **NEG-002** : un classement erroné en mineur laisse passer un défaut.
  - Mitigation : le doute classe en bloquant ; la liste complète est montrée à l'humain.

## Alternatives étudiées

### ALT-001 - Conserver le blocage par tout écart

**Raison du rejet** : le nombre de tours reste sans limite, et la livraison passe alors par des dérogations.

## Notes d'implémentation

- **IMP-001** : mettre à jour la référence du contrôle final : limite de 30 s, classement des écarts, deux tours, gabarit de verdict.
- **IMP-002** : mettre à jour les critères de complétion de la procédure de modification.
- **IMP-003** : ajouter à l'ADR-0133 une entrée datée dans `Historique des amendements`, qui nomme la partie remplacée.

## Références

- **REF-001** : [ADR-0133 - Contrôle final de workflow](0133-controle-final-de-workflow-script-et-revues-independantes.md) — remplace
