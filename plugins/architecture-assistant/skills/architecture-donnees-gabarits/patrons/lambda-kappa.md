# Lambda / Kappa

> Patrons d'architecture de traitement de données (Nathan Marz pour Lambda ; Jay Kreps, [Questioning the Lambda Architecture](https://www.oreilly.com/radar/questioning-the-lambda-architecture/), pour Kappa). Patrons **hors catalogue des patrons de l'Azure Architecture Center et hors Well-Architected Framework**. Agnostiques à la technologie : applicables sur Azure, AWS, sur site et en hybride.

## Objectif du patron

Le patron **Lambda Architecture** combine un traitement batch (couche batch, complète et précise) et un traitement speed (couche streaming, vue temps réel mais approximative). La couche batch corrige à terme la couche speed. Le patron **Kappa Architecture** élimine la couche batch : tout est traité en streaming (le stream est la source de vérité ; le batch n'est qu'un replay du stream).

**Principe Lambda** : deux chemins parallèles — batch (Hadoop, Spark batch) pour la précision, speed (Storm, Flink, Kafka Streams) pour la latence faible. La vue servie combine les deux (couche serving).

**Principe Kappa** : un seul chemin — streaming (Kafka, Flink, Kinesis). Le « batch » n'est qu'un replay du stream depuis le début ou depuis un snapshot. Plus simple à opérer, mais nécessite un log distribué persistant (Kafka, Kinesis) avec rétention longue.

## Quand l'envisager

- **Lambda** : quand il faut à la fois un traitement batch précis et un streaming à faible latence, et que la maintenance de deux chemins est acceptable.
- **Kappa** : quand on veut la simplicité (un seul chemin) et que l'infrastructure supporte un log distribué à longue rétention (Kafka, Kinesis).
- **Kappa + CDC** : le flux de changements est la source unique du journal rejoué.
- **Lambda/Kappa + Medallion** : les couches Medallion remplacent la couche serving ; le streaming alimente bronze, le batch ou le micro-batch produit silver et gold.
- **Lambda + CQRS** : la couche serving est un modèle de lecture ; l'écriture reste transactionnelle.
- **Lambda/Kappa + Event sourcing** : le journal d'événements peut servir de log de rejeu pour Kappa.

## Quand ne PAS l'envisager

- Si la latence n'est pas critique (le batch seul peut suffire).
- Si l'on ne peut pas maintenir un log distribué à longue rétention (Kappa l'exige).

## Prérequis

### Logiciel

- Lambda : chemin batch, chemin speed et couche serving.
- Kappa : journal distribué à longue rétention et moteur de streaming rejouable.

### Infrastructure

- **Azure** (Lambda) : Azure Databricks (batch) + Azure Stream Analytics ou Event Hubs (speed) ; couche serving via Azure Synapse.
- **Azure** (Kappa) : Event Hubs (log distribué) + Azure Stream Analytics ou Databricks Structured Streaming (streaming seul).
- **AWS** (Lambda) : Amazon EMR ou Athena (batch) + Kinesis Data Analytics ou Amazon MSK Connect (speed) ; couche serving via Redshift ou OpenSearch.
- **AWS** (Kappa) : Kinesis Data Streams (log distribué) + Amazon Kinesis Data Analytics ou MSK Connect (streaming seul).
- **Databricks** (Lambda) : Databricks batch jobs (batch) + Spark Structured Streaming (speed) ; couche serving via Delta Lake ou external index.
- **Databricks** (Kappa) : Kafka ou Databricks Delta sharing (log distribué) + Spark Structured Streaming (streaming seul).
- **Snowflake** (Lambda) : Snowflake batch tasks (batch) + External Tables ou Kafka connectors (speed) ; couche serving via vues matérialisées.
- **Snowflake** (Kappa) : Snowpipe Streaming (log distribué) + Snowflake Tasks (streaming quasi-temps réel).
- **Apache Spark** (Lambda/Kappa) : Structured Streaming ; même code batch et flux (Kappa).
- **Azure Synapse** (Lambda/Kappa) : Spark pour le flux, pool SQL pour le serving.
- **Amazon Athena** (Lambda/Kappa) : Serving SQL de la couche batch ; pas de traitement de flux.
- **Amazon Redshift** (Lambda/Kappa) : Ingestion de flux (Kinesis, MSK) ; serving analytique.
- **AWS Glue** (Lambda/Kappa) : Glue Streaming ; ETL batch pour la couche batch.
- **Amazon OpenSearch** (Lambda/Kappa) : Serving de recherche et de journaux sur le chemin rapide.
- **Elasticsearch** (Lambda/Kappa) : Serving de recherche et de journaux sur le chemin rapide.
- Plateformes : natif sur Databricks (Structured Streaming) et Fabric (Eventstream, Eventhouse) ; partiel sur Snowflake (Snowpipe Streaming, Dynamic Tables).
- Détail par plateforme (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Lambda : précision du batch et faible latence du streaming. | Lambda : deux chemins à maintenir et à surveiller. |
| Kappa : un seul chemin de code. | Kappa : coût de stockage d'un journal à longue rétention. |
| Rejeu possible depuis le journal (Kappa). | Vue servie temporairement incohérente (Lambda). |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Efficacité des performances | Faible latence et traitement de gros volumes. |
| Fiabilité | Correction du speed par le batch (Lambda) ou rejeu du journal (Kappa). |

## Source

[Questioning the Lambda Architecture – Jay Kreps (O'Reilly Radar)](https://www.oreilly.com/radar/questioning-the-lambda-architecture/)
