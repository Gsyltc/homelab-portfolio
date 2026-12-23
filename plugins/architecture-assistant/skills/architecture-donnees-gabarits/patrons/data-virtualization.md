# Data Virtualization

> Patron d'intégration de données (virtualisation et fédération de sources). Patron **hors catalogue des patrons cloud et hors Well-Architected Framework**. Agnostique à la technologie : applicable sur Azure, AWS, sur site et en hybride. Référence générale : [Data virtualization – Wikipédia](https://en.wikipedia.org/wiki/Data_virtualization).

## Objectif du patron

Exposer une vue unifiée de données réparties dans plusieurs systèmes **sans les copier**. Une couche de virtualisation traduit les requêtes vers les sources, combine les résultats et applique les règles d'accès communes. Un cache ou une matérialisation sélective peut réduire la latence.

## Quand l'envisager

- Pour interroger des sources hétérogènes (ERP, bases, API, lac) depuis un point d'accès unique.
- Pour éviter les copies lorsque la fraîcheur des données prime ou que la réglementation limite leur déplacement.
- Pour prototyper rapidement une vue métier avant de décider de matérialiser.
- Pour réduire le nombre de connecteurs point à point dans une architecture multiplateforme.

## Quand ne PAS l'envisager

- Pour des requêtes analytiques lourdes et répétées sur de gros volumes (préférer ETL/ELT ou CDC vers une cible analytique).
- Lorsque les sources ne supportent pas la charge supplémentaire de requêtes d'analyse.
- Lorsque la disponibilité de la couche de virtualisation ne peut pas être garantie : elle devient un point de défaillance commun.

## Prérequis

### Logiciel

- Moteur de virtualisation (produit dédié, fédération intégrée à l'entrepôt ou au lakehouse).
- Modèle de vues en couches (base, harmonisation, métier) et politiques d'accès centralisées.
- Stratégie de cache et d'invalidation.

### Infrastructure

- Connectivité à faible latence vers toutes les sources.
- Capacité des sources à absorber les requêtes fédérées.
- Plateformes pouvant porter le patron : Denodo, Fabric, Snowflake, Databricks, SAP, Azure Synapse, Amazon Athena, Amazon Redshift, Power BI. Détail (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Pas de copie ni de pipeline de chargement à maintenir. | Latence et charge reportées sur les sources. |
| Données toujours à jour à la source. | Cache obsolète si l'invalidation est mal réglée. |
| Gouvernance et sécurité centralisées sur les vues. | Point de défaillance commun et dépendance au produit. |
| Mise en place rapide d'une vue métier. | Performances moindres qu'une cible matérialisée pour les gros volumes. |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Sécurité | Contrôle d'accès et masquage centralisés au niveau des vues. |
| Optimisation des coûts | Moins de copies de données à stocker et à synchroniser. |

## Source

[Data virtualization – Wikipédia](https://en.wikipedia.org/wiki/Data_virtualization)
