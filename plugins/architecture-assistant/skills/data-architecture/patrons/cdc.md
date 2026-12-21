# Patron — CDC (Change Data Capture)

## Définition

Le patron **CDC (Change Data Capture)** capture les modifications (insertions, mises à jour, suppressions) d'une source de données et les propage vers une ou plusieurs cibles, de manière incrémentale et temps réel ou quasi-temps réel. CDC évite le rechargement complet des données (full load) en ne capturant que les deltas.

**Principe** : lire le journal de transactions de la source (WAL pour PostgreSQL, redo logs pour Oracle, binlog pour MySQL, etc.) ou utiliser des mécanismes de capture intégrés (Snowflake Streams, Delta Lake changefeeds) pour propager les modifications vers une cible (data warehouse, data lake, autre base).

## Quand utiliser

- Quand il faut une réplication quasi temps réel entre systèmes.
- Quand les chargements complets sont trop coûteux (volume, latence, coût).
- Quand il faut auditer les modifications de données (traçabilité, conformité).
- Quand on construit une architecture événementielle (CDC comme source d'événements).

## Quand ne pas utiliser

- Si le traitement par lots est acceptable et que la latence n'est pas critique.
- Si la base source n'expose ni journal de modifications ni mécanisme CDC.
- Si le volume de modifications est très faible (un chargement complet peut être plus simple).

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

## Intégrations possibles

- **CDC + Medallion** : le CDC alimente la couche bronze ; silver applique les fusions (upsert) et la déduplication.
- **CDC + Outbox** : lecture de la table outbox par le journal de transactions au lieu d'un poller.
- **CDC + CQRS** : le flux de changements met à jour le modèle de lecture sans modifier le code d'écriture.
- **CDC + Lambda/Kappa** : le flux de changements est le journal d'entrée de la voie streaming.
- **Plateformes** : natif sur Fabric (Mirroring), Snowflake (Streams + Tasks), Databricks (Delta Change Data Feed, Lakeflow Connect), SAP (SLT, ODP) ; Guardium en complément pour l'audit. Détail : `references/mapping-patrons-plateformes.md`.

## Renvois

- Plateformes associées : toutes (Azure, AWS, Databricks, Snowflake).
- Patrons liés : Outbox/Inbox (CDC comme source d'événements), Event sourcing (alternative complète à CDC).
