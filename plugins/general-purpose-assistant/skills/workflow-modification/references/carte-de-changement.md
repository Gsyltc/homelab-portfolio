# Carte de changement (un seul diagramme)

La fiche de changement contient **un seul** graphe Mermaid, en couleurs, qui superpose l'état avant et l'état après la modification. Il ne montre que les éléments touchés. La carte complète (`scripts/workflow_map.py`) sert de source, pas de rendu.

## Couleurs

| Couleur | Sens |
|---|---|
| Rouge | supprimé |
| Vert | nouveau |
| Violet | modifié |
| Blanc (couleur standard) | inchangé |

```
classDef retire fill:#f8d7da,stroke:#dc3545,color:#000
classDef ajoute fill:#d4edda,stroke:#28a745,color:#000
classDef modifie fill:#e2d9f3,stroke:#6f42c1,color:#000
classDef inchange fill:#fff,stroke:#333,color:#000
```

Déclarer les quatre classes dans chaque graphe.

## Périmètre

- Inclure : stages, gates, agents (lead, support, reviewer), artefacts `consomme` / `produit` et arêtes `requires_stage` ajoutés, modifiés ou supprimés ; frontières de gates (`sensors/gates.md`) touchées.
- Exclure : tout élément non touché.
- Exception : l'extrémité non touchée d'une arête touchée apparaît en **blanc** (nom seul), pour situer le lien.

## Conventions

- Un `subgraph` par phase, dans l'ordre du workflow. Une phase sans élément touché est omise.
- Un nœud par stage : `id["nom<br/>gate=<none|light|granular|explicit> · <ALWAYS|CONDITIONAL> <inline|subagent|mob><br/>lead: <agent>"]`. Ajouter `support` et `rev` s'ils sont touchés.
- **Nouveau** : nœud vert. **Supprimé** : nœud rouge. **Modifié** : un seul nœud violet, avec la valeur avant et après de chaque attribut changé (`gate=none → granular`, `lead: A → B`).
- **Déplacé de phase** : un nœud rouge dans l'ancienne phase, un nœud vert dans la nouvelle, reliés par une flèche pointillée `ancien -.->|déplacé| nouveau`.
- Arête `a --> b` : `b` requiert `a`. Libellé d'arête `-->|artefact|` pour un artefact touché.
  - Arête inchangée : flèche pleine par défaut.
  - Arête nouvelle : flèche pleine, verte (`linkStyle <n> stroke:#28a745`).
  - Arête supprimée : flèche pointillée `-.->`, rouge (`linkStyle <n> stroke:#dc3545`).
  - `<n>` est le rang de l'arête dans le graphe, à partir de 0, dans l'ordre de déclaration.
- Gate d'une frontière de phase touchée : nœud `gate_<n>{{"gate <frontière>"}}` coloré selon son statut, entre les phases concernées.
- Composant sans phase (sensor, protocole) : `subgraph hors-phase`.

## Exemple

Le stage `eligibility-check` passe en gate granulaire, `old-stage` est supprimé, `scoring` est ajouté.

```mermaid
flowchart LR
  subgraph inception
    req["requirements-analysis"]:::inchange
    elig["eligibility-check<br/>gate=none → granular<br/>ALWAYS inline<br/>lead: Architecte de solution"]:::modifie
    old["old-stage<br/>gate=none · ALWAYS inline"]:::retire
    nouveau["scoring<br/>gate=none · ALWAYS inline<br/>lead: Architecte de solution"]:::ajoute
  end
  req --> elig
  req -.-> old
  elig -->|verdict| nouveau
  linkStyle 1 stroke:#dc3545
  linkStyle 2 stroke:#28a745
  classDef retire fill:#f8d7da,stroke:#dc3545,color:#000
  classDef ajoute fill:#d4edda,stroke:#28a745,color:#000
  classDef modifie fill:#e2d9f3,stroke:#6f42c1,color:#000
  classDef inchange fill:#fff,stroke:#333,color:#000
```

## Procédure

1. Lire la carte (`python3 scripts/workflow_map.py <workflow>`) et la fiche des stages touchés.
2. Lister les éléments touchés à partir des `ACT-NNN` et des composants impactés.
3. Dessiner le graphe : état avant en rouge et violet (valeur avant), état après en vert et violet (valeur après), le reste en blanc.
4. Vérifier que chaque `ACT-NNN` structurel se lit dans le graphe, et que chaque couleur du graphe correspond à un `ACT-NNN`.
