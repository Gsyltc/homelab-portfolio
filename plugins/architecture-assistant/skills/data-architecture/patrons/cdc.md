# Patron — CDC (Change Data Capture)

## Définition

Le patron **CDC (Change Data Capture)** capture les modifications (insertions, mises à jour, suppressions) d'une source de données et les propage vers une ou plusieurs cibles, de manière incrémentale et temps réel ou quasi-temps réel. CDC évite le rechargement complet des données (full load) en ne capturant que les deltas.

**Principe** : lire le journal de transactions de la source (WAL pour PostgreSQL, redo logs pour Oracle, binlog pour MySQL, etc.) ou utiliser des mechanisms de capture intégrés (Snowflake Streams, Delta Lake changefeeds) pour propager les modifications vers une cible (data warehouse, data lake, autre base).

## Quand utiliser

- when you need near-real-time replication between systems.
- When full loads are too expensive (volume, latency, cost).
- When you need to audit data changes (lineage, compliance).
- When building event-driven architectures (CDC as event source).

## Quand ne pas utiliser

- If batch processing is acceptable and latency is not critical.
- If the source database does not support change logs or CDC mechanisms.
- If the volume of changes is very low (full load may be simpler).

## Implémentation par plateforme

### Azure
- **CDC** : SQL Server Change Data Capture (activé au niveau base), ou Azure Data Factory CDC connectors.
- **Cibles** : Azure Synapse, Azure Data Lake Storage, Event Hubs.

### AWS
- **CDC** : Amazon DMS (Database Migration Service) avec CDC, ou Debezium sur RDS/Aurora.
- **Cibles** : Redshift, S3, Kinesis Data Streams.

### Databricks
- **CDC** : Delta Lake changefeeds (Auto Loader avec cloudFiles), ou Spark structured streaming sur Kafka/Event Hubs.
- **Cibles** : Delta Lake tables (bronze/silver/gold), external systems via Databricks Workflows.

### Snowflake
- **CDC** : Snowflake Streams (sur tables ou schemas) + Tasks pour propager les changements.
- **Cibles** : autres tables Snowflake, external destinations via Snowpipe.

## Pièges

- **Latence de capture** : CDC est temps réel ou quasi-temps réel, mais la latence dépend du mécanisme (log-based vs trigger-based) et de la charge.
- **Ordre des modifications** : CDC garantit l'ordre par ligne mais pas nécessairement l'ordre global ; utiliser des clés de partitionnement si l'ordre global est critique.
- **Perte de données** : si le journal de transactions est purgé avant capture, des modifications peuvent être perdues ; surveiller la rétention des logs.

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : Outbox/Inbox (CDC comme source d'événements), Event sourcing (alternative complète à CDC).
