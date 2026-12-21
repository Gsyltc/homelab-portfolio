# Medallion (bronze / silver / gold)

> Patron d'architecture de lakehouse décrit par [Databricks](https://www.databricks.com/glossary/medallion-architecture). Patron **hors catalogue des patrons de l'Azure Architecture Center et hors Well-Architected Framework**. Agnostique à la technologie : applicable sur Azure, AWS, sur site et en hybride.

## Objectif du patron

Le patron **Medallion** (ou **Lakehouse architecture**) organise les données en trois couches : **bronze** (raw, append-only), **silver** (nettoyé, dédupliqué, enrichi), **gold** (agrégé, métier, prêt pour BI). Chaque couche ajoute de la qualité et de la structure ; les transformations sont traçables et rejouables.

**Principe bronze** : données brutes telles que reçues de la source (append-only, pas de transformation). **Principe silver** : données nettoyées, dédupliquées, enrichies (jointures, normalisation). **Principe gold** : données agrégées, métier, optimisées pour les requêtes BI (schéma en étoile, flocon).

## Quand l'envisager

- Quand on construit un lakehouse avec une séparation claire des responsabilités.
- Quand il faut une traçabilité de la donnée brute à la donnée prête pour le métier.
- Quand il faut rejouer les transformations (débogage, conformité).
- **Medallion + CDC** : le CDC alimente bronze en continu ; silver applique les changements.
- **Medallion + Lambda/Kappa** : bronze reçoit le flux streaming ; silver et gold sont rafraîchis en incrémental, ce qui évite deux chemins de code.
- **Medallion + Guardium** : classification et audit d'accès par couche (les données sensibles masquées dès silver).
- **Medallion + Denodo** : gold exposé en vues virtuelles aux consommateurs, sans copie supplémentaire.

## Quand ne PAS l'envisager

- Si un simple pipeline ETL sans couches suffit.
- Si le coût de stockage est critique (trois couches multiplient le stockage).

## Prérequis

### Logiciel

- Transformations incrémentales entre couches et contrôles de qualité à chaque couche.
- Stratégie de rétention par couche.

### Infrastructure

- **Azure** (Medallion) : Azure Data Lake Storage Gen2 (bronze/silver/gold folders) + Azure Synapse ou Databricks pour les transformations.
- **Azure** (Outils) : Azure Data Factory pipelines, Synapse notebooks.
- **AWS** (Medallion) : S3 buckets (bronze/silver/gold prefixes) + Amazon Redshift ou EMR pour les transformations.
- **AWS** (Outils) : AWS Glue ETL, Amazon Athena pour les requêtes ad-hoc.
- **Databricks** (Medallion) : Delta Lake tables (bronze/silver/gold schemas) + Spark structured streaming pour les transformations incrémentales.
- **Databricks** (Outils) : Databricks Workflows, Delta Lake time travel (versioning par couche).
- **Snowflake** (Medallion) : schemas Snowflake (bronze/silver/gold) + Streams et Tasks pour les transformations incrémentales.
- **Snowflake** (Outils) : Snowflake Tasks, vues matérialisées pour le gold layer.
- **Apache Spark** (Medallion) : Moteur de transformation entre couches (Delta/Iceberg).
- **Azure Data Lake Storage Gen2** (Medallion) : Stockage des couches (conteneurs ou dossiers par couche, Delta/Parquet).
- **Azure Synapse** (Medallion) : Pools Spark ou SQL serverless sur les couches ; voir le cycle de vie du produit face à Fabric.
- **Amazon Athena** (Medallion) : SQL sur les couches S3 ; transformations par CTAS/Iceberg.
- **Amazon Redshift** (Medallion) : Couche gold dans Redshift ; Spectrum pour lire bronze et silver sur S3.
- **AWS Glue** (Medallion) : Jobs de transformation bronze → silver → gold ; catalogue partagé.
- **Talend** (Medallion) : Jobs de transformation entre couches ; gouvernance du code à prévoir.
- **Power BI** (Medallion) : Consomme la couche gold (Direct Lake sur Fabric).
- **Microsoft Purview** (Medallion) : Classification et lignage par couche.
- Plateformes : natif sur Databricks (Delta, Lakeflow), Fabric (OneLake, lakehouse) et Snowflake (schémas, Dynamic Tables). Partiel sur SAP (couches Datasphere ou BW).
- Détail par plateforme (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Traçabilité de la donnée brute à la donnée métier. | Stockage multiplié par le nombre de couches. |
| Transformations rejouables. | Latence ajoutée par chaque couche. |
| Qualité croissante par couche. | Cohérence entre couches à contrôler en cas d'échec. |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Fiabilité | Données brutes conservées, transformations rejouables. |
| Excellence opérationnelle | Pipelines et contrôles de qualité par couche. |

## Source

[Medallion Architecture – Databricks](https://www.databricks.com/glossary/medallion-architecture)
