# Plateforme — Apache Spark

## Positionnement

Spark est le moteur open source de calcul distribué pour le traitement batch, le streaming (Structured Streaming), le SQL, le machine learning (MLlib) et les graphes (GraphX). Il est la base de Databricks, des pools Spark de Synapse et Fabric, d'AWS Glue et d'Amazon EMR. Ce fichier traite de Spark comme **moteur** ; la plateforme gérée Databricks a sa fiche (`databricks.md`).

**Cas d'usage typiques** :
- Transformations volumineuses (ETL/ELT) sur lac de données (Parquet, Delta, Iceberg, Hudi).
- Traitement de flux avec le même code que le batch (Kappa).
- Préparation de données pour le machine learning.

## Modèle de coût natif

Spark est gratuit (Apache 2.0). Le coût est celui du calcul et du stockage qui l'héberge : clusters auto-gérés (Kubernetes, YARN), EMR (instances + frais de service), Databricks (DBU), Synapse/Fabric (capacité), Glue (DPU).

**Prix** : variable selon l'hébergement ; voir la fiche de la plateforme concernée. Pour Databricks, `scripts/cout_plateformes.py --plateforme databricks`.

**Optimisations de coût** : instances ponctuelles (spot) pour les tâches tolérantes aux pannes, allocation dynamique des exécuteurs, formats colonnes, partitionnement et fichiers de taille adaptée, éviter les mélanges (shuffle) inutiles.

## Intégration multiplateformes

- **Stockage** : ADLS, S3, GCS, HDFS.
- **Bases** : JDBC (RDS/Aurora, Synapse, Redshift, Snowflake), connecteurs Cosmos DB, Elasticsearch/OpenSearch, Neo4j.
- **Flux** : Kafka, Event Hubs, Kinesis.
- **Catalogues** : Glue Data Catalog, Unity Catalog, Hive Metastore.

## Pièges

- **Exploitation lourde si auto-géré** : versions, dépendances, dimensionnement. Préférer un service géré sauf contrainte.
- **Petits fichiers et déséquilibre de données** (skew) : lenteur et coûts.
- **Latence de démarrage** : peu adapté à de la faible latence unitaire.
- **Différences entre distributions** : fonctions propres à Databricks (Photon, Delta avancé) non portables.

## Renvois

- Calculateur de coût : partiel (Databricks seulement).
- Patrons associés : Medallion, CDC (application des changements sur Delta/Iceberg), Lambda/Kappa (Structured Streaming).
- Voir aussi : `databricks.md`, `aws-glue.md`, `azure-synapse.md`.
