---
auteurs: Sylvain Goubaud
parties_prenantes: ""
accepte_par: Sylvain Goubaud
accepte_le: "2026-12-27"
supersedes: "0132"
superseded_by: ""
---

# Une relation non typée entre ADR devient une erreur

## Status

Accepted

## Date de création

2026-12-27

## Contexte

- **Problème** : un lien vers une ADR active sans type de relation n'est qu'un avertissement, que le code retour ignore.
- **Technique** : l'obligation vaut pour les ADR créées à partir du 2026-12-20 ; `adr_index.py check` ne signale aucun écart au 2026-12-27.
- **Tension** : bloquer impose la qualification ⇄ un simple renvoi de contexte doit aussi être typé.

## Critères de décision

| ID | Critère | Importance |
| --- | --- | --- |
| CRI-001 | Aucune relation implicite dans les nouvelles ADR | must |
| CRI-002 | Aucune réécriture de l'historique | must |

## Décision

`adr_index.py check` signale en **erreur** un lien non typé vers une ADR active, pour les ADR créées à partir du 2026-12-20.

- Cette règle remplace, dans l'ADR-0132, l'avertissement prévu pour ce cas.
- Les verdicts, leur forme et l'exemption des ADR antérieures restent inchangés.

## Conséquences

### Positives

- **POS-001** : le hook et le contrôle de workflow arrêtent une relation oubliée.

### Négatives

- **NEG-001** : un renvoi de contexte non typé bloque un commit.
  - Mitigation : le message d'erreur cite les types admis, dont `dépend de`.

## Alternatives étudiées

### ALT-001 - Garder l'avertissement

**Raison du rejet** : l'écart peut être livré sans que personne ne le voie.

## Notes d'implémentation

- **IMP-001** : passer l'écart en erreur dans `scripts/adr_index.py` et adapter `scripts/tests/test_adr_index.py`.
- **IMP-002** : mettre à jour la référence de l'index des ADR et la procédure de modification.
- **IMP-003** : ajouter à l'ADR-0132 une entrée datée dans `Historique des amendements`, qui nomme la partie remplacée.
- **IMP-004** : critère de réussite : `adr_index.py check` en code 0 sur l'historique.

## Références

- **REF-001** : [ADR-0132 - Qualification des relations entre ADR](0132-qualification-des-relations-entre-adr-remplacement-amendement-complement.md) — remplace
