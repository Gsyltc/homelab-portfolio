# Fiche de changement

Document de travail, **non versionné** (jamais ajouté au dépôt). Pas de fiche pour un correctif de forme (faute, lien, mise en page).

## Gabarit

```md
# Fiche de changement : <titre>

## Demande
<besoin en une à trois phrases ; workflow visé>

## Décisions applicables
- Retenues : <ADR> — <apport / contrainte>
- Écartées : <ADR> — <motif>
- Non affichées par la présélection : <N> (élargissement demandé : oui / non)

## Relations avec les ADR existantes
Une ligne par ADR retenue (candidates : `adr_index.py add` sur l'ADR en préparation, ou `--voisins`). Verdict et effets : § Relations entre ADR de la skill.
- <ADR> — Remplace (total / partiel) | Amende | Complète | Dépend de — <motif en une phrase>

## Composants impactés
- <chemin> — <nature du changement>

## Carte de changement
Un seul graphe Mermaid, en couleurs, des **seuls éléments touchés** (phases, stages, gates, agents, arêtes) : rouge supprimé, vert nouveau, violet modifié, blanc inchangé. Conventions dans [`carte-de-changement.md`](carte-de-changement.md).

```mermaid
<graphe>
```

## Actions
- ACT-001 : <action>
- ACT-002 : <action>

## Risques
- RIS-001 : <risque> — parade : <parade>

## Points forts
- FOR-001 : <point fort>

## Points faibles
- FAI-001 : <point faible> — parade : <parade, si réaliste>

## Structurant ?
Oui / Non — <justification par critère : structure, qualités, dépendances ou interfaces, techniques de construction>

## Recommandation
<accepter / ajuster / refuser, en une phrase>
```

## Verdict « structurant »

Oui si la modification touche au moins un critère :

- **structure** du workflow (phases, stages, graphe `consumes` / `requires_stage`, rôles) ;
- **caractéristiques de qualité** (gates, sensors, niveaux de validation, sécurité) ;
- **dépendances ou interfaces**, surtout externes (formats d'échange, outils, plateformes) ;
- **techniques de construction** (méthode, contrôles automatiques).

Non sinon. L'humain tranche à la validation de la fiche.

## Passage fiche → ADR

| Fiche | ADR |
|---|---|
| Carte de changement | `Contexte` (état actuel) et `Décision` (état cible), graphe repris tel quel |
| Demande, décisions applicables | `Contexte` (une force par puce), `Critères de décision` |
| Relations avec les ADR existantes | `supersedes` (verdict `Remplace`), `Références` typées `— remplace \| complète \| dépend de`. Un verdict `Amende` ne produit pas d'ADR. |
| Points forts | Conséquences positives (`POS-NNN`) |
| Risques, points faibles | Conséquences négatives (`NEG-NNN`) + `Mitigation :` |
| `ACT-NNN` | `Notes d'implémentation` (`IMP-NNN`) |
| Décisions écartées, options refusées | `Alternatives étudiées` |

L'implémentation suit les `IMP-NNN`. L'ADR ne mentionne ni la fiche ni le workflow qui l'a produite.
