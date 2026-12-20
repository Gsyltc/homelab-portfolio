# Patron — Lambda / Kappa Architecture

## Définition

Le patron **Lambda Architecture** combine un traitement batch (couche batch,complète et précise) et un traitement speed (couche streaming, vue temps réel mais approximative). La couche batch corrige eventuallement la couche speed. Le patron **Kappa Architecture** élimine la couche batch : tout est traité en streaming (le stream est la source de vérité ; le batch n'est qu'un replay du stream).

**Principe Lambda** : deux chemins parallèles — batch (Hadoop, Spark batch) pour la précision, speed (Storm, Flink, Kafka Streams) pour la latence faible. La vue servie combine les deux (couche serving).

**Principe Kappa** : un seul chemin — streaming (Kafka, Flink, Kinesis). Le « batch » n'est qu'un replay du stream depuis le début ou depuis un snapshot. Plus simple à opérer, mais nécessite un log distribué persistant (Kafka, Kinesis) avec rétention longue.

## Quand utiliser

- **Lambda** : when you need both precise batch processing and low-latency streaming, and you can tolerate the complexity of maintaining two paths.
- **Kappa** : when you want simplicity (one path) and your infrastructure supports long-retention distributed logs (Kafka, Kinesis).

## Quand ne pas utiliser

- If latency is not critical (batch alone may suffice).
- If you cannot afford to maintain a distributed log with long retention (Kappa requires it).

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
- **Cohérence eventual** : Lambda combine batch et speed ; la vue servie peut être incohérente temporairement jusqu'à ce que le batch corrige la couche speed.

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : Event sourcing (Kappa est une forme d'Event sourcing), CDC (pour alimenter le stream depuis des bases relationnelles).
