# CDC (Change Data Capture)

> Patron d'intégration de données (capture des changements, par exemple avec [Debezium](https://debezium.io/documentation/)). Patron **hors catalogue des patrons de l'Azure Architecture Center et hors Well-Architected Framework**. Agnostique à la technologie : applicable sur Azure, AWS, sur site et en hybride.

## Objectif du patron

Le patron **CDC (Change Data Capture)** capture les modifications (insertions, mises à jour, suppressions) d'une source de données et les propage vers une ou plusieurs cibles, de manière incrémentale et temps réel ou quasi-temps réel. CDC évite le rechargement complet des données (full load) en ne capturant que les deltas.

**Principe** : lire le journal de transactions de la source (WAL pour PostgreSQL, redo logs pour Oracle, binlog pour MySQL, etc.) ou utiliser des mécanismes de capture intégrés (Snowflake Streams, Delta Lake changefeeds) pour propager les modifications vers une cible (data warehouse, data lake, autre base).

## Quand l'envisager

- Quand il faut une réplication quasi temps réel entre systèmes.
- Quand les chargements complets sont trop coûteux (volume, latence, coût).
- Quand il faut auditer les modifications de données (traçabilité, conformité).
- Quand on construit une architecture événementielle (CDC comme source d'événements).
- **CDC + Medallion** : le CDC alimente la couche bronze ; silver applique les fusions (upsert) et la déduplication.
- **CDC + Outbox** : lecture de la table outbox par le journal de transactions au lieu d'un poller.
- **CDC + CQRS** : le flux de changements met à jour le modèle de lecture sans modifier le code d'écriture.
- **CDC + Lambda/Kappa** : le flux de changements est le journal d'entrée de la voie streaming.

## Quand ne PAS l'envisager

- Si le traitement par lots est acceptable et que la latence n'est pas critique.
- Si la base source n'expose ni journal de modifications ni mécanisme CDC.
- Si le volume de modifications est très faible (un chargement complet peut être plus simple).

## Prérequis

### Logiciel

- Mécanisme de capture : lecture du journal de transactions (WAL, redo logs, binlog) ou capture intégrée (Snowflake Streams, Delta Change Data Feed).
- Application des changements côté cible (`MERGE`, déduplication, gestion des suppressions et de l'ordre).

### Infrastructure

- **Azure** (CDC) : SQL Server Change Data Capture (activé au niveau base), ou Azure Data Factory CDC connectors.
- **Azure** (Cibles) : Azure Synapse, Azure Data Lake Storage, Event Hubs.
- **AWS** (CDC) : Amazon DMS (Database Migration Service) avec CDC, ou Debezium sur RDS/Aurora.
- **AWS** (Cibles) : Redshift, S3, Kinesis Data Streams.
- **Databricks** (CDC) : Delta Lake changefeeds (Auto Loader avec cloudFiles), ou Spark structured streaming sur Kafka/Event Hubs.
- **Databricks** (Cibles) : Delta Lake tables (bronze/silver/gold), external systems via Databricks Workflows.
- **Snowflake** (CDC) : Snowflake Streams (sur tables ou schemas) + Tasks pour propager les changements.
- **Snowflake** (Cibles) : autres tables Snowflake, external destinations via Snowpipe.
- **Amazon RDS / Aurora** (CDC) : Source : réplication logique ou binlog ; DMS ou Debezium en aval ; zero-ETL vers Redshift.
- **Amazon DynamoDB** (CDC) : Streams (rétention 24 h) vers Lambda ou Kinesis ; export vers S3.
- **Azure Cosmos DB** (CDC) : Change feed ; Synapse Link ou Fabric Mirroring pour l'analytique.
- **Debezium** (CDC) : Lecture du journal de transactions (PostgreSQL, MySQL, SQL Server, Oracle, MongoDB) vers Kafka ou Debezium Server ; coût de l'infrastructure Kafka.
- **Apache Spark** (CDC) : Structured Streaming + `MERGE` sur tables Delta/Iceberg.
- **Azure Data Lake Storage Gen2** (CDC) : Cible de fichiers de changements (Parquet, Delta) ; pas de moteur de capture.
- **Azure Synapse** (CDC) : Cible : chargement des changements par pipelines ou Spark.
- **Amazon Athena** (CDC) : Lecture des tables Iceberg alimentées par les changements ; pas de capture.
- **Amazon Redshift** (CDC) : Cible : zero-ETL depuis Aurora/RDS/DynamoDB, ou DMS.
- **AWS Glue** (CDC) : Applique les changements sur Iceberg, Hudi ou Delta (`MERGE`) ; jobs batch ou streaming.
- **Talend** (CDC) : Composants CDC selon l'édition ; sinon extraction incrémentale.
- **Amazon OpenSearch** (CDC) : Cible dérivée : index alimenté par Kafka Connect ou Firehose.
- **Elasticsearch** (CDC) : Cible dérivée : index alimenté par Kafka Connect ou Logstash.
- **Neo4j / bases graphe** (CDC) : Cible dérivée : graphe alimenté par Kafka Connect ; modélisation nœuds/relations à concevoir.
- Plateformes : natif sur Fabric (Mirroring), Snowflake (Streams + Tasks), Databricks (Delta Change Data Feed, Lakeflow Connect), SAP (SLT, ODP) ; Guardium en complément pour l'audit. Détail : `references/mapping-patrons-plateformes.md`.
- Détail par plateforme (complexité, effort, coût) : `references/mapping-patrons-plateformes.md`.

## Avantages et inconvénients

| Avantages | Inconvénients |
|-----------|---------------|
| Réplication quasi temps réel sans rechargement complet. | Latence variable selon le mécanisme (journal ou triggers) et la charge. |
| Faible charge sur la source avec une capture basée sur le journal. | Ordre garanti par ligne, pas globalement. |
| Traçabilité des modifications (audit). | Risque de perte si le journal est purgé avant capture. |

## Piliers couverts et objectifs réalisés

| Pilier (Well-Architected Framework) | Objectifs réalisés du pilier |
|-------------------------------------|-------------------------------|
| Fiabilité | Propagation incrémentale des changements, reprise à partir d'une position. |
| Efficacité des performances | Pas de chargement complet ; charge réduite sur la source. |

## Source

[Debezium documentation](https://debezium.io/documentation/)
