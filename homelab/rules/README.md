# Règles persistantes — mémoire du workflow Homelab

Ce répertoire contient la **mémoire de règles multi-couches** du workflow Homelab : les corrections humaines validées y deviennent des règles persistantes.

Ce README est une aide pour l'humain. Le contrat vit dans les protocoles :

- couches, précédence, boucle d'apprentissage, récapitulatif et format d'une règle : [`learning-loop.md`](../common/protocols/learning-loop.md) ;
- invariants non contournables et clauses SEC-1..5 : [`governance-security.md`](../common/protocols/governance-security.md).

## Contenu

| Chemin | Rôle |
| --- | --- |
| [`global.md`](global.md) | Couche `global` |
| `stacks/<stack>.md` | Couche `stack` ([gabarit](stacks/_template.md)) |
| `phases/<phase>.md` | Couche `phase` |
| `scopes/<scope>.md` | Couche `scope` ([gabarit](scopes/_template.md)) |
| [`recapitulatif.md`](recapitulatif.md) | Candidats ordinaires, sans valeur normative |
