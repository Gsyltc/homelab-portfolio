# Carte avant / après (éléments touchés)

La fiche de changement contient deux graphes Mermaid : l'état **avant** et l'état **après** la modification. Ils ne montrent que les éléments touchés. La carte complète (`scripts/workflow_map.py`) sert de source, pas de rendu.

## Périmètre

- Inclure : stages ajoutés, modifiés, retirés, déplacés de phase ; gates modifiés ; agents (lead, support, reviewer) modifiés ; artefacts `consomme` / `produit` modifiés ; arêtes `requires_stage` ajoutées, retirées ou modifiées ; frontières de gates (`sensors/gates.md`) touchées.
- Exclure : tout stage, agent ou arête non modifié.
- Exception : une extrémité non touchée d'une arête touchée apparaît en **talon** (nom seul, trait pointillé, classe `talon`), pour situer le lien.
- Une modification sans effet sur la structure (texte d'une fiche de stage seule) : un nœud `modifié`, sans arêtes.

## Conventions

- Un `subgraph` par phase, dans l'ordre du workflow. Une phase vide d'éléments touchés est omise.
- Un nœud par stage : `id["nom<br/>gate=<none|light|granular|explicit> · <ALWAYS|CONDITIONAL> <inline|subagent|mob><br/>lead: <agent>"]`. Ajouter `support` et `rev` s'ils sont touchés.
- Arête `requires_stage` : `a --> b` (b requiert a). Artefact touché : libellé d'arête `-->|artefact|`.
- Gate d'une frontière de phase : nœud `gate_<n>{{"gate <frontière>"}}` placé entre les phases concernées, seulement s'il est touché.
- Mêmes identifiants de nœud dans les deux graphes, pour comparer d'un coup d'œil.
- Classes de couleur (à déclarer dans chaque graphe) :

```
classDef ajoute fill:#d4edda,stroke:#28a745,color:#000
classDef modifie fill:#fff3cd,stroke:#e0a800,color:#000
classDef retire fill:#f8d7da,stroke:#dc3545,color:#000,stroke-dasharray:4 3
classDef talon fill:#f2f2f2,stroke:#999,color:#555,stroke-dasharray:2 3
```

- **Avant** : classes `modifie` et `retire` uniquement. **Après** : classes `ajoute` et `modifie` uniquement.
- Un élément déplacé de phase : `retire` dans l'avant (ancienne phase), `ajoute` dans l'après (nouvelle phase).

## Exemple (gate d'un stage rendu granulaire, nouveau stage inséré)

Avant :

```mermaid
flowchart LR
  subgraph inception
    req["requirements-analysis"]:::talon
    elig["eligibility-check<br/>gate=none · ALWAYS inline<br/>lead: Architecte de solution"]:::modifie
  end
  req --> elig
  classDef modifie fill:#fff3cd,stroke:#e0a800,color:#000
  classDef talon fill:#f2f2f2,stroke:#999,color:#555,stroke-dasharray:2 3
```

Après :

```mermaid
flowchart LR
  subgraph inception
    req["requirements-analysis"]:::talon
    elig["eligibility-check<br/>gate=granular · ALWAYS inline<br/>lead: Architecte de solution"]:::modifie
    nouveau["scoring<br/>gate=none · ALWAYS inline<br/>lead: Architecte de solution"]:::ajoute
  end
  req --> elig
  elig -->|verdict| nouveau
  classDef ajoute fill:#d4edda,stroke:#28a745,color:#000
  classDef modifie fill:#fff3cd,stroke:#e0a800,color:#000
  classDef talon fill:#f2f2f2,stroke:#999,color:#555,stroke-dasharray:2 3
```

## Procédure

1. Lire la carte (`python3 scripts/workflow_map.py <workflow>`) et la fiche des stages touchés.
2. Lister les éléments touchés à partir des `ACT-NNN` et des composants impactés.
3. Dessiner l'avant d'après la carte, puis l'après d'après les `ACT-NNN`.
4. Vérifier que chaque `ACT-NNN` structurel apparaît dans l'écart entre les deux graphes, et inversement.
5. Si le workflow n'a aucun élément touché dans la carte (ex. un sensor ou un protocole seul), dessiner les composants touchés comme nœuds hors phase (`subgraph hors-phase`).
