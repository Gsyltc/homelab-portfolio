# Gabarit — Modèle de données (conceptuel / logique / physique)

## Instructions

Utiliser ce gabarit pour documenter le modèle de données d'un projet : conceptuel (entités métier), logique (attributs, relations, formes normales), physique (implémentation dans la base de données cible).

## 1. Modèle conceptuel

### Entités métier

Lister les entités métier principales (objets du domaine) et leurs relations.

| Entité | Description | Relations |
|--------|-------------|-----------|
| _____________ | _______________ | _______________ |
| _____________ | _______________ | _______________ |
| _____________ | _______________ | _______________ |

### Diagramme conceptuel (optionnel)

Diagramme Entité-Relation (ERD) ou diagramme de classes UML montrant les entités et leurs relations. Générer en code (PlantUML, Mermaid, Archify) selon les préférences du projet.

## 2. Modèle logique

### Tables et attributs

Pour chaque entité, lister les attributs avec leur type logique, contraintes (NOT NULL, UNIQUE), et clés (primaire, étrangères).

| Table | Attribut | Type logique | Contraintes | Clé | Description |
|-------|----------|--------------|-------------|-----|-------------|
| _____________ | _____________ | _____________ | _____________ | PK / FK / — | _______________ |
| _____________ | _____________ | _____________ | _____________ | PK / FK / — | _______________ |

### Formes normales

Documenter les formes normales respectées (ou violées assumément) :

- **1NF** : atomicité des colonnes (pas de listes dans une cellule). ✅ / ❌
- **2NF** : dépendance fonctionnelle partielle éliminée. ✅ / ❌
- **3NF** : dépendance transitive éliminée. ✅ / ❌
- **BCNF** : généralisation de 3NF. ✅ / ❌

**Dénormalisation assumée** (si applicable) : lister les dénormalisations et leur justification (performance, simplicité de requête).

### Relations

Documenter les relations entre tables (1-N, N-M, avec table de jointure si N-M).

| Table A | Table B | Cardinalité | Clé étrangère | Description |
|---------|---------|-------------|---------------|-------------|
| _____________ | _____________ | 1-N / N-M | _____________ | _______________ |

## 3. Modèle physique

### Implémentation dans la base de données cible

Documenter l'implémentation physique : types de données spécifiques à la plateforme, index, partitionnement, clustering.

| Table | Type de base | Index | Partitionnement | Clustering | Notes |
|-------|--------------|-------|-----------------|------------|-------|
| _____________ | _____________ | _____________ | _____________ | _____________ | _______________ |

### Traçabilité des données

Documenter la traçabilité : lignage (lineage), audit des modifications, historique (time travel, event sourcing).

- **Lignage** : outil utilisé (OpenLineage, DataHub, lineage natif de la plateforme).
- **Audit** : journalisation des modifications (trigger, CDC, event log).
- **Historique** : time travel (Snowflake, Delta Lake), event sourcing, ou snapshots périodiques.

## 4. Diagrammes (optionnel)

Générer en code selon les préférences du projet :
- **PlantUML** : diagramme de classes ou ERD.
- **Mermaid** : diagramme ER ou classDiagram.
- **Archify** : diagramme interactif HTML.

Demander à l'humain le format souhaité avant génération (cf. fiche de l'agent `data-architect-agent.md`).

## Renvois

- Références associées : `references/bases-de-donnees.md` (7 familles, formes normales, ACID).
- Plateformes associées : toutes (chaque plateforme a ses spécificités physiques).
- Patrons associés : Medallion (bronze/silver/gold peut influencer le modèle physique), CQRS (write model vs read model).
