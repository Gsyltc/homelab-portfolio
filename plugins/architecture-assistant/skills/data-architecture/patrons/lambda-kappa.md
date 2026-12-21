# Patron — Lambda / Kappa Architecture

## Définition

Le patron **Lambda Architecture** combine un traitement batch (couche batch, complète et précise) et un traitement speed (couche streaming, vue temps réel mais approximative). La couche batch corrige à terme la couche speed. Le patron **Kappa Architecture** élimine la couche batch : tout est traité en streaming (le stream est la source de vérité ; le batch n'est qu'un replay du stream).

**Principe Lambda** : deux chemins parallèles — batch (Hadoop, Spark batch) pour la précision, speed (Storm, Flink, Kafka Streams) pour la latence faible. La vue servie combine les deux (couche serving).

**Principe Kappa** : un seul chemin — streaming (Kafka, Flink, Kinesis). Le « batch » n'est qu'un replay du stream depuis le début ou depuis un snapshot. Plus simple à opérer, mais nécessite un log distribué persistant (Kafka, Kinesis) avec rétention longue.

## Quand utiliser

- **Lambda** : quand il faut à la fois un traitement batch précis et un streaming à faible latence, et que la maintenance de deux chemins est acceptable.
- **Kappa** : quand on veut la simplicité (un seul chemin) et que l'infrastructure supporte un log distribué à longue rétention (Kafka, Kinesis).

## Quand ne pas utiliser

- Si la latence n'est pas critique (le batch seul peut suffire).
- Si l'on ne peut pas maintenir un log distribué à longue rétention (Kappa l'exige).

## Implémentation par plateforme

### Azure

- **Lambda** : Azure Databricks (batch) + Azure Stream Analytics ou Event Hubs (speed) ; couche serving via Azure Synapse.
- **Kappa** : Event Hubs (log distribué) + Azure Stream Analytics ou Databricks Structured Streaming (streaming seul).

### AWS

- **Lambda** : Amazon EMR ou Athena (batch) + Kinesis Data Analytics ou Amazon MSK Connect (speed) ; couche serving via Redshift ou OpenSearch.
- **Kappa** : Kinesis Data Streams (log distribué) + Amazon Kinesis Data Analytics ou MSK Connect (streaming seul).

### Databricks

- **Lambda** : Databricks batch jobs (batch) + Spark Structured Streaming (speed) ; couche serving via Delta Lake ou external index.
- **Kappa** : Kafka ou Databricks Delta sharing (log distribué) + Spark Structured Streaming (streaming seul).

### Snowflake

- **Lambda** : Snowflake batch tasks (batch) + External Tables ou Kafka connectors (speed) ; couche serving via vues matérialisées.
- **Kappa** : Snowpipe Streaming (log distribué) + Snowflake Tasks (streaming quasi-temps réel).

## Pièges

- **Complexité opérationnelle (Lambda)** : maintenir deux chemins (batch et speed) doubles les efforts de développement et de monitoring.
- **Rétention du log (Kappa)** : Kappa nécessite un log distribué avec rétention longue (jours, semaines, voire mois) ; le coût de stockage peut être élevé.
- **Cohérence à terme** : Lambda combine batch et speed ; la vue servie peut être incohérente temporairement jusqu'à ce que le batch corrige la couche speed.

## Intégrations possibles

- **Kappa + CDC** : le flux de changements est la source unique du journal rejoué.
- **Lambda/Kappa + Medallion** : les couches Medallion remplacent la couche serving ; le streaming alimente bronze, le batch ou le micro-batch produit silver et gold.
- **Lambda + CQRS** : la couche serving est un modèle de lecture ; l'écriture reste transactionnelle.
- **Lambda/Kappa + Event sourcing** : le journal d'événements peut servir de log de rejeu pour Kappa.
- **Plateformes** : natif sur Databricks (Structured Streaming) et Fabric (Eventstream, Eventhouse) ; partiel sur Snowflake (Snowpipe Streaming, Dynamic Tables).

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : Event sourcing (Kappa est une forme d'Event sourcing), CDC (pour alimenter le stream depuis des bases relationnelles).
