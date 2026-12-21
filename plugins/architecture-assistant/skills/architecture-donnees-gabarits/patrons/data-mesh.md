# Data Mesh

> Patron d'architecture organisationnelle et technique de données décrit par Zhamak Dehghani, [Data Mesh Principles and Logical Architecture](https://martinfowler.com/articles/data-mesh-principles.html). Patron **hors catalogue des patrons cloud et hors Well-Architected Framework**. Agnostique à la technologie.

## Objectif du patron

Décentraliser la responsabilité des données vers les **domaines métier**, qui publient leurs données sous forme de **produits de données** avec des contrats clairs, au-dessus d'une plateforme libre-service commune et d'une gouvernance fédérée. Quatre principes : propriété par domaine, données comme produit, plateforme libre-service, gouvernance fédérée et automatisée.

## Quand l'envisager

- Lorsque l'équipe de données centrale est un goulot d'étranglement pour de nombreux domaines.
- Pour une organisation grande, avec des domaines métier autonomes et des compétences données dans les équipes.
- Lorsque la qualité et la compréhension des données exigent la connaissance du métier du domaine.

## Quand ne PAS l'envisager

- Pour une petite organisation ou peu de domaines : une plateforme centralisée suffit.
- Lorsque les équipes de domaine n'ont pas les compétences ni la capacité de porter des produits de données.
- Sans soutien de la direction pour les rôles et responsabilités nouveaux (propriétaire de produit de données).

## Prérequis

### Logiciel

- Catalogue de produits de données, contrats (schéma, qualité, niveau de service), lignage.
- Politiques de gouvernance appliquées automatiquement (classification, accès).
- Modèles de pipelines et de déploiement réutilisables par les domaines.

### Infrastructure

- Plateforme de données libre-service (stockage, calcul, identité, supervision) avec isolation par domaine.
- Mécanisme de partage entre domaines (voir Data Sharing).
- Plateformes pouvant porter le patron : Databricks, Snowflake, Fabric, Denodo, Microsoft Purview (catalogue et gouvernance). Détail (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Évolutivité organisationnelle : moins de dépendance à une équipe centrale. | Changement organisationnel important. |
| Données proches du métier, meilleure qualité et responsabilité claire. | Risque de silos et de duplication sans gouvernance fédérée. |
| Produits de données réutilisables et découvrables. | Coût de la plateforme libre-service et des compétences dans chaque domaine. |
| | Peu de références matures ; mise en œuvre progressive recommandée. |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Excellence opérationnelle | Responsabilités claires par domaine, plateforme standardisée. |
| Sécurité | Gouvernance et classification appliquées de façon uniforme. |

## Source

[Data Mesh Principles and Logical Architecture – Martin Fowler](https://martinfowler.com/articles/data-mesh-principles.html)

Ouvrage de référence : *Data Mesh* de Zhamak Dehghani (O'Reilly, 2022).
